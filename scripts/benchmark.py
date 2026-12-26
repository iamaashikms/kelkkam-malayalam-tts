"""Measure speed and memory of Maya on this Mac: python -m scripts.benchmark"""

from __future__ import annotations

import time

import mlx.core as mx

from app.config import Settings
from app.engines.maya import MayaEngine

TEXT = (
    "കേരളത്തിന്റെ ചരിത്രത്തിന് ആയിരക്കണക്കിന് വർഷങ്ങളുടെ പഴക്കമുണ്ട്. പുരാതന കാലം മുതൽ തന്നെ "
    "അറബികളും റോമാക്കാരും ചൈനക്കാരും സുഗന്ധവ്യഞ്ജനങ്ങൾ തേടി ഇവിടെ എത്തിയിരുന്നു."
)


def main() -> None:
    engine = MayaEngine(Settings().models_dir)
    started = time.perf_counter()
    engine.load()
    print(f"load: {time.perf_counter() - started:.1f} s")
    for parts in (1, 1, 4, 12, 24):  # the first run includes the warm-up
        started = time.perf_counter()
        pieces = engine.synthesize_many([TEXT] * parts, "Jahnavi", "", seed=1)
        seconds = sum(len(audio) for _, audio in pieces) / engine.sample_rate
        elapsed = time.perf_counter() - started
        print(
            f"{parts:2} parts: {seconds:.0f} s of speech in {elapsed:.1f} s, "
            f"{seconds / elapsed:.1f}x real time"
        )
    print(f"peak model memory: {mx.get_peak_memory() / 1e9:.1f} GB")


if __name__ == "__main__":
    main()
