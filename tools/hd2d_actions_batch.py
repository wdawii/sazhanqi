"""Flash sprite-sheet generation for complete action sets (idle / walk / attack).

For each (anim, dir):
  sheet A = idle frames + walk frames (4x3 grid for player = 12 cells with 2 repeat fillers,
            or 4x4 for pet = 16 cells with 2 repeat fillers)
  sheet B = attack frames (player 4x2 = 8; pet 3x3 = 9)

Outputs research/hd2d_actions/{anim}_{dir}_{A|B}.png and a manifest cells.json.
"""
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

CELL = 352
OUT = ROOT / "research" / "hd2d_actions"
KEY = (ROOT / ".ark_key.txt").read_text(encoding="utf-8-sig").strip()
MODEL = "doubao-seedream-5-0-flash-260915"

# how many frames each character needs per action (frames actually used by the demo)
NEED = {100021: {3: 4, 4: 6, 0: 8}, 100373: {3: 8, 4: 6, 0: 9}}

ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
op = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=ctx))


def build_sheet(cat: ClientCatalog, anim: int, d: int, action: int, frames: list[int], cols: int, rows: int) -> Image.Image:
    sheet = Image.new("RGB", (cols * CELL, rows * CELL), (240, 240, 240))
    for i, fi in enumerate(frames):
        act = cat.sprite.find(anim, d, action)
        fid = act.frames[fi]
        rgba = Image.fromarray(cat.rgba(fid), "RGBA")
        k = min((CELL - 22) / rgba.width, (CELL - 22) / rgba.height, 3.0)
        rgba = rgba.resize((max(1, round(rgba.width * k)), max(1, round(rgba.height * k))), Image.NEAREST)
        col, row = i % cols, i // cols
        sheet.paste(rgba, (col * CELL + (CELL - rgba.width) // 2, row * CELL + (CELL - rgba.height) // 2), rgba)
    return sheet


def prompt_for(anim: int, d: int, action: int, kind: str, cols: int, rows: int) -> str:
    who = ("blond spiky-haired boy hero with a small axe" if anim == 100021 else
           "red horned dragon creature with white fur collar, white belly and white claws")
    style = ("Redraw this sprite sheet as HD-2D pixel art in the style of Octopath Traveler: crisp hard-edged pixels, "
             "no anti-aliasing, no photorealistic toy render. ")
    critical = (f"CRITICAL: preserve the exact {cols}x{rows} grid layout — every sprite stays inside its own cell, "
                "same position, same size, same facing direction, same pose phase as its source cell; do not move, "
                "merge, enlarge, add or remove any sprite. Plain flat light-grey background, no cast shadows. "
                "Keep the character design, colours and silhouette (white parts of the creature stay opaque white). No text.")
    if kind == "AB":
        idle_n = NEED[anim][3]; walk_n = NEED[anim][4]
        desc = (f"{cols}x{rows} sprite sheet of the same {who}, facing direction {d} of 8. "
                f"Reading order (left to right, top to bottom): cells 1-{idle_n} are the {idle_n}-frame idle breathing loop; "
                f"cells {idle_n+1}-{idle_n+walk_n} are the {walk_n}-frame walk cycle; remaining cells repeat the first idle poses. ")
    else:
        atk_n = NEED[anim][0]
        desc = (f"{cols}x{rows} sprite sheet of the same {who}, facing direction {d} of 8. "
                f"Reading order: {atk_n} consecutive frames of one melee attack animation (wind-up, swing, follow-through, recovery). "
                "Keep each frame's attack phase pose. ")
    return desc + style + critical


def call(sheet: Image.Image, prompt: str, cols: int, rows: int, dst: Path):
    buf = io.BytesIO(); sheet.save(buf, "PNG")
    body = {"model": MODEL, "prompt": prompt, "image": "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode(),
            "size": f"{cols*CELL}x{rows*CELL}", "response_format": "b64_json", "background": "opaque",
            "output_format": "png", "watermark": False}
    for attempt in range(4):
        req = urllib.request.Request("https://ark.cn-beijing.volces.com/api/v3/images/generations",
                                     data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json", "Authorization": "Bearer " + KEY}, method="POST")
        try:
            resp = json.loads(op.open(req, timeout=300).read())
            break
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")
            print("  API error", e.code, msg[:300].replace("\n", " "), flush=True)
            if attempt == 3:
                return False
            continue
        except Exception as e:
            print("  net error", repr(e)[:200], flush=True)
            if attempt == 3:
                return False
            continue
    dst.write_bytes(base64.b64decode(resp["data"][0]["b64_json"]))
    return True


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None  # e.g. "player0" to test one direction
    OUT.mkdir(parents=True, exist_ok=True)
    cat = ClientCatalog()
    manifest_path = OUT / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    todo = []
    for anim in (100021, 100373):
        for d in range(8):
            if only and only != (f"player{d}" if anim == 100021 else f"pet{d}"):
                continue
            # sheet A: idle + walk
            if anim == 100021:
                cols, rows = 4, 3
                frames = list(range(4)) + [3 + i for i in range(6)] + [0, 1]
                kinds = [("i", i) for i in range(4)] + [("w", i) for i in range(6)] + [("i", 0), ("i", 1)]
            else:
                cols, rows = 4, 4
                frames = list(range(8)) + [8 + i for i in range(6)] + [0, 1]
                kinds = [("i", i) for i in range(8)] + [("w", i) for i in range(6)] + [("i", 0), ("i", 1)]
            todo.append((anim, d, "AB", cols, rows, frames, kinds))
            # sheet B: attack
            if anim == 100021:
                cols, rows = 4, 2
                frames = list(range(8)); kinds = [("a", i) for i in range(8)]
            else:
                cols, rows = 3, 3
                frames = list(range(9)); kinds = [("a", i) for i in range(9)]
            todo.append((anim, d, "B", cols, rows, frames, kinds))

    for anim, d, kind, cols, rows, frames, kinds in todo:
        dst = OUT / f"{anim}_{d}_{kind}.png"
        key = f"{anim}:{d}:{kind}"
        if dst.exists() and key in manifest:
            continue
        if kind == "AB":
            sheet = build_sheet(cat, anim, d, 3, list(range(NEED[anim][3])), cols, rows)  # placeholder not used
            # build mixed idle+walk sheet manually
            sheet = Image.new("RGB", (cols * CELL, rows * CELL), (240, 240, 240))
            for i, (actkey, fi) in enumerate(kinds):
                action = 3 if actkey == "i" else 4
                act = cat.sprite.find(anim, d, action)
                fid = act.frames[fi]
                rgba = Image.fromarray(cat.rgba(fid), "RGBA")
                k = min((CELL - 22) / rgba.width, (CELL - 22) / rgba.height, 3.0)
                rgba = rgba.resize((max(1, round(rgba.width * k)), max(1, round(rgba.height * k))), Image.NEAREST)
                col, row = i % cols, i // cols
                sheet.paste(rgba, (col * CELL + (CELL - rgba.width) // 2, row * CELL + (CELL - rgba.height) // 2), rgba)
        else:
            sheet = build_sheet(cat, anim, d, 0, frames, cols, rows)
        p = prompt_for(anim, d, 0, kind, cols, rows)
        print("call", anim, d, kind, cols, rows, flush=True)
        ok = call(sheet, p, cols, rows, dst)
        if ok:
            manifest[key] = {"anim": anim, "dir": d, "kind": kind, "cols": cols, "rows": rows,
                             "cells": [list(k) for k in kinds]}
            print("  saved", dst.name, flush=True)
        else:
            print("  FAILED", flush=True)
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    cat.close()
    print("done", flush=True)


if __name__ == "__main__":
    main()
