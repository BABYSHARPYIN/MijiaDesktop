# 实验性摄像头助手（不包含 micam）

mijiaAPI 只有设备属性、动作和场景，没有视频流。公网中继需要另外的本机程序。

`eugeneRover/micam` 能通过小米 CS2 中继在非局域网环境取流，但仓库**没有 LICENSE**。MijiaDesktop **不捆绑**它的源码、协议实现或二进制。本目录只负责：

1. 启动你自己提供的助手进程；
2. 读取它打印的本机回环地址；
3. 把该地址代理给网页。拒绝非回环地址。

## 助手协议（本项目定义）

```text
helper --did DID --quality low|high --port PORT --auth AUTH_JSON
```

标准输出一行：

```text
STREAM http://127.0.0.1:PORT/stream.mjpeg
AUDIO http://127.0.0.1:PORT/audio.mp3
```

`AUDIO` 可选。`STREAM` 必须以 `http://127.0.0.1` 或 `http://localhost` 开头。路径以 `.ts` 结尾时，本机需要 `ffmpeg`，由 API 转成 MJPEG。

设置：

```bash
export MIJIA_DESKTOP_CAMERA_HELPER="/absolute/path/to/helper"
```

## 自行构建的 micam

若你已自行取得并编译 [eugeneRover/micam](https://github.com/eugeneRover/micam)（上游许可未确认，风险自负）：

```bash
export MIJIA_DESKTOP_MICAM_JAR="$HOME/src/micam/target/micam.jar"
export MIJIA_DESKTOP_MICAM_REGION=cn
export MIJIA_DESKTOP_MODE=live
```

启动参数只用公开 CLI：`--did`、`--port`、`--quality`（流畅=1，高清=2）、`--region`。本程序不写入 `~/.micam/credentials.json`，也不从 `auth.json` 复制 passToken。micam 需要你按它自己的文档完成本机登录。超时内没有 `Streaming at:` 行会失败并关掉进程。

安装 `ffmpeg` 后，`.ts` 会转成浏览器可播的 MJPEG。没有 ffmpeg 时界面会说明原因，并给出本机地址供 mpv / VLC 播放。
