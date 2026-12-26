"""The engines the app offers, in the order the page shows them. The first is the default."""

from __future__ import annotations

from pathlib import Path

from app.engines.base import TTSEngine
from app.engines.maya import MayaEngine
from app.engines.piper import PiperEngine
from app.engines.svara import SvaraEngine


def create_engines(models_dir: Path) -> tuple[TTSEngine, ...]:
    return (MayaEngine(models_dir), SvaraEngine(models_dir), PiperEngine(models_dir))
