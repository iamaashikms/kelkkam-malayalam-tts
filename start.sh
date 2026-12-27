#!/bin/bash
# Starts the app from a terminal: ./start.sh. Control-C stops it.
#   --no-browser    does not open the page by itself
set -euo pipefail
cd "$(dirname "$0")"
# Setup leaves models/.ready when it has finished. It only fetches what is missing, so it can run again.
if ! .venv/bin/python -c "import piper_tts" 2>/dev/null || [[ ! -f models/.ready ]]; then
  ./scripts/setup.sh --no-dev
fi
exec .venv/bin/python -m app "$@"
