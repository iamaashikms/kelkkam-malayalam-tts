#!/bin/bash
# Prepares everything: checks, Python environment, speech model. Safe to run again at any time.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$PATH:/opt/homebrew/bin"
UV_VERSION="0.14.0"

fail() { echo "✗ $1" >&2; exit 1; }

[[ "$(uname -sm)" == "Darwin arm64" ]] || fail "This app needs a Mac with an Apple chip (M1 or newer)."

python=""
for version in 3.12 3.13 3.11; do
  if command -v "python$version" >/dev/null; then python="python$version"; break; fi
done
[[ -n "$python" ]] || fail "Python 3.11, 3.12 or 3.13 is needed. Install it with: brew install python@3.12"

if ! command -v ffmpeg >/dev/null; then
  echo "! FFmpeg is missing. WAV works without it; for MP3 and M4A run: brew install ffmpeg"
fi

free_gb=$(df -g . | awk 'NR==2 {print $4}')
if [[ ! -f models/maya2-native-8bit/model.safetensors ]] && (( free_gb < 8 )); then
  fail "Only $free_gb GB is free. Please free up at least 8 GB."
fi

echo "→ Preparing the Python environment (.venv)"
[[ -x .venv/bin/python ]] || "$python" -m venv .venv
[[ -x .venv/bin/uv ]] || .venv/bin/python -m pip install --quiet --disable-pip-version-check "uv==$UV_VERSION"
# --inexact keeps uv itself, which lives in the same environment.
.venv/bin/uv sync --locked --inexact --quiet "$@"

echo "→ Preparing the speech model (3.7 GB the first time)"
.venv/bin/python -m scripts.download_models

echo "✓ Ready. Double-click 'Start Malayalam TTS.command' to open the app."
