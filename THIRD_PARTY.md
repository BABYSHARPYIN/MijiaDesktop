# Third-party notices

## mijiaAPI

- Project: [Do1e/mijia-api](https://github.com/Do1e/mijia-api)
- Package: `mijiaAPI` on PyPI, `>=5,<6`
- Docs: https://mijia-api.do1e.com
- License: GPL-3.0
- Role: login, homes, devices, properties, actions, scenes, and XiaoAI text commands. Auth file `~/.config/mijia-api/auth.json` matches the upstream CLI.
- MijiaDesktop is GPL-3.0-or-later because this library is strongly copyleft.

The web login uses the library's non-blocking helpers `_get_qr_login_data` and `_complete_qr_login` so a window can show the QR code. The public `QRlogin()` prints to a terminal and blocks. Those helpers are part of the installed library; this project does not add Xiaomi endpoints of its own.

## Python runtime libraries

Installed through `mijiaAPI` or directly, under their own licenses:

- FastAPI (MIT)
- Uvicorn (BSD-3-Clause)
- Pillow (HPND)
- qrcode (BSD)
- requests, pycryptodome, and other `mijiaAPI` dependencies as declared by that package

## Web UI

- React (MIT)
- Vite (MIT)

No Xiaomi, Mi Home, MijiaDeck, or MiHome-Windows images, icons, or binaries are included. The desktop icon is drawn by `scripts/gen-icons.py`.

## macOS shell

- Tauri 2 (Apache-2.0 / MIT)
- PyInstaller (GPL-2.0-or-later, with the upstream exception that lets the bootloader ship inside an executable under the application's license). The DMG is still GPL-3.0-or-later because of mijiaAPI and this project's own code. The one-file `mijia-api` binary is built by `scripts/build-api-binary.sh` and is not stored in git. Release artifacts only.

## Camera transport

mijiaAPI does not provide a video plane. MiHome-Windows likewise has no player.

Remote preview, when it works, uses a **local helper you supply**:

- [eugeneRover/micam](https://github.com/eugeneRover/micam), pinned by other clients at commit `2cc9d9e7607014d1d05c17bc5676544fbb0d5d24`, has **no LICENSE**. Redistribution is not confirmed.
- MijiaDesktop does **not** vendor micam source, a jar, or a reimplementation of its CS2/MISS protocol.
- Optional launcher flags (`--did`, `--port`, `--quality`, `--region`) are the public CLI. Credentials stay in micam's own file. This repository does not copy `passToken` into that file.
- [miiot/micam](https://github.com/miiot/micam) is a different, archived Apache-2.0 project (Miloco + go2rtc) and is not bundled. It is aimed at a local RTSP bridge, not the remote relay path.

If a device spec lists `start-hls-stream`, `start-rtsp-stream`, or `start-p2p-stream`, MijiaDesktop may call that action through `mijiaAPI.run_action`. Many models only return a LAN address. The UI says so. ffmpeg, if installed on the machine, can turn an RTSP URL into MJPEG. ffmpeg is not bundled (its build is often GPL/LGPL; install it yourself).

## Inspiration, not copies

UX ideas only, no assets and no code copied:

- [huanyuejue/MiHome-Windows](https://github.com/huanyuejue/MiHome-Windows)
- [Songmanual/MijiaDeck](https://github.com/Songmanual/MijiaDeck)
