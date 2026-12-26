"""Checks with the real voice model. Run with: pytest -m model"""

from __future__ import annotations

import socket
from pathlib import Path
from typing import Any

import pytest

from app.config import PROJECT_ROOT, Settings
from app.engines.maya import MayaEngine
from app.services.conversion import ConversionService

pytestmark = pytest.mark.model


def test_real_speech_is_made_without_the_internet(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine = MayaEngine(PROJECT_ROOT / "models")
    if not engine.is_installed:
        pytest.skip("The model is not downloaded")

    def refuse(*args: Any, **kwargs: Any) -> None:
        raise AssertionError("The app tried to use the network")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "getaddrinfo", refuse)

    text = "ഇന്ന് നല്ല മഴയാണ്. 1990-ൽ ആണ് ഞാൻ ജനിച്ചത്.\nനമുക്ക് ഒരു coffee കുടിക്കാം."
    result = ConversionService(engine, Settings(data_dir=tmp_path)).convert(
        text, "Anirban", tmp_path / "out.wav"
    )
    assert 6 < result.duration < 20
