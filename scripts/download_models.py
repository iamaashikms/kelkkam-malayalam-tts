"""Download the speech model once. Files are pinned to exact versions and checked by hash."""

from __future__ import annotations

import os
import sys

# The models are public: never send a stored Hugging Face login, and send no usage statistics.
os.environ["HF_HUB_DISABLE_IMPLICIT_TOKEN"] = "1"  # noqa: S105 - a switch
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"

from huggingface_hub import snapshot_download

from app.config import Settings
from app.engines.maya import MODEL_FILES, MayaEngine


def main() -> int:
    models_dir = Settings().models_dir
    for model in MODEL_FILES:
        print(f"Checking {model.repo} …")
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
    if not MayaEngine(models_dir).is_installed:
        print("Some model files are missing. Please run this again.", file=sys.stderr)
        return 1
    print(f"The speech model is ready in {models_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
