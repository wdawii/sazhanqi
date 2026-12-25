#!/usr/bin/env python3
"""More paint-media style sketches for original Stone Age 2.5 frames.

Classical filters only (Kuwahara, paper/canvas textures, edge washes).
This lab is meant to compare styles adjacent to oil paint and watercolor.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter, sobel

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
    smoothstep,
    watercolor,
)

OUT = ROOT / "docs" / "assets" / "paint-lab"


def _edges(lum: np.ndarray, lo: float = 0.04, hi: float = 0.22) -> np.ndarray:
    edge = np.hypot(sobel(lum, 0), sobel(lum, 1))
    return smoothstep(lo, hi, edge)


def gouache(img):
    """Opaque matte paint: flat pigment patches, slight contour, no bleed."""
    base = kuwahara(img, 4)
    lum = base @ LUMA
    out = lum[..., None] + (base - lum[..., None]) * 0.92
    out = 0.5 + (out - 0.5) * 1.02
    edge = _edges(lum, 0.045, 0.20)
    out = out * (1.0 - 0.16 * edge[..., None])
    paper = paper_texture(img.shape[:2], seed=51, coarse=0.018, fine=0.040)
    out = out * (1.0 + paper[..., None] * 0.75)
    out = out * 0.94 + 0.06
    out[..., 0] += 0.010
    out[..., 2] -= 0.004
    return normalize(shoulder(out, 0.89, 0.985))


def acrylic(img):
    """Cleaner, more saturated and graphic paint with a slight sheen."""
    base = kuwahara(img, 4)
    lum = base @ LUMA
    out = lum[..., None] + (base - lum[..., None]) * 1.14
    out = 0.5 + (out - 0.5) * 1.06
    bright = np.maximum(out - 0.58, 0.0) / 0.42
    bright = bright * bright
    glow = (gaussian_filter(bright, (4, 4, 0)) * 0.55
            + gaussian_filter(bright, (12, 12, 0)) * 0.45)
    out = out + glow * 0.07
    canvas = paper_texture(img.shape[:2], seed=61, coarse=0.010, fine=0.022)
    out = out * (1.0 + canvas[..., None])
    out[..., 0] += 0.006
    out[..., 2] -= 0.003
    return normalize(shoulder(out, 0.89, 0.985))


def impasto(img):
    """Thicker brush texture; heavier patches and directional paint relief."""
    base = kuwahara(img, 6)
    lum = base @ LUMA
    out = lum[..., None] + (base - lum[..., None]) * 1.08
    out = 0.5 + (out - 0.5) * 1.04
    detail = out - blur(out, 1.8)
    out = out + detail * 0.32
    rng = np.random.default_rng(73)
    noise = rng.normal(0.0, 1.0, img.shape[:2])
    stroke_h = gaussian_filter(noise, (0.7, 3.2))
    stroke_v = gaussian_filter(noise, (3.2, 0.7))
    brush = stroke_h * 0.58 + stroke_v * 0.42
    brush = brush / (np.std(brush) + 1e-6)
    out = out * (1.0 + brush[..., None] * 0.045)
    canvas = paper_texture(img.shape[:2], seed=83, coarse=0.016, fine=0.030)
    out = out * (1.0 + canvas[..., None] * 0.85)
    out[..., 0] += 0.008
    out[..., 2] -= 0.004
    return normalize(shoulder(out, 0.88, 0.985))


def ink_wash(img):
    """Ink-and-wash: muted pigment with stronger sumi-like contours."""
    base = kuwahara(img, 3)
    lum = base @ LUMA
    out = lum[..., None] + (base - lum[..., None]) * 0.68
    edge = _edges(lum, 0.045, 0.22)
    out = out * (1.0 - 0.28 * edge[..., None])
    cloud = paper_texture(img.shape[:2], seed=97, coarse=0.020, fine=0.012)
    out = out * (1.0 + cloud[..., None] * 0.55)
    out = out * 0.90 + 0.10
    out[..., 0] += 0.012
    out[..., 1] += 0.004
    return normalize(shoulder(out, 0.90, 0.985))


def wet_watercolor(img):
    """Loose wet-on-wet watercolor: more bleed, soft pigment pooling."""
    base = kuwahara(img, 2)
    wash = base * 0.58 + blur(base, 1.8) * 0.42
    lum = wash @ LUMA
    edge = _edges(lum, 0.05, 0.24)
    out = wash * (1.0 - 0.16 * edge[..., None])
    # broad pigment blooms / backruns
    rng = np.random.default_rng(101)
    bloom = gaussian_filter(rng.normal(0.0, 1.0, img.shape[:2]), 24.0)
    bloom = bloom / (np.std(bloom) + 1e-6)
    out = out * (1.0 + bloom[..., None] * 0.022)
    paper = paper_texture(img.shape[:2], seed=103, coarse=0.030, fine=0.045)
    out = out * (1.0 + paper[..., None] * 0.65)
    out = out * 0.90 + 0.10
    out[..., 0] -= 0.005
    out[..., 2] += 0.010
    return normalize(shoulder(out, 0.90, 0.985))


def tempera(img):
    """Chalky tempera / plaster: matte, slightly muted, paper-tooth surface."""
    base = kuwahara(img, 4)
    lum = base @ LUMA
    out = lum[..., None] + (base - lum[..., None]) * 0.84
    out = 0.5 + (out - 0.5) * 0.91
    edge = _edges(lum, 0.05, 0.22)
    out = out * (1.0 - 0.11 * edge[..., None])
    plaster = paper_texture(img.shape[:2], seed=111, coarse=0.055, fine=0.035)
    out = out * (1.0 + plaster[..., None])
    out = out * 0.93 + 0.07
    out[..., 0] += 0.012
    out[..., 1] += 0.006
    out[..., 2] -= 0.008
    return normalize(shoulder(out, 0.91, 0.985))


def pastel(img):
    """Soft chalk pastel: muted chalk colors and a stronger paper tooth."""
    base = kuwahara(img, 3)
    lum = base @ LUMA
    out = lum[..., None] + (base - lum[..., None]) * 0.80
    out = 0.5 + (out - 0.5) * 0.86
    edge = _edges(lum, 0.06, 0.25)
    out = out * (1.0 - 0.10 * edge[..., None])
    tooth = paper_texture(img.shape[:2], seed=127, coarse=0.045, fine=0.085)
    out = out * (1.0 + tooth[..., None] * 0.85)
    out = out * 0.94 + 0.06
    out[..., 0] += 0.014
    out[..., 1] += 0.004
    out[..., 2] += 0.006
    return normalize(shoulder(out, 0.91, 0.985))


STYLES = [
    ("gouache", "GOUACHE", gouache, 0.000),
    ("acrylic", "ACRYLIC", acrylic, 0.000),
    ("impasto", "IMPASTO", impasto, 0.000),
    ("ink-wash", "INK & WASH", ink_wash, 0.010),
    ("wet-watercolor", "WET WATERCOLOR", wet_watercolor, 0.000),
    ("tempera", "TEMPERA / PLASTER", tempera, 0.010),
    ("pastel", "CHALK PASTEL", pastel, 0.020),
]


def run(src_path: Path, prefix: str, title: str, upscale: int):
    base = load(src_path)
    results = []
    # Keep the two styles the user likes as anchors on the same sheet.
    anchors = [("OIL PAINT", oil_paint), ("WATERCOLOR", watercolor)]
    for ident, label, fn, lift in STYLES:
        img = match_brightness(fn(base), base, lift)
        img = normalize(shoulder(img, 0.88, 0.985))
        results.append((label, img))
        out = save_image(img, upscale)
        out.save(OUT / f"{prefix}-{ident}.jpg", quality=94, optimize=True, progressive=True)
    for label, fn in anchors:
        img = match_brightness(fn(base), base, 0.0)
        img = normalize(shoulder(img, 0.88, 0.985))
        save_image(img, upscale).save(OUT / f"{prefix}-{label.lower().replace(' ', '-')}.jpg",
                                     quality=94, optimize=True, progressive=True)
    anchor_results = [
        (label, normalize(shoulder(match_brightness(fn(base), base, 0.0), 0.88, 0.985)))
        for label, fn in anchors
    ]
    contact_sheet(base, anchor_results + results, title,
                  OUT / f"{prefix}-paint-contact-sheet.jpg")
    return results


def save_image(img: np.ndarray, upscale: int):
    from PIL import Image
    out = Image.fromarray(np.clip(img * 255.0 + 0.5, 0, 255).astype(np.uint8))
    if upscale != 1:
        out = out.resize((out.width * upscale, out.height * upscale), Image.LANCZOS)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    run(ROOT / "docs/assets/cinematic/original-1002.png",
        "shop", "Stone Age 2.5 · paint-media lab · interior", 2)
    run(ROOT / "docs/assets/p2-battle.png",
        "battle", "Stone Age 2.5 · paint-media lab · battle", 1)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
