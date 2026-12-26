"""Turn the finished WAV into the format and sound the listener wants, with FFmpeg."""

from __future__ import annotations

import logging
import shutil
import subprocess
import threading
from pathlib import Path

import soundfile as sf

from app.audio.sound import Sound
from app.core.errors import AudioProcessingError

logger = logging.getLogger(__name__)

_lock = threading.Lock()  # two quick clicks must not write the same file at once

MEDIA_TYPES = {"wav": "audio/wav", "mp3": "audio/mpeg", "m4a": "audio/mp4"}
_ENCODERS = {
    "wav": ["-c:a", "pcm_s16le", "-f", "wav"],
    "mp3": ["-c:a", "libmp3lame", "-b:a", "128k", "-f", "mp3"],
    "m4a": ["-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", "-f", "ipod"],
}


def ffmpeg_path() -> str | None:
    # Apps started from Finder do not get Homebrew's folder in PATH.
    return shutil.which("ffmpeg") or shutil.which("ffmpeg", path="/opt/homebrew/bin:/usr/local/bin")


def export(wav: Path, audio_format: str, sound: Sound = Sound()) -> Path:  # noqa: B008 - immutable
    """Return the audio in the requested format and sound, converting it the first time only."""
    if audio_format == "wav" and sound.is_natural:
        return wav
    if audio_format not in _ENCODERS:
        raise AudioProcessingError(f"Unsupported audio format: {audio_format}")
    with _lock:
        if sound.is_natural:
            destination = wav.with_suffix(f".{audio_format}")
        else:
            destination = wav.with_name(f"{wav.stem}~{sound.tag}.{audio_format}")
            _remove_other_sounds(wav, sound)
        if not destination.exists():
            _encode(wav, destination, audio_format, sound)
        return destination


def delete_audio(wav: Path) -> None:
    """Delete a recording with every format and sound made from it."""
    with _lock:
        for path in [*(wav.with_suffix(f".{f}") for f in MEDIA_TYPES), *_changed_sounds(wav)]:
            path.unlink(missing_ok=True)


def _remove_other_sounds(wav: Path, sound: Sound) -> None:
    """Keep one changed sound per conversion: trying many on a long text would fill the disk."""
    for path in _changed_sounds(wav):
        if not path.name.startswith(f"{wav.stem}~{sound.tag}."):
            path.unlink(missing_ok=True)


def _changed_sounds(wav: Path) -> list[Path]:
    # Names are free text, so they must not be used as a search pattern.
    return [path for path in wav.parent.glob("*~*") if path.name.startswith(f"{wav.stem}~")]


def _encode(wav: Path, destination: Path, audio_format: str, sound: Sound) -> None:
    ffmpeg = ffmpeg_path()
    if ffmpeg is None:
        raise AudioProcessingError(
            "FFmpeg is needed for MP3 and M4A files and for the sound settings. Install it with "
            "'brew install ffmpeg', or download the WAV file with the normal sound."
        )
    partial = destination.with_suffix(f".{audio_format}.part")
    try:
        effects = [] if sound.is_natural else ["-af", sound.filters(sf.info(wav).samplerate)]
        command = [ffmpeg, "-y", "-v", "error", "-i", str(wav), *effects]
        command += [*_ENCODERS[audio_format], str(partial)]
        subprocess.run(command, check=True, capture_output=True, text=True, timeout=1800)  # noqa: S603
        partial.replace(destination)
    except (subprocess.SubprocessError, sf.LibsndfileError, OSError) as error:
        logger.error("FFmpeg failed: %s", getattr(error, "stderr", None) or error)
        raise AudioProcessingError(
            f"The {audio_format.upper()} file could not be created. "
            "Try the WAV file with the normal sound instead."
        ) from error
    finally:
        partial.unlink(missing_ok=True)
