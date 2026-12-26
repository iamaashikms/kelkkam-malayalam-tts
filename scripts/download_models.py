"""Download speech models once: python -m scripts.download_models [engine ...]

Files are pinned to exact versions and checked by hash.
"""

from __future__ import annotations

import argparse
import os
import sys

# The models are public: never send a stored Hugging Face login, and send no usage statistics.
os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"  # noqa: S105 - a switch
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

from huggingface_hub import snapshot_download

from app.config import Settings
from app.engines.registry import create_engines

DEFAULT_ENGINES = ("maya", "piper")


def main() -> int:
    models_dir = Settings().models_dir
    engines = {engine.id: engine for engine in create_engines(models_dir)}
    parser = argparse.ArgumentParser(description="Download speech models")
    parser.add_argument("engines", nargs="*", metavar="engine", help=", ".join(engines))
    chosen = parser.parse_args().engines or DEFAULT_ENGINES
    if unknown := set(chosen) - set(engines):
        parser.error(f"unknown engine: {', '.join(sorted(unknown))}. Choose: {', '.join(engines)}")

    for engine_id in chosen:
        engine = engines[engine_id]
        for model in engine.model_files:
            print(f"Checking {engine.label}: {model.repo} …")
            try:
                snapshot_download(
                    model.repo,
                    revision=model.revision,
                    allow_patterns=list(model.files),
                    local_dir=models_dir / model.folder,
                )
            except Exception as error:
                print(f"\nThe download did not finish: {error}", file=sys.stderr)
                print("Check your internet connection and run this again.", file=sys.stderr)
                return 1
        if not engine.is_installed:
            print("Some model files are missing. Please run this again.", file=sys.stderr)
            return 1
        print(f"{engine.label} is ready.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
