#!/bin/bash
# Double-click in Finder to start the app. Close this window to stop it.
cd "$(dirname "$0")" || exit 1
# Also after an update that needs new parts: setup only fetches what is missing.
if ! .venv/bin/python -c "import piper_tts" 2>/dev/null || [[ ! -f models/maya2-native-8bit/model.safetensors ]]; then
  ./scripts/setup.sh --no-dev || { read -r -p "Setup did not finish. Press Return to close."; exit 1; }
fi
.venv/bin/python -m app || read -r -p "The app stopped with an error. Press Return to close."
