# 003 macOS shell

Tauri 2 project in `apps/desktop`. Window title `MijiaDesktop`. It loads the web UI from `apps/web/dist`; it does not reimplement screens.

## Dev

`./scripts/agent-dev.sh` starts the API and Vite. `npm run dev` in `apps/desktop` opens the Vite URL. Debug builds do not spawn a sidecar and do not kill an API they did not start.

## Release bundle

`./scripts/build-mac.sh` on Linux prints the Mac steps and exits 0. It does not produce a DMG. Linux CI cannot either.

On Darwin the same script:

1. Builds the web UI with `apps/web/.env.desktop` (`VITE_API_BASE=http://127.0.0.1:8787`).
2. Runs PyInstaller (`scripts/build-api-binary.sh`) to a one-file `mijia-api`. That directory is gitignored.
3. Copies it to `apps/desktop/src-tauri/binaries/mijia-api-<rust-host-triple>`, also gitignored.
4. Copies `LICENSE`, `NOTICE`, and `THIRD_PARTY.md` into `src-tauri/resources/`.
5. Runs `tauri build` with `tauri.sidecar.json`, which adds the sidecar and limits bundles to `.app` and `.dmg`.

The packaged executable looks for `mijia-api` beside itself (`Contents/MacOS/mijia-api`). On launch it starts that binary bound to `127.0.0.1:8787` and the window calls that origin. On quit it signals the sidecar process group. If `/api/health` already returns MijiaDesktop, the shell reuses that process and leaves it running. Stdout goes to `~/Library/Logs/MijiaDesktop/api.log`.

Mode defaults to mock so the first open works offline. Live QR stays available from the login screen and 设置. `MIJIA_DESKTOP_MODE` overrides `~/.config/mijia-desktop/mode`.

CSP allows the loopback API plus `http:` / `https:` images and media so a Xiaomi QR image and a LAN or HTTPS camera URL can load inside the webview. Camera helper binaries are still chosen with `MIJIA_DESKTOP_CAMERA_HELPER` or `MIJIA_DESKTOP_MICAM_JAR`. They are not inside the DMG. The sidecar prepends Homebrew and `/usr/local/bin` to `PATH` so a user-installed ffmpeg can be found when the app is launched from Finder.

The DMG is unsigned. Gatekeeper may require a Control-click Open the first time. Notarization is out of scope.
