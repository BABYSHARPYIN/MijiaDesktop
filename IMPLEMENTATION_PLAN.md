# Implementation plan

## v0.1 (this tree)

- [x] GPL-3.0-or-later, NOTICE, THIRD_PARTY, disclaimer
- [x] API wrapping mijiaAPI, auth path compatible with the CLI
- [x] Mock mode for CI: QR confirm, grouped devices, power toggle, generated controls, scenes, XiaoAI, camera
- [x] Live mode: QR via library helpers, props, actions, scenes, XiaoAI text when the spec has the action
- [x] Camera stage: preview, quality, mute, fullscreen, PTZ drag, release
- [x] Optional experimental relay, no micam source
- [x] Web UI, Chinese, light/dark/system, logout
- [x] Tauri 2 shell and `build-mac` script
- [x] macOS `.app` / `.dmg` starts a PyInstaller API sidecar on `127.0.0.1:8787` and stops it on quit
- [x] Real Mi Home account only. No demo mode in the UI or the packaged app. CI keeps an in-process test double
- [x] `./scripts/agent-bootstrap.sh` picks Python >= 3.10 (`python3.12` / Homebrew / `uv` before bare `python3`)
- [x] `./scripts/agent-dev.sh`
- [x] Specs, this plan, work-unit template, shape → craft → reflect
- [x] Docker Compose for web + API (real account)

## Distribution

- DMG binaries stay out of git. `macos-dmg.yml` builds an Apple Silicon DMG on `macos-latest` and can attach it to a GitHub Release. Intel DMGs are built on an Intel Mac and uploaded the same way. Linux smoke does not produce a DMG.
- The bundle is GPL-3.0-or-later. `LICENSE`, `NOTICE`, and `THIRD_PARTY.md` (including PyInstaller, Tauri, and mijiaAPI) are copied into the app Resources.

## Later

- Windows shell and tray widgets
- Cloud recording playback
- Two-way talk and a full camera settings page
- Every device model, and HACS-style coverage
- A first-party remote transport if a licensed implementation exists. Until then the helper stays optional

## Checks before calling a change done

```bash
./scripts/smoke.sh
npm run build --prefix apps/web
```
