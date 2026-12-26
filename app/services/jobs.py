"""Runs conversions one at a time on a single background thread."""

from __future__ import annotations

import logging
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from enum import StrEnum

from app.core.errors import ConversionCancelled, TTSError
from app.services.conversion import ConversionService, Speaker
from app.services.library import Library, Recording, count_words, preview
from app.services.naming import file_name

logger = logging.getLogger(__name__)


class JobStatus(StrEnum):
    QUEUED = "queued"
    PREPARING = "preparing"
    CONVERTING = "converting"
    DONE = "done"
    FAILED = "failed"
    CANCELLED = "cancelled"


ACTIVE = frozenset({JobStatus.QUEUED, JobStatus.PREPARING, JobStatus.CONVERTING})


@dataclass
class Job:
    id: str
    status: JobStatus = JobStatus.QUEUED
    done: int = 0
    total: int = 0
    seconds_left: float | None = None
    error: str | None = None
    recording: Recording | None = None
    cancel: threading.Event = field(default_factory=threading.Event)


class JobManager:
    def __init__(self, service: ConversionService, library: Library) -> None:
        self._service = service
        self._library = library
        self._jobs: dict[str, Job] = {}
        # One worker, for two reasons: MLX models must stay on the thread that loaded them, and
        # two conversions at once would only slow each other down.
        self._worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="tts")

    def submit(self, text: str, speaker: Speaker, name: str = "") -> Job:
        self._service.check(text)
        job = Job(id=uuid.uuid4().hex)
        self._jobs[job.id] = job
        self._worker.submit(self._run, job, text, speaker, name)
        return job

    def get(self, job_id: str) -> Job | None:
        return self._jobs.get(job_id)

    def cancel(self, job: Job) -> None:
        job.cancel.set()
        if job.status is JobStatus.QUEUED:
            job.status = JobStatus.CANCELLED

    def clear(self) -> None:
        """Stop all conversions, delete all audio and free the memory of the engines."""
        for job in list(self._jobs.values()):
            self.cancel(job)
        self._jobs.clear()
        self._library.clear()
        # The rest waits for the piece being read. Models may only be touched on the worker thread.
        self._worker.submit(self._service.forget_everything)

    def close(self) -> None:
        for job in list(self._jobs.values()):
            job.cancel.set()
        # Waiting jobs end at once because they are cancelled; a waiting clean-up still runs.
        self._worker.shutdown(wait=True)

    def _run(self, job: Job, text: str, speaker: Speaker, name: str) -> None:
        if job.cancel.is_set():
            job.status = JobStatus.CANCELLED
            return
        job.status = JobStatus.PREPARING
        began = time.monotonic()
        first: tuple[float, int] | None = None  # pieces kept from an earlier try took no time
        voice = next(v.short_label for v in speaker.engine.voices if v.id == speaker.voice)
        # Chosen when the work starts: earlier conversions in the queue may take the same name.
        recording_id = self._library.free_id(file_name(name, text, voice))

        def on_progress(done: int, total: int) -> None:
            nonlocal first
            now = time.monotonic()
            started, already_done = first = first or (now, done)
            made = done - already_done
            job.done, job.total, job.status = done, total, JobStatus.CONVERTING
            job.seconds_left = (now - started) / made * (total - done) if made else None

        try:
            result = self._service.convert(
                text, speaker, self._library.wav(recording_id), on_progress, job.cancel.is_set
            )
            recording = Recording(
                id=recording_id,
                text=preview(text),
                words=count_words(text),
                engine=speaker.engine.id,
                voice=speaker.voice,
                mood=speaker.mood,
                duration=result.duration,
                seconds_taken=time.monotonic() - began,
                created=time.time(),
            )
            self._library.add(recording)
            if job.cancel.is_set():  # everything was cleared while the last piece was joined
                self._library.delete(recording_id)
                raise ConversionCancelled("The conversion was stopped.")
            job.recording, job.status = recording, JobStatus.DONE
        except ConversionCancelled:
            job.status = JobStatus.CANCELLED
        except TTSError as error:
            job.error, job.status = str(error), JobStatus.FAILED
        except OSError as error:
            logger.exception("Conversion failed")
            job.error = f"A file could not be written ({error.strerror}). Is the disk full?"
            job.status = JobStatus.FAILED
        except Exception:
            logger.exception("Conversion failed")
            job.error = "Something unexpected went wrong. Details are in the Terminal window."
            job.status = JobStatus.FAILED
