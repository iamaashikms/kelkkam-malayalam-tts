"""Measure speed and memory of the speech model on this Mac: python -m scripts.benchmark"""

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
    engine.synthesize("നമസ്കാരം.", "Jahnavi", seed=1)  # warm-up
    for run in range(3):
        started = time.perf_counter()
        audio = engine.synthesize(TEXT, "Jahnavi", seed=run)
        elapsed = time.perf_counter() - started
        seconds = len(audio) / engine.sample_rate
        print(
            f"run {run + 1}: {seconds:.1f} s of speech in {elapsed:.1f} s, {seconds / elapsed:.2f}x"
        )
    print(f"peak model memory: {mx.get_peak_memory() / 1e9:.1f} GB")


if __name__ == "__main__":
    main()
