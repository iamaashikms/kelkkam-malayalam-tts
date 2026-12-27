"""The voices trained by this project are downloaded and checked."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from app.engines.piper import TRAINED_FOLDER
from scripts import download_models


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def test_trained_voices_are_downloaded_checked_and_repaired(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source, models = tmp_path / "release", tmp_path / "models"
    source.mkdir()
    (source / "voice.onnx").write_bytes(b"good")
    monkeypatch.setattr(download_models, "TRAINED_FILES", {"voice.onnx": sha256(b"good")})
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


def test_a_stopped_download_continues_and_a_damaged_start_is_replaced(tmp_path: Path) -> None:
    source, target = tmp_path / "source", tmp_path / "models" / "voice"
    source.write_bytes(b"0123456789")
    target.parent.mkdir()
    for kept in (b"01234", b"xxxxx", b"0123456789", b"longer than the file"):
        target.unlink(missing_ok=True)
        (target.parent / "voice.part").write_bytes(kept)
        assert download_models.download(source.as_uri(), target, sha256(b"0123456789"))
        assert target.read_bytes() == b"0123456789"
        assert [path.name for path in target.parent.iterdir()] == ["voice"]


def test_small_files_are_checked_with_the_hash_git_uses(tmp_path: Path) -> None:
    source = tmp_path / "config.json"
    source.write_bytes(b"hello\n")
    git_hash = "ce013625030ba8dba906f756967f9e9ca394464a"
    assert download_models.download(source.as_uri(), tmp_path / "copy", git_hash)
