"""Prepares everything: checks, Python environment, speech models. Safe to run again at any time.

Started by setup.sh and start.bat with the Python they found, before anything is installed.
    svara       adds Svara (another 3.6 GB; Macs with an Apple chip only)
    --no-dev    leaves out the developer tools
"""

from __future__ import annotations

import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UV_VERSION = "0.14.0"
IS_WINDOWS = sys.platform == "win32"
HAS_APPLE_CHIP = (sys.platform, platform.machine()) == ("darwin", "arm64")
FREE_GB = 8 if HAS_APPLE_CHIP else 2


def fail(message: str) -> None:
    sys.exit(f"✗ {message}")


def run(*command: str | Path) -> None:
    code = subprocess.run([str(part) for part in command], cwd=ROOT, check=False).returncode  # noqa: S603
    if code:
        sys.exit(code)


def main() -> None:
    options = [a for a in sys.argv[1:] if a.startswith("--")]
    engines = [a for a in sys.argv[1:] if not a.startswith("--")]
    ready = ROOT / "models" / ".ready"

    if not (3, 11) <= sys.version_info[:2] <= (3, 14):
        fail(f"Python 3.11 to 3.14 is needed, this is {platform.python_version()}.")
    if sys.platform == "darwin" and not HAS_APPLE_CHIP:
        fail("On a Mac, this app needs an Apple chip (M1 or newer).")
    if not HAS_APPLE_CHIP:
        print("! Maya 2 and Svara need a Mac with an Apple chip. You get Piper, the fast engine.")
    free_gb = shutil.disk_usage(ROOT).free // 10**9
    if not ready.exists() and free_gb < FREE_GB:
        fail(f"Only {free_gb} GB is free. Please free up at least {FREE_GB} GB.")

    print("→ Preparing the Python environment (.venv)", flush=True)
    programs = ROOT / ".venv" / ("Scripts" if IS_WINDOWS else "bin")
    suffix = ".exe" if IS_WINDOWS else ""
    python, uv = programs / f"python{suffix}", programs / f"uv{suffix}"
    if subprocess.run([sys.executable, "-c", "import ensurepip"], check=False).returncode:
        fail("Part of Python is missing. Install it with: sudo apt install python3-venv")
    if not python.exists():
        run(sys.executable, "-m", "venv", ".venv")
    if not uv.exists():
        run(
            python, "-m", "pip", "install", "-q", "--disable-pip-version-check", f"uv=={UV_VERSION}"
        )
    # --inexact keeps uv itself, which lives in the same environment.
    run(uv, "sync", "--locked", "--inexact", "--quiet", "--python", python, *options)

    size = "3.9 GB" if HAS_APPLE_CHIP else "250 MB"
    print(f"→ Preparing the speech models ({size} the first time)", flush=True)
    run(python, "-m", "scripts.download_models", *engines)
    ready.touch()

    # Asked in the new environment, because the app knows where FFmpeg may be.
    question = "from app.audio.export import *; print('' if ffmpeg_path() else FFMPEG_INSTALL)"
    found = subprocess.run(  # noqa: S603
        [str(python), "-c", question], cwd=ROOT, check=True, capture_output=True, text=True
    )
    if install := found.stdout.strip():
        print(f"! FFmpeg is missing. WAV works without it; for MP3 and M4A run: {install}")
    print(f"✓ Ready. To open the app, run {'start.bat' if IS_WINDOWS else './start.sh'}")


if __name__ == "__main__":
    main()
