from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from app.core.errors import ModelLoadError, SynthesisError
from app.engines import registry
from app.engines.maya import drop_false_start
from app.engines.maya_numbers import normalization
from app.engines.piper import PIPER_VOICES, TRAINED_FOLDER, PiperEngine
from app.engines.registry import create_engines, has_apple_chip
from app.engines.svara import SvaraEngine, to_frames, to_levels
from tests.conftest import RATE, tone

needs_apple_chip = pytest.mark.skipif(not has_apple_chip(), reason="needs an Apple chip")


def test_engines_have_different_names_and_valid_choices(tmp_path: Path) -> None:
    engines = create_engines(tmp_path)
    for attribute in ("id", "name", "label"):
        assert len({getattr(e, attribute) for e in engines}) == len(engines)
    for engine in engines:
        assert engine.voices
        assert engine.description
        assert engine.model_files


def test_a_missing_engine_says_how_to_add_it(tmp_path: Path) -> None:
    for engine in create_engines(tmp_path):
        assert not engine.is_installed
        engine.unload()  # harmless when nothing is loaded
        with pytest.raises(ModelLoadError, match="setup"):
            engine.load()


def test_piper_comes_first_because_the_page_selects_the_first_engine(tmp_path: Path) -> None:
    assert create_engines(tmp_path)[0].id == "piper"


def test_only_piper_is_offered_without_an_apple_chip(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(registry, "has_apple_chip", lambda: False)
    assert [engine.id for engine in create_engines(tmp_path)] == ["piper"]


@needs_apple_chip
def test_the_copied_number_rules_are_those_of_mlx_audio() -> None:
    from mlx_audio.tts.models.maya2 import normalization as original

    ours, theirs = Path(normalization.__file__), Path(original.__file__)
    for name in ("normalization.py", "normalization_data.json"):
        assert ours.with_name(name).read_text("utf-8") == theirs.with_name(name).read_text("utf-8")


def test_maya_false_starts_are_removed_but_speech_is_not() -> None:
    step = RATE * 80 // 1000
    speech, silence, noise = tone(1), np.zeros(2 * step, np.float32), tone(0.08, 500, 0.015)
    false_start = np.concatenate([speech, silence, noise])
    assert len(drop_false_start(false_start, RATE)) == len(false_start) - step
    for complete in (speech, np.concatenate([silence, speech]), noise):
        assert drop_false_start(complete, RATE) is complete


def test_svara_codes_are_sorted_by_level_and_bad_frames_are_dropped() -> None:
    offsets = np.arange(7) * 4096
    first, second = (offsets + 1).tolist(), (offsets + np.arange(10, 17)).tolist()
    misplaced = [5] * 7
    frames = to_frames([*first, *misplaced, *second, 1, 2])
    assert frames.tolist() == [[1] * 7, [10, 11, 12, 13, 14, 15, 16]]
    assert to_levels(frames) == [[1, 10], [1, 1, 11, 14], [1, 1, 1, 1, 12, 13, 15, 16]]
    assert len(to_frames([])) == 0


LEVELS = {"meera": 0.1, "arjun": 0.2, "jahnavi": 0.7, "charvi": 0.8}


@pytest.fixture
def piper(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> PiperEngine:
    """Piper with small stand-ins for its voices: each says one second at its own level."""
    for name in PIPER_VOICES.files:
        path = tmp_path / PIPER_VOICES.folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()

    def load(path: Path) -> Any:
        level = next(x for name, x in LEVELS.items() if name in path.name)

        def synthesize(text: str, config: Any) -> list[Any]:
            if text == "broken":
                raise RuntimeError("secret detail")
            return [SimpleNamespace(audio_float_array=np.full(11_025, level)) for _ in text.split()]

        return SimpleNamespace(synthesize=synthesize)

    monkeypatch.setattr("piper_tts.PiperVoice.load", load)
    return PiperEngine(tmp_path)


def test_piper_uses_the_chosen_voice_and_joins_its_sentences(piper: PiperEngine) -> None:
    audio = piper.synthesize("ഒന്ന് രണ്ട്", "arjun", "", 1)
    assert audio.dtype == np.float32
    assert len(audio) == piper.sample_rate
    assert audio[0] == pytest.approx(0.2)
    piper.unload()
    assert piper.synthesize("ഒന്ന്", "meera", "", 1)[0] == pytest.approx(0.1), "loads again"


def test_piper_offers_a_trained_voice_only_when_its_files_are_there(
    piper: PiperEngine, tmp_path: Path
) -> None:
    assert [v.id for v in piper.voices] == ["meera", "arjun"]
    folder = tmp_path / TRAINED_FOLDER
    folder.mkdir()
    for voice in ("jahnavi", "charvi"):
        (folder / f"ml_IN-{voice}-medium.onnx").touch()
        assert voice not in {v.id for v in piper.voices}, "its settings file is missing"
        (folder / f"ml_IN-{voice}-medium.onnx.json").touch()
        assert piper.voices[-1].id == voice
        assert piper.synthesize("ഒന്ന്", voice, "", 1)[0] == pytest.approx(LEVELS[voice])
        piper.unload()


def test_piper_failures_are_explained(piper: PiperEngine, monkeypatch: pytest.MonkeyPatch) -> None:
    for text in ("broken", ""):
        with pytest.raises(SynthesisError, match="Piper"):
            piper.synthesize(text, "meera", "", 1)
    piper.unload()

    def fail(path: Path) -> None:
        raise ValueError("damaged file")

    monkeypatch.setattr("piper_tts.PiperVoice.load", fail)
    with pytest.raises(ModelLoadError, match="setup"):
        piper.load()


class FakeSvaraParts:
    """Stands in for the tokenizer, the language model and the codec of Svara."""

    def __init__(self, tokens: list[int]) -> None:
        self.tokens = tokens
        self.texts: list[str] = []
        self.prompts: list[list[int]] = []

    def encode(self, text: str, add_special_tokens: bool) -> Any:
        self.texts.append(text)
        return SimpleNamespace(ids=[7, 8])

    def generate_step(self, prompt: Any, model: Any, **options: Any) -> Any:
        self.prompts.append(prompt.tolist())
        return ((token, None) for token in self.tokens)

    def decode_range(self, levels: Any, start: int, end: int, left: int, right: int) -> Any:
        return np.full((1, (end - start) * 2048, 1), 0.1)


def make_svara(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, tokens: list[int]
) -> tuple[SvaraEngine, FakeSvaraParts]:
    parts = FakeSvaraParts(tokens)
    engine = SvaraEngine(tmp_path)
    engine._model = engine._codec = engine._tokenizer = parts
    monkeypatch.setattr("mlx_audio.lm.generate.generate_step", parts.generate_step)
    return engine, parts


FRAME = [128266 + position * 4096 for position in range(7)]
START, END = [128261, 128257], [128258]


@needs_apple_chip
def test_svara_reads_with_a_mood_and_stops_at_the_end_of_speech(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    engine, parts = make_svara(tmp_path, monkeypatch, [*START, *FRAME * 40, *END, *FRAME])
    audio = engine.synthesize("മഴ.", "Malayalam (Male)", "sad", 1)
    assert len(audio) == 40 * 2048, "all windows, and nothing after the end mark"
    engine.synthesize("മഴ.", "Malayalam (Female)", "neutral", 1)
    assert parts.texts == ["Malayalam (Male): മഴ. <sad>", "Malayalam (Female): മഴ."]
    assert parts.prompts[0] == [128259, 128000, 7, 8, 128009, 128260]
    engine.unload()
    with pytest.raises(ModelLoadError):
        engine.synthesize("മഴ.", "Malayalam (Male)", "sad", 1)


@needs_apple_chip
def test_svara_failures_are_explained(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    engine, parts = make_svara(tmp_path, monkeypatch, [*START, *END])
    with pytest.raises(SynthesisError, match="no audio"):
        engine.synthesize("മഴ.", "Malayalam (Male)", "sad", 1)
    parts.tokens = FRAME
    monkeypatch.setattr(parts, "decode_range", None)
    with pytest.raises(SynthesisError, match="failed"):
        engine.synthesize("മഴ.", "Malayalam (Male)", "sad", 1)
