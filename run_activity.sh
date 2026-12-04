#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# Big Data Systems - one-command activity runner
#
#   ./run_activity.sh 1
#   ./run_activity.sh 2
#   ./run_activity.sh 3
#   ./run_activity.sh 4
#   ./run_activity.sh 5
#   ./run_activity.sh all
#   ./run_activity.sh status
#   ./run_activity.sh help
#
# This wrapper only locates the project virtual environment and delegates to
# scripts/execution/run_activity.py.  All orchestration, validation, logging,
# evidence and screenshot handling lives in that single Python driver.
# ---------------------------------------------------------------------------
set -u

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="$ROOT/.venv/bin/python"

if [ ! -x "$PY" ]; then
  PY="$(command -v python3 2>/dev/null || true)"
fi

if [ -z "$PY" ] || [ ! -x "$PY" ]; then
  echo "ERROR: no Python interpreter found." >&2
  echo "Install Python 3.10+ and create the project virtual environment:" >&2
  echo "  python3 -m venv .venv && .venv/bin/python -m pip install -r backend/requirements.txt" >&2
  exit 127
fi

cd "$ROOT" || {
  echo "ERROR: cannot enter project root: $ROOT" >&2
  exit 1
}

exec "$PY" "$ROOT/scripts/execution/run_activity.py" "$@"
