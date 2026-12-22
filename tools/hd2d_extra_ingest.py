# -*- coding: utf-8 -*-
"""Split the extra HD-2D action sheets for 100373 into per-frame HD sprites and
merge them into docs/assets/hd/overrides.json + the embedded HD_OVERRIDES in playpage.py."""
from __future__ import annotations

import json, re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(r"D:\stoneage")
SRC = ROOT / "research" / "hd2d_actions"
FRAMES = ROOT / "docs" / "battle" / "pet-100373-badoran"
OUT = ROOT / "docs" / "assets" / "hd"
ANIM = json.loads((FRAMES / "anim.json").read_text(encoding="utf-8"))
CELL = 352
MAN = json.loads((SRC / "manifest_extra.json").read_text(encoding="utf-8"))
OV = json.loads((OUT / "overrides.json").read_text(encoding="utf-8"))

def cutout(cell: Image.Image) -> Image.Image:
    im = cell.convert("RGBA")
    ImageDraw.floodfill(im, (0, 0), (255, 0, 255, 255), thresh=48)
    a = np.array(im)
    bg = (a[..., 0] == 255) & (a[..., 1] == 0) & (a[..., 2] == 255)
    a[bg, 3] = 0
    im = Image.fromarray(a, "RGBA")
    bbox = im.getbbox()
    if bbox is None:
        raise ValueError("empty cutout")
    return im.crop(bbox)

done = 0
seen = set()
for key, meta in MAN.items():
    sheet_path = SRC / meta["file"]
    action = int(meta["action"]); cols = int(meta["cols"]); rows = int(meta["rows"])
    sheet = Image.open(sheet_path).convert("RGB")
    for i, (d, fi) in enumerate(meta["cells"]):
        d = int(d); fi = int(fi)
        if (action, d, fi) in seen: continue
        seen.add((action, d, fi))
        f = ANIM[f"{action}_{d}"]["frames"][fi]
        ofile = FRAMES / "images" / f"{f['image']}.png"
        ow, oh = Image.open(ofile).size
        col, row = i % cols, i // cols
        cell = sheet.crop((col * CELL, row * CELL, (col + 1) * CELL, (row + 1) * CELL))
        try:
            hd = cutout(cell)
        except Exception as e:
            print("cutout failed", key, i, e); continue
        small = hd.resize((ow, oh), Image.LANCZOS)
        a = np.array(small)
        alpha = a[..., 3] > 128
        rgb = Image.fromarray(a[..., :3].copy(), "RGB").quantize(colors=32, method=Image.MEDIANCUT, dither=Image.NONE).convert("RGB")
        rgba = np.dstack([np.array(rgb), np.where(alpha, 255, 0).astype(np.uint8)])
        name = f"100373_{d}_{action}_{fi}.png"
        Image.fromarray(rgba, "RGBA").save(OUT / name)
        OV[f"100373:{d}:{action}:{fi}"] = {
            "src": "/api/play/hd/" + name + "?v=81", "ox": f["ox"], "oy": f["oy"], "w": ow, "h": oh
        }
        done += 1

(OUT / "overrides.json").write_text(json.dumps(OV, ensure_ascii=False, indent=1), encoding="utf-8")

def block_text(manifest):
    lines = ["const HD_OVERRIDES = {"]
    keys = sorted(manifest, key=lambda k: [int(x) for x in k.split(":")])
    for i, k in enumerate(keys):
        v = manifest[k]
        s = json.dumps(v, ensure_ascii=False).replace('": ', '": ').replace('":', '":')
        # json.dumps produces normal JSON
        comma = "," if i < len(keys) - 1 else ""
        lines.append(f'  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False, separators=(", ", ": "))}{comma}')
    lines.append("};")
    return "\n".join(lines)

p = ROOT / "tools" / "assetforge" / "playpage.py"
s = p.read_text(encoding="utf-8")
i = s.index("const HD_OVERRIDES = {")
j = s.index("\n};", i) + 3
s = s[:i] + block_text(OV) + s[j:]
p.write_text(s, encoding="utf-8")
print("ingested", done, "extra HD frames; manifest entries", len(OV))
