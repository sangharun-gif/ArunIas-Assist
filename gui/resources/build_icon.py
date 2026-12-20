#!/usr/bin/env python3
"""Rebuild gui/resources/AppIcon.icns.

Run from anywhere:
    python3 gui/resources/build_icon.py

Requires Pillow and macOS `iconutil` (ships with Xcode command-line tools).
"""
import os
import shutil
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_ICNS = os.path.join(HERE, "AppIcon.icns")


def make_image(px):
    img = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad = px // 16
    r = px // 4
    for y in range(px):
        t = y / (px - 1)
        col = (int(30 + 20 * t), int(180 - 60 * t), int(220 - 40 * t))
        d.line([(0, y), (px, y)], fill=col + (255,))
    mask = Image.new("L", (px, px), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle((pad, pad, px - pad, px - pad), radius=r, fill=255)
    img.putalpha(mask)

    font = None
    for cand in ("/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                 "/System/Library/Fonts/Helvetica.ttc",
                 "/System/Library/Fonts/SFNS.ttf"):
        try:
            font = ImageFont.truetype(cand, max(8, int(px * 0.42)))
            break
        except Exception:
            font = None
    if font is None:
        font = ImageFont.load_default()

    text = "AI"
    bbox = d.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x = (px - tw) // 2 - bbox[0]
    y = (px - th) // 2 - bbox[1]
    d.text((x, y), text, font=font, fill=(255, 255, 255, 255))
    return img


MAPPING = {
    16: [("icon_16x16.png", 1)],
    32: [("icon_16x16@2x.png", 2), ("icon_32x32.png", 1)],
    64: [("icon_32x32@2x.png", 2)],
    128: [("icon_128x128.png", 1)],
    256: [("icon_128x128@2x.png", 2), ("icon_256x256.png", 1)],
    512: [("icon_256x256@2x.png", 2), ("icon_512x512.png", 1)],
    1024: [("icon_512x512@2x.png", 2)],
}


def main():
    iconset = tempfile.mkdtemp(prefix="icon.iconset.")
    # iconutil expects a directory named *.iconset
    iconset_dir = iconset + ".iconset"
    os.rename(iconset, iconset_dir)
    try:
        for base, entries in MAPPING.items():
            for name, scale in entries:
                px = base * scale
                img = make_image(px)
                img.save(os.path.join(iconset_dir, name))
        subprocess.run(
            ["iconutil", "-c", "icns", iconset_dir, "-o", OUT_ICNS],
            check=True,
        )
    finally:
        shutil.rmtree(iconset_dir, ignore_errors=True)
    print("wrote", OUT_ICNS)


if __name__ == "__main__":
    main()