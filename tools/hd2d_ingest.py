"""Turn Seedream HD-2D frames into in-game sprite overrides (all dirs & idle frames).

Outputs docs/assets/hd/<anim>_<dir>_3_<frame>.png and docs/assets/hd/overrides.json
with manifest keys "anim:dir:action:frame" and per-frame anchors (bottom-centre).
"""
from __future__ import annotations

import glob
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(r"D:\stoneage")
HD = ROOT / "research" / "hd2d"
OUT = ROOT / "docs" / "assets" / "hd"
sys.path.insert(0, str(ROOT / "tools"))
from assetforge.formats.client import ClientCatalog


def cutout(path: Path) -> Image.Image:
    im = Image.open(path).convert("RGBA")
    ImageDraw.floodfill(im, (0, 0), (255, 0, 255, 255), thresh=48)
    arr = np.array(im)
    bg = (arr[..., 0] == 255) & (arr[..., 1] == 0) & (arr[..., 2] == 255)
    arr[bg, 3] = 0
    im = Image.fromarray(arr, "RGBA")
    return im.crop(im.getbbox())


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    cat = ClientCatalog()
    manifest = {}
    files = sorted(HD.glob("*_hd2d.png"))
    for fp in files:
        m = re.fullmatch(r"(\d+)_(\d+)_3_(\d+)_hd2d\.png", fp.name)
        if not m:
            continue
        anim, d, fi = int(m.group(1)), int(m.group(2)), int(m.group(3))
        act = cat.sprite.find(anim, d, 3)
        if not act or fi >= len(act.frames):
            continue
        rec = cat.adrn[act.frames[fi]]
        ow, oh, ox, oy = rec.w, rec.h, rec.ox, rec.oy
        hd = cutout(fp)
        scale = min(ow / hd.width, oh / hd.height)
        nw, nh = max(1, round(hd.width * scale)), max(1, round(hd.height * scale))
        small = hd.resize((nw, nh), Image.LANCZOS)
        a = np.array(small)
        alpha = a[..., 3] > 128
        rgb = Image.fromarray(a[..., :3].copy(), "RGB").quantize(colors=32, method=Image.MEDIANCUT, dither=Image.NONE).convert("RGB")
        out = np.array(rgb).astype(np.uint8)
        rgba = np.dstack([out, np.where(alpha, 255, 0).astype(np.uint8)])
        name = f"{anim}_{d}_3_{fi}"
        Image.fromarray(rgba, "RGBA").save(OUT / (name + ".png"))
        bcx, bcy = ox + ow / 2, oy + oh
        new_ox, new_oy = round(bcx - nw / 2), round(bcy - nh)
        manifest[f"{anim}:{d}:3:{fi}"] = {"src": f"/api/play/hd/{name}.png", "ox": new_ox, "oy": new_oy, "w": nw, "h": nh}
    (OUT / "overrides.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print("frames", len(manifest))
    cat.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
