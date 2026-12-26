"""Svara v1 on Apple Silicon: a language model that writes audio codes, and can act out a mood.

Like Maya, load() and synthesize_many() must run on one thread (see maya.py).
"""

from __future__ import annotations

import gc
import json
import logging
import time
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from app.core.errors import ModelLoadError, SynthesisError
from app.engines.base import ModelFiles, Mood, OneAtATime, Samples, Voice, are_downloaded
from app.engines.numbers import expand_malayalam_numbers

logger = logging.getLogger(__name__)

Frames = NDArray[np.int64]

SPEECH_MODEL = ModelFiles(
    repo="mlx-community/svara-tts-v1-8bit",
    revision="4531082be5031017247db28b144d0d9390f82273",
    folder="svara-8bit",
    files=(
        "model.safetensors",
        "model.safetensors.index.json",
        "config.json",
        "tokenizer.json",
        "tokenizer_config.json",
        "README.md",
    ),
)
AUDIO_CODEC = ModelFiles(
    repo="mlx-community/snac_24khz",
    revision="556af1cd3b1c5f2d294f6aa9bb886245d7b716ac",
    folder="snac-codec",
    files=("model.safetensors", "config.json", "README.md"),
)

# The prompt layout and sampling of Orpheus, the model Svara was trained from. The layout and values
# in Svara's own inference repository made it repeat phrases (docs/ENGINE_COMPARISON.md).
_BEGIN_OF_TEXT, _END_OF_TURN = 128000, 128009
_START_OF_HUMAN, _END_OF_HUMAN = 128259, 128260
_END_OF_SPEECH = 128258
_FIRST_AUDIO_CODE = 128266
_CODES_PER_LEVEL = 4096
_CODES_PER_FRAME = 7
_TOKENS_PER_SECOND = 82
_TEMPERATURE, _TOP_P = 0.6, 0.8
_REPETITION_PENALTY, _REPETITION_WINDOW = 1.3, 20
# Long audio is decoded in windows, which needs far less memory. Neighbouring frames avoid clicks.
_WINDOW_FRAMES, _CONTEXT_FRAMES = 32, 2


class SvaraEngine(OneAtATime):
    id = "svara"
    label = "Svara"
    description = "Can speak with a mood, such as sad or fearful. Two voices."
    name = f"svara-8bit-{SPEECH_MODEL.revision[:8]}"
    sample_rate = 24_000
    voices = (
        Voice("Malayalam (Female)", "Woman"),
        Voice("Malayalam (Male)", "Man"),
    )
    moods = (
        Mood("neutral", "Normal"),
        Mood("happy", "Happy"),
        Mood("sad", "Sad"),
        Mood("fear", "Fearful"),
        Mood("anger", "Angry"),
        Mood("surprise", "Surprised"),
        Mood("disgust", "Disgusted"),
    )
    model_files = (SPEECH_MODEL, AUDIO_CODEC)

    def __init__(self, models_dir: Path) -> None:
        self._models_dir = models_dir
        self._model: Any = None
        self._codec: Any = None
        self._tokenizer: Any = None

    @property
    def is_installed(self) -> bool:
        return are_downloaded(self.model_files, self._models_dir)

    def load(self) -> None:
        if self._model is not None:
            return
        if not self.is_installed:
            raise ModelLoadError(
                "Svara is not installed yet. Run ./scripts/setup.sh svara to add it."
            )
        started = time.perf_counter()
        try:
            import mlx.core as mx
            from mlx_audio.codec.models.snac import SNAC
            from mlx_audio.lm.models.llama import Model, ModelArgs
            from mlx_audio.utils import apply_quantization
            from tokenizers import Tokenizer

            folder = self._models_dir / SPEECH_MODEL.folder
            config = json.loads((folder / "config.json").read_text())
            weights: Any = mx.load(str(folder / "model.safetensors"))
            model = Model(ModelArgs.from_dict(config))
            apply_quantization(model, config, weights)
            model.load_weights(list(weights.items()))
            mx.eval(model.parameters())
            model.eval()

            codec_folder = self._models_dir / AUDIO_CODEC.folder
            codec = SNAC.from_config(codec_folder / "config.json")
            codec.load_weights(str(codec_folder / "model.safetensors"))
            mx.eval(codec.parameters())
            codec.eval()
            self._tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
        except Exception as error:
            logger.exception("Could not load Svara")
            raise ModelLoadError(
                "Svara could not be loaded. Close other large apps and try again. "
                "If it keeps failing, run ./scripts/setup.sh svara to repair the download."
            ) from error
        self._model, self._codec = model, codec
        logger.info("Svara loaded in %.1f s", time.perf_counter() - started)

    def unload(self) -> None:
        if self._model is None:
            return
        import mlx.core as mx

        self._model = self._codec = self._tokenizer = None
        gc.collect()
        mx.clear_cache()

    def expand_numbers(self, text: str) -> str:
        return expand_malayalam_numbers(text)

    def synthesize(self, text: str, voice: str, mood: str, seed: int) -> Samples:
        self.load()
        import mlx.core as mx

        mx.random.seed(seed)
        try:
            codes = self._write_codes(_prompt(self._tokenizer, text, voice, mood), len(text))
            frames = to_frames(codes)
            if len(frames) == 0:
                raise SynthesisError("Svara returned no audio.")
            return self._decode(frames)
        except SynthesisError:
            raise
        except Exception as error:
            logger.exception("Speech generation failed")
            raise SynthesisError("Svara failed while reading the text.") from error
        finally:
            mx.clear_cache()

    def _decode(self, frames: Frames) -> Samples:
        import mlx.core as mx

        levels = [mx.array(level)[None] for level in to_levels(frames)]
        windows = []
        for start in range(0, len(frames), _WINDOW_FRAMES):
            end = min(start + _WINDOW_FRAMES, len(frames))
            audio = self._codec.decode_range(levels, start, end, _CONTEXT_FRAMES, _CONTEXT_FRAMES)
            windows.append(np.array(audio, dtype=np.float32).reshape(-1))
            mx.clear_cache()
        return np.concatenate(windows)

    def _write_codes(self, prompt: list[int], characters: int) -> list[int]:
        import mlx.core as mx
        from mlx_audio.lm.generate import generate_step
        from mlx_audio.lm.sample_utils import make_logits_processors, make_sampler

        codes: list[int] = []
        max_seconds = 5 + characters / 4  # past this the model is stuck
        for token, _ in generate_step(
            mx.array(prompt),
            self._model,
            max_tokens=int(max_seconds * _TOKENS_PER_SECOND),
            sampler=make_sampler(_TEMPERATURE, _TOP_P),
            logits_processors=make_logits_processors(
                repetition_penalty=_REPETITION_PENALTY,
                repetition_context_size=_REPETITION_WINDOW,
            ),
        ):
            if token == _END_OF_SPEECH:
                break
            if token >= _FIRST_AUDIO_CODE:  # smaller ones only mark where the speech starts
                codes.append(int(token) - _FIRST_AUDIO_CODE)
        return codes


def _prompt(tokenizer: Any, text: str, voice: str, mood: str) -> list[int]:
    tag = "" if mood == "neutral" else f" <{mood}>"
    words = tokenizer.encode(f"{voice}: {text}{tag}", add_special_tokens=False).ids
    return [_START_OF_HUMAN, _BEGIN_OF_TEXT, *words, _END_OF_TURN, _END_OF_HUMAN]


def to_frames(codes: list[int]) -> Frames:
    """Group codes in frames of seven and drop frames with a code from the wrong position."""
    whole = len(codes) // _CODES_PER_FRAME * _CODES_PER_FRAME
    frames = np.array(codes[:whole], dtype=np.int64).reshape(-1, _CODES_PER_FRAME)
    frames = frames - np.arange(_CODES_PER_FRAME) * _CODES_PER_LEVEL
    good = ((frames >= 0) & (frames < _CODES_PER_LEVEL)).all(axis=1)
    return frames[good]


def to_levels(frames: Frames) -> list[list[int]]:
    """Order the codes as the SNAC decoder wants them: coarse, middle and fine."""
    positions = ([0], [1, 4], [2, 3, 5, 6])
    return [frames[:, columns].reshape(-1).tolist() for columns in positions]
