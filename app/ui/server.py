"""Local web interface: a small JSON API and one static page."""

import logging
import mimetypes
from collections.abc import AsyncIterator, Awaitable, Callable, Sequence
from contextlib import asynccontextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Annotated, Any, Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app import __doc__ as app_description
from app.audio.export import MEDIA_TYPES, export, ffmpeg_path
from app.audio.sound import PITCH_RANGE, SPEED_RANGE, TONE_RANGE, Sound
from app.config import Settings
from app.core.errors import AudioProcessingError, InvalidTextError
from app.engines.base import TTSEngine
from app.services.conversion import ConversionService, Speaker
from app.services.jobs import Job, JobManager
from app.services.library import Library, Recording

logger = logging.getLogger(__name__)
# Some Windows computers call scripts plain text, and browsers then refuse to run them.
mimetypes.add_type("text/javascript", ".js")
_STATIC = Path(__file__).parent / "static"
_CSP = "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"


class ConversionRequest(BaseModel):
    text: str
    engine: str
    voice: str
    mood: str = ""
    name: str = ""


def _describe_engine(engine: TTSEngine) -> dict[str, Any]:
    return {
        "id": engine.id,
        "label": engine.label,
        "description": engine.description,
        "installed": engine.is_installed,
        "voices": [{"id": v.id, "label": v.label} for v in engine.voices],
        "moods": [{"id": m.id, "label": m.label} for m in engine.moods],
    }


def _describe(job: Job) -> dict[str, Any]:
    return {
        "id": job.id,
        "status": job.status,
        "done": job.done,
        "total": job.total,
        "seconds_left": job.seconds_left,
        "recording": asdict(job.recording) if job.recording else None,
        "error": job.error,
    }


def create_app(engines: Sequence[TTSEngine], settings: Settings) -> FastAPI:
    service = ConversionService(engines, settings)
    library = Library(settings.generated_dir)
    jobs = JobManager(service, library)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        service.remove_old_pieces()
        yield
        jobs.close()

    app = FastAPI(
        title="Malayalam TTS",
        description=app_description or "",
        lifespan=lifespan,
        docs_url=None,  # the built-in API pages load scripts from the internet
        redoc_url=None,
    )
    # Refuse other host names, so that a website cannot reach this app through DNS tricks.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    @app.middleware("http")
    async def security_headers(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        response = await call_next(request)
        response.headers["Content-Security-Policy"] = _CSP
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-cache"
        return response

    @app.exception_handler(InvalidTextError)
    async def invalid_text(_: Request, error: InvalidTextError) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=422)

    @app.exception_handler(AudioProcessingError)
    async def audio_failed(_: Request, error: AudioProcessingError) -> JSONResponse:
        return JSONResponse({"detail": str(error)}, status_code=500)

    def find_job(job_id: str) -> Job:
        job = jobs.get(job_id)
        if job is None:
            raise HTTPException(404, "This conversion no longer exists. Please convert again.")
        return job

    def find_recording(recording_id: str) -> Recording:
        recording = library.get(recording_id)
        if recording is None:
            raise HTTPException(404, "This audio no longer exists. Please convert again.")
        return recording

    FoundJob = Annotated[Job, Depends(find_job)]  # noqa: N806 - a type alias
    FoundRecording = Annotated[Recording, Depends(find_recording)]  # noqa: N806

    @app.get("/api/status")
    def status() -> dict[str, Any]:
        return {
            "app": "malayalam-tts",
            "engines": [_describe_engine(engine) for engine in engines],
            "formats": list(MEDIA_TYPES) if ffmpeg_path() else ["wav"],
            "max_text_chars": settings.max_text_chars,
        }

    @app.post("/api/jobs", status_code=202)
    def start(request: ConversionRequest) -> dict[str, Any]:
        engine = next((e for e in engines if e.id == request.engine), None)
        if engine is None:
            raise HTTPException(422, "Please choose an engine from the list.")
        if request.voice not in {v.id for v in engine.voices}:
            raise HTTPException(422, "Please choose a voice from the list.")
        if request.mood not in ({m.id for m in engine.moods} or {""}):
            raise HTTPException(422, "Please choose a mood from the list.")
        speaker = Speaker(engine, request.voice, request.mood)
        return _describe(jobs.submit(request.text, speaker, request.name))

    @app.get("/api/jobs/{job_id}")
    def progress(job: FoundJob) -> dict[str, Any]:
        return _describe(job)

    @app.post("/api/jobs/{job_id}/cancel")
    def cancel(job: FoundJob) -> dict[str, Any]:
        jobs.cancel(job)
        return _describe(job)

    @app.get("/api/recordings")
    def recordings() -> list[dict[str, Any]]:
        return [asdict(recording) for recording in library.all()]

    @app.delete("/api/recordings", status_code=204)
    def clear_everything() -> None:
        jobs.clear()

    @app.delete("/api/recordings/{recording_id}", status_code=204)
    def delete_recording(recording: FoundRecording) -> None:
        library.delete(recording.id)

    @app.get("/api/recordings/{recording_id}/audio.{audio_format}")
    def audio(
        recording: FoundRecording,
        audio_format: Literal["wav", "mp3", "m4a"],
        speed: Annotated[float, Query(ge=SPEED_RANGE[0], le=SPEED_RANGE[1])] = 1.0,
        pitch: Annotated[float, Query(ge=PITCH_RANGE[0], le=PITCH_RANGE[1])] = 0.0,
        tone: Annotated[float, Query(ge=TONE_RANGE[0], le=TONE_RANGE[1])] = 0.0,
    ) -> FileResponse:
        return FileResponse(
            export(library.wav(recording.id), audio_format, Sound(speed, pitch, tone)),
            media_type=MEDIA_TYPES[audio_format],
            filename=f"{recording.id}.{audio_format}",
            content_disposition_type="inline",
        )

    app.mount("/", StaticFiles(directory=_STATIC, html=True), name="static")
    return app
