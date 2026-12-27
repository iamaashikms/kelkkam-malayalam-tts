"""Download speech models once: python -m scripts.download_models [engine ...]

Files are pinned to exact versions and checked by hash.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import subprocess
import sys
from pathlib import Path

# The models are public: never send a stored Hugging Face login, and send no usage statistics.
os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"  # noqa: S105 - a switch
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

from huggingface_hub import snapshot_download

from app.config import Settings
from app.engines.piper import TRAINED_FILES, TRAINED_FILES_URL, TRAINED_FOLDER
from app.engines.registry import create_engines

DEFAULT_ENGINES = ("maya", "piper")


def _has_hash(path: Path, sha256: str) -> bool:
    return path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == sha256


def download_trained_voices(models_dir: Path, url: str = TRAINED_FILES_URL) -> bool:
    """Fetch the Piper voices trained by this project. The app also works without them."""
    folder = models_dir / TRAINED_FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    for name, sha256 in TRAINED_FILES.items():
        target = folder / name
        if _has_hash(target, sha256):
            continue
        partial = folder / f"{name}.part"
        command = ["/usr/bin/curl", "-fsSL", "--retry", "3", "-o", str(partial), f"{url}/{name}"]
        finished = subprocess.run(command, check=False).returncode == 0  # noqa: S603
        if not finished or not _has_hash(partial, sha256):
            partial.unlink(missing_ok=True)
            return False
        partial.replace(target)
    return True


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
        if engine_id == "piper" and not download_trained_voices(models_dir):
            print("Jahnavi for Piper could not be downloaded. Everything else works without her.")
            print("Run this again later to add her.")
        print(f"{engine.label} is ready.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
