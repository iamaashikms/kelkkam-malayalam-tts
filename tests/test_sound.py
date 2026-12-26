from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
import soundfile as sf

from app.audio.export import export, ffmpeg_path
from app.audio.sound import PITCH_RANGE, SPEED_RANGE, TONE_RANGE, Sound
from app.engines.base import Samples
from tests.conftest import RATE, tone

pytestmark = pytest.mark.skipif(ffmpeg_path() is None, reason="needs FFmpeg")


def render(folder: Path, audio: Samples, sound: Sound, rate: int = RATE) -> tuple[Samples, int]:
    wav = folder / "job.wav"
    sf.write(wav, audio, rate, subtype="PCM_16")
    return sf.read(export(wav, "wav", sound), dtype="float32")  # type: ignore[no-any-return]


def loudest_frequency(audio: Samples, rate: int) -> float:
    middle = audio[len(audio) // 4 : -len(audio) // 4]
    spectrum = np.abs(np.fft.rfft(middle * np.hanning(len(middle))))
    return float(np.argmax(spectrum) * rate / len(middle))


def level(audio: Samples) -> float:
    return float(np.sqrt(np.mean(audio**2)))


@pytest.mark.parametrize("speed", [0.5, 0.8, 1.25, 2.0])
def test_speed_changes_the_length_but_not_the_pitch(tmp_path: Path, speed: float) -> None:
    audio, rate = render(tmp_path, tone(4), Sound(speed=speed))
    assert len(audio) / rate == pytest.approx(4 / speed, rel=0.03)
    assert loudest_frequency(audio, rate) == pytest.approx(220, rel=0.02)


@pytest.mark.parametrize("pitch", [-6, -2.5, 3, 6])
@pytest.mark.parametrize("rate", [24_000, 22_050])
def test_pitch_changes_the_pitch_but_not_the_length(
    tmp_path: Path, pitch: float, rate: int
) -> None:
    source = 0.3 * np.sin(2 * np.pi * 220 * np.arange(4 * rate) / rate).astype(np.float32)
    audio, new_rate = render(tmp_path, source, Sound(pitch=pitch), rate)
    assert new_rate == rate
    assert len(audio) / rate == pytest.approx(4, rel=0.03)
    assert loudest_frequency(audio, rate) == pytest.approx(220 * 2 ** (pitch / 12), rel=0.02)


def test_tone_moves_the_balance_between_low_and_high(tmp_path: Path) -> None:
    low, high = tone(2, 120, 0.1), tone(2, 7000, 0.1)
    assert level(render(tmp_path, low, Sound(tone=-5))[0]) > level(low) * 1.5
    assert level(render(tmp_path, high, Sound(tone=-4))[0]) < level(high) * 0.7
    assert level(render(tmp_path, high, Sound(tone=5))[0]) > level(high) * 1.5


def test_every_extreme_works_without_distortion(tmp_path: Path) -> None:
    for speed in SPEED_RANGE:
        for pitch in PITCH_RANGE:
            for shade in TONE_RANGE:
                audio, _ = render(tmp_path, tone(1, 150, 0.85), Sound(speed, pitch, shade))
                assert len(audio)
                assert np.max(np.abs(audio)) <= 0.95


def test_the_normal_sound_is_the_untouched_file(tmp_path: Path) -> None:
    wav = tmp_path / "job.wav"
    sf.write(wav, tone(1), RATE)
    assert export(wav, "wav", Sound()) == wav


def test_only_the_last_changed_sound_is_kept(tmp_path: Path) -> None:
    render(tmp_path, tone(1), Sound(speed=1.2))
    normal = export(tmp_path / "job.wav", "mp3")
    last = export(tmp_path / "job.wav", "wav", Sound(speed=1.25))
    same = export(tmp_path / "job.wav", "mp3", Sound(speed=1.25))
    assert set(tmp_path.iterdir()) == {tmp_path / "job.wav", normal, last, same}
