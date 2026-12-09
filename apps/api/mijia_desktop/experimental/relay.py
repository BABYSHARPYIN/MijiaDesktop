"""Start a user-supplied camera helper and proxy its loopback stream.

This file does not speak Xiaomi's camera protocol.
"""

from __future__ import annotations

import os
import re
import selectors
import shlex
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

from ..errors import DeskError

_LOOPBACK = {"127.0.0.1", "localhost", "::1"}
# AUDIO is optional and often printed on the line after STREAM. Returning on
# the first stream line drops that audio URL when the two writes are split.
_AUDIO_GRACE = 0.5
_URL_RE = re.compile(r"https?://(?:127\.0\.0\.1|localhost|\[::1\])(?::\d+)?\S*")
_SECRET_MARKERS = ("token", "ssecurity", "password", "passtoken", "serviceToken")


@dataclass
class HelperStream:
    process: subprocess.Popen
    stream_url: str
    audio_url: str | None = None
    ffmpeg: subprocess.Popen | None = None
    note: str = ""
    player: str = "mjpeg"
    _stopped: bool = field(default=False, init=False)

    def stop(self) -> None:
        if self._stopped:
            return
        self._stopped = True
        for proc in (self.ffmpeg, self.process):
            if proc is None or proc.poll() is not None:
                continue
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()


def scrub(text: str) -> str:
    lowered = text.lower()
    if any(marker.lower() in lowered for marker in _SECRET_MARKERS):
        return "[已省略可能含登录信息的输出]"
    return text.strip()[:300]


def assert_loopback(url: str) -> str:
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or parsed.hostname not in _LOOPBACK:
        raise DeskError(502, "helper_url", "助手返回的地址不是本机回环地址，已拒绝代理")
    return url.strip().rstrip(").,")


def parse_announcement(line: str) -> tuple[str, str] | None:
    raw = line.strip()
    upper = raw.upper()
    if upper.startswith("STREAM "):
        return ("stream", assert_loopback(raw.split(None, 1)[1]))
    if upper.startswith("AUDIO "):
        return ("audio", assert_loopback(raw.split(None, 1)[1]))
    match = _URL_RE.search(raw)
    if match and "stream" in raw.lower():
        return ("stream", assert_loopback(match.group(0)))
    return None


def needs_ffmpeg(url: str) -> bool:
    path = urlparse(url).path.lower()
    return path.endswith((".ts", ".mp4", ".flv"))


def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def start_ffmpeg_mjpeg(source_url: str) -> subprocess.Popen:
    if not ffmpeg_available():
        raise DeskError(
            503,
            "ffmpeg_missing",
            "中继给了 MPEG-TS，浏览器不能直接播。安装 ffmpeg 后可转成 MJPEG，"
            f"或用 mpv 打开 {source_url}",
        )
    return subprocess.Popen(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            source_url,
            "-an",
            "-f",
            "mpjpeg",
            "-q:v",
            "8",
            "pipe:1",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )


def _read_announcements(proc: subprocess.Popen, timeout: float) -> tuple[str, str | None]:
    if proc.stdout is None:
        raise DeskError(502, "helper_failed", "无法读取助手输出")
    selector = selectors.DefaultSelector()
    selector.register(proc.stdout, selectors.EVENT_READ)
    deadline = time.monotonic() + timeout
    pending = ""
    stream_url = None
    audio_url = None
    stream_seen: float | None = None
    tail: list[str] = []
    try:
        while time.monotonic() < deadline:
            if stream_url and audio_url:
                return stream_url, audio_url
            if stream_url and stream_seen is None:
                stream_seen = time.monotonic()
            if stream_seen is not None and time.monotonic() - stream_seen >= _AUDIO_GRACE:
                return stream_url, audio_url
            if proc.poll() is not None and not selector.get_map():
                break
            wait = 0.2
            if stream_seen is not None:
                remaining = _AUDIO_GRACE - (time.monotonic() - stream_seen)
                wait = max(0.02, min(0.2, remaining))
            events = selector.select(timeout=wait)
            if not events and proc.poll() is not None:
                break
            for key, _ in events:
                chunk = os.read(key.fd, 4096)
                if not chunk:
                    selector.unregister(key.fileobj)
                    continue
                pending += chunk.decode("utf-8", "replace")
                while "\n" in pending:
                    line, pending = pending.split("\n", 1)
                    tail.append(scrub(line))
                    tail = tail[-8:]
                    parsed = None
                    try:
                        parsed = parse_announcement(line)
                    except DeskError:
                        tail.append("助手打印了非本机地址，已忽略")
                    if not parsed:
                        continue
                    kind, url = parsed
                    if kind == "stream":
                        stream_url = url
                    else:
                        audio_url = url
        if stream_url:
            return stream_url, audio_url
    finally:
        selector.close()
    detail = "；".join(piece for piece in tail if piece) or "没有输出"
    code = "helper_failed"
    if proc.poll() not in (None, 0):
        code = "helper_exit"
    raise DeskError(502, code, f"摄像头助手没有给出本机流地址（{detail}）")


def start_helper(command: list[str], timeout: float) -> HelperStream:
    try:
        proc = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
        )
    except OSError as exc:
        raise DeskError(502, "helper_spawn", f"无法启动摄像头助手：{exc}") from exc
    try:
        stream_url, audio_url = _read_announcements(proc, timeout)
        ffmpeg_proc = None
        note = "实验性中继。兼容性取决于你本机的助手和摄像头型号，不保证所有机型。"
        if needs_ffmpeg(stream_url):
            ffmpeg_proc = start_ffmpeg_mjpeg(stream_url)
            note += " 浏览器播放的是 ffmpeg 转出的 MJPEG。"
        return HelperStream(
            process=proc,
            stream_url=stream_url,
            audio_url=audio_url,
            ffmpeg=ffmpeg_proc,
            note=note,
        )
    except Exception:
        if proc.poll() is None:
            proc.terminate()
        raise


def command_from_env(did: str, quality: str, port: int, auth_path: str) -> list[str] | None:
    custom = os.environ.get("MIJIA_DESKTOP_CAMERA_HELPER", "").strip()
    if custom:
        return shlex.split(custom) + [
            "--did",
            did,
            "--quality",
            quality,
            "--port",
            str(port),
            "--auth",
            auth_path,
        ]
    jar = os.environ.get("MIJIA_DESKTOP_MICAM_JAR", "").strip()
    if not jar:
        return None
    if not Path(jar).is_file():
        raise DeskError(503, "micam_jar_missing", f"找不到 micam jar：{jar}。本仓库不附带该文件。")
    java = os.environ.get("MIJIA_DESKTOP_JAVA", "java")
    region = os.environ.get("MIJIA_DESKTOP_MICAM_REGION", "cn")
    micam_quality = "1" if quality == "low" else "2"
    return [
        java,
        "-jar",
        jar,
        "--did",
        did,
        "--port",
        str(port),
        "--quality",
        micam_quality,
        "--region",
        region,
    ]


UNAVAILABLE_MESSAGE = (
    "现在不能播放远程画面。mijiaAPI 没有视频接口；"
    "公网中继依赖你本机自行提供的实验性助手。"
    "eugeneRover/micam 没有公开许可证，MijiaDesktop 不捆绑它的源码或二进制。"
    "可设置 MIJIA_DESKTOP_CAMERA_HELPER，或在自行编译 micam 后设置 MIJIA_DESKTOP_MICAM_JAR。"
    "设备规格里如果声明了云台动作，拖动仍会通过 mijiaAPI 发送，与画面是否接通无关。"
)
