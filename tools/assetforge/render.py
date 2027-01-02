"""CPU renderers used by the asset browser and by golden-image tests."""
from __future__ import annotations

from PIL import Image

from . import config
from .formats.client import ClientCatalog, MapData, SpriteAction


def _composite(canvas, img, x: int, y: int) -> None:
    import numpy as np

    h, w = img.shape[:2]
    ch, cw = canvas.shape[:2]
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, cw), min(y + h, ch)
    if x0 >= x1 or y0 >= y1:
        return
    src = img[y0 - y:y1 - y, x0 - x:x1 - x]
    dst = canvas[y0:y1, x0:x1]
    alpha = src[..., 3:4].astype("uint16") + 1
    inv = 256 - alpha
    dst[..., :3] = (src[..., :3].astype("uint16") * alpha + dst[..., :3].astype("uint16") * inv) >> 8
    dst[..., 3] = 255


def render_sab_background(cat: ClientCatalog, battle_map, background=(12, 11, 8, 255)) -> Image.Image:
    """Render a 20x20 battle map (SAB) into one isometric image.

    Each SAB cell packs the ground tile id in its high byte; the low byte is a
    flag byte (verified against battle00.sab: high bytes 100..120 are the grass
    and dirt tiles used by the island maps).
    """
    import numpy as np

    placements: list[tuple[int, np.ndarray, int, int]] = []
    for s in range(battle_map.height):
        for e in range(battle_map.width):
            value = battle_map.tiles[s * battle_map.width + e]
            tile_id = value >> 8
            if tile_id <= 99:
                continue
            tile = cat.tile(tile_id)
            if tile is None:
                continue
            img, ox, oy = tile
            x = (e + s) * config.HALF_W + ox
            y = (s - e) * config.HALF_H + oy
            placements.append((s - e, img, x, y))
    if not placements:
        canvas = np.zeros((8, 8, 4), dtype=np.uint8)
        return Image.fromarray(canvas, "RGBA")
    min_x = min(p[2] for p in placements)
    min_y = min(p[3] for p in placements)
    max_x = max(p[2] + p[1].shape[1] for p in placements)
    max_y = max(p[3] + p[1].shape[0] for p in placements)
    canvas = np.zeros((max_y - min_y, max_x - min_x, 4), dtype=np.uint8)
    canvas[..., :] = background
    placements.sort(key=lambda p: p[0])
    for _depth, img, x, y in placements:
        _composite(canvas, img, x - min_x, y - min_y)
    return Image.fromarray(canvas, "RGBA")


def render_map_region(
    cat: ClientCatalog,
    data: MapData,
    cx: int,
    cy: int,
    cw: int,
    ch: int,
    scale: int = 1,
    background: tuple[int, int, int, int] = (16, 24, 20, 255),
    include_objects: bool = True,
) -> Image.Image:
    """Render a rectangular slice of map cells in isometric projection."""
    import numpy as np

    cx = max(0, min(cx, data.width - 1))
    cy = max(0, min(cy, data.height - 1))
    cw = max(1, min(cw, data.width - cx))
    ch = max(1, min(ch, data.height - cy))

    placements: list[tuple[int, int, int, int, np.ndarray]] = []
    layers = [(0, data.ground)]
    if include_objects:
        layers.append((1, data.objects))
    for s in range(cy, cy + ch):
        row = s * data.width
        for e in range(cx, cx + cw):
            cell = row + e
            for layer, layer_data in layers:
                map_id = layer_data[cell]
                if not map_id or map_id <= 99:
                    continue
                tile = cat.tile(map_id)
                if tile is None:
                    continue
                img, ox, oy = tile
                x = (e + s) * config.HALF_W + ox
                y = (s - e) * config.HALF_H + oy
                placements.append((s - e, layer, x, y, img))

    if not placements:
        canvas = np.zeros((16, 16, 4), dtype=np.uint8)
        canvas[..., :] = background
        return Image.fromarray(canvas, "RGBA")

    min_x = min(p[2] for p in placements)
    min_y = min(p[3] for p in placements)
    max_x = max(p[2] + p[4].shape[1] for p in placements)
    max_y = max(p[3] + p[4].shape[0] for p in placements)

    width, height = max_x - min_x, max_y - min_y
    canvas = np.zeros((height, width, 4), dtype=np.uint8)
    canvas[..., :] = background
    placements.sort(key=lambda p: (p[0], p[1]))
    for _depth, _layer, x, y, img in placements:
        _composite(canvas, img, x - min_x, y - min_y)

    out = Image.fromarray(canvas, "RGBA")
    if scale != 1:
        out = out.resize((out.width * scale, out.height * scale), Image.NEAREST)
    return out


def render_map_thumbnail(cat: ClientCatalog, data: MapData, max_width: int = 240) -> Image.Image:
    """A readable crop around the map centre, scaled down for lists."""
    cw = min(data.width, 44)
    ch = min(data.height, 34)
    cx = max(0, (data.width - cw) // 2)
    cy = max(0, (data.height - ch) // 2)
    img = render_map_region(cat, data, cx, cy, cw, ch, scale=1)
    if img.width > max_width:
        ratio = max_width / img.width
        img = img.resize((int(img.width * ratio), int(img.height * ratio)), Image.LANCZOS)
    return img


def render_action_strip(
    cat: ClientCatalog,
    action: SpriteAction,
    scale: int = 2,
    background: tuple[int, int, int, int] | None = None,
) -> Image.Image:
    import numpy as np

    frames: list[np.ndarray] = []
    for image_id in action.frames:
        if image_id == 0xFFFFFFFF:  # "no frame" sentinel used by some animations
            continue
        if not 0 <= image_id < len(cat.adrn):
            continue
        frames.append(cat.rgba(image_id))
    if not frames:
        canvas = np.zeros((8, 8, 4), dtype=np.uint8)
        return Image.fromarray(canvas, "RGBA")

    pad = 4
    gap = 2
    max_h = max(f.shape[0] for f in frames)
    width = sum(f.shape[1] for f in frames) + gap * (len(frames) - 1) + pad * 2
    height = max_h + pad * 2
    canvas = np.zeros((height, width, 4), dtype=np.uint8)
    if background is not None:
        canvas[..., :] = background
    x = pad
    for img in frames:
        # bottom-align frames so the character's feet stay on one line
        y = pad + (max_h - img.shape[0])
        _composite(canvas, img, x, y)
        x += img.shape[1] + gap

    out = Image.fromarray(canvas, "RGBA")
    if scale != 1:
        out = out.resize((out.width * scale, out.height * scale), Image.NEAREST)
    return out


def render_anim_strip(
    cat: ClientCatalog,
    anim_id: int,
    direction: int = 0,
    action: int = 0,
    scale: int = 2,
) -> Image.Image | None:
    act = cat.sprite.find(anim_id, direction, action)
    if act is None:
        return None
    return render_action_strip(cat, act, scale=scale)
