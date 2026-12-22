"""Software 3D concept renderer: chibi player + pet, 8 directions, flat shading.

No Blender needed: low-poly primitives are rasterised with numpy into a z-buffer,
downsampled to pixel-art size and quantised to a small palette. This is a proof
of concept for the "3D model -> 2D sprite" pipeline.
"""
from __future__ import annotations

import math
import sys

import numpy as np
from PIL import Image

W = H = 96          # internal render size
OUT = 56            # sprite box


def sphere(c, r, colour, lat=6, lon=10, squash=1.0):
    tris = []
    c = np.array(c, float)
    for i in range(lat):
        t0, t1 = math.pi * i / lat, math.pi * (i + 1) / lat
        for j in range(lon):
            p0, p1 = 2 * math.pi * j / lon, 2 * math.pi * (j + 1) / lon
            pts = []
            for t, p in ((t0, p0), (t1, p0), (t1, p1), (t0, p1)):
                pts.append(c + r * np.array([math.sin(t) * math.cos(p), math.sin(t) * math.sin(p) * squash, math.cos(t)]))
            tris.append((pts[0], pts[1], pts[2], colour))
            tris.append((pts[0], pts[2], pts[3], colour))
    return tris


def tube(p0, p1, r0, r1, colour, seg=8):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    axis = p1 - p0
    axis = axis / (np.linalg.norm(axis) + 1e-9)
    a = np.array([1, 0, 0]) if abs(axis[0]) < 0.9 else np.array([0, 1, 0])
    u = np.cross(axis, a); u = u / np.linalg.norm(u)
    v = np.cross(axis, u)
    tris = []
    for i in range(seg):
        t0, t1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
        d0 = u * math.cos(t0) + v * math.sin(t0)
        d1 = u * math.cos(t1) + v * math.sin(t1)
        a0, a1 = p0 + d0 * r0, p0 + d1 * r0
        b0, b1 = p1 + d0 * r1, p1 + d1 * r1
        tris.append((a0, b0, b1, colour)); tris.append((a0, b1, a1, colour))
        tris.append((p0, a1, a0, colour))   # cap
        tris.append((p1, b0, b1, colour))
    return tris


SKIN = (238, 190, 140)
HAIR = (235, 92, 28)
TUNIC = (86, 150, 216)
TRIM = (245, 225, 170)
BOOT = (120, 78, 40)
WOOD = (110, 70, 36)
STEEL = (196, 202, 208)
PET = (232, 172, 70)
PET_DARK = (190, 112, 40)
EYE = (24, 20, 18)


def player(phase=0.0, az=0.0):
    """Chibi adventurer. az rotates the whole model (towards camera = 0)."""
    swing = math.sin(phase) * 0.45
    bob = abs(math.sin(phase)) * 0.03
    parts = []
    # legs
    parts += tube((-0.16, 0, 0.42 + bob), (-0.16 - swing * 0.15, 0.02, 0.06), 0.10, 0.085, SKIN)
    parts += tube((0.16, 0, 0.42 + bob), (0.16 + swing * 0.15, -0.02, 0.06), 0.10, 0.085, SKIN)
    parts += sphere((-0.16 - swing * 0.15, 0.07, 0.05), 0.13, BOOT, lat=4, lon=8, squash=1.4)
    parts += sphere((0.16 + swing * 0.15, 0.07, 0.05), 0.13, BOOT, lat=4, lon=8, squash=1.4)
    # tunic (tapered)
    parts += tube((0, 0, 0.42 + bob), (0, 0, 0.98 + bob), 0.36, 0.27, TUNIC, seg=12)
    parts += tube((0, 0, 0.44 + bob), (0, 0, 0.50 + bob), 0.36, 0.34, TRIM, seg=12)
    # arms
    ax = math.sin(phase) * 0.25
    parts += tube((-0.34, 0, 0.92 + bob), (-0.44, 0.02 + ax, 0.62 + bob), 0.085, 0.075, SKIN)
    parts += tube((0.34, 0, 0.92 + bob), (0.44, 0.02 - ax, 0.62 + bob), 0.085, 0.075, SKIN)
    parts += sphere((-0.45, 0.04 + ax, 0.58 + bob), 0.10, SKIN, lat=4, lon=8)
    parts += sphere((0.45, 0.04 - ax, 0.58 + bob), 0.10, SKIN, lat=4, lon=8)
    # head
    parts += sphere((0, 0, 1.22 + bob), 0.44, SKIN, lat=6, lon=12)
    # hair cap + spikes
    parts += sphere((0, -0.05, 1.36 + bob), 0.46, HAIR, lat=6, lon=12)
    for k in range(5):
        a = -0.9 + k * 0.45
        bx, by = math.sin(a) * 0.34, -0.05 + math.cos(a) * -0.10
        parts += tube((bx, by, 1.55 + bob), (bx * 1.35, by, 1.86 + bob), 0.13, 0.0, HAIR, seg=6)
    # eyes
    parts += sphere((-0.16, 0.40, 1.20 + bob), 0.065, EYE, lat=4, lon=6)
    parts += sphere((0.16, 0.40, 1.20 + bob), 0.065, EYE, lat=4, lon=6)
    # held axe in right hand
    hand = np.array([0.52, 0.10 - ax, 0.62 + bob])
    tilt = -0.5 + math.sin(phase) * 0.5
    d = np.array([math.sin(tilt), 0.1, math.cos(tilt)]) * 0.55
    parts += tube(hand, hand + d, 0.035, 0.035, WOOD, seg=6)
    tip = hand + d
    parts += tube(tip + np.array([-0.06, -0.03, 0.02]), tip + np.array([0.22, -0.03, 0.14]), 0.05, 0.14, STEEL, seg=6)
    return rotate_parts(parts, az)


def pet(phase=0.0, az=0.0):
    bob = math.sin(phase) * 0.02
    parts = []
    parts += sphere((0, 0, 0.42 + bob), 0.42, PET, lat=5, lon=10, squash=1.25)
    parts += sphere((0, -0.02, 0.48 + bob), 0.30, (250, 220, 150), lat=4, lon=8, squash=1.15)
    parts += sphere((0, 0.26, 0.80 + bob), 0.30, PET, lat=5, lon=10)
    parts += sphere((0, 0.42, 0.80 + bob), 0.19, (250, 220, 150), lat=4, lon=8, squash=1.1)
    parts += sphere((-0.13, 0.50, 0.90 + bob), 0.055, EYE, lat=4, lon=6)
    parts += sphere((0.13, 0.50, 0.90 + bob), 0.055, EYE, lat=4, lon=6)
    # ears / horns
    parts += tube((-0.20, 0.05, 1.02 + bob), (-0.30, 0.0, 1.28 + bob), 0.075, 0.0, PET_DARK, seg=6)
    parts += tube((0.20, 0.05, 1.02 + bob), (0.30, 0.0, 1.28 + bob), 0.075, 0.0, PET_DARK, seg=6)
    # feet
    for sx in (-1, 1):
        parts += sphere((sx * 0.25, 0.05, 0.08), 0.14, PET_DARK, lat=4, lon=8, squash=1.3)
    # tail
    parts += tube((0, -0.42, 0.50 + bob), (0, -0.82, 0.42 + bob), 0.10, 0.02, PET_DARK, seg=6)
    return rotate_parts(parts, az)


def rotate_parts(parts, az):
    c, s = math.cos(az), math.sin(az)
    out = []
    for a, b, c_, col in parts:
        pts = []
        for p in (a, b, c_):
            x, y, z = p
            pts.append(np.array([x * c - y * s, x * s + y * c, z]))
        out.append((pts[0], pts[1], pts[2], col))
    return out


def render(parts, elev=14.0, scale=44.0, cx=W / 2, cy=H - 12, light=(0.35, -0.75, 0.55)):
    e = math.radians(elev)
    zb = np.full((H, W), -1e9, float)
    img = np.zeros((H, W, 3), float)
    L = np.array(light, float); L /= np.linalg.norm(L)
    for a, b, c, col in parts:
        # camera tilt about X (screen projection)
        def proj(p):
            x, y, z = p
            sy = y * math.sin(e) + z * math.cos(e)        # up in screen
            depth = y * math.cos(e) - z * math.sin(e)      # closer = larger
            return x, sy, depth
        (x0, y0, d0), (x1, y1, d1), (x2, y2, d2) = proj(a), proj(b), proj(c)
        px = [(x0 * scale + cx, cy - y0 * scale), (x1 * scale + cx, cy - y1 * scale), (x2 * scale + cx, cy - y2 * scale)]
        minx = max(int(math.floor(min(p[0] for p in px))), 0); maxx = min(int(math.ceil(max(p[0] for p in px))), W - 1)
        miny = max(int(math.floor(min(p[1] for p in px))), 0); maxy = min(int(math.ceil(max(p[1] for p in px))), H - 1)
        if maxx < minx or maxy < miny: continue
        xs, ys = np.meshgrid(np.arange(minx, maxx + 1) + 0.5, np.arange(miny, maxy + 1) + 0.5)
        den = (px[1][1] - px[2][1]) * (px[0][0] - px[2][0]) + (px[2][0] - px[1][0]) * (px[0][1] - px[2][1])
        if abs(den) < 1e-9: continue
        w0 = ((px[1][1] - px[2][1]) * (xs - px[2][0]) + (px[2][0] - px[1][0]) * (ys - px[2][1])) / den
        w1 = ((px[2][1] - px[0][1]) * (xs - px[2][0]) + (px[0][0] - px[2][0]) * (ys - px[2][1])) / den
        w2 = 1 - w0 - w1
        mask = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not mask.any(): continue
        d = w0 * d0 + w1 * d1 + w2 * d2
        sub = zb[miny:maxy + 1, minx:maxx + 1]
        keep = mask & (d > sub)
        if not keep.any(): continue
        n = np.cross(np.array(b) - np.array(a), np.array(c) - np.array(a))
        n = n / (np.linalg.norm(n) + 1e-9)
        shade = 0.62 + 0.38 * max(0.0, float(np.dot(n, L)))
        # quantised two-tone shading for a pixel-art feel
        shade = 0.78 if shade < 0.8 else (0.9 if shade < 0.95 else 1.0)
        sub[keep] = d[keep]
        colv = np.array(col, float) * shade
        img[miny:maxy + 1, minx:maxx + 1][keep] = colv
    # downsample (area-ish by stepping 2)
    step = 2
    small = img[::step, ::step]
    mask_small = (zb[::step, ::step] > -1e8)
    rgba = np.zeros((small.shape[0], small.shape[1], 4), np.uint8)
    rgba[..., :3] = np.clip(small, 0, 255).astype(np.uint8)
    rgba[..., 3] = mask_small * 255
    im = Image.fromarray(rgba, "RGBA")
    # crop to content bbox then scale to sprite height
    bbox = im.getbbox()
    if bbox: im = im.crop(bbox)
    return im


def main(out: str) -> int:
    dirs = 8
    cell = 74
    sheet = Image.new("RGBA", (cell * dirs, cell * 2), (28, 26, 34, 255))
    for k in range(dirs):
        # facing: dir 0 = towards camera (front); rotate model so we see sides/back
        az = math.radians(k * 45)
        p = render(player(0.0, az))
        p = p.resize((int(p.width * 1.55), int(p.height * 1.55)), Image.NEAREST) if p.width < 40 else p
        sheet.alpha_composite(p, (k * cell + (cell - p.width) // 2, cell - p.height + 8))
    for k in range(dirs):
        az = math.radians(k * 45)
        q = render(pet(0.0, az), scale=58)
        q = q.resize((int(q.width * 1.35), int(q.height * 1.35)), Image.NEAREST) if q.width < 40 else q
        sheet.alpha_composite(q, (k * cell + (cell - q.width) // 2, cell * 2 - q.height + 4))
    sheet.save(out)
    print("saved", out, sheet.size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "char-concept.png"))
