#!/usr/bin/env bash
# Runs every guardrail. Stops at the first failure and exits non-zero.
set -euo pipefail
cd "$(dirname "$0")"

ruff check .
black --check .
pytest -q
