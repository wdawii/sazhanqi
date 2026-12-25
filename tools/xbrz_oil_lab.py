#!/usr/bin/env python3
"""Compare regular Oil Paint with xBRZ 4x -> Oil Paint.

Runs on the same original scene frames as style_lab.  xBRZ is used as a
pre-upscale; the oil filter is then applied at the 4x resolution with a few
Kuwahara radii so the brush size can be compared.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image
from scalerack import xbrz
from style_lab import (
    LUMA,
    ROOT,
    blur,
    contact_sheet,
    kuwahara,
    load,
    match_brightness,
    normalize,
    oil_paint,
    paper_texture,
    shoulder,
)

OUT = ROOT / "docs" / "assets" / "xbrz-oil-lab"


def oil_at(img: np.ndarray, radius: int, seed: int = 33) -> np.ndarray:
    """Oil Paint with a configurable Kuwahara radius (for 4x input)."""
    base = kuwahara(img, radius=radius)
    lum = (base @ LUMA)[..., None]
    out = lum + (base - lum) * 1.08
    out = 0.5 + (out - 0.5) * 1.04
    detail = out - blur(out, 1.35)
    out = out + detail * 0.28
    canvas = paper_texture(img.shape[:2], seed=seed, coarse=0.022, fine=0.030)
    out = out * (1.0 + canvas[..., None])
    out[..., 0] += 0.010
    out[..., 2] -= 0.006
    return normalize(shoulder(out, 0.88, 0.985))


def scale_xbrz(img: np.ndarray) -> np.ndarray:
    pil = Image.fromarray(np.clip(img * 255.0 + 0.5, 0, 255).astype(np.uint8), "RGB")
    return np.asarray(xbrz(pil, factor=4).convert("RGB"), np.float32) / 255.0


def save_rgb(img: np.ndarray, path: Path):
    Image.fromarray(np.clip(img * 255.0 + 0.5, 0, 255).astype(np.uint8)).save(
        path, quality=94, optimize=True, progressive=True)


def run(src_path: Path, prefix: str, title: str):
    base = load(src_path)
    up = scale_xbrz(base)

    direct = normalize(shoulder(match_brightness(oil_paint(base), base, 0.0), 0.88, 0.985))
    results = [
        ("OIL PAINT (1x)", direct),
        ("XBRZ 4X", up),
    ]
    for radius in (5, 10, 20):
        img = normalize(shoulder(match_brightness(oil_at(up, radius), base, 0.0), 0.88, 0.985))
        results.append((f"XBRZ 4X -> OIL R{radius}", img))
        save_rgb(img, OUT / f"{prefix}-xbrz4x-oil-r{radius}.jpg")
    save_rgb(direct, OUT / f"{prefix}-oil-direct.jpg")
    save_rgb(up, OUT / f"{prefix}-xbrz4x.jpg")
    contact_sheet(base, results, title, OUT / f"{prefix}-xbrz-oil-contact-sheet.jpg")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    run(ROOT / "docs/assets/cinematic/original-1002.png",
        "shop", "Stone Age 2.5 · xBRZ 4x -> Oil Paint · interior")
    run(ROOT / "docs/assets/p2-battle.png",
        "battle", "Stone Age 2.5 · xBRZ 4x -> Oil Paint · battle")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
