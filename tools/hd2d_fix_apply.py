"""Apply the regenerated single-action sheets for the damaged directions and rebuild manifest."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(r"D:\stoneage")
sys.path.insert(0, str(ROOT / "tools"))
from hd2d_actions_ingest import cutout
from assetforge.formats.client import ClientCatalog

SRC = ROOT / "research" / "hd2d_actions"
OUT = ROOT / "docs" / "assets" / "hd"
CELL = 352
cat = ClientCatalog()


def process(sheet_path: Path, anim: int, d: int, action: int, fi: int, cells: int):
    sheet = Image.open(sheet_path).convert("RGB")
    cell = sheet.crop(((fi % 4) * CELL, (fi // 4) * CELL, (fi % 4 + 1) * CELL, (fi // 4 + 1) * CELL))
    hd = cutout(cell)
    act = cat.sprite.find(anim, d, action)
    rec = cat.adrn[act.frames[fi]]
    small = hd.resize((rec.w, rec.h), Image.LANCZOS)
    a = np.array(small); alpha = a[..., 3] > 128
    rgb = Image.fromarray(a[..., :3].copy(), "RGB").quantize(colors=32, method=Image.MEDIANCUT, dither=Image.NONE).convert("RGB")
    rgba = np.dstack([np.array(rgb), np.where(alpha, 255, 0).astype(np.uint8)])
    Image.fromarray(rgba, "RGBA").save(OUT / f"{anim}_{d}_{action}_{fi}.png")


# player cardinal dirs: walk from dedicated W sheets; idle restored from AB cells 0..3 for every direction
for d in (0, 2, 4, 6):
    for i in range(6):
        process(SRC / f"100021_{d}_W.png", 100021, d, 4, i, 6)
for d in range(8):
    for i in range(4):
        process(SRC / f"100021_{d}_AB.png", 100021, d, 3, i, 4)
# pet dir5: walk from new W sheet; idle fallback to original (remove bad frames)
for i in range(6):
    process(SRC / "100373_5_W.png", 100373, 5, 4, i, 6)
for i in range(8):
    fp = OUT / f"100373_5_3_{i}.png"
    if fp.exists(): fp.unlink()

# rebuild manifest from files
man = {}
for fp in OUT.glob("*.png"):
    m = re.fullmatch(r"(\d+)_(\d+)_(0|3|4)_(\d+)\.png", fp.name)
    if not m: continue
    anim, d, action, fi = map(int, m.groups())
    act = cat.sprite.find(anim, d, action)
    if not act or fi >= len(act.frames): continue
    rec = cat.adrn[act.frames[fi]]
    man[f"{anim}:{d}:{action}:{fi}"] = {"src": f"/api/play/hd/{fp.name}", "ox": rec.ox, "oy": rec.oy, "w": rec.w, "h": rec.h}
(OUT / "overrides.json").write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
print("manifest entries", len(man))
cat.close()
