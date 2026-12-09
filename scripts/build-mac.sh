#!/usr/bin/env bash
# Produce MijiaDesktop.app and a .dmg on macOS.
# Linux CI cannot build this binary. See docs/PUBLISH.md.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

if [[ "$(uname -s)" != "Darwin" ]]; then
  cat <<'EOF'
This host is not macOS, so no DMG was produced.
Linux CI cannot cross-compile the MijiaDesktop .app or .dmg.

Build on a Mac with Xcode command line tools, Rust 1.92+ (rustup stable), Node, and Python >= 3.10:

  xcode-select --install
  # rustup: https://rustup.rs
  ./scripts/agent-bootstrap.sh
  ./scripts/build-mac.sh

The script prints the .app and .dmg paths. Do not commit those files.
Attach the .dmg to a GitHub Release (Actions workflow macos-dmg, or the
manual steps in docs/PUBLISH.md).

Owner checkout used for a later local build:
  /Users/rio/Desktop/Project/MijiaDesktop
EOF
  exit 0
fi

if ! command -v rustc >/dev/null 2>&1 || ! command -v cargo >/dev/null 2>&1; then
  echo "Rust is required. Install it from https://rustup.rs and open a new shell." >&2
  exit 1
fi
if ! xcode-select -p >/dev/null 2>&1; then
  echo "Xcode command line tools are required: xcode-select --install" >&2
  exit 1
fi
if ! command -v npm >/dev/null 2>&1; then
  echo "npm is required to build the web UI and the Tauri shell." >&2
  exit 1
fi
if [[ ! -x "$ROOT/.venv/bin/python" ]]; then
  echo "Run ./scripts/agent-bootstrap.sh first." >&2
  exit 1
fi
if ! "$ROOT/.venv/bin/python" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)'; then
  echo "The .venv Python is older than 3.10. Re-run ./scripts/agent-bootstrap.sh." >&2
  exit 1
fi
if ! "$ROOT/.venv/bin/python" -c 'import re,subprocess,sys; text=subprocess.check_output(["rustc","--version"],text=True); match=re.search(r"(\d+)\.(\d+)", text); parts=tuple(int(part) for part in match.groups()); sys.exit(0 if parts >= (1, 92) else 1)'; then
  echo "Rust 1.92 or newer is required for this Tauri shell. Run: rustup update stable" >&2
  exit 1
fi

"$ROOT/.venv/bin/python" "$ROOT/scripts/gen-icons.py"
npm run build:desktop --prefix "$ROOT/apps/web"
"$ROOT/scripts/build-api-binary.sh"

if rustc --print host-tuple >/dev/null 2>&1; then
  TRIPLE="$(rustc --print host-tuple)"
else
  TRIPLE="$(rustc -Vv | awk '/^host:/{print $2}')"
fi
if [[ -z "$TRIPLE" ]]; then
  echo "Could not read the Rust host triple from rustc." >&2
  exit 1
fi

BIN_DIR="$ROOT/apps/desktop/src-tauri/binaries"
RES_DIR="$ROOT/apps/desktop/src-tauri/resources"
mkdir -p "$BIN_DIR" "$RES_DIR"
cp "$ROOT/packaging/dist/mijia-api" "$BIN_DIR/mijia-api-$TRIPLE"
chmod +x "$BIN_DIR/mijia-api-$TRIPLE"
cp "$ROOT/LICENSE" "$ROOT/NOTICE" "$ROOT/THIRD_PARTY.md" "$RES_DIR/"

cd "$ROOT/apps/desktop"
npm install
npx tauri build --config src-tauri/tauri.sidecar.json

shopt -s nullglob
dmgs=("$ROOT"/apps/desktop/src-tauri/target/release/bundle/dmg/*.dmg)
apps=("$ROOT"/apps/desktop/src-tauri/target/release/bundle/macos/*.app)
if [[ ${#dmgs[@]} -eq 0 || ${#apps[@]} -eq 0 ]]; then
  echo "tauri build finished without both a .dmg and a .app." >&2
  echo "Look under apps/desktop/src-tauri/target/release/bundle/." >&2
  exit 1
fi
echo "App: ${apps[0]}"
echo "DMG: ${dmgs[0]}"
echo "The bundled API listens on 127.0.0.1:8787, starts with the app, and stops on quit."
echo "The app uses a real Mi Home account. Scan the QR on the login screen with the Mi Home app."
