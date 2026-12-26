#!/bin/bash
# Everything that must pass before a merge. Add --model to include tests with the real voice.
set -euo pipefail
cd "$(dirname "$0")/.."
.venv/bin/ruff format --check .
.venv/bin/ruff check .
.venv/bin/mypy
.venv/bin/pytest -q --cov=app --cov-report=term-missing:skip-covered --cov-fail-under=85
if [[ "${1:-}" == "--model" ]]; then .venv/bin/pytest -q -m model; fi
