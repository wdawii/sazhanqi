"""Export original 2.5 world-HUD bitmaps (bottom bar, task buttons, top widgets)."""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

ROOT = Path(r"D:\stoneage")
sys.path.insert(0, str(ROOT / "tools"))
from assetforge.formats.client import ClientCatalog

OUT = ROOT / "docs" / "assets" / "ui"
OUT.mkdir(parents=True, exist_ok=True)
cat = ClientCatalog()


def img(mid: int) -> Image.Image:
    idx = cat.adrn.by_map_id.get(mid)
    if idx is None:
        raise KeyError(mid)
    return Image.fromarray(cat.rgba(idx), "RGBA")


# bottom wooden strip
img(26012).save(OUT / "bar.png")
# 7 task buttons, normal + pressed
for i in range(7):
    img(26150 + i * 2).save(OUT / f"btn-{i}.png")
    img(26151 + i * 2).save(OUT / f"btn-{i}-on.png")

# top-left widget: panel 26236 + five small icons (from classic_hud.gd layout)
left = img(26236).copy()
for i, mid in enumerate((26101, 26103, 26105, 26234, 26237)):
    left.alpha_composite(img(mid), (3 + i * 33, 3))
left.save(OUT / "widget-left.png")
print("left widget", left.size)

# top-right widget: panel 26260 with clock strips + icons
right = img(26260).copy()
print("right base", right.size)
for mid, pos in ((26119, (72, 5)), (26120, (136, 5)), (26111, (4, 4)), (26113, (35, 4)),
                 (26249, (66, 4)), (26115, (106, 42))):
    ic = img(mid)
    print(" icon", mid, ic.size, "at", pos)
    if pos[0] + ic.width <= right.width+20 and pos[1] + ic.height <= right.height+20:
        # expand base canvas if needed
        if pos[0] + ic.width > right.width or pos[1] + ic.height > right.height:
            big = Image.new("RGBA", (max(right.width, pos[0] + ic.width), max(right.height, pos[1] + ic.height)), (0, 0, 0, 0))
            big.alpha_composite(right); right = big
        right.alpha_composite(ic, pos)
right.save(OUT / "widget-right.png")
print("right widget", right.size)

# 3x3 original window panel tiles -> 192x144 border image
panel = Image.new("RGBA", (64 * 3, 48 * 3), (0, 0, 0, 0))
for n in range(9):
    panel.alpha_composite(img(26001 + n), ((n % 3) * 64, (n // 3) * 48))
panel.save(OUT / "panel.png")
print("panel", panel.size)
cat.close()
