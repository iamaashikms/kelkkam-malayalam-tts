"""Maya reading several texts at once.

mlx-audio reads one text at a time, which leaves the graphics chip mostly idle. Here one step makes
the next 80 ms of up to BATCH_SIZE texts together, and a waiting text takes the place of a finished
one. The sampling rules and their values are those of ``Model.generate`` in mlx-audio 0.6.13.
"""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from typing import Any

import mlx.core as mx
import numpy as np
from mlx_audio.codec.models.mimi import MimiStreamingDecoder
from mlx_audio.lm.models.cache import BatchKVCache
from mlx_audio.tts.models.maya2.maya2 import pack_prompt

from app.engines.base import Samples

BATCH_SIZE = 12  # more gains little, because most of the work is then waiting for the chip

_TEMPERATURE = 0.9
_TOP_K = 64
_DETAIL_TEMPERATURE = 0.7
_DETAIL_TOP_K = 64
_REPEAT_PENALTY = 0.8
_REPEAT_WINDOW = 12
_MIN_STEPS = 2
_END_LIKELY = 0.35
_END_ACCUMULATED = 0.6
_CODEC_STEPS = 25  # turned into sound at once; more needs more memory


@dataclass
class _Reading:
    """One text being read."""

    index: int
    max_steps: int
    codes: list[Any] = field(default_factory=list)  # 32 numbers for each step
    recent: list[int] = field(default_factory=list)
    hazard: float = 0.0  # chance that the speech should have ended by now

    def is_over(self, end_chance: float, end_is_likeliest: bool) -> bool:
        if len(self.codes) >= self.max_steps:
            return True
        if len(self.codes) < _MIN_STEPS:
            return False
        self.hazard = 1 - (1 - self.hazard) * (1 - end_chance)
        return end_is_likeliest or end_chance >= _END_LIKELY or self.hazard >= _END_ACCUMULATED


class BatchReader:
    def __init__(self, model: Any, language: str) -> None:
        self._model = model
        self._language = language
        self._end = model.config.codebook_size  # the number that means "the speech has ended"
        self._memory = model.depth.speaker_memory(None)

    def read(
        self, texts: Sequence[str], voice: str, max_steps: Sequence[int]
    ) -> Iterator[tuple[int, Samples]]:
        """Yield (position in ``texts``, audio) as each text is finished, in any order."""
        waiting = list(range(len(texts)))
        readings: list[_Reading] = []
        cache: list[BatchKVCache] = []
        hidden: Any = None
        logits: Any = None
        while waiting or readings:
            while waiting and len(readings) < BATCH_SIZE:
                index = waiting.pop(0)
                new_hidden, new_logits, new_cache = self._begin(texts[index], voice)
                readings.append(_Reading(index, max_steps[index]))
                if hidden is None:
                    hidden, logits, cache = new_hidden, new_logits, new_cache
                    continue
                hidden = mx.concatenate([hidden, new_hidden])
                logits = mx.concatenate([logits, new_logits])
                for old, new in zip(cache, new_cache, strict=True):
                    old.extend(new)

            scores = self._scores(logits, readings)
            chances = mx.softmax(scores, axis=-1)
            ends = chances[:, self._end]
            likeliest = mx.argmax(chances, axis=-1) == self._end
            # Work out the next sound before asking whether there is one: waiting for the graphics
            # chip once for each step instead of twice is faster.
            codes = self._next_codes(hidden, logits, scores)
            mx.eval(ends, likeliest, codes)
            over = [
                reading.is_over(chance, is_likeliest)
                for reading, chance, is_likeliest in zip(
                    readings, np.array(ends), np.array(likeliest), strict=True
                )
            ]
            if any(over):
                for reading, is_over in zip(readings, over, strict=True):
                    if is_over:
                        yield reading.index, self._to_audio(reading)
                kept = [row for row, is_over in enumerate(over) if not is_over]
                readings = [readings[row] for row in kept]
                if not readings:
                    hidden = logits = None
                    continue
                rows = mx.array(kept)
                codes = codes[rows]
                for layer in cache:
                    layer.filter(rows)

            for reading, step in zip(readings, np.array(codes), strict=True):
                reading.codes.append(step)
                reading.recent = [*reading.recent, int(step[0])][-_REPEAT_WINDOW:]
            hidden, logits = self._model(self._model.audio_in.frames(codes)[:, None], cache)
            hidden, logits = hidden[:, -1], logits[:, -1]

    def _begin(self, text: str, voice: str) -> tuple[Any, Any, list[BatchKVCache]]:
        prompt = pack_prompt(self._model._tokenizer, text, self._language, voice)
        cache = [BatchKVCache([0]) for _ in self._model.backbone.lm.layers]
        hidden, logits = self._model(self._model.compose_inputs(prompt), cache)
        return hidden[:, -1], logits[:, -1], cache

    def _scores(self, logits: Any, readings: list[_Reading]) -> Any:
        """How well each sound fits next, without the unlikely and the just repeated ones."""
        penalties = np.zeros(logits.shape, dtype=np.float32)
        for row, reading in enumerate(readings):
            penalties[row, reading.recent] = _REPEAT_PENALTY
        scores = logits.astype(mx.float32) / _TEMPERATURE - mx.array(penalties)
        worst_kept = mx.sort(scores, axis=-1)[:, -_TOP_K][:, None]
        return mx.where(scores < worst_kept, -mx.inf, scores)

    def _next_codes(self, hidden: Any, logits: Any, scores: Any) -> Any:
        sounds = mx.arange(scores.shape[-1]) != self._end
        scores = mx.where(sounds, scores, -mx.inf)
        # When only the end was left, choose among all sounds.
        has_choice = mx.any(mx.isfinite(scores), axis=-1, keepdims=True)
        scores = mx.where(has_choice, scores, mx.where(sounds, logits.astype(mx.float32), -mx.inf))
        first = mx.random.categorical(scores)
        return self._model.depth.generate(
            hidden, first, self._memory, _DETAIL_TEMPERATURE, _DETAIL_TOP_K
        )

    def _to_audio(self, reading: _Reading) -> Samples:
        codes = mx.array(np.stack(reading.codes, axis=-1))[None]
        codec = self._model._codec
        MimiStreamingDecoder(codec)  # forgets the previous text
        parts = []
        for start in range(0, codes.shape[-1], _CODEC_STEPS):
            audio = codec.decode_step(codes[:, :, start : start + _CODEC_STEPS])
            parts.append(np.array(audio.astype(mx.float32)).reshape(-1))
        mx.clear_cache()  # otherwise unused memory grows to many gigabytes
        return np.concatenate(parts)
