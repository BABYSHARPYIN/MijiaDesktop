# 003 macOS shell

Tauri 2 project in `apps/desktop`. Window title `MijiaDesktop`. It loads the web UI; it does not reimplement screens.

`./scripts/build-mac.sh` on Linux prints the Mac steps and exits 0. On macOS it builds the web bundle with the desktop API base, then `tauri build`.

The shell expects the Python API on `127.0.0.1:8787`. CSP allows that origin for fetch, images, and media.
