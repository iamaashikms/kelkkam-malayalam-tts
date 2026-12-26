"""Convert the finished WAV to other formats with FFmpeg."""

from __future__ import annotations

import logging
import shutil
import subprocess
import threading
from pathlib import Path

from app.core.errors import AudioProcessingError

logger = logging.getLogger(__name__)

_lock = threading.Lock()  # two quick clicks must not write the same file at once

MEDIA_TYPES = {"wav": "audio/wav", "mp3": "audio/mpeg", "m4a": "audio/mp4"}
_ENCODERS = {
    "mp3": ["-c:a", "libmp3lame", "-b:a", "128k", "-f", "mp3"],
    "m4a": ["-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", "-f", "ipod"],
}


def ffmpeg_path() -> str | None:
    # Apps started from Finder do not get Homebrew's folder in PATH.
    return shutil.which("ffmpeg") or shutil.which("ffmpeg", path="/opt/homebrew/bin:/usr/local/bin")


def export(wav: Path, audio_format: str) -> Path:
    """Return the audio in the requested format, converting it the first time only."""
    if audio_format == "wav":
        return wav
    if audio_format not in _ENCODERS:
        raise AudioProcessingError(f"Unsupported audio format: {audio_format}")
    with _lock:
        destination = wav.with_suffix(f".{audio_format}")
        return destination if destination.exists() else _encode(wav, destination, audio_format)


def _encode(wav: Path, destination: Path, audio_format: str) -> Path:
    ffmpeg = ffmpeg_path()
    if ffmpeg is None:
        raise AudioProcessingError(
            f"FFmpeg is needed for {audio_format.upper()} files. Install it with "
            "'brew install ffmpeg', or download the WAV file instead."
        )
    partial = destination.with_suffix(f".{audio_format}.part")
    command = [ffmpeg, "-y", "-v", "error", "-i", str(wav), *_ENCODERS[audio_format], str(partial)]
    try:
        subprocess.run(command, check=True, capture_output=True, text=True, timeout=1800)  # noqa: S603
        partial.replace(destination)
    except (subprocess.SubprocessError, OSError) as error:
        logger.error("FFmpeg failed: %s", getattr(error, "stderr", None) or error)
        raise AudioProcessingError(
            f"The {audio_format.upper()} file could not be created. Try the WAV file instead."
        ) from error
    finally:
        partial.unlink(missing_ok=True)
    return destination
