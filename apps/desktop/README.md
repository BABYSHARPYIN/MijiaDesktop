# macOS 壳

这是一个 Tauri 2 窗口，加载同一套网页。它不另写一套界面。

开发时先在仓库根目录启动 API 和 Vite（`./scripts/agent-dev.sh`），再在本目录执行 `npm install && npm run dev`。窗口打开 `http://127.0.0.1:5173`，网页把 `/api` 代理到 `127.0.0.1:8787`。

打包前在 Mac 上执行仓库根目录的 `./scripts/build-mac.sh`。桌面构建使用 `apps/web/.env.desktop`，把接口地址写成 `http://127.0.0.1:8787`，所以打包后的 App 仍然要本机先跑 API。Linux 上这个脚本只打印步骤，不产出 `.app`。

选择 Tauri 而不是 Electron：壳只负责窗口，体积和依赖更小。若某台 Mac 上 Tauri 的系统库过不去，仍可直接用浏览器打开 Web UI，功能相同。
