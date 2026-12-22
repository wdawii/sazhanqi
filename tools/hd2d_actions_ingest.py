"""Ingest hd2d_actions sheets into docs/assets/hd/ sprites + manifest."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(r"D:\stoneage")
SRC = ROOT / "research" / "hd2d_actions"
OUT = ROOT / "docs" / "assets" / "hd"
sys.path.insert(0, str(ROOT / "tools"))
from assetforge.formats.client import ClientCatalog

CELL = 352
KIND2ACTION = {"i": 3, "w": 4, "a": 0}


def cutout(cell: Image.Image) -> Image.Image:
    im = cell.convert("RGBA")
    ImageDraw.floodfill(im, (0, 0), (255, 0, 255, 255), thresh=48)
    a = np.array(im)
    bg = (a[..., 0] == 255) & (a[..., 1] == 0) & (a[..., 2] == 255)
    a[bg, 3] = 0
    im = Image.fromarray(a, "RGBA")
    bbox = im.getbbox()
    return im.crop(bbox)


def main() -> int:
    cat = ClientCatalog()
    manifest = json.loads((SRC / "manifest.json").read_text(encoding="utf-8"))
    done = 0
    for key, meta in manifest.items():
        anim, d, kind = meta["anim"], meta["dir"], meta["kind"]
        cols, rows = meta["cols"], meta["rows"]
        sheet_path = SRC / f"{anim}_{d}_{kind}.png"
        if not sheet_path.exists():
            print("missing sheet", sheet_path.name); continue
        sheet = Image.open(sheet_path)
        for i, (k, fi) in enumerate(meta["cells"]):
            action = KIND2ACTION[k]
            act = cat.sprite.find(anim, d, action)
            if not act or fi >= len(act.frames):
                continue
            rec = cat.adrn[act.frames[fi]]
            col, row = i % cols, i // cols
            cell = sheet.crop((col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL))
            hd = cutout(cell)
            # exact original frame box, keeping the original anchor (rec.ox,rec.oy)
            small = hd.resize((rec.w, rec.h), Image.LANCZOS)
            a = np.array(small); alpha = a[..., 3] > 128
            rgb = Image.fromarray(a[..., :3].copy(), "RGB").quantize(colors=32, method=Image.MEDIANCUT, dither=Image.NONE).convert("RGB")
            rgba = np.dstack([np.array(rgb), np.where(alpha, 255, 0).astype(np.uint8)])
            Image.fromarray(rgba, "RGBA").save(OUT / f"{anim}_{d}_{action}_{fi}.png")
            done += 1
    # rebuild manifest from files
    man = {}
    for fp in OUT.glob("*.png"):
        m = re.fullmatch(r"(\d+)_(\d+)_(0|3|4)_(\d+)\.png", fp.name)
        if not m:
            continue
        anim, d, action, fi = map(int, m.groups())
        act = cat.sprite.find(anim, d, action)
        if not act or fi >= len(act.frames):
            continue
        rec = cat.adrn[act.frames[fi]]
        man[f"{anim}:{d}:{action}:{fi}"] = {"src": f"/api/play/hd/{fp.name}", "ox": rec.ox, "oy": rec.oy, "w": rec.w, "h": rec.h}
    (OUT / "overrides.json").write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    print("ingested cells", done, "manifest entries", len(man))
    cat.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
