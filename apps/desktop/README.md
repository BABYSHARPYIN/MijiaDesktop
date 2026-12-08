# macOS 壳

这是一个 Tauri 2 窗口，加载同一套网页。它不另写一套界面。

开发时先在仓库根目录启动 API 和 Vite（`./scripts/agent-dev.sh`），再在本目录执行 `npm install && npm run dev`。窗口打开 `http://127.0.0.1:5173`。调试构建不会再启动第二个接口，退出时也不会关掉你自己启动的 API。

安装包在 Mac 上由仓库根目录的 `./scripts/build-mac.sh` 生成。它会：

1. 用 `apps/web/.env.desktop` 把接口地址写成 `http://127.0.0.1:8787` 并构建网页
2. 用 PyInstaller 打出 `mijia-api`（不提交到 git）
3. 让 Tauri 把它放进 `.app` 的 `Contents/MacOS/`，并打出 `.dmg`

双击 App 会启动这个接口，退出时结束它。默认是演示模式，可以离线使用。登录页和设置里可以换成真实米家扫码。Linux 上 `./scripts/build-mac.sh` 只说明步骤，不产出 DMG。发布上传见 `docs/PUBLISH.md`。

选择 Tauri 而不是 Electron：壳只负责窗口和拉起本机接口。若某台 Mac 上 Tauri 的系统库过不去，仍可直接用浏览器打开 Web UI，功能相同，但浏览器不会替你启动 API。
