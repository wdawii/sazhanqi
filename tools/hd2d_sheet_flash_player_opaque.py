"""Flash pet sheet, opaque light-grey background (white scales must stay opaque)."""
from __future__ import annotations

import base64, io, json, ssl, sys, urllib.request, urllib.error
from pathlib import Path
from PIL import Image

ROOT = Path(r"D:\stoneage")
sys.path.insert(0, str(ROOT / "tools"))
from assetforge.formats.client import ClientCatalog

CELL_W = CELL_H = 256
W, H = CELL_W * 4, CELL_H * 2
key = (ROOT / ".ark_key.txt").read_text(encoding="utf-8-sig").strip()
MODEL = "doubao-seedream-5-0-flash-260915"
PROMPT = (
    "This is a 4x2 sprite sheet of 8 separate pixel-art game sprites of the SAME blond-haired boy hero with a small axe, shown from "
    "8 different facing directions. Redraw the whole sheet as HD-2D pixel art in the style of Octopath Traveler: "
    "crisp hard-edged pixels, no anti-aliasing, no photorealistic toy render. CRITICAL: keep the exact 4x2 grid "
    "layout; each sprite must stay fully inside its own cell, centred, same size as its source cell (do not enlarge, "
    "do not cross cell boundaries), on a plain flat light-grey background, no cast shadows. "
    "Keep each sprite's design, pose, facing direction, silhouette and colours unchanged — the white fur collar, "
    "white belly and white claws MUST remain opaque white, and the red scales remain red. No text."
)

cat = ClientCatalog()
sheet = Image.new("RGB", (W, H), (245, 245, 245))
for d in range(8):
    act = cat.sprite.find(100021, d, 3)
    fid = act.frames[0]
    rgba = Image.fromarray(cat.rgba(fid), "RGBA")
    k = min((CELL_W - 24) / rgba.width, (CELL_H - 24) / rgba.height, 3.0)
    rgba = rgba.resize((round(rgba.width * k), round(rgba.height * k)), Image.NEAREST)
    col, row = d % 4, d // 4
    sheet.paste(rgba, (col * CELL_W + (CELL_W - rgba.width) // 2, row * CELL_H + (CELL_H - rgba.height) // 2), rgba)
cat.close()
sheet.save(ROOT / "research" / "hd2d" / "sheet_flash_player_opaque_in.png")

buf = io.BytesIO(); sheet.save(buf, "PNG")
data_url = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
body = {"model": MODEL, "prompt": PROMPT, "image": data_url, "size": "1408x704",
        "response_format": "b64_json", "background": "opaque", "output_format": "png", "watermark": False}
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
op = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=ctx))
req = urllib.request.Request("https://ark.cn-beijing.volces.com/api/v3/images/generations",
                             data=json.dumps(body).encode(),
                             headers={"Content-Type": "application/json", "Authorization": "Bearer " + key}, method="POST")
try:
    resp = json.loads(op.open(req, timeout=300).read())
except urllib.error.HTTPError as e:
    raise SystemExit(e.code + " " + e.read().decode("utf-8", "replace")[:800])
out = ROOT / "research" / "hd2d" / "sheet_flash_player_opaque_out.png"
out.write_bytes(base64.b64decode(resp["data"][0]["b64_json"]))
im = Image.open(out); print("saved", out, im.format, im.size, im.mode)
