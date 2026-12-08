#!/usr/bin/env bash
# Install Python and web dependencies for agents and humans.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
# shellcheck disable=SC1091
source "$ROOT/scripts/python_picker.sh"

if venv_is_stale "$ROOT"; then
  echo "Removing .venv because its Python is older than 3.10." >&2
  echo "macOS /usr/bin/python3 is often 3.9 and cannot install this project." >&2
  rm -rf .venv
fi

if [[ ! -d .venv ]]; then
  if ! PYTHON="$(select_python)"; then
    python_requirement_message >&2
    exit 1
  fi
  echo "Creating .venv with $PYTHON"
  "$PYTHON" -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
python scripts/gen-icons.py

if ! command -v npm >/dev/null 2>&1; then
  echo "npm is required for the web UI" >&2
  exit 1
fi
npm install --prefix apps/web
echo "Bootstrap finished. Next: ./scripts/agent-dev.sh"
