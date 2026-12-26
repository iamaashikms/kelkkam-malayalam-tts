"""Maya 2 Native on Apple Silicon, through mlx-audio.

MLX ties work to the thread that created it: load() and synthesize() must run on one thread.
"""

from __future__ import annotations

import gc
import logging
import os
import time
from pathlib import Path
from typing import Any

import numpy as np

from app.core.errors import ModelLoadError, SynthesisError
from app.engines.base import ModelFiles, Mood, Samples, Voice, are_downloaded
from app.engines.numbers import expand_malayalam_numbers

logger = logging.getLogger(__name__)


SPEECH_MODEL = ModelFiles(
    repo="aruntemme/maya2-native-mlx-8bit",
    revision="ee18411e5f4f69dcd526b66d2b18dbb8e2f21c8e",
    folder="maya2-native-8bit",
    files=(
        "model.safetensors",
        "model.safetensors.index.json",
        "config.json",
        "backbone/config.json",
        "backbone/generation_config.json",
        "backbone/tokenizer.json",
        "backbone/tokenizer_config.json",
        "voices/voices.json",
        "LICENSE",
        "README.md",
    ),
)
AUDIO_CODEC = ModelFiles(
    repo="kyutai/moshiko-pytorch-bf16",
    revision="2bfc9ae6e89079a5cc7ed2a68436010d91a3d289",
    folder="mimi-codec",
    files=("tokenizer-e351c8d8-checkpoint125.safetensors", "README.md"),
)

# The voices with Malayalam in their training data; the other ten speak it with an accent.
# Clearest first, as measured in docs/ENGINE_COMPARISON.md. The first one is the default.
VOICES = (
    Voice("Jahnavi", "Jahnavi – woman, warm and friendly"),
    Voice("Anirban", "Anirban – man, steady narrator"),
    Voice("Vasant", "Vasant – older man, steady narrator"),
    Voice("Charvi", "Charvi – young woman, energetic"),
    Voice("Siddhant", "Siddhant – man, clear and professional"),
    Voice("Malini", "Malini – older woman, steady narrator"),
    Voice("Nakul", "Nakul – young man, bright"),
    Voice("Vaidehi", "Vaidehi – woman, calm and gentle"),
    Voice("Ahana", "Ahana – young woman, bright"),
    Voice("Satvik", "Satvik – young man, warm and friendly"),
)

_FRAMES_PER_SECOND = 12.5
_LANGUAGE = "ml"
_SILENCE = 0.001  # -60 dBFS; the model's own silence is about -73


class MayaEngine:
    id = "maya"
    label = "Maya 2"
    description = "The most natural speech, with ten voices."
    name = f"maya2-8bit-{SPEECH_MODEL.revision[:8]}"
    sample_rate = 24_000
    voices = VOICES
    moods: tuple[Mood, ...] = ()
    model_files = (SPEECH_MODEL, AUDIO_CODEC)

    def __init__(self, models_dir: Path) -> None:
        self._models_dir = models_dir
        self._model: Any = None

    @property
    def is_installed(self) -> bool:
        return are_downloaded(self.model_files, self._models_dir)

    def load(self) -> None:
        if self._model is not None:
            return
        if not self.is_installed:
            raise ModelLoadError(
                "The speech model is not installed yet. Run ./scripts/setup.sh to download it."
            )
        # Everything is on disk. Make sure no library tries to look online.
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"
        started = time.perf_counter()
        try:
            from mlx_audio.codec.models.mimi import Mimi
            from mlx_audio.codec.models.mimi.mimi import mimi_202407
            from mlx_audio.tts.utils import load

            model = load(self._models_dir / SPEECH_MODEL.folder)
            codec = Mimi(mimi_202407(32))
            codec.load_pytorch_weights(
                str(self._models_dir / AUDIO_CODEC.folder / AUDIO_CODEC.files[0]), strict=True
            )
            codec.eval()
            # Private attribute: the public path can only fetch the codec from the Hugging Face
            # cache. This is why pyproject.toml pins mlx-audio exactly.
            model._codec = codec
        except Exception as error:
            logger.exception("Could not load the speech model")
            raise ModelLoadError(
                "The speech model could not be loaded. Close other large apps and try again. "
                "If it keeps failing, run ./scripts/setup.sh to repair the download."
            ) from error
        self._model = model
        logger.info("Speech model loaded in %.1f s", time.perf_counter() - started)

    def unload(self) -> None:
        if self._model is None:
            return
        import mlx.core as mx

        self._model = None
        gc.collect()
        mx.clear_cache()

    def expand_numbers(self, text: str) -> str:
        return expand_malayalam_numbers(text)

    def synthesize(self, text: str, voice: str, mood: str, seed: int) -> Samples:
        self.load()
        import mlx.core as mx

        mx.random.seed(seed)
        # Slow Malayalam speech is about 8 characters a second; past double that time it is stuck.
        max_seconds = 5 + len(text) / 4
        try:
            parts = [
                np.array(result.audio, dtype=np.float32)
                for result in self._model.generate(
                    text,
                    voice=voice,
                    lang_code=_LANGUAGE,
                    normalize=False,
                    max_tokens=int(max_seconds * _FRAMES_PER_SECOND),
                )
            ]
        except Exception as error:
            logger.exception("Speech generation failed")
            raise SynthesisError("The speech model failed while reading the text.") from error
        finally:
            mx.clear_cache()
        if not parts:
            raise SynthesisError("The speech model returned no audio.")
        return drop_false_start(np.concatenate(parts), self.sample_rate)


def drop_false_start(audio: Samples, sample_rate: int) -> Samples:
    """Remove the beginning of a new sound after the speech has ended.

    The model often decides to stop one step late. By then it has fallen silent and started another
    sound, which is cut off after 80 ms and is heard as a noise between two pieces.
    """
    step = int(sample_rate / _FRAMES_PER_SECOND)
    before = audio[-step - step // 2 : -step]
    if len(before) and float(np.sqrt(np.mean(before**2))) < _SILENCE:
        return audio[:-step]
    return audio
