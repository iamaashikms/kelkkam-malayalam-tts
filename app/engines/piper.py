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
# Trained by us on speech made with Maya 2 (docs/decisions/0007).
# A voice is offered only when its files are here.
TRAINED_VOICES = (
    Voice("jahnavi", "Jahnavi – woman, Maya 2 copy"),
    Voice("charvi", "Charvi – young woman, Maya 2 copy"),
)
TRAINED_FOLDER = "piper-trained"
TRAINED_FILES_URL = (
    "https://github.com/iamaashikms/kelkkam-malayalam-tts/releases/download/voices-1"
)
TRAINED_FILES = {  # name: SHA-256
    "ml_IN-jahnavi-medium.onnx": "13f42a7827d49aa494a1e8de4eaacb6560f2661685b15ec6c9ad521c1db944f7",
    "ml_IN-jahnavi-medium.onnx.json": (
        "255aeb526e2d96923117b471d45be668c106b9a962d9a5f34402781c0414deb6"
    ),
    "ml_IN-charvi-medium.onnx": "50dd7162d6f45607baf868a7649727da3e438da0a55902be6338bf127476fbba",
    "ml_IN-charvi-medium.onnx.json": (
        "3b1fa82a4cd145e21001944ae23868fe5bfadf40aafa03125d64286496210e1c"
    ),
}


def _model_path(name: str) -> str:
    return f"ml/ml_IN/{name}/medium/ml_IN-{name}-medium.onnx"


def _trained_path(voice: str) -> str:
    return f"{TRAINED_FOLDER}/ml_IN-{voice}-medium.onnx"


PIPER_VOICES = ModelFiles(
    repo="rhasspy/piper-voices",
    revision="6992629d6fdfcf57cbf19cae34e747a532a390f6",
    folder="piper",
    files=tuple(_model_path(voice.id) + suffix for voice in VOICES for suffix in ("", ".json")),
)
_SENTENCE_SILENCE = 0.35


class PiperEngine(OneAtATime):
    id = "piper"
    label = "Piper"
    description = "Very fast and light. Good for drafts and older computers; sounds plainer."
    name = f"piper-{PIPER_VOICES.revision[:8]}"
    sample_rate = 22_050
    moods: tuple[Mood, ...] = ()
    model_files = (PIPER_VOICES,)

    def __init__(self, models_dir: Path) -> None:
        self._models_dir = models_dir
        self._loaded: dict[str, Any] = {}

    @property
    def voices(self) -> tuple[Voice, ...]:
        return VOICES + self._trained_voices()

    def _trained_voices(self) -> tuple[Voice, ...]:
        return tuple(
            voice
            for voice in TRAINED_VOICES
            if all(
                (self._models_dir / (_trained_path(voice.id) + suffix)).is_file()
                for suffix in ("", ".json")
            )
        )

    @property
    def is_installed(self) -> bool:
        return are_downloaded(self.model_files, self._models_dir)

    def load(self) -> None:
        if self._loaded:
            return
        if not self.is_installed:
            raise ModelLoadError("Piper is not installed yet. Run the setup to add it.")
        try:
            from piper_tts import PiperVoice

            paths = {v.id: f"{PIPER_VOICES.folder}/{_model_path(v.id)}" for v in VOICES}
            paths |= {v.id: _trained_path(v.id) for v in self._trained_voices()}
            self._loaded = {
                voice: PiperVoice.load(self._models_dir / path) for voice, path in paths.items()
            }
        except Exception as error:
            logger.exception("Could not load Piper")
            raise ModelLoadError(
                "Piper could not be loaded. Run the setup again to repair it."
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
