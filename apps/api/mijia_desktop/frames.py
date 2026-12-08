"""Synthetic JPEG frames for the mock camera. Not a Xiaomi stream."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

_FONT_CANDIDATES = (
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
)


def _font(size: int):
    for path in _FONT_CANDIDATES:
        if Path(path).is_file():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def render_mock_frame(name: str, quality: str, yaw: float, pitch: float, muted: bool) -> bytes:
    high = quality == "high"
    width, height = (960, 540) if high else (480, 270)
    image = Image.new("RGB", (width, height), (28, 28, 30))
    draw = ImageDraw.Draw(image)
    step = 40 if high else 24
    offset_x = int(yaw / 140 * width * 0.35)
    offset_y = int(pitch / 40 * height * 0.35)
    for x in range(-width, width * 2, step):
        draw.line((x + offset_x, 0, x + offset_x, height), fill=(58, 58, 62))
    for y in range(-height, height * 2, step):
        draw.line((0, y + offset_y, width, y + offset_y), fill=(58, 58, 62))
    cx, cy = width // 2, height // 2
    arm = 18 if high else 12
    draw.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), outline=(10, 132, 255), width=2)
    draw.line((cx - arm, cy, cx + arm, cy), fill=(10, 132, 255), width=2)
    draw.line((cx, cy - arm, cx, cy + arm), fill=(10, 132, 255), width=2)
    title = _font(28 if high else 16)
    small = _font(18 if high else 12)
    draw.text((24, 20), "MijiaDesktop 模拟画面", font=title, fill=(245, 245, 247))
    draw.text((24, 58 if high else 44), name, font=small, fill=(174, 174, 178))
    quality_label = "高清" if high else "流畅"
    mute_label = "已静音" if muted else "未静音"
    footer = f"{quality_label}  yaw {yaw:.0f}  pitch {pitch:.0f}  {mute_label}"
    draw.text((24, height - (42 if high else 28)), footer, font=small, fill=(142, 142, 147))
    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=85 if high else 60)
    return buffer.getvalue()


def mjpeg_chunk(jpeg: bytes) -> bytes:
    return b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n"
