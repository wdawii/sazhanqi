"""Shape-safe palette modernisation for the 256-colour StoneAge assets.

The client stores every bitmap as an 8-bit palette index map.  Shape,
silhouette and transparency therefore live in the index map + palette *index*
0, while colour lives in the palette.  Replacing the palette changes colour
without touching geometry at all.

This module grades a palette in OKLCH and keeps it a true palette:

* sRGB <-> OKLab / OKLCH conversion with gamut mapping by chroma reduction;
* perceptual S-curve, mid-chroma vibrance, neon ceiling, slight jade hue shift
  on the lime greens, cool-shadow / warm-highlight split tone;
* system colours (0..15, pure primaries / white 249..255) stay untouched;
* equal source colours always get equal output colours;
* the mapping is made injective per palette, so two colours that used to be
  distinguishable can never collapse into one (which would erase an internal
  contour).  Tiny RGB nudges (usually 1 LSB) repair rounding collisions.

Only numpy is required.

Usage (from tools/)::

    python -m assetforge.palette_grade report
    python -m assetforge.palette_grade grade Palet_1.sap --variant balanced
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from . import config
from .formats.client import load_palette, palette_names

# --------------------------------------------------------------------------
# OKLab / OKLCH (Björn Ottosson's reference matrices)
# --------------------------------------------------------------------------
def srgb_to_linear(rgb_u8: np.ndarray) -> np.ndarray:
    c = np.asarray(rgb_u8, dtype=np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def linear_to_oklab(lin: np.ndarray) -> np.ndarray:
    r, g, b = lin[..., 0], lin[..., 1], lin[..., 2]
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b
    l_, m_, s_ = np.cbrt(l), np.cbrt(m), np.cbrt(s)
    return np.stack([
        0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_,
        1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_,
        0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_,
    ], -1)


def oklab_to_linear(lab: np.ndarray) -> np.ndarray:
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b
    l, m, s = l_ ** 3, m_ ** 3, s_ ** 3
    return np.stack([
        4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
        -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
        -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s,
    ], -1)


def linear_to_srgb_u8(lin: np.ndarray) -> np.ndarray:
    lin = np.clip(lin, 0.0, 1.0)
    c = np.where(lin <= 0.0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - 0.055)
    return np.clip(np.rint(c * 255.0), 0, 255).astype(np.uint8)


def _smoothstep(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


# --------------------------------------------------------------------------
# grade
# --------------------------------------------------------------------------
VARIANT_PARAMS = {
    "subtle":   dict(contrast=0.07, vib=0.08, ceil=0.195, cool=0.006, warm=0.010, green=3.0),
    "balanced": dict(contrast=0.12, vib=0.14, ceil=0.185, cool=0.010, warm=0.016, green=6.0),
    "bold":     dict(contrast=0.18, vib=0.20, ceil=0.175, cool=0.014, warm=0.022, green=10.0),
}

# Fixed system ranges.  Their colours are never edited (also by value, so a
# duplicate of a system colour elsewhere in the palette stays its twin).
PROTECTED_INDEX_RANGES = ((0, 16), (249, 256))


def _protected_colours(pal: np.ndarray) -> set[tuple[int, int, int]]:
    colours: set[tuple[int, int, int]] = set()
    for lo, hi in PROTECTED_INDEX_RANGES:
        for i in range(lo, hi):
            colours.add(tuple(int(v) for v in pal[i]))
    return colours


def _grade_raw(pal_u8: np.ndarray, variant: str) -> np.ndarray:
    """Per-colour transform, before collision repair.  Pure function of RGB."""
    P = VARIANT_PARAMS[variant]
    rgb = pal_u8.astype(np.float64)
    lab = linear_to_oklab(srgb_to_linear(rgb))
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    C = np.hypot(a, b)
    H = np.arctan2(b, a)

    # 1) perceptual contrast S-curve around mid-grey
    L2 = L + P["contrast"] * 4.0 * (L - 0.5) * L * (1.0 - L)
    # 2) vibrance for low/mid chroma; leave near-neutrals alone
    bell = _smoothstep(0.018, 0.055, C) * (1.0 - _smoothstep(0.14, 0.22, C))
    C2 = C * (1.0 + P["vib"] * bell)
    # 3) soft-compress over-saturated neons
    C2 = C2 - np.maximum(C2 - P["ceil"], 0.0) * 0.45
    # 4) hue polish: nudge lime greens toward fresher jade/emerald
    Hdeg = np.degrees(H)
    gweight = np.exp(-0.5 * ((Hdeg - 139.0) / 22.0) ** 2)
    H2 = H + np.radians(P["green"] * gweight)
    a2 = C2 * np.cos(H2)
    b2 = C2 * np.sin(H2)
    # 5) split tone: slightly cool shadows, warm highlights
    shadow = (1.0 - _smoothstep(0.15, 0.55, L)) * _smoothstep(0.03, 0.25, C)
    light = _smoothstep(0.55, 0.95, L)
    a2 = a2 - P["cool"] * shadow
    b2 = b2 - 1.2 * P["cool"] * shadow + P["warm"] * light

    lab2 = np.stack([L2, a2, b2], -1)
    lin2 = oklab_to_linear(lab2)

    # gamut mapping: reduce chroma only (keep L and H) for out-of-sRGB entries
    out = lin2.copy()
    bad = (out.min(-1) < -1e-4) | (out.max(-1) > 1.0 + 1e-4)
    if bad.any():
        Lb, ab, bb = lab2[bad, 0], lab2[bad, 1], lab2[bad, 2]
        lo = np.zeros(len(Lb))
        hi = np.ones(len(Lb))
        for _ in range(18):
            mid = (lo + hi) / 2
            trial = oklab_to_linear(np.stack([Lb, ab * mid, bb * mid], -1))
            ok = (trial.min(-1) >= -1e-5) & (trial.max(-1) <= 1.0 + 1e-5)
            lo = np.where(ok, mid, lo)
            hi = np.where(ok, hi, mid)
        out[bad] = oklab_to_linear(np.stack([Lb, ab * lo, bb * lo], -1))

    graded = linear_to_srgb_u8(out)

    protected = _protected_colours(pal_u8)
    for i in range(256):
        if tuple(int(v) for v in pal_u8[i]) in protected:
            graded[i] = pal_u8[i]
    graded[0] = (0, 0, 0)
    return graded


def _nearest_free_rgb(target: tuple[int, int, int], used: set[tuple[int, int, int]]):
    """Smallest RGB nudge (<= 3 LSB) that reaches a colour not yet used."""
    t = np.array(target, dtype=np.int64)
    for radius in (1, 2, 3):
        offsets = []
        for dr in range(-radius, radius + 1):
            for dg in range(-radius, radius + 1):
                for db in range(-radius, radius + 1):
                    if max(abs(dr), abs(dg), abs(db)) != radius:
                        continue
                    offsets.append((dr * dr + dg * dg + db * db, dr, dg, db))
        offsets.sort()
        for _d2, dr, dg, db in offsets:
            cand = t + np.array([dr, dg, db])
            if cand.min() < 0 or cand.max() > 255:
                continue
            key = (int(cand[0]), int(cand[1]), int(cand[2]))
            if key not in used:
                return key
    raise RuntimeError(f"could not separate colour {target} within 3 LSB")


def grade_palette(pal_u8: np.ndarray, variant: str = "balanced") -> np.ndarray:
    """Return a graded (256, 3) uint8 palette.

    Guarantees per call:
      * index 0 stays black and protected system colours keep their RGB;
      * two indices with the same source RGB still have the same output RGB;
      * two indices with different source RGB still have different output RGB
        (collision repair nudges at most a few RGB steps, usually one).
    """
    if variant not in VARIANT_PARAMS:
        raise ValueError(f"unknown variant {variant!r}; choose from {sorted(VARIANT_PARAMS)}")
    pal = np.asarray(pal_u8, dtype=np.uint8)
    if pal.shape != (256, 3):
        raise ValueError(f"expected (256, 3) palette, got {pal.shape}")

    raw = _grade_raw(pal, variant)
    unique_src = sorted({tuple(int(v) for v in c) for c in pal})
    lab_src = linear_to_oklab(srgb_to_linear(pal.astype(np.float64)))
    src_first: dict[tuple[int, int, int], int] = {}
    for i in range(256):
        src_first.setdefault(tuple(int(v) for v in pal[i]), i)

    protected = _protected_colours(pal)
    final: dict[tuple[int, int, int], tuple[int, int, int]] = {}
    used: set[tuple[int, int, int]] = set()

    # Protected colours claim their original RGB first.
    for c in sorted(protected):
        final[c] = c
        used.add(c)

    # Deterministic order: by source lightness then RGB.
    rest = [c for c in unique_src if c not in protected]
    rest.sort(key=lambda c: (float(lab_src[src_first[c], 0]), c))
    for c in rest:
        i = src_first[c]
        cand = tuple(int(v) for v in raw[i])
        if cand in used:
            cand = _nearest_free_rgb(cand, used)
        final[c] = cand
        used.add(cand)

    out = np.empty_like(pal)
    for i in range(256):
        out[i] = final[tuple(int(v) for v in pal[i])]
    out[0] = (0, 0, 0)
    return out


def apply_palette_grade(catalog, variant: str = "balanced") -> np.ndarray:
    """Opt-in integration: swap a ClientCatalog's palette for a graded copy.

    The decoded-RGBA LRU cache is keyed by image index only, so it has to be
    flushed or already-decoded sprites would keep their old colours.  Call this
    on a fresh catalog, before it starts serving images.  Nothing is written to
    the original client files.
    """
    catalog.palette = grade_palette(np.asarray(catalog.palette, dtype=np.uint8), variant)
    cache = getattr(catalog, "_cache", None)
    if cache is not None:
        cache.clear()
    order = getattr(catalog, "_cache_order", None)
    if order is not None:
        order.clear()
    return catalog.palette


# --------------------------------------------------------------------------
# verification
# --------------------------------------------------------------------------
def grade_report(src: np.ndarray, dst: np.ndarray) -> dict:
    """Check the two properties a true palette regrade must keep."""
    src = np.asarray(src)
    dst = np.asarray(dst)
    by_src: dict[tuple[int, int, int], set[tuple[int, int, int]]] = {}
    for i in range(256):
        key = tuple(int(v) for v in src[i])
        by_src.setdefault(key, set()).add(tuple(int(v) for v in dst[i]))
    duplicates_consistent = all(len(v) == 1 for v in by_src.values())
    out_colour_count = sum(len(v) for v in by_src.values())
    injective = duplicates_consistent and out_colour_count == len(by_src)
    return {
        "unique_src": len(by_src),
        "unique_dst": len({tuple(int(v) for v in c) for c in dst}),
        "duplicates_consistent": bool(duplicates_consistent),
        "injective": bool(injective),
        "no_new_merges": bool(out_colour_count == len(by_src)),
    }


def cmd_report(_args) -> int:
    ok = True
    for name in palette_names():
        src = load_palette(config.PAL_DIR / name)
        dst = grade_palette(src, "balanced")
        rep = grade_report(src, dst)
        good = rep["injective"]
        ok &= good
        print(f"{name:14s} unique {rep['unique_src']:3d} -> {rep['unique_dst']:3d}  "
              f"injective={rep['injective']}  no_new_merges={rep['no_new_merges']}")
    print("ALL OK" if ok else "FAILED")
    return 0 if ok else 1


def cmd_grade(args) -> int:
    src = load_palette(config.PAL_DIR / args.palette)
    dst = grade_palette(src, args.variant)
    print("idx   before    after     dE(OKLab)")
    a = linear_to_oklab(srgb_to_linear(src.astype(np.float64)))
    b = linear_to_oklab(srgb_to_linear(dst.astype(np.float64)))
    for i in range(256):
        if tuple(src[i]) != tuple(dst[i]):
            print(f"{i:3d}  #{src[i][0]:02x}{src[i][1]:02x}{src[i][2]:02x}  #{dst[i][0]:02x}{dst[i][1]:02x}{dst[i][2]:02x}  "
                  f"{float(np.linalg.norm(b[i] - a[i])):.3f}")
    print(grade_report(src, dst))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m assetforge.palette_grade")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("report", help="verify injectivity of the balanced grade for all 16 palettes")
    p.set_defaults(func=cmd_report)
    p = sub.add_parser("grade", help="show the per-entry diff for one palette")
    p.add_argument("palette", nargs="?", default="Palet_1.sap")
    p.add_argument("--variant", default="balanced", choices=sorted(VARIANT_PARAMS))
    p.set_defaults(func=cmd_grade)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
