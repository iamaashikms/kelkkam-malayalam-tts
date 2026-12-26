"""Checks with the real voice model. Run with: pytest -m model"""

from __future__ import annotations

import socket
from pathlib import Path
from typing import Any

import pytest

from app.config import PROJECT_ROOT, Settings
from app.engines.registry import create_engines
from app.services.conversion import ConversionService, Speaker

pytestmark = pytest.mark.model


@pytest.mark.parametrize(
    ("engine_id", "voice", "mood"),
    [("maya", "Anirban", ""), ("svara", "Malayalam (Male)", "sad"), ("piper", "meera", "")],
)
def test_real_speech_is_made_without_the_internet(
    engine_id: str, voice: str, mood: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engines = {e.id: e for e in create_engines(PROJECT_ROOT / "models")}
    engine = engines[engine_id]
    if not engine.is_installed:
        pytest.skip("The model is not downloaded")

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
