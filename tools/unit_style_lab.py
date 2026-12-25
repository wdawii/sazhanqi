#!/usr/bin/env python3
"""Compare soft style passes on xBRZ-4x unit frames."""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt

from scalerack import xbrz
from style_lab import oil_paint, soft_focus, watercolor
from paint_lab import gouache, wet_watercolor, pastel
from xbrz_finalize_units import erode_alpha, TARGET_BROWN

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "assets" / "unit-soft-styles"


def style_rgba(rgba: np.ndarray, fn) -> np.ndarray:
    alpha = rgba[..., 3]
    rgb = rgba[..., :3].astype(np.float32) / 255.0
    opaque = alpha > 0
    if not opaque.any():
        return rgba
    if (~opaque).any():
        _, nearest = distance_transform_edt(~opaque, return_indices=True)
        rgb = np.where(opaque[..., None], rgb, rgb[nearest[0], nearest[1]])
    styled = fn(rgb)
    out = rgba.copy()
    out[..., :3] = np.clip(styled * 255.0 + 0.5, 0, 255).astype(np.uint8)
    out[..., 3] = alpha
    return out


def finish(rgba: np.ndarray) -> np.ndarray:
    rgba = rgba.copy()
    rgba[..., 3] = erode_alpha(rgba[..., 3], 2)
    black = ((rgba[..., 3] > 0) & (rgba[..., :3] == 0).all(axis=-1))
    rgba[black, :3] = TARGET_BROWN
    return rgba


STYLES = [
    ("xbrz", "xBRZ 4x（无风格）", lambda img: img),
    ("oil7", "Oil R7", lambda img: oil_paint(img, radius=7)),
    ("soft-focus", "Soft Focus", soft_focus),
    ("watercolor", "Watercolor", watercolor),
    ("gouache", "Gouache", gouache),
    ("wet-watercolor", "Wet Watercolor", wet_watercolor),
    ("pastel", "Chalk Pastel", pastel),
]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    items = [
        ("113034", "虎系 · 贝鲁卡"),
        ("97060", "布依系 · 布比"),
        ("114957", "鲨鱼系 · 克邦凯斯"),
        ("122532", "暴暴系 · 帖拉所伊朵"),
    ]
    images = {}
    for pid, name in items:
        with Image.open(f"/tmp/mk-assets/bitmap_{pid}.png") as im:
            up = np.asarray(xbrz(im.convert("RGBA"), factor=4), np.uint8).copy()
        for ident, label, fn in STYLES:
            out = finish(style_rgba(up, fn))
            images[(pid, ident)] = Image.fromarray(out, "RGBA")
            images[(pid, ident)].save(OUT / f"{pid}-{ident}.png", optimize=True)
    # contact sheet
    tile_w, tile_h = 270, 300
    head_h, col_h, row_h = 58, 34, 28
    font = ImageFont.truetype("/System/Library/Fonts/Hiragino Sans GB.ttc", 17)
    try:
        title_font = ImageFont.truetype("/System/Library/Fonts/STHeiti Medium.ttc", 20)
    except Exception:
        title_font = font
    sheet = Image.new("RGB", (4 * tile_w, head_h + col_h + len(STYLES) * (row_h + tile_h)), (20, 17, 13))
    d = ImageDraw.Draw(sheet)
    d.text((18, 18), "xBRZ 4x → Soft Styles → erode 2px → brown", fill=(245, 228, 190), font=title_font)
    for col, (pid, name) in enumerate(items):
        d.text((col * tile_w + 10, head_h + 8), name, fill=(238, 213, 164), font=font)
    for row, (ident, label, fn) in enumerate(STYLES):
        y0 = head_h + col_h + row * (row_h + tile_h)
        d.text((10, y0 + 5), label, fill=(238, 213, 164), font=font)
        for col, (pid, name) in enumerate(items):
            im = images[(pid, ident)]
            bg = Image.new("RGBA", (tile_w, tile_h), (28, 23, 17, 255))
            scale = min((tile_w - 16) / im.width, (tile_h - 16) / im.height, 1.0)
            size = (max(1, round(im.width * scale)), max(1, round(im.height * scale)))
            im2 = im.resize(size, Image.LANCZOS)
            bg.alpha_composite(im2, ((tile_w - size[0]) // 2, (tile_h - size[1]) // 2))
            sheet.paste(bg.convert("RGB"), (col * tile_w, y0 + row_h))
    sheet.save(OUT / "unit-soft-style-contact-sheet.jpg", quality=94, optimize=True, progressive=True)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
