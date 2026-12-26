from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

import numpy as np
import pytest
import soundfile as sf

from app.config import Settings
from app.core.errors import ConversionCancelled, InvalidTextError, SynthesisError
from app.services.conversion import ConversionService, Speaker
from tests.conftest import RATE, FakeEngine, tone

SENTENCE = "ഇത് ഒരു പരീക്ഷണ വാചകം ആണ്, ഭാഗം {} ഇവിടെ തീരുന്നു."
LONG_TEXT = "\n".join(" ".join(SENTENCE.format(f"{p}-{s}") for s in range(5)) for p in range(40))


def test_long_text_is_read_completely_in_order_with_one_model_load(
    settings: Settings, tmp_path: Path
) -> None:
    engine = FakeEngine()
    progress: list[tuple[int, int]] = []
    result = ConversionService([engine], settings).convert(
        LONG_TEXT, Speaker(engine, "A"), tmp_path / "out.wav", lambda d, t: progress.append((d, t))
    )
    assert "".join("".join(engine.spoken).split()) == "".join(LONG_TEXT.split())
    assert engine.load_count == 1
    total = len(engine.spoken)
    assert progress == [(n, total) for n in range(total + 1)]
    info = sf.info(result.wav)
    assert (info.samplerate, info.channels) == (RATE, 1)
    assert info.duration == pytest.approx(result.duration)
    assert not list(settings.work_dir.iterdir()), "temporary pieces must be removed"


def test_same_text_continues_after_a_failure(settings: Settings, tmp_path: Path) -> None:
    broken = True

    def speak(text: str, seed: int) -> np.ndarray:
        if broken and "3-0" in text:
            raise SynthesisError("boom")
        return tone(len(text) / 14)

    engine = FakeEngine(speak)
    service = ConversionService([engine], settings)
    with pytest.raises(SynthesisError):
        service.convert(LONG_TEXT, Speaker(engine, "A"), tmp_path / "out.wav")
    finished = len(engine.spoken) - 1
    assert finished > 5
    assert not (tmp_path / "out.wav").exists()

    broken = False
    engine.spoken.clear()
    service.convert(LONG_TEXT, Speaker(engine, "A"), tmp_path / "out.wav")
    assert "3-0" in engine.spoken[0], "pieces that were ready must not be generated again"


def test_another_voice_does_not_reuse_pieces(settings: Settings, tmp_path: Path) -> None:
    engine = FakeEngine()
    service = ConversionService([engine], settings)
    calls = 0

    def stop_after_two() -> bool:
        nonlocal calls
        calls += 1
        return calls > 2

    with pytest.raises(ConversionCancelled):
        service.convert(
            LONG_TEXT, Speaker(engine, "A"), tmp_path / "a.wav", is_cancelled=stop_after_two
        )
    first = engine.spoken[0]
    engine.spoken.clear()
    service.convert(LONG_TEXT, Speaker(engine, "B"), tmp_path / "b.wav")
    assert engine.spoken[0] == first


@pytest.mark.parametrize(
    "bad",
    [np.zeros(RATE, dtype=np.float32), tone(0.1), tone(60)],
    ids=["silent", "words skipped", "stuck"],
)
def test_implausible_audio_is_generated_again(
    settings: Settings, tmp_path: Path, bad: np.ndarray
) -> None:
    seeds: list[int] = []

    def speak(text: str, seed: int) -> np.ndarray:
        seeds.append(seed)
        return bad if len(seeds) == 1 else tone(len(text) / 14)

    engine = FakeEngine(speak)
    ConversionService([engine], settings).convert(
        SENTENCE.format(1), Speaker(engine, "A"), tmp_path / "out.wav"
    )
    assert len(set(seeds)) == 2


def test_pieces_finished_in_any_order_are_joined_in_the_right_one(
    settings: Settings, tmp_path: Path
) -> None:
    class Backwards(FakeEngine):
        def synthesize_many(self, texts: Any, *choice: Any) -> Any:
            return reversed(list(super().synthesize_many(texts, *choice)))

    levels = {"ഒന്ന്": 0.1, "രണ്ട്": 0.2, "മൂന്ന്": 0.3}

    def speak(text: str, seed: int) -> np.ndarray:
        if "രണ്ട്" in text and seed == 1000:
            return np.zeros(RATE, dtype=np.float32)  # this one has to be tried again
        return tone(1, level=next(level for word, level in levels.items() if word in text))

    engine = Backwards(speak)
    result = ConversionService([engine], settings).convert(
        "\n".join(levels), Speaker(engine, "A"), tmp_path / "out.wav"
    )
    audio, _ = sf.read(result.wav)
    peaks = [np.abs(part).max() for part in np.array_split(audio, 3)]
    assert peaks == sorted(peaks)
    assert len(engine.spoken) == 4


def test_a_difficult_piece_is_read_in_smaller_parts(settings: Settings, tmp_path: Path) -> None:
    engine = FakeEngine(lambda text, seed: tone(len(text) / 14 if len(text) < 40 else 0.1))
    text = SENTENCE.format(1)
    ConversionService([engine], settings).convert(text, Speaker(engine, "A"), tmp_path / "out.wav")
    short = [t for t in engine.spoken if len(t) < 40]
    assert "".join("".join(short).split()) == "".join(text.split())


def test_unreadable_text_reports_the_part(settings: Settings, tmp_path: Path) -> None:
    engine = FakeEngine(lambda text, seed: np.zeros(RATE, dtype=np.float32))
    with pytest.raises(SynthesisError, match="മലയാളം"):
        ConversionService([engine], settings).convert(
            "മലയാളം.", Speaker(engine, "A"), tmp_path / "out.wav"
        )


def test_empty_text_never_loads_the_model(settings: Settings, tmp_path: Path) -> None:
    engine = FakeEngine()
    with pytest.raises(InvalidTextError):
        ConversionService([engine], settings).convert(
            "  ", Speaker(engine, "A"), tmp_path / "out.wav"
        )
    assert engine.load_count == 0


def test_moods_reach_the_engine_and_do_not_share_pieces(settings: Settings, tmp_path: Path) -> None:
    engine = FakeEngine()
    service = ConversionService([engine], settings)
    checks = iter([False, True])
    with pytest.raises(ConversionCancelled):
        service.convert(
            LONG_TEXT, Speaker(engine, "A", "sad"), tmp_path / "a.wav",
            is_cancelled=lambda: next(checks),
        )  # fmt: skip
    first = engine.spoken[0]
    service.convert(LONG_TEXT, Speaker(engine, "A", "happy"), tmp_path / "b.wav")
    assert engine.spoken[1] == first
    assert engine.spoken_moods[:2] == ["sad", "happy"]


def test_only_the_chosen_engine_stays_in_memory(settings: Settings, tmp_path: Path) -> None:
    first, second = FakeEngine(engine_id="first"), FakeEngine(engine_id="second")
    service = ConversionService([first, second], settings)
    service.convert("മലയാളം.", Speaker(first, "A"), tmp_path / "a.wav")
    assert (first.loaded, second.loaded) == (True, False)
    service.convert("മലയാളം.", Speaker(second, "A"), tmp_path / "b.wav")
    assert (first.loaded, second.loaded) == (False, True)
    assert second.spoken == ["മലയാളം."]


def test_only_old_unfinished_pieces_are_removed(settings: Settings) -> None:
    old, new = settings.work_dir / "old", settings.work_dir / "new"
    old.mkdir(parents=True)
    new.mkdir()
    past = time.time() - 8 * 86_400
    os.utime(old, (past, past))
    ConversionService([FakeEngine()], settings).remove_old_pieces()
    assert list(settings.work_dir.iterdir()) == [new]
