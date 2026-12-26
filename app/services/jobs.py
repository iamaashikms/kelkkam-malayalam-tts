"""Runs conversions one at a time on a single background thread."""

from __future__ import annotations

import logging
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path

from app.core.errors import ConversionCancelled, TTSError
from app.services.conversion import ConversionService, Speaker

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
    duration: float | None = None
    error: str | None = None
    wav: Path | None = None
    cancel: threading.Event = field(default_factory=threading.Event)


class JobManager:
    def __init__(self, service: ConversionService, output_dir: Path) -> None:
        self._service = service
        self._output_dir = output_dir
        self._jobs: dict[str, Job] = {}
        # One worker, for two reasons: MLX models must stay on the thread that loaded them, and
        # two conversions at once would only slow each other down.
        self._worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="tts")

    def submit(self, text: str, speaker: Speaker) -> Job:
        self._service.check(text)
        job = Job(id=uuid.uuid4().hex)
        self._jobs[job.id] = job
        self._worker.submit(self._run, job, text, speaker)
        return job

    def get(self, job_id: str) -> Job | None:
        return self._jobs.get(job_id)

    def cancel(self, job: Job) -> None:
        job.cancel.set()
        if job.status is JobStatus.QUEUED:
            job.status = JobStatus.CANCELLED

    def close(self) -> None:
        for job in list(self._jobs.values()):
            job.cancel.set()
        self._worker.shutdown(wait=True, cancel_futures=True)

    def _run(self, job: Job, text: str, speaker: Speaker) -> None:
        if job.cancel.is_set():
            job.status = JobStatus.CANCELLED
            return
        job.status = JobStatus.PREPARING
        started: float | None = None

        def on_progress(done: int, total: int) -> None:
            nonlocal started
            now = time.monotonic()
            if started is None:
                started = now
            job.done, job.total, job.status = done, total, JobStatus.CONVERTING
            job.seconds_left = (now - started) / done * (total - done) if done else None

        try:
            result = self._service.convert(
                text, speaker, self._output_dir / f"{job.id}.wav", on_progress, job.cancel.is_set
            )
            job.wav, job.duration, job.status = result.wav, result.duration, JobStatus.DONE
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
