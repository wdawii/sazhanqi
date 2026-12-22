"""Seedream 5.0 Flash sheet test: 8 directions (4x2) per sheet, transparent PNG."""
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

CELL_W, CELL_H = 256, 256
COLS, ROWS = 4, 2
W, H = CELL_W * COLS, CELL_H * ROWS
key = (ROOT / ".ark_key.txt").read_text(encoding="utf-8-sig").strip()
MODEL = "doubao-seedream-5-0-flash-260915"

PROMPT = (
    "This is a 4x2 sprite sheet of 8 separate pixel-art game sprites of the SAME character, shown from "
    "8 different facing directions (top row left→right: south, south-west, west, north-west; bottom row: "
    "north, north-east, east, south-east). Redraw the whole sheet as HD-2D pixel art in the style of "
    "Octopath Traveler: crisp hard-edged pixels, no anti-aliasing, no photorealistic toy render. "
    "CRITICAL: keep the exact 4x2 grid layout; each sprite must stay fully inside its own cell, "
    "centred, same size as its source cell (do not enlarge, do not cross cell boundaries), transparent "
    "background, no shadows. Keep each sprite's design, pose, facing direction, silhouette and colours unchanged. No text."
)

ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
op = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=ctx))


def build(anim: int) -> Image.Image:
    cat = ClientCatalog()
    sheet = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for d in range(8):
        act = cat.sprite.find(anim, d, 3)
        fid = act.frames[0]
        rgba = Image.fromarray(cat.rgba(fid), "RGBA")
        k = min((CELL_W - 24) / rgba.width, (CELL_H - 24) / rgba.height, 3.0)
        rgba = rgba.resize((round(rgba.width * k), round(rgba.height * k)), Image.NEAREST)
        col, row = d % 4, d // 4
        sheet.alpha_composite(rgba, (col * CELL_W + (CELL_W - rgba.width) // 2,
                                     row * CELL_H + (CELL_H - rgba.height) // 2))
    cat.close()
    return sheet


def call(sheet: Image.Image, name: str):
    sheet.save(ROOT / "research" / "hd2d" / name)
    buf = io.BytesIO(); sheet.save(buf, "PNG")
    data_url = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
    body = {"model": MODEL, "prompt": PROMPT, "image": data_url, "size": "1408x704",
            "response_format": "b64_json", "background": "transparent", "output_format": "png",
            "watermark": False}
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
            print("API error", e.code, msg[:600], file=sys.stderr)
            if attempt == 2:
                return None
            if "size" in msg and "1024x512" in msg:
                body["size"] = "1024x1024"; continue
            if "transparent" in msg or "background" in msg:
                body.pop("background", None); body.pop("output_format", None); continue
            return None
    item = resp["data"][0]
    if item.get("b64_json"):
        out = ROOT / "research" / "hd2d" / name.replace("_in_", "_out_")
        out.write_bytes(base64.b64decode(item["b64_json"]))
        print("saved", out)
    else:
        print(json.dumps(resp)[:400])


for anim, name in ((100021, "sheet_flash_player_in.png"), (100373, "sheet_flash_pet_in.png")):
    call(build(anim), name)
