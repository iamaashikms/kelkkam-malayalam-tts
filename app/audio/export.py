"""Turn the finished WAV into the format and sound the listener wants, with FFmpeg."""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
import sys
import threading
import time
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


# Where installers put FFmpeg when PATH does not know it yet: apps started from Finder do not get
# Homebrew's folder, and Windows windows opened before the installation do not get winget's.
_FFMPEG_FOLDERS = os.pathsep.join(
    ["/opt/homebrew/bin", "/usr/local/bin"]
    if sys.platform != "win32"
    else [os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Links")]
)
FFMPEG_INSTALL = {
    "darwin": "brew install ffmpeg",
    "win32": "winget install Gyan.FFmpeg",
}.get(sys.platform, "sudo apt install ffmpeg")


def ffmpeg_path() -> str | None:
    return shutil.which("ffmpeg") or shutil.which("ffmpeg", path=_FFMPEG_FOLDERS)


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
            _remove(path)


def _remove(path: Path) -> None:
    """Windows refuses to delete a file that is being sent to the browser: wait for it briefly."""
    for _ in range(20):
        try:
            return path.unlink(missing_ok=True)
        except PermissionError:
            time.sleep(0.1)
    logger.warning("%s is still in use. It will be deleted when the page is refreshed.", path.name)


def _remove_other_sounds(wav: Path, sound: Sound) -> None:
    """Keep one changed sound per conversion: trying many on a long text would fill the disk."""
    for path in _changed_sounds(wav):
        if not path.name.startswith(f"{wav.stem}~{sound.tag}."):
            _remove(path)


def _changed_sounds(wav: Path) -> list[Path]:
    # Names are free text, so they must not be used as a search pattern.
    return [path for path in wav.parent.glob("*~*") if path.name.startswith(f"{wav.stem}~")]


def _encode(wav: Path, destination: Path, audio_format: str, sound: Sound) -> None:
    ffmpeg = ffmpeg_path()
    if ffmpeg is None:
        raise AudioProcessingError(
            "FFmpeg is needed for MP3 and M4A files and for the sound settings. Install it with "
            f"'{FFMPEG_INSTALL}', or download the WAV file with the normal sound."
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
