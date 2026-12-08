#!/usr/bin/env python3
"""Draw a simple MijiaDesktop icon. No third-party artwork."""

from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "apps" / "desktop" / "src-tauri" / "icons"


def draw(size: int) -> Image.Image:
    image = Image.new("RGBA", (size, size), (28, 28, 30, 255))
    pen = ImageDraw.Draw(image)
    margin = size // 8
    pen.rounded_rectangle(
        (margin, margin, size - margin, size - margin),
        radius=size // 5,
        fill=(0, 113, 227, 255),
    )
    pen.ellipse((size * 0.34, size * 0.30, size * 0.66, size * 0.62), fill=(255, 255, 255, 255))
    pen.rounded_rectangle(
        (size * 0.30, size * 0.66, size * 0.70, size * 0.76),
        radius=size // 40,
        fill=(255, 255, 255, 230),
    )
    return image


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    sizes = {
        "32x32.png": 32,
        "128x128.png": 128,
        "128x128@2x.png": 256,
        "icon.png": 512,
    }
    for name, size in sizes.items():
        draw(size).save(OUT / name)
    draw(256).save(OUT / "icon.ico", sizes=[(256, 256), (64, 64), (32, 32), (16, 16)])
    print(f"icons written to {OUT}")


if __name__ == "__main__":
    main()
