"""Download speech models: python -m scripts.download_models [engine ...]

Files are pinned to exact versions and checked by hash, so running this again repairs damaged ones.
curl does the work because it continues a stopped download; huggingface_hub starts again.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

# The models are public: send no usage statistics.
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

from huggingface_hub import get_hf_file_metadata, hf_hub_url
from huggingface_hub.utils import logging as hub_logging

from app.config import Settings
from app.engines.base import ModelFiles
from app.engines.piper import TRAINED_FILES, TRAINED_FILES_URL, TRAINED_FOLDER
from app.engines.registry import create_engines

hub_logging.set_verbosity_error()  # it advises an account, which nobody needs here

DEFAULT_ENGINES = ("maya", "piper")
_CANNOT_CONTINUE = (22, 33, 36)  # curl: the server refused, or cannot continue this file


def _has_hash(path: Path, expected: str) -> bool:
    """Compare with a SHA-256, or with the shorter hash that Git gives to small files."""
    if not path.is_file():
        return False
    if len(expected) == 64:
        digest = hashlib.sha256()
    else:
        digest = hashlib.sha1(f"blob {path.stat().st_size}\0".encode(), usedforsecurity=False)
    with path.open("rb") as file:
        while block := file.read(1 << 20):
            digest.update(block)
    return digest.hexdigest() == expected


def download(url: str, target: Path, expected_hash: str) -> bool:
    """Fetch a file unless it is already there and undamaged. A stopped download continues."""
    if _has_hash(target, expected_hash):
        return True
    curl = shutil.which("curl")
    if curl is None:
        raise FileNotFoundError("curl is missing. Install it with: sudo apt install curl")
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(f"{target.name}.part")
    print(f"  {target.name}", flush=True)
    for _ in range(2):  # the second time from the start, if what was kept turns out to be damaged
        if not _has_hash(partial, expected_hash):
            command = [curl, "-fL", "--progress-bar", "--retry", "3", "-C", "-"]
            # Run inside the folder: curl on Windows cannot write to a path with Malayalam letters.
            code = subprocess.run(  # noqa: S603
                [*command, "-o", partial.name, url], cwd=partial.parent, check=False
            ).returncode
            if code in _CANNOT_CONTINUE:
                partial.unlink(missing_ok=True)
                continue
            if code:
                return False
        if _has_hash(partial, expected_hash):
            partial.replace(target)
            return True
        partial.unlink()
    return False


def download_model(model: ModelFiles, models_dir: Path) -> bool:
    for name in model.files:
        url = hf_hub_url(model.repo, name, revision=model.revision)
        expected_hash = get_hf_file_metadata(url, token=False).etag
        if not expected_hash or not download(url, models_dir / model.folder / name, expected_hash):
            return False
    return True


def download_trained_voices(models_dir: Path, url: str = TRAINED_FILES_URL) -> bool:
    """Fetch the Piper voices trained by this project. The app also works without them."""
    folder = models_dir / TRAINED_FOLDER
    return all(download(f"{url}/{name}", folder / name, h) for name, h in TRAINED_FILES.items())


def main() -> int:
    models_dir = Settings().models_dir
    engines = {engine.id: engine for engine in create_engines(models_dir)}
    parser = argparse.ArgumentParser(description="Download speech models")
    parser.add_argument("engines", nargs="*", metavar="engine", help=", ".join(engines))
    chosen = parser.parse_args().engines or [e for e in DEFAULT_ENGINES if e in engines]
    if unknown := set(chosen) - set(engines):
        names = ", ".join(sorted(unknown))
        parser.error(f"not available on this computer: {names}. Choose: {', '.join(engines)}")

    for engine_id in chosen:
        engine = engines[engine_id]
        for model in engine.model_files:
            print(f"Checking {engine.label}: {model.repo} …", flush=True)
            problem = "a file is missing or damaged"
            try:
                finished = download_model(model, models_dir)
            except Exception as error:
                finished, problem = False, str(error)
            if not finished:
                print(f"\nThe download did not finish: {problem}", file=sys.stderr)
                print("Check your internet connection and run this again.", file=sys.stderr)
                return 1
        if engine_id == "piper" and not download_trained_voices(models_dir):
            print("Jahnavi for Piper could not be downloaded. Everything else works without her.")
            print("Run the setup again later to add her.")
        print(f"{engine.label} is ready.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
