"""The engines the app offers, in the order the page shows them. The first is the default."""

from __future__ import annotations

import platform
import sys
from pathlib import Path

from app.engines.base import TTSEngine
from app.engines.maya import MayaEngine
from app.engines.piper import PiperEngine
from app.engines.svara import SvaraEngine


def has_apple_chip() -> bool:
    """Maya 2 and Svara run on MLX, which exists only for these Macs. Piper runs everywhere."""
    return (sys.platform, platform.machine()) == ("darwin", "arm64")


def create_engines(models_dir: Path) -> tuple[TTSEngine, ...]:
    piper = PiperEngine(models_dir)
    if not has_apple_chip():
        return (piper,)
    return (MayaEngine(models_dir), SvaraEngine(models_dir), piper)
