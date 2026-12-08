#!/usr/bin/env bash
# Install Python and web dependencies for agents and humans.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ ! -d .venv ]]; then
  python3 -m venv .venv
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
