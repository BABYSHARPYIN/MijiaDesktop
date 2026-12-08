#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
if [[ ! -x .venv/bin/pytest ]]; then
  echo "Run ./scripts/agent-bootstrap.sh first" >&2
  exit 1
fi
# shellcheck disable=SC1091
source .venv/bin/activate
pytest -q
