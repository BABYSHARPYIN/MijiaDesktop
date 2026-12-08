#!/usr/bin/env bash
# Build a one-file mijia_desktop binary with PyInstaller for the current OS.
# The macOS DMG script copies the result into the Tauri sidecar slot.
# Do not commit packaging/dist or apps/desktop/src-tauri/binaries.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PYTHON="${MIJIA_PYTHON:-$ROOT/.venv/bin/python}"
if [[ ! -x "$PYTHON" ]]; then
  echo "Run ./scripts/agent-bootstrap.sh first (expected $ROOT/.venv/bin/python)." >&2
  exit 1
fi
if ! "$PYTHON" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)'; then
  echo "The API binary needs Python >= 3.10. Re-run ./scripts/agent-bootstrap.sh." >&2
  exit 1
fi
"$PYTHON" -m pip install "pyinstaller>=6.11,<7"
OUT="$ROOT/packaging/dist"
WORK="$ROOT/packaging/build"
rm -rf "$OUT" "$WORK"
mkdir -p "$OUT" "$WORK"
"$PYTHON" -m PyInstaller \
  --noconfirm \
  --clean \
  --onefile \
  --name mijia-api \
  --noupx \
  --distpath "$OUT" \
  --workpath "$WORK" \
  --specpath "$WORK" \
  --paths "$ROOT/apps/api" \
  --collect-submodules mijia_desktop \
  --collect-all mijiaAPI \
  --collect-all uvicorn \
  --collect-all fastapi \
  --collect-all starlette \
  --collect-all pydantic \
  --collect-all pydantic_core \
  --collect-all anyio \
  --collect-all PIL \
  --collect-all qrcode \
  --copy-metadata mijiaAPI \
  --copy-metadata fastapi \
  --copy-metadata uvicorn \
  --copy-metadata pillow \
  --copy-metadata pydantic \
  "$ROOT/apps/api/mijia_desktop/standalone.py"
BIN="$OUT/mijia-api"
if [[ ! -x "$BIN" && -x "$OUT/mijia-api.exe" ]]; then
  BIN="$OUT/mijia-api.exe"
fi
if [[ ! -s "$BIN" ]]; then
  echo "PyInstaller did not write $OUT/mijia-api" >&2
  exit 1
fi
chmod +x "$BIN" 2>/dev/null || true
echo "API binary: $BIN"
