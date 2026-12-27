#!/bin/bash
# Everything that must pass before a merge. Add --model to include tests with the real voice.
set -euo pipefail
cd "$(dirname "$0")/.."
bin=.venv/bin; [[ -d .venv/Scripts ]] && bin=.venv/Scripts  # Windows
coverage=()
if [[ "$(uname -sm)" == "Darwin arm64" ]]; then  # elsewhere the tests of the Mac-only engines are skipped
  coverage=(--cov=app --cov-report=term-missing:skip-covered --cov-fail-under=85)
fi
"$bin/ruff" format --check .
"$bin/ruff" check .
"$bin/mypy"
"$bin/pytest" -q ${coverage[@]+"${coverage[@]}"}
if [[ "${1:-}" == "--model" ]]; then "$bin/pytest" -q -m model; fi
