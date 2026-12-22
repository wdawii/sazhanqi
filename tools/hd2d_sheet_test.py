"""Sprite-sheet experiment: put 16 original frames in a 4x4 grid, ask Seedream
to repaint the whole sheet while preserving exact grid layout."""
from __future__ import annotations

import base64
import io
import json
import ssl
import sys
import urllib.request
import urllib.error
from pathlib import Path

from PIL import Image

ROOT = Path(r"D:\stoneage")
sys.path.insert(0, str(ROOT / "tools"))
from assetforge.formats.client import ClientCatalog

CELL = 256
SHEET = CELL * 4
key = (ROOT / ".ark_key.txt").read_text(encoding="utf-8-sig").strip()
model = "doubao-seedream-5-0-pro-260628"

cat = ClientCatalog()
sheet = Image.new("RGB", (SHEET, SHEET), (250, 250, 250))
cells = []
for row, anim in enumerate((100021, 100373)):
    for d in range(8):
        act = cat.sprite.find(anim, d, 3)
        fid = act.frames[0]
        rec = cat.adrn[fid]
        rgba = Image.fromarray(cat.rgba(fid), "RGBA")
        rgba = rgba.resize((rgba.width * 3, rgba.height * 3), Image.NEAREST)
        if rgba.width > CELL - 16 or rgba.height > CELL - 16:
            k = min((CELL - 16) / rgba.width, (CELL - 16) / rgba.height)
            rgba = rgba.resize((int(rgba.width * k), int(rgba.height * k)), Image.NEAREST)
        col = d % 4
        r = row * 2 + (d // 4)
        x = col * CELL + (CELL - rgba.width) // 2
        y = r * CELL + (CELL - rgba.height) // 2
        sheet.paste(rgba, (x, y), rgba)
        cells.append((anim, d, r, col))
(cat.close() if hasattr(cat, "close") else None)
sheet.save(ROOT / "research" / "hd2d" / "sheet_src.png")

buf = io.BytesIO(); sheet.save(buf, "PNG")
data_url = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
prompt = (
    "This is a 4x4 sprite sheet of 16 separate game sprites on a plain light grey background "
    "(8 directions of a blond boy hero in the first two rows, 8 directions of a red horned creature in the last two rows). "
    "Redraw this ENTIRE sprite sheet as HD-2D pixel art in the style of Octopath Traveler. "
    "CRITICAL: preserve the exact 4x4 grid layout — every sprite stays in its own cell at the same position and size, "
    "keep white background, do NOT merge cells, do NOT move, resize, add or remove any sprite. "
    "Keep each sprite's design, pose, facing direction, silhouette and colours unchanged. "
    "Crisp hard-edged pixel art, no anti-aliasing, no photorealistic toy render. No text."
)
body = {"model": model, "prompt": prompt, "image": data_url, "size": "1024x1024",
        "response_format": "b64_json", "watermark": False}
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
op = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=ctx))
for attempt in range(3):
    req = urllib.request.Request("https://ark.cn-beijing.volces.com/api/v3/images/generations",
                                 data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer " + key},
                                 method="POST")
    try:
        resp = json.loads(op.open(req, timeout=300).read())
        break
    except urllib.error.HTTPError as e:
        msg = e.read().decode("utf-8", "replace")
        if "sequential_image_generation" in msg and "sequential_image_generation" in body:
            body.pop("sequential_image_generation", None); continue
        raise SystemExit(f"API {e.code}: {msg[:800]}")
item = resp["data"][0]
if item.get("b64_json"):
    (ROOT / "research" / "hd2d" / "sheet_out.png").write_bytes(base64.b64decode(item["b64_json"]))
    print("saved sheet_out.png")
else:
    print(json.dumps(resp)[:500])
