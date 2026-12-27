from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from app.audio import export as export_module
from app.audio.export import export, ffmpeg_path
from app.audio.processing import is_valid_chunk, join_chunks, save_chunk, trim
from app.core.errors import AudioProcessingError
from tests.conftest import RATE, tone

needs_ffmpeg = pytest.mark.skipif(ffmpeg_path() is None, reason="FFmpeg is not installed")


def dominant_frequency(audio: np.ndarray) -> float:
    spectrum = np.abs(np.fft.rfft(audio))
    return float(np.fft.rfftfreq(len(audio), 1 / RATE)[np.argmax(spectrum)])


def test_join_keeps_order_pauses_and_length(tmp_path: Path) -> None:
    parts = []
    for index, frequency in enumerate((200, 400, 800)):
        path = tmp_path / f"{index}.wav"
        save_chunk(path, tone(1, frequency), RATE)
        parts.append((path, 0.5))
    duration = join_chunks(parts, tmp_path / "all.wav", RATE)

    audio, rate = sf.read(tmp_path / "all.wav")
    assert rate == RATE
    assert duration == pytest.approx(4.0)  # no pause after the last piece
    assert len(audio) == 4 * RATE
    for start, frequency in ((0, 200), (1.5, 400), (3, 800)):
        piece = audio[int(start * RATE) : int((start + 1) * RATE)]
        assert dominant_frequency(piece) == pytest.approx(frequency, abs=2)
    assert np.max(np.abs(audio[int(1.05 * RATE) : int(1.45 * RATE)])) == 0


def test_join_refuses_a_different_sample_rate(tmp_path: Path) -> None:
    sf.write(tmp_path / "bad.wav", tone(1), 16_000)
    with pytest.raises(AudioProcessingError, match="wrong format"):
        join_chunks([(tmp_path / "bad.wav", 0)], tmp_path / "all.wav", RATE)
    assert not (tmp_path / "all.wav").exists()
    assert not list(tmp_path.glob("*.part"))


def test_join_reports_missing_and_empty_input(tmp_path: Path) -> None:
    with pytest.raises(AudioProcessingError):
        join_chunks([(tmp_path / "none.wav", 0)], tmp_path / "all.wav", RATE)
    with pytest.raises(AudioProcessingError):
        join_chunks([], tmp_path / "all.wav", RATE)


def test_trim_removes_silence_and_limits_peaks() -> None:
    silence = np.zeros(RATE, dtype=np.float32)
    trimmed = trim(np.concatenate([silence, tone(1, level=1.4), silence]), RATE)
    assert len(trimmed) / RATE == pytest.approx(1.2, abs=0.05)
    assert np.max(np.abs(trimmed)) <= 0.9
    assert trimmed[0] == trimmed[-1] == 0


def test_joins_have_no_clicks(tmp_path: Path) -> None:
    """Even pieces that start and stop in full voice, off centre, meet the pause smoothly."""
    parts = []
    for index in range(3):
        path = tmp_path / f"{index}.wav"
        save_chunk(path, trim(tone(1, 150 + 60 * index) + 0.05, RATE), RATE)
        parts.append((path, 0.35))
    join_chunks(parts, tmp_path / "all.wav", RATE)
    audio, _ = sf.read(tmp_path / "all.wav")
    speech_step = 2 * np.pi * 270 / RATE * 0.3  # the steepest step inside the tones themselves
    assert np.max(np.abs(np.diff(audio))) < speech_step * 1.2
    for pause in (1.0, 2.35):
        edge = audio[int((pause - 0.003) * RATE) : int(pause * RATE)]
        assert np.max(np.abs(edge)) < 0.01, "the voice fades out before the pause"


def test_silent_audio_is_an_error() -> None:
    with pytest.raises(AudioProcessingError):
        trim(np.zeros(RATE, dtype=np.float32), RATE)


def test_damaged_chunk_is_detected(tmp_path: Path) -> None:
    path = tmp_path / "a.wav"
    assert not is_valid_chunk(path, RATE)
    path.write_bytes(b"not audio")
    assert not is_valid_chunk(path, RATE)
    save_chunk(path, tone(0.5), RATE)
    assert is_valid_chunk(path, RATE)


@needs_ffmpeg
@pytest.mark.parametrize(("audio_format", "codec"), [("mp3", "mp3"), ("m4a", "aac")])
def test_export_creates_a_valid_file(tmp_path: Path, audio_format: str, codec: str) -> None:
    wav = tmp_path / "a.wav"
    sf.write(wav, tone(2), RATE)
    path = export(wav, audio_format)
    probe = subprocess.run(  # noqa: S603
        [
            str(Path(ffmpeg_path() or "").with_name("ffprobe")),
            "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path),
        ],
        check=True, capture_output=True,
    )  # fmt: skip
    info = json.loads(probe.stdout)
    assert info["streams"][0]["codec_name"] == codec
    assert float(info["format"]["duration"]) == pytest.approx(2, abs=0.15)
    assert not list(tmp_path.glob("*.part"))


def test_export_without_ffmpeg_explains_what_to_do(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(export_module, "ffmpeg_path", lambda: None)
    with pytest.raises(AudioProcessingError, match="install"):
        export(tmp_path / "a.wav", "mp3")
    assert export(tmp_path / "a.wav", "wav") == tmp_path / "a.wav"


@needs_ffmpeg
def test_failed_export_leaves_nothing_behind(tmp_path: Path) -> None:
    wav = tmp_path / "a.wav"
    wav.write_bytes(b"broken")
    with pytest.raises(AudioProcessingError, match="WAV"):
        export(wav, "mp3")
    assert [p.name for p in tmp_path.iterdir()] == ["a.wav"]


def test_a_file_that_is_still_playing_is_deleted_a_moment_later(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Windows refuses to delete open files."""
    wav = tmp_path / "മഴ.wav"
    wav.touch()
    unlink, refusals = Path.unlink, [PermissionError()] * 2

    def busy(path: Path, missing_ok: bool = False) -> None:
        if path == wav and refusals:
            raise refusals.pop()
        unlink(path, missing_ok)

    monkeypatch.setattr(Path, "unlink", busy)
    monkeypatch.setattr(export_module.time, "sleep", lambda seconds: None)
    export_module.delete_audio(wav)
    assert not wav.exists()
    wav.touch()
    refusals[:] = [PermissionError()] * 99
    export_module.delete_audio(wav)  # gives up without an error; the next refresh tries again
    assert wav.exists()
