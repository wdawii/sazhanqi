"""Offline cinematic-look lab for StoneAge 2.5 (no AI, no repaint).

This is a *screen-space* proof of concept, separate from the runtime renderer:
it takes a frame produced by the normal asset renderer and pushes it toward a
low-key, warm-key / plum-fill HD-2D-ish mood using only classical image
processing:

    pseudo-relief (luminance-derived normals)
    -> light field (warm practicals + violet ambient/fill)
    -> ACES filmic tone map -> gamma crush -> vibrance + highlight desaturation
    -> split-tone / mid-tone tint -> multi-scale warm bloom -> vignette
    -> clarity -> tilt-shift DOF -> film grain -> Lanczos 2x

The light positions in ``CINE_LIGHTS`` were art-directed for this one frame
(map 1002, the item shop at 720x480).  They are *screen-space coordinates*,
not game lights: a real runtime version needs a per-map light sprite table.
This file deliberately does not change the game or the original assets.

Run from the repository root::

    python tools/cinematic_lab.py
"""
from __future__ import annotations

from collections import OrderedDict
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "assets" / "cinematic"

# (cx, cy, sx, sy, intensity, colour), fractions of the frame / of its height.
CINE_LIGHTS = [
    (0.08, 0.10, 0.45, 0.38, 2.60, (1.00, 0.68, 0.46)),   # key: left stall
    (0.55, 0.06, 0.36, 0.28, 2.20, (1.00, 0.70, 0.48)),   # key: back counter
    (0.78, 0.69, 0.22, 0.18, 1.80, (1.00, 0.42, 0.22)),   # small warm practical (bottom-right)
    (0.50, 0.52, 0.30, 0.30, 1.20, (1.00, 0.78, 0.66)),   # soft front fill on the player
    (0.86, 0.20, 0.55, 0.45, 1.20, (0.56, 0.42, 1.00)),   # violet fill on the stone counter
]
CINE_AMBIENT = (0.100, 0.085, 0.240)
CINE_RELIEF = dict(k=18.0, amt=0.32, spec=0.10, shin=18.0)

CINE = dict(
    exposure=0.85,
    gamma=2.62, sat=1.06, hidesat=0.75,
    bloom_thr=0.50, bloom_strength=0.95,
    vig_strength=0.74, focus_y=0.52, dof_amt=1.5,
    shadow_tint=(0.012, -0.006, 0.046),
    highlight_tint=(0.014, 0.002, -0.014),
    mid_tint=(0.000, -0.006, 0.032),
    clarity=0.30,
)
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


# --------------------------------------------------------------------------
# colour space / filters (float32, linear light unless noted)
# --------------------------------------------------------------------------
def srgb_to_linear(rgb_u8):
    c = rgb_u8.astype(np.float32) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def linear_to_srgb(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055).astype(np.float32)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def blur(arr, sigma):
    """Gaussian blur for float arrays (HxW or HxWxC), FFT based, reflect pad."""
    if sigma <= 0:
        return arr.astype(np.float32, copy=True)
    a = np.asarray(arr, dtype=np.float32)
    two = a.ndim == 2
    if two:
        a = a[..., None]
    h, w = a.shape[:2]
    pad = int(3 * sigma) + 1
    ap = np.pad(a, ((pad, pad), (pad, pad), (0, 0)), mode="reflect")
    H, W = ap.shape[:2]
    fy = np.fft.fftfreq(H).astype(np.float32)[:, None]
    fx = np.fft.rfftfreq(W).astype(np.float32)[None, :]
    g = np.exp(-2.0 * (np.pi * sigma) ** 2 * (fx * fx + fy * fy)).astype(np.float32)
    f = np.fft.rfft2(ap, axes=(0, 1))
    f *= g[..., None]
    out = np.fft.irfft2(f, s=(H, W), axes=(0, 1)).astype(np.float32)[pad:pad + h, pad:pad + w]
    return out[..., 0] if two else out


def aces(x):
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    return np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0).astype(np.float32)


def make_light_field(h, w, lights=CINE_LIGHTS, ambient=CINE_AMBIENT):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    aspect = (w - 1) / (h - 1)
    X = x / (h - 1) * aspect
    Y = y / (h - 1)
    field = np.ones((h, w, 3), np.float32) * np.array(ambient, np.float32)
    for cx, cy, sx, sy, inten, col in lights:
        d2 = ((X - cx * aspect) / sx) ** 2 + ((Y - cy) / sy) ** 2
        field += np.exp(-0.5 * d2)[..., None] * (np.array(col, np.float32) * inten)
    return field


def vignette_mask(h, w, strength=0.74, start=0.34, end=1.08):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    X = (x / (w - 1) - 0.5) * (w / h)
    Y = (y / (h - 1) - 0.5)
    return 1.0 - strength * smoothstep(start, end, np.sqrt(X * X + Y * Y))


def _grain(h, w, seed=1234, amount=0.014):
    rng = np.random.default_rng(seed)
    return blur(rng.normal(0.0, 1.0, (h, w)).astype(np.float32), 0.45) * amount


# --------------------------------------------------------------------------
# the pipeline
# --------------------------------------------------------------------------
def cinematic(rgb_u8, upscale=2, with_stages=False):
    """Return PIL RGB image (and optionally a dict of intermediate arrays)."""
    img = rgb_u8.astype(np.float32) / 255.0
    h, w = img.shape[:2]
    C = CINE
    stages = OrderedDict()
    stages["0-input"] = img.copy()

    lin = srgb_to_linear(rgb_u8)

    # --- pseudo-relief: luminance as a height field, then a directional light.
    # This is not a real normal map: it gives the flat 1999 sprites a subtle
    # material response (wood grain catches light, stone gets a bevel).
    lum0 = img @ LUMA
    gy, gx = np.gradient(blur(lum0, 1.1))
    nx = -gx * CINE_RELIEF["k"]
    ny = -gy * CINE_RELIEF["k"]
    nz = np.ones_like(nx)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    nx *= inv; ny *= inv; nz *= inv
    Lx, Ly, Lz = -0.45, -0.55, 0.70
    ln = (Lx * Lx + Ly * Ly + Lz * Lz) ** 0.5
    Lx, Ly, Lz = Lx / ln, Ly / ln, Lz / ln
    ndl = nx * Lx + ny * Ly + nz * Lz
    shade = np.clip(ndl / Lz, 0.15, 2.0)
    lin = lin * (1.0 + CINE_RELIEF["amt"] * (shade[..., None] - 1.0))
    hx, hy, hz = Lx, Ly, Lz + 1.0
    hn = (hx * hx + hy * hy + hz * hz) ** 0.5
    ndh = np.clip((nx * hx + ny * hy + nz * hz) / hn, 0, 1)
    spec = ndh ** CINE_RELIEF["shin"] * CINE_RELIEF["spec"]
    lin = lin + spec[..., None] * np.array([1.0, 0.85, 0.65], np.float32) * (0.4 + lum0[..., None])

    # --- re-light with warm practicals + violet ambient/fill, then filmic curve
    lin = lin * make_light_field(h, w) * C["exposure"]
    disp = linear_to_srgb(aces(lin))
    disp = np.clip(disp, 0, 1) ** C["gamma"]
    stages["1-relight"] = disp.copy()

    # --- grade: vibrance, protect/desaturate highlights, split-tone + mid wash
    ld = np.clip(disp @ LUMA, 0, 1)
    hi_mask = smoothstep(0.55, 0.95, ld)
    disp = ld[..., None] + (disp - ld[..., None]) * C["sat"] * (1.0 - C["hidesat"] * hi_mask[..., None])
    hi = smoothstep(0.40, 0.95, ld)
    sh = 1.0 - smoothstep(0.02, 0.40, ld)
    disp = disp + hi[..., None] * np.array(C["highlight_tint"], np.float32)
    disp = disp + sh[..., None] * np.array(C["shadow_tint"], np.float32)
    midm = smoothstep(0.05, 0.25, ld) * (1.0 - smoothstep(0.45, 0.75, ld))
    disp = disp + midm[..., None] * np.array(C["mid_tint"], np.float32)
    stages["2-grade"] = disp.copy()

    # --- bloom: soft-knee bright pass, three radii, warm-tinted halo
    bright = np.maximum(disp - C["bloom_thr"], 0) / (1.0 - C["bloom_thr"])
    bright = bright * bright
    glow = blur(bright, 3) * 0.55 + blur(bright, 9) * 0.30 + blur(bright, 22) * 0.22
    disp = disp + glow * C["bloom_strength"] * np.array([1.0, 0.82, 0.60], np.float32)

    # --- lens vignette (screen-space, no depth needed)
    disp = disp * vignette_mask(h, w, C["vig_strength"])[..., None]
    stages["3-bloom"] = disp.copy()

    # --- clarity on the focused band, then tilt-shift depth of field
    detail = disp - blur(disp, 1.3)
    disp = disp + detail * C["clarity"]
    y = np.arange(h, dtype=np.float32) / (h - 1)
    f = smoothstep(0.35, 1.0, np.abs(y - C["focus_y"]) / 0.5)[:, None, None]
    blur1 = blur(disp, 1.2 * C["dof_amt"])
    blur2 = blur(disp, 3.0 * C["dof_amt"])
    b = blur1 * (1 - 0.5 * f) + blur2 * (0.5 * f)
    disp = disp * (1 - f) + b * f

    # --- film grain, clipped, then Lanczos 2x (classical, no AI)
    gn = _grain(h, w)
    disp = np.clip(disp + gn[..., None] * (0.45 + 0.55 * (1 - ld[..., None])), 0, 1)
    stages["4-final"] = disp.copy()

    out = Image.fromarray((disp * 255 + 0.5).astype(np.uint8), "RGB")
    if upscale != 1:
        out = out.resize((w * upscale, h * upscale), Image.LANCZOS)
    if with_stages:
        return out, {k: Image.fromarray((np.clip(v, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")
                     for k, v in stages.items()}
    return out


if __name__ == "__main__":
    src = OUT / "original-1002.png"
    if not src.exists():
        print("source frame missing:", src)
        raise SystemExit(2)
    base = np.asarray(Image.open(src).convert("RGB"))
    OUT.mkdir(parents=True, exist_ok=True)
    out, stages = cinematic(base, with_stages=True)
    out.save(OUT / "cinematic-1002.png")
    for k, im in stages.items():
        im.save(OUT / f"stage-{k}.png")
    print("wrote", OUT / "cinematic-1002.png", out.size)
