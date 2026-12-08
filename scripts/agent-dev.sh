#!/usr/bin/env bash
# Start the API and the web UI.
# Mode is mock unless MIJIA_DESKTOP_MODE or ~/.config/mijia-desktop/mode says live.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
if [[ ! -x .venv/bin/python ]]; then
  echo "Run ./scripts/agent-bootstrap.sh first" >&2
  exit 1
fi
# shellcheck disable=SC1091
source .venv/bin/activate
# Leave MIJIA_DESKTOP_MODE unset unless the caller set it, so a saved
# ~/.config/mijia-desktop/mode choice still applies. Unset means mock.
export MIJIA_DESKTOP_HOST="${MIJIA_DESKTOP_HOST:-127.0.0.1}"
export MIJIA_DESKTOP_PORT="${MIJIA_DESKTOP_PORT:-8787}"
MODE_LABEL="${MIJIA_DESKTOP_MODE:-saved-or-mock}"

python -m mijia_desktop &
API_PID=$!
npm run dev --prefix apps/web &
WEB_PID=$!
trap 'kill $API_PID $WEB_PID 2>/dev/null || true' EXIT INT TERM
echo "API  http://${MIJIA_DESKTOP_HOST}:${MIJIA_DESKTOP_PORT}  mode=${MODE_LABEL}"
echo "Web  http://127.0.0.1:5173"
wait
