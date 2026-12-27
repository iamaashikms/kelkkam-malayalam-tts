#!/bin/bash
# Prepares everything on a Mac or on Linux. Safe to run again at any time. See setup.py for the options.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$PATH:/opt/homebrew/bin"
for python in python3.12 python3.13 python3.11 python3.14 python3; do
  if "$python" -c 'import sys; sys.exit(not (3, 11) <= sys.version_info[:2] <= (3, 14))' 2>/dev/null; then
    exec "$python" scripts/setup.py "$@"
  fi
done
install="sudo apt install python3 python3-venv"
[[ "$(uname)" == "Darwin" ]] && install="brew install python@3.12"
echo "✗ Python 3.11, 3.12, 3.13 or 3.14 is needed. Install it with: $install" >&2
exit 1
