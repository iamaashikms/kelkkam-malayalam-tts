"""The voices trained by this project are downloaded and checked."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from app.engines.piper import TRAINED_FOLDER
from scripts import download_models


def test_trained_voices_are_downloaded_checked_and_repaired(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source, models = tmp_path / "release", tmp_path / "models"
    source.mkdir()
    (source / "voice.onnx").write_bytes(b"good")
    monkeypatch.setattr(
        download_models, "TRAINED_FILES", {"voice.onnx": hashlib.sha256(b"good").hexdigest()}
    )
    voice = models / TRAINED_FOLDER / "voice.onnx"

    assert download_models.download_trained_voices(models, source.as_uri())
    assert voice.read_bytes() == b"good"

    voice.write_bytes(b"damaged")
    assert download_models.download_trained_voices(models, source.as_uri())
    assert voice.read_bytes() == b"good"


@pytest.mark.parametrize("content", [b"wrong", None])
def test_a_wrong_or_missing_voice_is_refused(
    content: bytes | None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source, models = tmp_path / "release", tmp_path / "models"
    source.mkdir()
    if content is not None:
        (source / "voice.onnx").write_bytes(content)
    monkeypatch.setattr(download_models, "TRAINED_FILES", {"voice.onnx": "0" * 64})
    assert not download_models.download_trained_voices(models, source.as_uri())
    assert list((models / TRAINED_FOLDER).iterdir()) == []
