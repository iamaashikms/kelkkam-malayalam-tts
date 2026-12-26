#!/bin/bash
# Starts the app from a terminal: ./start.sh. Control-C stops it.
#   --no-browser    does not open the page by itself
set -euo pipefail
cd "$(dirname "$0")"
# Also after an update that needs new parts: setup only fetches what is missing.
if ! .venv/bin/python -c "import piper_tts" 2>/dev/null || [[ ! -f models/maya2-native-8bit/model.safetensors ]]; then
  ./scripts/setup.sh --no-dev
fi
exec .venv/bin/python -m app "$@"
