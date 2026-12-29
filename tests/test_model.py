"""Checks with the real voice model. Run with: pytest -m model"""

from __future__ import annotations

import socket
from pathlib import Path
from typing import Any

import numpy as np
import pytest

from app.config import PROJECT_ROOT, Settings
from app.engines.maya import MayaEngine
from app.engines.registry import create_engines
from app.services.conversion import ConversionService, Speaker

pytestmark = pytest.mark.model


@pytest.mark.parametrize(
    ("engine_id", "voice", "mood"),
    [
        ("maya", "Anirban", ""),
        ("svara", "Malayalam (Male)", "sad"),
        ("piper", "meera", ""),
        ("piper", "jahnavi", ""),
        ("piper", "charvi", ""),
    ],
)
def test_real_speech_is_made_without_the_internet(
    engine_id: str, voice: str, mood: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engines = {e.id: e for e in create_engines(PROJECT_ROOT / "models")}
    engine = engines.get(engine_id)
    if engine is None or not engine.is_installed:
        pytest.skip("The model is not downloaded")
    if voice not in {v.id for v in engine.voices}:
        pytest.skip("The files of this voice are not here")

    def refuse(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("The app tried to use the network")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)

    text = "ഇന്ന് നല്ല മഴയാണ്. 1990-ൽ ആണ് ഞാൻ ജനിച്ചത്.\nനമുക്ക് ഒരു coffee കുടിക്കാം."
    result = ConversionService([engine], Settings(data_dir=tmp_path)).convert(
        text, Speaker(engine, voice, mood), tmp_path / "out.wav"
    )
    assert 6 < result.duration < 20
    engine.unload()


def test_maya_gives_the_same_predictions_for_many_texts_as_for_one() -> None:
    """Texts of different length share each step, until one of them ends."""
    mx = pytest.importorskip("mlx.core", reason="needs an Apple chip")
    engine = MayaEngine(PROJECT_ROOT / "models")
    if not engine.is_installed:
        pytest.skip("The model is not downloaded")
    engine.load()
    reader = engine._reader
    model = reader._model
    sounds = mx.array(np.random.default_rng(0).integers(0, 2048, (2, 10, 32)))

    def follow(texts: list[str], rows: list[int]) -> Any:
        """The chances of each next sound for the last text."""
        _, _, cache = reader._begin(texts[0], "Jahnavi")
        for text in texts[1:]:
            for layer, new in zip(cache, reader._begin(text, "Jahnavi")[2], strict=True):
                layer.extend(new)
        chances = []
        for step in range(sounds.shape[1]):
            if step == 5 and len(rows) > 1:
                rows = rows[1:]
                for layer in cache:
                    layer.filter(mx.array([1]))
            frames = model.audio_in.frames(sounds[mx.array(rows), step])[:, None]
            _, logits = model(frames, cache)
            chances.append(mx.softmax(logits[-1, -1].astype(mx.float32)))
        return mx.stack(chances)

    short, long = "മഴ പെയ്തു.", "രാത്രി മുഴുവൻ കാറ്റ് വീശി, ആരോ വാതിലിൽ മുട്ടി."
    for first, second in ((short, long), (long, short)):
        alone, shared = follow([second], [1]), follow([first, second], [0, 1])
        difference = np.abs(np.array(alone - shared)).sum(axis=-1).mean() / 2
        assert difference < 0.05, "more than rounding"
    engine.unload()
