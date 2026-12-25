#!/usr/bin/env python3
"""Low-poly and grain experiments on the same original Stone Age frames."""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, sobel
from scipy.spatial import Delaunay

from style_lab import (
    LUMA,
    ROOT,
    contact_sheet,
    load,
    match_brightness,
    normalize,
    paper_texture,
    shoulder,
    smoothstep,
)

OUT = ROOT / "docs" / "assets" / "texture-lab"


def _sample_rgb(img: np.ndarray, x: float, y: float) -> np.ndarray:
    h, w = img.shape[:2]
    cx = int(np.clip(round(x), 0, w - 1))
    cy = int(np.clip(round(y), 0, h - 1))
    return img[cy, cx]


def low_poly(img, spacing_factor: float = 16.0, jitter: float = 0.34, seed: int = 5,
             feature_points: int = 100):
    """Triangulated flat-color facets, coarse to fine by spacing_factor."""
    h, w = img.shape[:2]
    spacing = max(18.0, min(h, w) / spacing_factor)
    nx = max(3, int(round(w / spacing)))
    ny = max(3, int(round(h / spacing)))
    rng = np.random.default_rng(seed)
    points = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x = i * w / nx
            y = j * h / ny
            if 0 < i < nx and 0 < j < ny:
                x += rng.uniform(-jitter, jitter) * spacing
                y += rng.uniform(-jitter, jitter) * spacing
            points.append((x, y))
    # Put extra vertices where the source has strong contours; this keeps
    # recognizable figures while leaving the broad background facets large.
    lum = img @ LUMA
    grad = np.hypot(sobel(lum, 0), sobel(lum, 1))
    grad = gaussian_filter(grad, 1.2)
    flat = grad.ravel().astype(np.float64)
    flat = flat / (flat.sum() + 1e-9)
    if feature_points > 0:
        picks = rng.choice(flat.size, size=min(feature_points, flat.size), replace=False, p=flat)
        for index in picks:
            y, x = divmod(int(index), w)
            points.append((x + rng.uniform(-jitter, jitter) * spacing * 0.35,
                           y + rng.uniform(-jitter, jitter) * spacing * 0.35))
    tri = Delaunay(np.asarray(points, dtype=np.float64))
    color_src = gaussian_filter(img, (1.0, 1.0, 0), mode="reflect")
    # Draw at 2x and downsample for smoother facet boundaries.
    scale = 2
    canvas = Image.new("RGB", (w * scale, h * scale), (0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    for simplex in tri.simplices:
        p = [points[k] for k in simplex]
        cx = sum(q[0] for q in p) / 3.0
        cy = sum(q[1] for q in p) / 3.0
        color = (_sample_rgb(color_src, cx, cy)
                 + sum(_sample_rgb(color_src, q[0], q[1]) for q in p)) / 4.0
        # Tiny per-facet value shift gives the triangles a hand-cut look.
        shade = 1.0 + rng.uniform(-0.018, 0.018)
        color = np.clip(color * shade, 0.0, 1.0)
        fill = tuple(int(round(float(v) * 255)) for v in color)
        draw.polygon([(q[0] * scale, q[1] * scale) for q in p], fill=fill)
    canvas = canvas.resize((w, h), Image.LANCZOS)
    out = np.asarray(canvas, np.float32) / 255.0
    return normalize(shoulder(out, 0.90, 0.985))


def low_poly_fine(img):
    return low_poly(img, spacing_factor=22.0, jitter=0.30, seed=11, feature_points=140)


def low_poly_coarse(img):
    return low_poly(img, spacing_factor=12.0, jitter=0.34, seed=5, feature_points=70)


def film_grain(img, strength: float = 0.055, chroma: float = 0.018, seed: int = 31):
    """Fine photographic grain, stronger in midtones and shadows."""
    h, w = img.shape[:2]
    rng = np.random.default_rng(seed)
    luma = rng.normal(0.0, 1.0, (h, w))
    luma = gaussian_filter(luma, 0.55)
    luma = luma / (np.std(luma) + 1e-6)
    color = gaussian_filter(rng.normal(0.0, 1.0, (h, w, 3)), (0.70, 0.70, 0))
    color = color / (np.std(color) + 1e-6)
    lum = img @ LUMA
    gate = 1.0 - 0.55 * smoothstep(0.55, 0.95, lum)
    out = img + (luma * strength * gate)[..., None] + color * chroma
    out = 0.5 + (out - 0.5) * 1.015
    return normalize(shoulder(out, 0.90, 0.985))


def print_grain(img, seed: int = 41):
    """Limited palette + ordered-looking dither + paper tooth; scanned-print feel."""
    rgb = Image.fromarray(np.clip(img * 255.0 + 0.5, 0, 255).astype(np.uint8))
    q = rgb.quantize(colors=6, method=Image.Quantize.MEDIANCUT,
                     dither=Image.Dither.FLOYDSTEINBERG).convert("RGB")
    out = np.asarray(q, np.float32) / 255.0
    # light paper/texture granulation on top of the quantized inks
    paper = paper_texture(img.shape[:2], seed=seed, coarse=0.035, fine=0.075)
    out = out * (1.0 + paper[..., None] * 0.85)
    out = out * 0.95 + 0.05
    # A restrained amount of fine grain keeps the flat print colors alive.
    grain = film_grain(out, strength=0.018, chroma=0.006, seed=seed + 3)
    return normalize(shoulder(grain, 0.90, 0.985))


STYLES = [
    ("lowpoly", "LOW POLY", low_poly_coarse, 0.010),
    ("lowpoly-fine", "LOW POLY FINE", low_poly_fine, 0.010),
    ("film-grain", "FILM GRAIN", film_grain, 0.010),
    ("print-grain", "PRINT GRAIN", print_grain, 0.015),
]


def save_image(img: np.ndarray, upscale: int):
    out = Image.fromarray(np.clip(img * 255.0 + 0.5, 0, 255).astype(np.uint8))
    if upscale != 1:
        out = out.resize((out.width * upscale, out.height * upscale), Image.LANCZOS)
    return out


def run(src_path: Path, prefix: str, title: str, upscale: int):
    base = load(src_path)
    results = []
    for ident, label, fn, lift in STYLES:
        img = match_brightness(fn(base), base, lift)
        img = normalize(shoulder(img, 0.88, 0.985))
        results.append((label, img))
        save_image(img, upscale).save(OUT / f"{prefix}-{ident}.jpg",
                                      quality=94, optimize=True, progressive=True)
    contact_sheet(base, results, title, OUT / f"{prefix}-texture-contact-sheet.jpg")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    run(ROOT / "docs/assets/cinematic/original-1002.png",
        "shop", "Stone Age 2.5 · low-poly & grain lab · interior", 2)
    run(ROOT / "docs/assets/p2-battle.png",
        "battle", "Stone Age 2.5 · low-poly & grain lab · battle", 1)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
