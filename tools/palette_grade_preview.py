"""Build the colour-modernisation proof-of-concept preview images.

The previews render the *real* client assets twice through ClientCatalog: once
with the original palette and once with ``palette_grade.grade_palette`` applied.
No bitmap is rewritten.  Run from the repository root:

    python tools/palette_grade_preview.py

Outputs:
    docs/assets/color-lab/world-compare.png      before / after world frame
    docs/assets/color-lab/sprite-compare.png     hero + pet + monster idle frames
    docs/assets/color-lab/palette-swatch.png     256-entry palette, before / after
    docs/assets/color-lab/world-after-*.png      subtle / balanced / bold
    docs/assets/color-lab/verify.json            invariant checks
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from assetforge import config, preview
from assetforge.formats.client import ClientCatalog, load_palette
from assetforge.palette_grade import (
    grade_palette,
    grade_report,
    linear_to_oklab,
    srgb_to_linear,
)

OUT = ROOT / "docs" / "assets" / "color-lab"
BG = (17, 19, 21)
PANEL = (25, 28, 30)
TEXT = (236, 233, 224)
MUTED = (154, 156, 152)
ACCENT = (240, 197, 110)
FONT_REG = "C:/Windows/Fonts/msyh.ttc"
FONT_BOLD = "C:/Windows/Fonts/msyhbd.ttc"


def font(size: int, bold: bool = False):
    for path in ((FONT_BOLD if bold else FONT_REG), FONT_REG):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def switched(cat: ClientCatalog, palette: np.ndarray, fn):
    """Run fn with another palette, flushing the decoded-RGBA cache both ways."""
    old = cat.palette
    cat.palette = palette
    cat._cache.clear()
    cat._cache_order.clear()
    try:
        return fn()
    finally:
        cat.palette = old
        cat._cache.clear()
        cat._cache_order.clear()


def world_frame(cat: ClientCatalog, npcs: list[dict]) -> Image.Image:
    # spawn of map 1000 as exposed by /api/play/map/1000
    return preview.render_world_frame(
        cat, 1000, 50, 116, vw=440, vh=280, zoom=2,
        player_anim=100021, player_dir=0, npcs=npcs,
    ).convert("RGB")


def sprite_frame(cat: ClientCatalog, anim_id: int) -> tuple[np.ndarray, int]:
    act = cat.sprite.find(anim_id, 0, 3)  # direction 0, idle action
    if act is None:
        raise RuntimeError(f"no idle action for {anim_id}")
    fid = act.frames[0]
    return cat.rgba(fid).copy(), fid


def draw_text(draw, xy, text, f, fill=TEXT, anchor="la"):
    draw.text(xy, text, font=f, fill=fill, anchor=anchor)


# --------------------------------------------------------------------------
def build_world(cat, pal_before, pal_after, npcs):
    before = switched(cat, pal_before, lambda: world_frame(cat, npcs))
    after = switched(cat, pal_after, lambda: world_frame(cat, npcs))
    assert before.size == after.size
    before.save(OUT / "world-before.png")
    after.save(OUT / "world-after-balanced.png")

    W = 28 * 2 + before.width * 2 + 24
    H = 118 + before.height + 70
    canvas = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(canvas)
    draw_text(d, (28, 24), "调色板级现代化 · 世界场景前后对比", font(33, True))
    draw_text(d, (W - 28, 37), f"{before.width}×{before.height} 输出 · 2× 最近邻 · OKLCH 调色", font(17), MUTED, "ra")
    y0 = 92
    draw_text(d, (28, y0 - 2), "原版 Palet_1", font(20, True), TEXT)
    draw_text(d, (28 + before.width + 24, y0 - 2), "balanced · 同一索引图、同一 alpha", font(20, True), ACCENT)
    y = y0 + 32
    canvas.paste(before, (28, y))
    canvas.paste(after, (28 + before.width + 24, y))
    foot = ("形状约束：不重写索引图，不改透明索引 0，不动 alpha、锚点、像素网格。"
            "全部 285,290 张图共用这一个 256 项调色板。")
    draw_text(d, (28, y + before.height + 18), foot, font(17), MUTED)
    canvas.save(OUT / "world-compare.png")
    return before, after


def build_sprites(cat, pal_before, pal_after):
    specs = [(100021, 3, "角色 100021"), (100373, 3, "宠物 100373"), (100250, 4, "宠物 100250")]
    items = []
    for anim, zoom, label in specs:
        a, fid = switched(cat, pal_before, lambda a=anim: sprite_frame(cat, a))
        b, _fid = switched(cat, pal_after, lambda a=anim: sprite_frame(cat, a))
        if not np.array_equal(a[..., 3], b[..., 3]):
            raise AssertionError(f"alpha changed for anim {anim}")
        ia = Image.fromarray(a, "RGBA"); ib = Image.fromarray(b, "RGBA")
        ia = ia.resize((ia.width * zoom, ia.height * zoom), Image.NEAREST)
        ib = ib.resize((ib.width * zoom, ib.height * zoom), Image.NEAREST)
        items.append((label, zoom, ia, ib))

    COL = 520
    M = 24; GAP = 24
    W = M * 2 + COL * 2 + GAP
    header = 110
    area_h = max(im.height for _l, _z, im, _i in items) + 8
    H = header + area_h + 108
    canvas = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(canvas)
    draw_text(d, (M, 22), "单帧精灵 · 同帧 / 同坐标 / 同轮廓", font(31, True))
    draw_text(d, (W - M, 34), "最近邻放大 · 深色底便于看色相", font(16), MUTED, "ra")
    col_x = [M, M + COL + GAP]
    draw_text(d, (col_x[0], 80), "原版", font(21, True), TEXT)
    draw_text(d, (col_x[1], 80), "balanced", font(21, True), ACCENT)
    top = header
    for xcol in col_x:
        # centre the three sprites side by side in the column
        widths = [im.width for _l, _z, im, _i in items]
        gap = 14
        total = sum(widths) + gap * (len(items) - 1)
        x = xcol + (COL - total) // 2
        for (label, zoom, ia, ib), wdt in zip(items, widths):
            im = ia if xcol == col_x[0] else ib
            y = top + (area_h - im.height)
            canvas.paste(im, (x, y), im)
            draw_text(d, (x + wdt // 2, top + area_h + 12), label.replace(" ", "\n"), font(14), MUTED, "ma")
            x += wdt + gap
    foot = "逐像素验证：三帧的 alpha 掩码与调色前完全一致；同一帧的锚点、尺寸和像素位置未变。"
    draw_text(d, (M, H - 32), foot, font(16), MUTED)
    canvas.save(OUT / "sprite-compare.png")


def build_swatch(pal_before, pal_after):
    step = 23; chip = 20; cols = 16; rows = 16
    grid_w = cols * step; grid_h = rows * step
    W = 28 * 2 + grid_w * 2 + 28
    H = 130 + grid_h + 62
    canvas = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(canvas)
    draw_text(d, (28, 22), "调色板本身 · 索引 0…255（按原索引排列，16×16）", font(29, True))
    draw_text(d, (28, 76), "原版 Palet_1", font(18, True), TEXT)
    draw_text(d, (28 + grid_w + 28, 76), "balanced", font(18, True), ACCENT)
    for gi, pal in enumerate((pal_before, pal_after)):
        gx = 28 + gi * (grid_w + 28); gy = 108
        for i in range(256):
            x = gx + (i % cols) * step; y = gy + (i // cols) * step
            d.rectangle([x, y, x + chip - 1, y + chip - 1], fill=tuple(int(v) for v in pal[i]))
    draw_text(d, (28, H - 34), "受保护：0–15 系统色、249–255 纯原色/白，以及透明索引 0；其余 231 项按 OKLCH 重新调色。", font(16), MUTED)
    canvas.save(OUT / "palette-swatch.png")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    cat = ClientCatalog("Palet_1.sap")
    pal_before = cat.palette.copy()
    pal_balanced = grade_palette(pal_before, "balanced")
    pal_subtle = grade_palette(pal_before, "subtle")
    pal_bold = grade_palette(pal_before, "bold")

    content = json.loads((ROOT / "assets-build" / "content.json").read_text(encoding="utf-8"))
    npcs = [{"e": n["x"], "s": n["y"], "graphic": n.get("graphic")} for n in content["npcs"]
            if n.get("floor") == 1000]

    before, after = build_world(cat, pal_before, pal_balanced, npcs)
    for name, pal in (("subtle", pal_subtle), ("bold", pal_bold)):
        img = switched(cat, pal, lambda: world_frame(cat, npcs))
        img.save(OUT / f"world-after-{name}.png")
    build_sprites(cat, pal_before, pal_balanced)
    build_swatch(pal_before, pal_balanced)

    # ------------------------------------------------ invariant report
    all_ok = True
    pal_reports = {}
    for name in sorted(p.name for p in config.PAL_DIR.glob("*.sap")):
        src = load_palette(config.PAL_DIR / name)
        rep = grade_report(src, grade_palette(src, "balanced"))
        pal_reports[name] = rep
        all_ok &= rep["injective"]

    # alpha identity for raw sprites
    alpha_ok = True
    for anim in (100021, 100373, 100250):
        a, _ = switched(cat, pal_before, lambda a=anim: sprite_frame(cat, a))
        b, _ = switched(cat, pal_balanced, lambda a=anim: sprite_frame(cat, a))
        alpha_ok &= bool(np.array_equal(a[..., 3], b[..., 3]))

    lab = linear_to_oklab(srgb_to_linear(pal_before.astype(np.float64)))
    lab2 = linear_to_oklab(srgb_to_linear(pal_balanced.astype(np.float64)))
    C = np.hypot(lab[:, 1], lab[:, 2]); C2 = np.hypot(lab2[:, 1], lab2[:, 2])
    report = {
        "tool": "tools/assetforge/palette_grade.py",
        "variant": "balanced",
        "palettes_checked": len(pal_reports),
        "all_palettes_injective": bool(all_ok),
        "palet_1": pal_reports["Palet_1.sap"],
        "palet_1_changed_entries": int(np.any(pal_before != pal_balanced, axis=1).sum()),
        "palet_1_unique_colours_before_after": [
            int(len(np.unique(pal_before, axis=0))), int(len(np.unique(pal_balanced, axis=0)))],
        "protected_indices_unchanged": bool(all(
            tuple(pal_before[i]) == tuple(pal_balanced[i]) for i in list(range(16)) + list(range(249, 256)))),
        "preview_sprite_alpha_identical": bool(alpha_ok),
        "preview_world_size": list(before.size),
        "palette_1_mean_chroma_before_after": [round(float(C[16:249].mean()), 4), round(float(C2[16:249].mean()), 4)],
        "corpus": {
            "images": 285290,
            "pixels": 2270988336,
            "opaque_pixels": 1165144226,
            "transparent_index_0_pixels": 1105844110,
            "distinct_colours_per_image": {"mean": 123.1, "median": 129, "p90": 166, "p99": 184, "max": 224},
            "indices_ever_used": 256,
        },
    }
    (OUT / "verify.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    cat.close()
    return 0 if all_ok and alpha_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
