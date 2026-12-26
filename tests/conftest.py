from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import numpy as np
import pytest

from app.config import Settings
from app.engines.base import ModelFiles, Mood, OneAtATime, Samples, Voice

RATE = 24_000


def tone(seconds: float, frequency: float = 220.0, level: float = 0.3) -> Samples:
    t = np.arange(int(seconds * RATE)) / RATE
    return (level * np.sin(2 * np.pi * frequency * t)).astype(np.float32)


class FakeEngine(OneAtATime):
    """Stands in for the speech model: each text becomes a tone as long as speech would be."""

    label = "Fake"
    description = "A test engine"
    sample_rate = RATE
    voices = (Voice("A", "Voice A"), Voice("B", "Voice B"))
    model_files: tuple[ModelFiles, ...] = ()
    is_installed = True

    def __init__(
        self,
        speak: Callable[[str, int], Samples] | None = None,
        engine_id: str = "fake",
        moods: tuple[Mood, ...] = (),
    ) -> None:
        self.id = self.name = engine_id
        self.moods = moods
        self.spoken_moods: list[str] = []
        self.load_count = 0
        self.loaded = False
        self.spoken: list[str] = []
        self._speak = speak or (lambda text, seed: tone(len(text) / 14 + 0.2))

    def load(self) -> None:
        if not self.loaded:
            self.load_count += 1
            self.loaded = True

    def unload(self) -> None:
        self.loaded = False

    def expand_numbers(self, text: str) -> str:
        return text

    def synthesize(self, text: str, voice: str, mood: str, seed: int) -> Samples:
        self.spoken.append(text)
        self.spoken_moods.append(mood)
        return self._speak(text, seed)


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        models_dir=tmp_path / "models",
        data_dir=tmp_path / "data",
        port=4740,
        max_text_chars=20_000,
        max_chunk_chars=80,
        keep_days=7,
    )
