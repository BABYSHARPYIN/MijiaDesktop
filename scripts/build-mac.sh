#!/usr/bin/env bash
# Best-effort macOS bundle. On Linux this only checks that the Tauri project is present.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "macOS packaging needs a Mac with Xcode command line tools and Rust."
  echo "The shell project is at apps/desktop. On a Mac:"
  echo "  ./scripts/agent-bootstrap.sh"
  echo "  ./scripts/build-web.sh   # or: npm run build:desktop --prefix apps/web"
  echo "  cd apps/desktop && npm install && npm run tauri build"
  echo "Start the API first (./scripts/agent-dev.sh or python -m mijia_desktop)."
  echo "The desktop build bakes VITE_API_BASE=http://127.0.0.1:8787 via apps/web/.env.desktop."
  exit 0
fi
"$ROOT/scripts/gen-icons.py" || "$ROOT/.venv/bin/python" "$ROOT/scripts/gen-icons.py"
npm run build:desktop --prefix "$ROOT/apps/web"
cd "$ROOT/apps/desktop"
npm install
npx tauri build
