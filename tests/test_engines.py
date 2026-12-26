from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from app.core.errors import ModelLoadError
from app.engines.registry import create_engines
from app.engines.svara import to_frames, to_levels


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
        with pytest.raises(ModelLoadError, match=r"setup\.sh"):
            engine.load()


def test_svara_codes_are_sorted_by_level_and_bad_frames_are_dropped() -> None:
    offsets = np.arange(7) * 4096
    first, second = (offsets + 1).tolist(), (offsets + np.arange(10, 17)).tolist()
    misplaced = [5] * 7
    frames = to_frames([*first, *misplaced, *second, 1, 2])
    assert frames.tolist() == [[1] * 7, [10, 11, 12, 13, 14, 15, 16]]
    assert to_levels(frames) == [[1, 10], [1, 1, 11, 14], [1, 1, 1, 1, 12, 13, 15, 16]]
    assert len(to_frames([])) == 0
