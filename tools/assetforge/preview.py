"""Render a single game frame to PNG (used for docs and golden images)."""
from __future__ import annotations

import numpy as np
from PIL import Image

from . import config
from .formats.client import ClientCatalog, load_map
from .render import render_sab_background
from .server.tables import load_server_data


def _composite(canvas: np.ndarray, img: np.ndarray, x: int, y: int) -> None:
    h, w = img.shape[:2]
    ch, cw = canvas.shape[:2]
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, cw), min(y + h, ch)
    if x0 >= x1 or y0 >= y1:
        return
    src = img[y0 - y:y1 - y, x0 - x:x1 - x]
    dst = canvas[y0:y1, x0:x1]
    a = src[..., 3:4].astype("uint16") + 1
    inv = 256 - a
    dst[..., :3] = (src[..., :3].astype("uint16") * a + dst[..., :3].astype("uint16") * inv) >> 8
    dst[..., 3] = 255


def render_battle_frame(
    cat: ClientCatalog,
    enemies: list[dict],
    map_id: int = 100,
    e: int = 600,
    s: int = 450,
    player_anim: int = 100000,
    pet_anim: int | None = 100250,
    width: int = 1280,
    height: int = 800,
) -> Image.Image | None:
    """Approximate the in-game battle layout for docs / golden images."""
    from PIL import ImageDraw, ImageFont

    from .render import render_map_region

    data = load_map(config.MAP_DIR, map_id)
    if data is None:
        return None
    cx = max(0, min(e - 12, data.width - 24))
    cy = max(0, min(s - 9, data.height - 18))
    bg = render_map_region(cat, data, cx, cy, 24, 18, scale=1,
                           background=(12, 11, 8, 255), include_objects=False)
    scale = max(width / bg.width, height / bg.height)
    bg = bg.resize((int(bg.width * scale), int(bg.height * scale)), Image.NEAREST)
    canvas = Image.new("RGBA", (width, height), (12, 11, 8, 255))
    canvas.paste(bg, ((width - bg.width) // 2, (height - bg.height) // 2), bg)

    def sprite(anim_id: int):
        act = cat.sprite.find(anim_id, 0, 0)
        if not act or not act.frames:
            return None
        fid = act.frames[0]
        rec = cat.adrn[fid]
        img = Image.fromarray(cat.rgba(fid), "RGBA")
        img = img.resize((img.width * 2, img.height * 2), Image.NEAREST)
        return img, rec.ox * 2, rec.oy * 2

    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 14)
    except OSError:
        font = ImageFont.load_default()

    def bar(x, y, w, h, pct, colour):
        draw.rectangle([x, y, x + w, y + h], fill=(58, 47, 33, 255))
        draw.rectangle([x, y, x + max(0, int(w * pct)), y + h], fill=colour)

    slots = [(0.66, 0.40), (0.78, 0.50), (0.58, 0.52)]
    for i, enemy in enumerate(enemies[:3]):
        sp = sprite(enemy.get("anim") or 0)
        if sp is None:
            continue
        img, ox, oy = sp
        sc = min(1.0, 232 / img.height, 300 / img.width)
        if sc < 1:
            img = img.resize((max(1, int(img.width * sc)), max(1, int(img.height * sc))), Image.NEAREST)
            ox, oy = int(ox * sc), int(oy * sc)
        ax, ay = int(width * slots[i][0]), int(height * slots[i][1])
        dx, dy = ax + ox, ay + oy
        canvas.paste(img, (dx, dy), img)
        draw.text((ax - 40, dy - 26), f"{enemy['name']} Lv{enemy['level']}", font=font, fill=(239, 227, 200))
        bar(ax - 28, dy - 8, 56, 5, enemy.get("hp", 1) / max(1, enemy.get("max_hp", 1)), (211, 116, 92))

    for anim_id, fx, fy, label, hp, mp in (
        (player_anim, 0.26, 0.64, "你 Lv1", 0.85, 0.6),
        (pet_anim, 0.37, 0.56, "乌力 Lv1", 0.9, None),
    ):
        if not anim_id:
            continue
        sp = sprite(anim_id)
        if sp is None:
            continue
        img, ox, oy = sp
        sc = min(1.0, 240 / img.height, 220 / img.width)
        if sc < 1:
            img = img.resize((max(1, int(img.width * sc)), max(1, int(img.height * sc))), Image.NEAREST)
            ox, oy = int(ox * sc), int(oy * sc)
        ax, ay = int(width * fx), int(height * fy)
        dx, dy = ax + ox, ay + oy
        canvas.paste(img, (dx, dy), img)
        draw.text((ax - 30, dy - 26), label, font=font, fill=(239, 227, 200))
        bar(ax - 32, dy - 8, 64, 6, hp, (143, 191, 106))
        if mp is not None:
            bar(ax - 32, dy + 2, 64, 3, mp, (78, 158, 181))

    return canvas


def render_world_frame(
    cat: ClientCatalog,
    map_id: int,
    pe: int,
    ps: int,
    vw: int = 640,
    vh: int = 400,
    zoom: int = 2,
    player_anim: int = 100000,
    player_dir: int = 0,
    npcs: list[dict] | None = None,
) -> Image.Image | None:
    data = load_map(config.MAP_DIR, map_id)
    if data is None:
        return None
    px = (pe + ps) * config.HALF_W
    py = (ps - pe) * config.HALF_H
    cam_x = px - vw / 2
    cam_y = py - vh / 2

    place: list[tuple[float, int, np.ndarray, int, int]] = []
    e0, e1 = max(0, pe - 30), min(data.width - 1, pe + 30)
    s0, s1 = max(0, ps - 30), min(data.height - 1, ps + 30)
    for s in range(s0, s1 + 1):
        for e in range(e0, e1 + 1):
            i = s * data.width + e
            depth = s - e
            for layer, arr in ((0, data.ground), (1, data.objects)):
                mid = arr[i]
                if not mid or mid <= 99:
                    continue
                tile = cat.tile(mid)
                if tile is None:
                    continue
                img, ox, oy = tile
                x = (e + s) * config.HALF_W - cam_x + ox
                y = (s - e) * config.HALF_H - cam_y + oy
                if x < vw and y < vh and x + img.shape[1] > 0 and y + img.shape[0] > 0:
                    place.append((depth, layer, img, int(x), int(y)))

    for npc in npcs or []:
        graphic = npc.get("graphic")
        if not graphic:
            continue
        act = cat.sprite.find(graphic, 0, 0)
        if act and act.frames:
            fid = act.frames[0]
        elif 0 <= graphic < len(cat.adrn):
            fid = graphic
        else:
            continue
        rec = cat.adrn[fid]
        img = cat.rgba(fid)
        e, s = npc["e"], npc["s"]
        x = (e + s) * config.HALF_W - cam_x + rec.ox
        y = (s - e) * config.HALF_H - cam_y + rec.oy
        place.append((s - e + 0.5, 2, img, int(x), int(y)))

    act = cat.sprite.find(player_anim, player_dir, 3)
    if act and act.frames:
        fid = act.frames[0]
        rec = cat.adrn[fid]
        fx, fy = rec.ox, rec.oy
        if act.offsets and (act.offsets[0][0] or act.offsets[0][1]):
            fx, fy = act.offsets[0]
        img = cat.rgba(fid)
        place.append((ps - pe + 0.5, 3, img, int(px - cam_x + fx), int(py - cam_y + fy)))

    canvas = np.zeros((vh, vw, 4), dtype=np.uint8)
    canvas[..., :] = (12, 11, 8, 255)
    place.sort(key=lambda p: (p[0], p[1]))
    for _d, _l, img, x, y in place:
        _composite(canvas, img, x, y)

    out = Image.fromarray(canvas, "RGBA")
    if zoom != 1:
        out = out.resize((out.width * zoom, out.height * zoom), Image.NEAREST)
    return out
