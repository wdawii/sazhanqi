"""Build an HD-2D style test scene (one screen) from Flash sheets + post FX."""
from __future__ import annotations

import io
import json
import random
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(r"D:\stoneage")
sys.path.insert(0, str(ROOT / "tools"))
from assetforge.formats.client import ClientCatalog
from assetforge import preview
from assetforge import config as cfg

OUT = ROOT / "docs" / "assets" / "hd2d_showcase"
OUT.mkdir(parents=True, exist_ok=True)
HD = ROOT / "research" / "hd2d"


def cell_sprites(sheet_name: str, anim: int, cat: ClientCatalog):
    sheet = Image.open(HD / sheet_name).convert("RGBA")
    ImageDraw.floodfill(sheet, (0, 0), (255, 0, 255, 255), thresh=48)
    a = np.array(sheet)
    bg = (a[..., 0] == 255) & (a[..., 1] == 0) & (a[..., 2] == 255)
    a[bg, 3] = 0
    sheet = Image.fromarray(a, "RGBA")
    for d in range(8):
        col, row = d % 4, d // 4
        cell = sheet.crop((col * 352, row * 352, (col + 1) * 352, (row + 1) * 352))
        cell = cell.crop(cell.getbbox())
        act = cat.sprite.find(anim, d, 3)
        rec = cat.adrn[act.frames[0]]
        # exact original frame box so preview placement (rec.ox/oy) lines up
        small = cell.resize((rec.w, rec.h), Image.LANCZOS)
        arr = np.array(small)
        alpha = arr[..., 3] > 128
        rgb = Image.fromarray(arr[..., :3], "RGB").quantize(colors=32, method=Image.MEDIANCUT, dither=Image.NONE).convert("RGB")
        rgba = np.dstack([np.array(rgb), np.where(alpha, 255, 0).astype(np.uint8)])
        Image.fromarray(rgba, "RGBA").save(OUT / f"{anim}_{d}.png")


def postfx(im: Image.Image) -> Image.Image:
    a = np.asarray(im.convert("RGB")).astype(np.float32) / 255.0
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # 1) warm directional light from upper-left
    d = np.sqrt((xx / w) ** 2 + (yy / h) ** 2) / 1.4
    warm = np.clip(1 - d * 1.6, 0, 1)[..., None] * np.array([1.0, 0.78, 0.45], np.float32) * 0.22
    a = a + warm * (1 - a)
    # 2) bloom: bright areas
    lum = a.mean(axis=2)
    bright = a * np.clip((lum - 0.72) / 0.25, 0, 1)[..., None]
    bl = np.asarray(Image.fromarray(np.clip(bright * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(12))).astype(np.float32) / 255.0
    a = 1 - (1 - a) * (1 - bl * 0.55)
    # 3) contrast + saturation
    gray = a.mean(axis=2, keepdims=True)
    a = gray + (a - gray) * 1.08
    a = (a - 0.5) * 1.06 + 0.5
    # 4) vignette
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    vig = np.clip(1 - np.clip(r - 0.55, 0, 1) * 0.75, 0, 1)[..., None]
    a = a * vig
    out = Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8), "RGB").convert("RGBA")
    # 5) floating dust / fireflies (bokeh)
    rng = random.Random(7)
    glows = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glows)
    for _ in range(46):
        x = rng.uniform(0, w); y = rng.uniform(0, h * 0.9)
        rad = rng.uniform(1.5, 5.5)
        alpha = int(rng.uniform(30, 110))
        dg.ellipse((x - rad, y - rad, x + rad, y + rad), fill=(255, 218, 150, alpha))
    glows = glows.filter(ImageFilter.GaussianBlur(3.5))
    out.alpha_composite(glows)
    return out.convert("RGB")


def main() -> int:
    cat = ClientCatalog()
    cell_sprites("sheet_flash_player_opaque_out.png", 100021, cat)
    cell_sprites("sheet_flash_pet_opaque_out.png", 100373, cat)

    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    d = json.loads(op.open("http://127.0.0.1:8777/api/play/map/1000", timeout=60).read())
    spawn = d["spawn"]; npcs = d["npcs"]

    # ---- BEFORE (original sprites) ----
    before = preview.render_world_frame(cat, 1000, spawn["e"], spawn["s"], vw=680, vh=420, zoom=2,
                                        player_anim=100021, player_dir=spawn.get("dir", 0), npcs=npcs)

    # ---- HD-2D: swap player idle frame with Flash sheet sprite ----
    act = cat.sprite.find(100021, spawn.get("dir", 0), 3)
    target_fid = act.frames[0]
    hd = Image.open(OUT / f"100021_{spawn.get('dir', 0)}.png").convert("RGBA")
    hd_arr = np.array(hd)
    orig_rgba = cat.rgba
    cat.rgba = lambda fid: hd_arr if fid == target_fid else orig_rgba(fid)
    after = preview.render_world_frame(cat, 1000, spawn["e"], spawn["s"], vw=680, vh=420, zoom=2,
                                       player_anim=100021, player_dir=spawn.get("dir", 0), npcs=npcs)
    cat.rgba = orig_rgba

    styled = postfx(after)
    styled.save(ROOT / "docs" / "assets" / "hd2d-showcase.png")
    before.convert("RGB").save(ROOT / "docs" / "assets" / "hd2d-showcase-before.png")
    # side-by-side
    sw, sh = 680, 420
    b = before.convert("RGB").resize((sw, sh), Image.LANCZOS)
    s = styled.resize((sw, sh), Image.LANCZOS)
    combo = Image.new("RGB", (sw * 2 + 12, sh), (16, 16, 16))
    combo.paste(b, (0, 0)); combo.paste(s, (sw + 12, 0))
    combo.save(ROOT / "docs" / "assets" / "hd2d-showcase-compare.png")
    print("saved docs/assets/hd2d-showcase.png (+ before / compare)")
    cat.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
