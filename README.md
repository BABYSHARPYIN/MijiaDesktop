# MijiaDesktop

在电脑上看和控制米家设备。网页是主界面，macOS 用一个很薄的窗口加载同一套页面。设备、场景和小爱文字指令走 [mijiaAPI](https://github.com/Do1e/mijia-api)（GPL-3.0）。摄像头画面在演示模式里由本机生成；真实远程预览需要你自己提供实验性助手，本仓库不附带没有许可证的 micam。

这不是小米或米家的官方软件。仅供个人学习。你需要自己接受小米的服务条款和使用风险。

English, short: unofficial web + macOS shell for your own Mi Home account. Mock mode needs no Xiaomi login. Live mode uses `mijiaAPI` and `~/.config/mijia-api/auth.json`. GPL-3.0-or-later.

## 安装并启动

```bash
./scripts/agent-bootstrap.sh
./scripts/agent-dev.sh
```

浏览器打开 http://127.0.0.1:5173 。默认是演示模式，点「模拟米家 App 扫码」。接口在 http://127.0.0.1:8787 。

macOS 自带的 `python3` 经常是 3.9，不能装这个项目。安装脚本会依次尝试 `python3.12`、`python3.11`、Homebrew 路径和 `uv`，最后才用 `python3`，并且要求 3.10 或更新。没有合适的解释器时会直接说明怎么装。

也可以：`make bootstrap` 然后 `make dev`。

测试（不需要米家账号）：

```bash
./scripts/smoke.sh
```

## 真实账号

```bash
MIJIA_DESKTOP_MODE=live ./scripts/agent-dev.sh
```

用米家 App 扫网页上的二维码。登录文件与上游命令行相同：`~/.config/mijia-api/auth.json`。退出登录会删除这个文件。可用 `MIJIA_AUTH_PATH` 换路径。

## 网页里有什么

- 设备按家庭、房间分组，在线状态，规格里有开关时可以直接拨
- 设备详情按规格生成控件：布尔开关、数值滑杆、枚举选择、无参数动作按钮
- 手动场景列表和执行
- 小爱：选在线音箱，发送文字。默认静默。规格里没有 `execute-text-directive` 时会说明发不了
- 摄像头：从卡片进入画面。画质、静音、全屏；规格声明了云台就可以拖动。关闭即停流
- 设置：浅色 / 深色 / 跟随系统，退出登录

## 摄像头（真实账号）

mijiaAPI 没有视频接口。三条路：

1. **演示**：本机 JPEG，CI 走这条。
2. **远程中继**：你自己编译或取得助手后设置其一  
   `MIJIA_DESKTOP_CAMERA_HELPER`（见 `apps/api/mijia_desktop/experimental/README.md`）  
   `MIJIA_DESKTOP_MICAM_JAR` 指向你自己的 [eugeneRover/micam](https://github.com/eugeneRover/micam) jar。上游没有 LICENSE，所以这里不打包它。MPEG-TS 需要本机安装 ffmpeg。
3. **规格动作**：仅当设备规格里有 `start-hls-stream` / `start-rtsp-stream` / `start-p2p-stream` 时，通过 mijiaAPI 调用。很多机型只在局域网有效，界面会写明。

没有可用的流时，画面区域显示原因，不会假装正在播放。云台仍然只发送规格里声明的方向。

建议的真机检查：登录 → 打开一台在线摄像头 → 看清传输标记 → 切换画质、静音、全屏 → 若支持云台则拖动 → 关闭后确认助手进程退出。

## macOS

双击安装后的 App 会自己在 `127.0.0.1:8787` 启动捆绑的接口，退出时关掉。第一次打开是演示模式，不需要网络。登录页可以改成真实米家扫码；这个选择写在 `~/.config/mijia-desktop/mode`。环境变量 `MIJIA_DESKTOP_MODE` 仍然优先。

在 Mac 上打包（需要 Xcode 命令行工具、Rust 1.92 或更新、Node、Python 3.10 或更新）：

```bash
xcode-select --install
./scripts/agent-bootstrap.sh
./scripts/build-mac.sh
```

脚本结束时会打印 `.app` 和 `.dmg` 的路径，通常在 `apps/desktop/src-tauri/target/release/bundle/`。不要把 DMG 或 PyInstaller 产物提交进 git。Linux 和 GitHub 的 `ubuntu-latest` 打不出这个二进制。发布步骤见 [docs/PUBLISH.md](docs/PUBLISH.md)：Actions 里的 `macos-dmg` 可在 Apple Silicon 上构建并挂到 Release，Intel 需要在 Intel Mac 上本地构建再上传。

未签名的 DMG 第一次打开若被系统拦住：在「访达」里对 App 按住 Control 再点「打开」，或执行 `xattr -dr com.apple.quarantine` 指向那个 `.app`。开发时仍可以只开浏览器，或先 `./scripts/agent-dev.sh` 再 `npm run dev --prefix apps/desktop`。

## Docker

```bash
docker compose up --build
```

网页 http://localhost:8080 ，API http://localhost:8787 。默认演示模式。

## Agent

`AGENTS.md`：安装、测试、启动、摄像头边界、按工作单元迭代。工作记录在 `.agent/work/`，规格在 `docs/specs/`，计划在 `IMPLEMENTATION_PLAN.md`。

## 许可与声明

[GNU GPL-3.0-or-later](LICENSE)。第三方说明见 [THIRD_PARTY.md](THIRD_PARTY.md) 和 [NOTICE](NOTICE)。

MijiaDesktop 与小米、米家没有隶属关系。不要用它查看你没有权限的设备。

v0.1 不做：Windows 托盘小部件、云录像回放、双向对讲、覆盖每一个型号、公证过的安装包。公开仓库和 DMG 上传见 [docs/PUBLISH.md](docs/PUBLISH.md)。
