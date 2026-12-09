# MijiaDesktop — agent guide

Unofficial Mi Home desktop: a Python API around `mijiaAPI`, a Chinese web UI, and a Tauri 2 macOS shell that loads that UI. License: GPL-3.0-or-later.

The app always uses a **real Mi Home account**. It does not offer a demo mode. `MIJIA_DESKTOP_MODE` and `~/.config/mijia-desktop/mode` are ignored. CI uses an in-process test double and does not call Xiaomi. Do not start a live QR login unless a human is present to scan it.

## One-command setup and run

```bash
./scripts/agent-bootstrap.sh
./scripts/agent-dev.sh
```

- API: http://127.0.0.1:8787
- Web: http://127.0.0.1:5173
- Login: open the web UI and scan the QR with the Mi Home app. Do this only when a human is present.
- Bootstrap refuses macOS system Python 3.9. It tries `python3.12`, `python3.11`, `python3.13`, `python3.10`, Homebrew prefixes, then `uv python find`, and only then `python3` if that interpreter is >= 3.10. Override with `MIJIA_PYTHON`.

Tests (no Xiaomi account):

```bash
./scripts/smoke.sh
```

Other entry points: `make bootstrap`, `make dev`, `make test`, `make build-web`, `make build-mac`.

## Layout

| Path | What |
| --- | --- |
| `apps/api/mijia_desktop` | FastAPI process. `live_backend.py` for mijiaAPI. `mock_backend.py` is an in-process test double, not a user-facing mode |
| `apps/api/mijia_desktop/experimental` | Optional camera helper adapter. No micam source |
| `apps/web` | Vite + React UI |
| `apps/desktop` | Tauri 2 shell. Release builds start `binaries/mijia-api` and stop it on quit |
| `scripts/build-mac.sh` | On Darwin: PyInstaller sidecar + `.app` + `.dmg`. Elsewhere: instructions only |
| `scripts/build-api-binary.sh` | PyInstaller one-file `mijia-api`. Output is gitignored |
| `docs/specs` | Product decisions |
| `IMPLEMENTATION_PLAN.md` | What v0.1 includes and what is later |
| `.agent/work` | Work units. One branch per unit |
| `docs/loops/shape-craft-reflect.md` | How to iterate |

## macOS app

`./scripts/build-mac.sh` on Linux prints the Mac steps and exits 0. It does not produce a DMG. GitHub `ubuntu-latest` cannot either. The workflow `.github/workflows/macos-dmg.yml` runs on `macos-latest` via `workflow_dispatch` or when a Release is published, and uploads the DMG. That runner is Apple Silicon. An Intel DMG is a local `./scripts/build-mac.sh` on an Intel Mac, then a Release upload. See `docs/PUBLISH.md`.

Do not commit `packaging/dist/`, `apps/desktop/src-tauri/binaries/`, or the `.dmg`. The app bundle copies `LICENSE`, `NOTICE`, and `THIRD_PARTY.md` into Resources.

Opening the `.app` starts the bundled API on `127.0.0.1:8787` against the real Mi Home account. Quit kills that process. If something is already healthy on port 8787, the shell uses it and does not kill it. Logs: `~/Library/Logs/MijiaDesktop/api.log`.

Camera helpers stay environment variables (`MIJIA_DESKTOP_CAMERA_HELPER`, `MIJIA_DESKTOP_MICAM_JAR`). The sidecar is not blocked on micam, and it does not vendor ffmpeg. GUI launches get `/opt/homebrew/bin` and `/usr/local/bin` prepended to `PATH` so a user-installed ffmpeg can be found.

## Live account

```bash
./scripts/agent-dev.sh
```

QR login writes `~/.config/mijia-api/auth.json` (override with `MIJIA_AUTH_PATH`). The same file works with the `mijiaAPI` CLI. Logout deletes that file.

Do not print auth JSON, passToken, or serviceToken. Do not add HTTP paths that mijiaAPI does not already call.

## Cameras

Mock cameras stream generated JPEG from this process. CI covers open, quality, mute flag, drag-to-PTZ, and close.

Live cameras:

1. If `MIJIA_DESKTOP_CAMERA_HELPER` or `MIJIA_DESKTOP_MICAM_JAR` is set, start that local program and proxy only a loopback URL. See `apps/api/mijia_desktop/experimental/README.md`.
2. Else, if the device spec from `get_device_info` lists a start-hls/rtsp/p2p action, call it through mijiaAPI. Say plainly when the result is likely LAN-only.
3. Else return `camera_relay_unavailable`. The page shows that error. PTZ still works when the spec declares a directional action.

Do not vendor eugeneRover/micam. It has no license. Do not reimplement its relay protocol in this repo.

Real-account check (human, not CI): live login, open an online camera, confirm the transport badge (`helper` or `spec-http` / `spec-rtsp`), switch 流畅/高清, mute, fullscreen, drag if the spec has PTZ, close the window and confirm the helper process exits.

## Iteration loop

Read `docs/loops/shape-craft-reflect.md`. For each change:

1. Add or update a work unit in `.agent/work/WU-xxx.md` from `TEMPLATE.md`.
2. Branch `work/<id>-<slug>` (humans and later agents). This v0.1 snapshot was asked to land on `main`.
3. Implement only that unit. Run `./scripts/smoke.sh`.
4. Commit with a conventional message. Do not commit `.venv`, `node_modules`, or auth files.

## Docker

`docker compose up --build` serves the UI on port 8080 and the API on 8787. Both use the real account. Docker is optional; this environment may not have the daemon.
