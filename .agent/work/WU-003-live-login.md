# WU-003 Live login and no demo mode

- status: done
- branch: cursor/live-login-no-mock-bd52
- spec: docs/specs/001-api.md, docs/specs/002-web.md

## Shape

After a Mi Home QR login succeeds, devices, scenes, and Xiaoai speakers load when the saved auth file is valid. The app no longer offers or defaults to demo data.

Out of scope: a new camera transport, vendoring micam, changing mijiaAPI itself.

## Craft

- [x] Branch created
- [x] Tests cover login-then-devices when the pre-login client does not reload auth.json, and when `available` stays false but the credential keys are present
- [x] Tests cover that the product ignores a mock mode file and env var, and that the UI has no demo-mode copy
- [x] `./scripts/smoke.sh`
- [x] Web build

## Reflect

`./scripts/smoke.sh`: 17 passed. `npm run build --prefix apps/web` passed (`tsc --noEmit` and Vite).

`mijiaAPI` 5.0.0 reads `auth.json` only in its constructor, and `available` returns false when `check_new_msg` throws even if `ua`, `ssecurity`, `userId`, `cUserId`, and `serviceToken` are present. The QR poll used to report authenticated from an internal flag as soon as the library logged 登录成功, so the UI left the QR screen while `/api/devices` still returned 401. The live backend now rebuilds the client from the saved file and treats those credential keys as a session. Poll does not send the UI in until that session is usable.

The sidebar pill used to say 已连接米家账号 whenever the mode was live. It now shows the masked account from `/api/session`. A later 401 on devices, scenes, or speakers returns to the QR screen.

Demo mode is gone from the UI, the mode endpoint, and the default process. The in-process double remains for tests that must not call Xiaomi.

Browser check against a local stub (no Xiaomi): login has no demo controls; after the stub session becomes authenticated the device card, scenes, and settings render, and the pill reads 已登录 22···31. When session says authenticated but devices return 401, the UI leaves the shell and shows the QR screen again.

The first CI run failed `test_live_helper_proxies_loopback_mjpeg` because the helper reader returned on the STREAM line and sometimes missed the AUDIO line printed immediately after. It now keeps reading for half a second. A test prints those lines 150ms apart.

Still needs a human on a Mac: scan a real QR in the packaged app and confirm the device list loads without restarting the sidecar.
