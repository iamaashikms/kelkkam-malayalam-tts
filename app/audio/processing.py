"""Checks, trims and joins speech. Audio is always decoded, never joined as raw bytes."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import numpy as np
import soundfile as sf

from app.core.errors import AudioProcessingError
from app.engines.base import Samples

_FRAME_SECONDS = 0.02
_SPEECH_LEVEL = 0.01  # about -40 dBFS
_KEEP_SECONDS = 0.1  # left around speech, so soft consonants and breaths are not clipped
_FADE_IN_SECONDS = 0.01
_FADE_OUT_SECONDS = 0.05
_PEAK = 0.89  # -1 dBFS


def speech_bounds(audio: Samples, sample_rate: int) -> tuple[int, int] | None:
    """Return the first and last sample of speech, or None when the audio is silent."""
    frame = int(sample_rate * _FRAME_SECONDS)
    count = len(audio) // frame
    if count == 0:
        return None
    levels = np.sqrt(np.mean(audio[: count * frame].reshape(count, frame) ** 2, axis=1))
    loud = np.flatnonzero(levels > _SPEECH_LEVEL)
    if len(loud) == 0:
        return None
    return int(loud[0]) * frame, (int(loud[-1]) + 1) * frame


def trim(audio: Samples, sample_rate: int) -> Samples:
    """Remove silence at both ends and fade the edges, so that joins do not click."""
    bounds = speech_bounds(audio, sample_rate)
    if bounds is None:
        raise AudioProcessingError("A piece of audio is silent.")
    keep = int(sample_rate * _KEEP_SECONDS)
    trimmed = audio[max(0, bounds[0] - keep) : bounds[1] + keep].copy()
    trimmed -= trimmed.mean()  # an offset would click where the pause begins
    fade_in = _ramp(min(int(sample_rate * _FADE_IN_SECONDS), len(trimmed) // 2))
    fade_out = _ramp(min(int(sample_rate * _FADE_OUT_SECONDS), len(trimmed) // 2))
    trimmed[: len(fade_in)] *= fade_in
    trimmed[len(trimmed) - len(fade_out) :] *= fade_out[::-1]
    peak = float(np.max(np.abs(trimmed)))
    return trimmed * (_PEAK / peak) if peak > _PEAK else trimmed


def _ramp(length: int) -> Samples:
    """A smooth rise from 0 to 1, without the corners of a straight line."""
    return (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, length))).astype(np.float32)


def save_chunk(path: Path, audio: Samples, sample_rate: int) -> None:
    """Write atomically, so an interrupted conversion never leaves half a file behind."""
    partial = path.with_suffix(".part")
    sf.write(partial, audio, sample_rate, format="WAV", subtype="FLOAT")
    partial.replace(path)


def is_valid_chunk(path: Path, sample_rate: int) -> bool:
    try:
        info = sf.info(path)
    except (sf.LibsndfileError, OSError):
        return False
    return bool(info.samplerate == sample_rate and info.channels == 1 and info.frames > 0)


def join_chunks(parts: Sequence[tuple[Path, float]], destination: Path, sample_rate: int) -> float:
    """Join (file, pause after it in seconds) into one 16-bit WAV. Returns its length in seconds.

    One chunk is in memory at a time, so the length of the text does not matter.
    """
    if not parts:
        raise AudioProcessingError("There is no audio to join.")
    partial = destination.with_suffix(".part")
    frames = 0
    try:
        with sf.SoundFile(
            partial, "w", samplerate=sample_rate, channels=1, format="WAV", subtype="PCM_16"
        ) as output:
            for index, (path, pause) in enumerate(parts):
                audio, rate = sf.read(path, dtype="float32", always_2d=False)
                if rate != sample_rate or audio.ndim != 1:
                    raise AudioProcessingError(f"Audio piece {index + 1} has the wrong format.")
                output.write(audio)
                frames += len(audio)
                if index < len(parts) - 1:
                    silence = np.zeros(int(pause * sample_rate), dtype=np.float32)
                    output.write(silence)
                    frames += len(silence)
        partial.replace(destination)
    except (sf.LibsndfileError, OSError) as error:
        raise AudioProcessingError(f"The audio could not be joined: {error}") from error
    finally:
        partial.unlink(missing_ok=True)
    return frames / sample_rate
