#!/usr/bin/env python3
"""Classical stylization experiments for Stone Age 2.5 original frames.

No AI, no repainting: every result is produced from one source frame with
classical filters (Kuwahara, Orton/screen diffusion, bloom, paper grain, etc.).
This is an offline visual lab; it does not change the game runtime.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, sobel

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "assets" / "style-lab"
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def load(path: Path) -> np.ndarray:
    return np.asarray(Image.open(path).convert("RGB"), np.float32) / 255.0


def save(img: np.ndarray, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(img * 255.0 + 0.5, 0, 255).astype(np.uint8)).save(
        path, quality=94, optimize=True, progressive=True)


def blur(a: np.ndarray, sigma: float) -> np.ndarray:
    return gaussian_filter(a, sigma=(sigma, sigma, 0), mode="reflect")


def normalize(a: np.ndarray) -> np.ndarray:
    return np.clip(a, 0, 1)


def screen(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return 1.0 - (1.0 - a) * (1.0 - b)


def shoulder(a: np.ndarray, knee: float = 0.80, ceiling: float = 0.985) -> np.ndarray:
    """Soft-knee highlight roll-off to keep bright sand/stone from clipping."""
    x = np.clip(a, 0.0, None)
    y = x.copy()
    high = x > knee
    y[high] = knee + (ceiling - knee) * (1.0 - np.exp(-(x[high] - knee) / (ceiling - knee)))
    return y


def match_brightness(out: np.ndarray, base: np.ndarray, lift: float = 0.0) -> np.ndarray:
    """Keep a filter from washing out brighter maps; match mean luminance."""
    out = np.clip(out, 0.0, 1.0)
    base_luma = float((np.clip(base, 0.0, 1.0) @ LUMA).mean())
    out_luma = float((out @ LUMA).mean())
    target = min(0.92, max(0.02, base_luma + lift))
    if out_luma > 1e-6:
        out = out * (target / out_luma)
    return np.clip(out, 0.0, 1.0)


def smoothstep(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def soft_blend(base: np.ndarray, blurred: np.ndarray, amount: float, guard: float = 0.65) -> np.ndarray:
    """Screen-style diffusion with reduced lift in already-bright areas."""
    lum = base @ LUMA
    mask = 1.0 - guard * smoothstep(0.52, 0.90, lum)
    a = (amount * mask)[..., None]
    return base * (1.0 - a) + screen(base, blurred) * a


def integral(a: np.ndarray) -> np.ndarray:
    """Summed-area table with a zero row/column."""
    s = np.zeros((a.shape[0] + 1, a.shape[1] + 1), np.float64)
    s[1:, 1:] = a.astype(np.float64).cumsum(0).cumsum(1)
    return s


def box_sum(s: np.ndarray, r: int, quadrant: int) -> np.ndarray:
    """Sums for one of Kuwahara's four quadrants (window side r+1)."""
    h = s.shape[0] - 2 * r - 1
    w = s.shape[1] - 2 * r - 1
    if quadrant == 0:  # top-left
        return (s[r + 1:r + 1 + h, r + 1:r + 1 + w] - s[0:h, r + 1:r + 1 + w]
                - s[r + 1:r + 1 + h, 0:w] + s[0:h, 0:w])
    if quadrant == 1:  # top-right
        return (s[r + 1:r + 1 + h, 2 * r + 1:2 * r + 1 + w] - s[0:h, 2 * r + 1:2 * r + 1 + w]
                - s[r + 1:r + 1 + h, r:r + w] + s[0:h, r:r + w])
    if quadrant == 2:  # bottom-left
        return (s[2 * r + 1:2 * r + 1 + h, r + 1:r + 1 + w] - s[r:r + h, r + 1:r + 1 + w]
                - s[2 * r + 1:2 * r + 1 + h, 0:w] + s[r:r + h, 0:w])
    # bottom-right
    return (s[2 * r + 1:2 * r + 1 + h, 2 * r + 1:2 * r + 1 + w] - s[r:r + h, 2 * r + 1:2 * r + 1 + w]
            - s[2 * r + 1:2 * r + 1 + h, r:r + w] + s[r:r + h, r:r + w])


def kuwahara(img: np.ndarray, radius: int = 4) -> np.ndarray:
    """Edge-preserving Kuwahara filter for a float RGB image."""
    r = max(1, int(radius))
    p = np.pad(img, ((r, r), (r, r), (0, 0)), mode="reflect")
    side = r + 1
    area = side * side
    lum = p @ LUMA
    s_lum = integral(lum)
    s_l2 = integral(lum * lum)
    means_l = [box_sum(s_lum, r, q) / area for q in range(4)]
    vars_l = [np.maximum(0.0, box_sum(s_l2, r, q) / area - m * m) for q, m in enumerate(means_l)]
    choice = np.argmin(np.stack(vars_l, axis=0), axis=0)
    channel_means = []
    for c in range(3):
        s = integral(p[..., c])
        channel_means.append(np.stack([box_sum(s, r, q) / area for q in range(4)], axis=0))
    means = np.stack(channel_means, axis=-1)  # 4, H, W, 3
    idx = np.broadcast_to(choice[None, ..., None], (1,) + choice.shape + (3,))
    take = np.take_along_axis(means, idx, axis=0)[0]
    return take.astype(np.float32)


def paper_texture(shape, seed=7, coarse=0.0, fine=0.0):
    rng = np.random.default_rng(seed)
    n = (gaussian_filter(rng.normal(0, 1, shape), 1.0) * 0.55
         + gaussian_filter(rng.normal(0, 1, shape), 5.5) * 0.35
         + gaussian_filter(rng.normal(0, 1, shape), 18.0) * 0.10)
    return coarse * gaussian_filter(n, 8.0) + fine * n


def soft_focus(img, sigma=5.5, amount=0.32, lift=0.012, warm=0.008):
    b = blur(img, sigma)
    out = soft_blend(img, b, amount, 0.70)
    out = out * (1.0 - lift) + lift
    out[..., 0] += warm
    out[..., 2] -= warm * 0.35
    return normalize(shoulder(out, 0.82, 0.985))


def dreamy(img):
    b = blur(img, 11.0)
    out = soft_blend(img, b, 0.30, 0.85)
    # luminous bloom from the upper midtones
    bright = np.maximum(out - 0.62, 0.0) / 0.38
    bright = bright * bright
    glow = (gaussian_filter(bright, (3, 3, 0)) * 0.5
            + gaussian_filter(bright, (10, 10, 0)) * 0.3
            + gaussian_filter(bright, (22, 22, 0)) * 0.2)
    out = out + glow * 0.12
    out = out * 0.96 + 0.04
    out[..., 0] += 0.012
    out[..., 2] += 0.012
    return normalize(shoulder(out, 0.78, 0.985))


def pastel(img):
    lum = (img @ LUMA)[..., None]
    out = lum + (img - lum) * 0.78
    out = 0.5 + (out - 0.5) * 0.86
    out = out * 0.94 + 0.06
    out = soft_focus(out, sigma=7.0, amount=0.20, lift=0.02, warm=0.006)
    out[..., 0] += 0.018
    out[..., 1] += 0.006
    out[..., 2] += 0.025
    return normalize(shoulder(out, 0.86, 0.985))


def watercolor(img):
    base = kuwahara(img, radius=3)
    bleed = blur(base, 0.5)
    lum = bleed @ LUMA
    edge = np.hypot(sobel(lum, 0), sobel(lum, 1))
    edge = smoothstep(0.06, 0.24, edge)
    # darker pigment only at real contours, not at paper grain
    out = bleed * (1.0 - 0.26 * edge[..., None])
    # paper tooth and a light wash of paper white
    paper = paper_texture(img.shape[:2], seed=21, coarse=0.035, fine=0.045)
    out = out * (1.0 + paper[..., None] * 0.8)
    out = out * 0.92 + 0.08
    out[..., 0] -= 0.006
    out[..., 2] += 0.010
    return normalize(shoulder(out, 0.88, 0.985))


def oil_paint(img, radius=5):
    base = kuwahara(img, radius=radius)
    # thick paint / slight color simplification, then a restrained canvas relief
    lum = (base @ LUMA)[..., None]
    out = lum + (base - lum) * 1.08
    out = 0.5 + (out - 0.5) * 1.04
    detail = out - blur(out, 1.35)
    out = out + detail * 0.28
    canvas = paper_texture(img.shape[:2], seed=33, coarse=0.022, fine=0.030)
    out = out * (1.0 + canvas[..., None])
    out[..., 0] += 0.010
    out[..., 2] -= 0.006
    return normalize(shoulder(out, 0.88, 0.985))


def storybook(img):
    out = soft_focus(img, sigma=7.5, amount=0.30, lift=0.03, warm=0.016)
    out[..., 0] *= 1.035
    out[..., 1] *= 1.012
    out[..., 2] *= 0.94
    paper = paper_texture(img.shape[:2], seed=41, coarse=0.045, fine=0.060)
    out = out * (1.0 + paper[..., None])
    # gentle warm vignette, not a heavy cinematic one
    h, w = img.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    d = np.sqrt(((x / (w - 1) - 0.5) * 1.15) ** 2 + ((y / (h - 1) - 0.5) * 1.05) ** 2)
    vig = 1.0 - 0.16 * np.clip((d - 0.28) / 0.55, 0, 1) ** 2
    out = out * vig[..., None] * 0.98 + 0.02
    return normalize(shoulder(out, 0.86, 0.985))


def mist(img):
    b = blur(img, 18.0)
    out = soft_blend(img, b, 0.42, 0.75)
    # cool morning wash, stronger near the top
    h = img.shape[0]
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    wash = np.array([0.72, 0.82, 0.86], np.float32)
    out = out + (wash - out) * (0.08 + 0.10 * (1.0 - yy))
    out = 0.5 + (out - 0.5) * 0.80
    out = out * 0.94 + 0.06
    return normalize(shoulder(out, 0.84, 0.985))


STYLES = [
    ("soft-focus", "SOFT FOCUS", soft_focus, 0.035),
    ("dreamy", "DREAMY BLOOM", dreamy, 0.055),
    ("pastel", "PASTEL AIR", pastel, 0.060),
    ("watercolor", "WATERCOLOR", watercolor, 0.000),
    ("oil", "OIL PAINT", oil_paint, 0.000),
    ("storybook", "WARM STORYBOOK", storybook, 0.040),
    ("mist", "MORNING MIST", mist, 0.050),
]


def font(size=18):
    try:
        return ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", size)
    except Exception:
        try:
            return ImageFont.truetype("DejaVuSans-Bold.ttf", size)
        except Exception:
            return ImageFont.load_default(size)


def contact_sheet(base: np.ndarray, results, title: str, out_path: Path, tile_w=640, tile_h=None):
    h, w = base.shape[:2]
    if tile_h is None:
        tile_h = round(tile_w * h / w)
    label_h = 34
    header_h = 58
    cols = 4
    rows = (len(results) + 1 + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tile_w, header_h + rows * (tile_h + label_h)), (16, 14, 11))
    draw = ImageDraw.Draw(sheet)
    f_head = font(24)
    f_label = font(17)
    draw.text((18, 14), title, fill=(245, 228, 190), font=f_head)
    items = [("BASE", base)] + results
    for i, (label, img) in enumerate(items):
        col = i % cols
        row = i // cols
        x = col * tile_w
        y = header_h + row * (tile_h + label_h)
        im = Image.fromarray(np.clip(img * 255 + 0.5, 0, 255).astype(np.uint8))
        im = im.resize((tile_w, tile_h), Image.LANCZOS)
        sheet.paste(im, (x, y + label_h))
        draw.text((x + 8, y + 6), label, fill=(238, 213, 164), font=f_label)
    sheet.save(out_path, quality=94, optimize=True, progressive=True)
    return sheet


def run(src_path: Path, prefix: str, title: str, upscale: int, save_individual: bool):
    base = load(src_path)
    results = []
    for ident, label, fn, lift in STYLES:
        img = fn(base)
        img = normalize(shoulder(match_brightness(img, base, lift), 0.88, 0.985))
        results.append((label, img))
        if save_individual:
            out = Image.fromarray(np.clip(img * 255 + 0.5, 0, 255).astype(np.uint8))
            if upscale != 1:
                out = out.resize((out.width * upscale, out.height * upscale), Image.LANCZOS)
            out.save(OUT / f"{prefix}-{ident}.jpg", quality=94, optimize=True, progressive=True)
    # individual base too
    if save_individual:
        out = Image.fromarray(np.clip(base * 255 + 0.5, 0, 255).astype(np.uint8))
        if upscale != 1:
            out = out.resize((out.width * upscale, out.height * upscale), Image.LANCZOS)
        out.save(OUT / f"{prefix}-base.jpg", quality=94, optimize=True, progressive=True)
    contact_sheet(base, results, title, OUT / f"{prefix}-contact-sheet.jpg")
    return results


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    run(ROOT / "docs/assets/cinematic/original-1002.png",
        "shop", "Stone Age 2.5 · Original 720x480 interior · stylization lab", 2, True)
    run(ROOT / "docs/assets/p2-battle.png",
        "battle", "Stone Age 2.5 · Original battle frame · stylization lab", 1, True)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
