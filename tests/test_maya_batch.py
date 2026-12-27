from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

mx = pytest.importorskip("mlx.core", reason="needs an Apple chip")

from app.engines import maya_batch  # noqa: E402
from app.engines.maya_batch import BatchReader, _Reading  # noqa: E402


class FakeMaya:
    """Says its text's number once for each step that is left, then ends.

    One step of sound is [number, number, steps left], so that mixed-up texts would be noticed.
    """

    config = SimpleNamespace(codebook_size=100)
    backbone = SimpleNamespace(lm=SimpleNamespace(layers=[]))
    _tokenizer = None

    def __init__(self) -> None:
        self.depth = SimpleNamespace(speaker_memory=lambda refs: None, generate=self.next_step)
        self.audio_in = SimpleNamespace(frames=lambda codes: codes.astype(mx.float32))
        self._codec = SimpleNamespace(decode_step=lambda codes: codes[:, :1])
        self.largest_batch = 0

    def compose_inputs(self, prompt: str) -> Any:
        number, steps = map(int, prompt.split())
        return mx.array([[[0.0, number, steps]]])

    def __call__(self, state: Any, cache: Any) -> tuple[Any, Any]:
        self.largest_batch = max(self.largest_batch, state.shape[0])
        sounds = mx.where(state[..., 2:] > 0, state[..., 1:2], 100)
        return state, 50.0 * (mx.arange(101) == sounds)

    @staticmethod
    def next_step(hidden: Any, first: Any, *settings: Any) -> Any:
        return mx.stack([first, hidden[:, 1], hidden[:, 2] - 1], axis=1).astype(mx.int32)


@pytest.fixture
def maya(monkeypatch: pytest.MonkeyPatch) -> FakeMaya:
    monkeypatch.setattr(maya_batch, "BATCH_SIZE", 4)
    monkeypatch.setattr(maya_batch, "pack_prompt", lambda tokenizer, text, language, voice: text)
    monkeypatch.setattr(maya_batch, "MimiStreamingDecoder", lambda codec: None)
    return FakeMaya()


def test_every_text_gets_its_own_sound_whatever_finishes_first(maya: FakeMaya) -> None:
    steps = [30, 3, 60, 5, 4, 26, 2, 9, 9, 40]
    texts = [f"{number} {count}" for number, count in enumerate(steps)]
    finished = list(BatchReader(maya, "ml").read(texts, "A", [100] * len(texts)))
    order = [index for index, _ in finished]
    assert sorted(order) == list(range(len(texts)))
    assert order[0] == 1, "short texts do not wait for long ones"
    assert maya.largest_batch == 4
    for index, audio in finished:
        assert audio.tolist() == [index] * steps[index]


def test_a_stuck_text_is_cut_off(maya: FakeMaya) -> None:
    [(_, audio)] = BatchReader(maya, "ml").read(["7 1000"], "A", [20])
    assert audio.tolist() == [7] * 20
    assert list(BatchReader(maya, "ml").read([], "A", [])) == []


def test_when_speech_ends() -> None:
    step = np.zeros(32)
    assert not _Reading(0, 9).is_over(1.0, True), "never before it has begun"
    assert _Reading(0, 9, codes=[step] * 2).is_over(0.35, False)
    assert _Reading(0, 9, codes=[step] * 2).is_over(0.1, True)
    slow = _Reading(0, 9, codes=[step] * 2)
    assert [slow.is_over(0.3, False) for _ in range(3)] == [False, False, True], "chances add up"
