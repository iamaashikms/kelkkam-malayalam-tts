"""Piper: small voices that run on the processor, many times faster than real time."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import numpy as np

from app.core.errors import ModelLoadError, SynthesisError
from app.engines.base import ModelFiles, Mood, OneAtATime, Samples, Voice, are_downloaded
from app.engines.numbers import expand_malayalam_numbers

logger = logging.getLogger(__name__)

VOICES = (
    Voice("meera", "Meera – woman, clear reader"),
    Voice("arjun", "Arjun – man, clear reader"),
)


def _model_path(voice: str) -> str:
    return f"ml/ml_IN/{voice}/medium/ml_IN-{voice}-medium.onnx"


PIPER_VOICES = ModelFiles(
    repo="rhasspy/piper-voices",
    revision="6992629d6fdfcf57cbf19cae34e747a532a390f6",
    folder="piper",
    files=tuple(_model_path(v.id) + suffix for v in VOICES for suffix in ("", ".json")),
)
_SENTENCE_SILENCE = 0.35


class PiperEngine(OneAtATime):
    id = "piper"
    label = "Piper"
    description = "Very fast and light. Good for drafts and older Macs; sounds plainer."
    name = f"piper-{PIPER_VOICES.revision[:8]}"
    sample_rate = 22_050
    voices = VOICES
    moods: tuple[Mood, ...] = ()
    model_files = (PIPER_VOICES,)

    def __init__(self, models_dir: Path) -> None:
        self._models_dir = models_dir
        self._loaded: dict[str, Any] = {}

    @property
    def is_installed(self) -> bool:
        return are_downloaded(self.model_files, self._models_dir)

    def load(self) -> None:
        if self._loaded:
            return
        if not self.is_installed:
            raise ModelLoadError("Piper is not installed yet. Run ./scripts/setup.sh to add it.")
        try:
            from piper_tts import PiperVoice

            folder = self._models_dir / PIPER_VOICES.folder
            self._loaded = {v.id: PiperVoice.load(folder / _model_path(v.id)) for v in VOICES}
        except Exception as error:
            logger.exception("Could not load Piper")
            raise ModelLoadError(
                "Piper could not be loaded. Run ./scripts/setup.sh to repair it."
            ) from error

    def unload(self) -> None:
        self._loaded = {}

    def expand_numbers(self, text: str) -> str:
        return expand_malayalam_numbers(text)

    def synthesize(self, text: str, voice: str, mood: str, seed: int) -> Samples:
        # Piper has no seed: every call varies a little by itself.
        self.load()
        from piper_tts import SynthesisConfig

        config = SynthesisConfig(sentence_silence=_SENTENCE_SILENCE)
        try:
            parts = [
                np.asarray(chunk.audio_float_array, dtype=np.float32)
                for chunk in self._loaded[voice].synthesize(text, config)
            ]
        except Exception as error:
            logger.exception("Speech generation failed")
            raise SynthesisError("Piper failed while reading the text.") from error
        if not parts:
            raise SynthesisError("Piper returned no audio.")
        return np.concatenate(parts)
