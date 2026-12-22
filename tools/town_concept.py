"""Concept preview for a cleaner hub layout (new Samgir central square).

Renders a proposed 48x48 town with a compact central plaza, four straight
avenues, a central statue and four shops placed by function around the square.
Runs entirely offline against the local 2.5 client pack; output is a PNG preview.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image, ImageDraw

from assetforge.formats.client import ClientCatalog

W = H = 56
CX = CY = 28
GRASS = [158, 161]
SAND = [104, 108, 109, 112, 110, 117, 103, 107, 106, 113, 105, 102, 114, 115, 111, 101, 100, 116]

BUILDINGS = [
    (44, 28, 10042),   # NE 道具店
    (28, 44, 10044),   # SE 医院
    (12, 28, 10139),   # SW 武器店
    (28, 12, 10046),   # NW 宠物店
]
STATUE = (28, 28, 10045)


def is_plaza(e: int, s: int) -> bool:
    dx, dy = e - CX, s - CY
    # screen-space ellipse centered on the square, radius ~ 9 tiles
    return (dx + dy) ** 2 * 32 ** 2 + (dy - dx) ** 2 * 24 ** 2 <= 270 ** 2


def is_road(e: int, s: int) -> bool:
    de, ds = e - CX, s - CY
    dx, dy = de + ds, ds - de
    return abs(dy) <= 1 or abs(dx) <= 1


def ground_tile(e: int, s: int) -> int:
    if is_plaza(e, s) or is_road(e, s):
        return SAND[(e * 7 + s * 13) % len(SAND)]
    return GRASS[(e * 5 + s * 3) % len(GRASS)]


def main(out_path: str) -> int:
    cat = ClientCatalog()
    # world canvas, centered on tile (CX, CY)
    ring = 0
    for e in range(W):
        for s in range(H):
            ring = max(ring, abs(e - CX), abs(s - CY))
    cw, ch = (W + H) * 32 + 256, (W + H) * 24 + 512
    ox = cw // 2 - (CX + CY) * 32
    oy = ch // 2 - (CY - CX) * 24
    canvas = Image.new("RGBA", (cw, ch), (12, 11, 8, 255))

    # ground, far to near
    cells = sorted(((e, s) for e in range(W) for s in range(H)), key=lambda p: p[1] - p[0])
    for e, s in cells:
        tid = ground_tile(e, s)
        idx = cat.adrn.by_map_id.get(tid)
        if idx is None:
            continue
        rec = cat.adrn[idx]
        img = Image.fromarray(cat.rgba(idx), "RGBA")
        x = (e + s) * 32 + ox + rec.ox
        y = (s - e) * 24 + oy + rec.oy
        canvas.alpha_composite(img, (x, y))

    objs: list[tuple[int, int, int]] = list(BUILDINGS) + [STATUE]
    # trees along the four avenues (both sides), outside the plaza
    for k in range(11, 27, 4):
        for de, ds in ((1, 1), (-1, -1)):
            base_e, base_s = CX + de * k, CY + ds * k
            side = (base_e + 1, base_s) if de > 0 else (base_e - 1, base_s)
            objs.append((side[0], side[1], 11024 if (k // 4) % 2 == 0 else 11023))
            side2 = (base_e, base_s + 1) if de > 0 else (base_e, base_s - 1)
            objs.append((side2[0], side2[1], 11200 if (k // 4) % 2 == 0 else 11022))
    # corner ginkgo accents
    for e, s in ((15, 26), (26, 15), (41, 30), (30, 41)):
        objs.append((e, s, 11201))

    # draw objects by base line
    draw_list = []
    for e, s, tid in objs:
        idx = cat.adrn.by_map_id.get(tid)
        if idx is None:
            continue
        rec = cat.adrn[idx]
        img = Image.fromarray(cat.rgba(idx), "RGBA")
        x = (e + s) * 32 + ox + rec.ox
        y = (s - e) * 24 + oy + rec.oy
        draw_list.append((y + rec.h, 0, img, x, y))
    draw_list.sort(key=lambda v: v[0])
    for _, _, img, x, y in draw_list:
        canvas.alpha_composite(img, (x, y))

    px = (CX + CY) * 32 + ox
    py = (CY - CX) * 24 + oy
    view = canvas.crop((px - 640, py - 400, px + 640, py + 400))
    view.save(out_path)
    print("saved", out_path, view.size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "new-town-concept.png"))
