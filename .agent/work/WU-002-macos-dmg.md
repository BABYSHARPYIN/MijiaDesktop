# WU-002 Self-contained macOS DMG

- status: done
- branch: cursor/macos-dmg-sidecar-119d
- spec: docs/specs/003-macos.md

## Shape

Opening the installed Mac app starts the bundled API on 127.0.0.1:8787, shows the existing UI, and stops that API on quit. First launch is mock and works offline. Live QR login stays on the login screen. `./scripts/build-mac.sh` writes a .dmg on Darwin only. The binary is not committed.

Out of scope: notarization, Intel CI, micam inside the DMG, Windows.

## Craft

- [x] Branch created
- [x] Mock test covers mode switching without a Xiaomi account
- [x] Python picker tests cover 3.9 vs 3.12
- [x] `./scripts/smoke.sh` passes
- [x] Web build passes

## Reflect

Verified on Linux: `./scripts/smoke.sh` (15 tests), `npm run build` and `build:desktop`, `cargo test` for the shell, and a PyInstaller `mijia-api` that answered `/api/health` in mock mode and exited on SIGTERM. `./scripts/build-mac.sh` on Linux prints instructions and does not emit a DMG.

A Mac with Xcode CLT and Rust 1.92+ runs `./scripts/agent-bootstrap.sh` then `./scripts/build-mac.sh`. Upload steps are in docs/PUBLISH.md. Real-account QR was not exercised.
