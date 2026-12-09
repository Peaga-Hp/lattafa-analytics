"""Product thumbnails for the charts (step 3.2): one 56 x 56 px WebP per product photo, shown at 28 px.

The photos are already square, so the thumbnail is a plain resize, never stretched; the rounded corners are baked in
as transparency, because a chart label cannot clip an image. Photos stay local (dashboard/img is out of Git), so this
runs on the machine that has them.

Run: python scripts/product_thumbs.py   (or make thumbs)
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "dashboard" / "img" / "products"
OUT = SRC / "thumb"
SIZE, RADIUS, SCALE = 56, 12, 4   # the mask is drawn 4x larger and reduced, for smooth corners


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    mask = Image.new("L", (SIZE * SCALE, SIZE * SCALE), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, SIZE * SCALE - 1, SIZE * SCALE - 1), RADIUS * SCALE, fill=255)
    mask = mask.resize((SIZE, SIZE), Image.LANCZOS)
    done = 0
    for photo in sorted(SRC.glob("*@2x.webp")):
        img = Image.open(photo).convert("RGB")
        w, h = img.size
        side = min(w, h)   # square crop from the centre, in case a photo is not square
        img = img.crop(((w - side) // 2, (h - side) // 2, (w + side) // 2, (h + side) // 2)).resize((SIZE, SIZE), Image.LANCZOS)
        img.putalpha(mask)
        img.save(OUT / (photo.stem.replace("@2x", "") + ".webp"), "WEBP", quality=88)
        done += 1
    print(f"{done} thumbnails in {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
