# -*- coding: utf-8 -*-
"""HD-2D beautification for the four missing 100373 actions (hurt/down/capture-fail/guard).

Generates:
  action 2 (down, 9 frames): one 4x3 sheet per direction  -> 100373_{d}_D.png
  action 9 (capture fail, 13 frames): one 4x4 sheet per direction -> 100373_{d}_F.png
  action 1 (hurt, 1 frame x 8 dirs): one 4x2 sheet -> 100373_H.png
  action 10 (guard, 1 frame x 8 dirs): one 4x2 sheet -> 100373_G.png

The source images come from the already downloaded original-frame folder
docs/battle/pet-100373-badoran (anim.json + images/*.png).
"""
from __future__ import annotations

import base64, io, json, ssl, sys, time, urllib.request, urllib.error
from pathlib import Path
from PIL import Image

ROOT = Path(r"D:\stoneage")
OUT = ROOT / "research" / "hd2d_actions"
FRAMES = ROOT / "docs" / "battle" / "pet-100373-badoran"
ANIM = json.loads((FRAMES / "anim.json").read_text(encoding="utf-8"))
KEY = (ROOT / ".ark_key.txt").read_text(encoding="utf-8-sig").strip()
MODEL = "doubao-seedream-5-0-flash-260915"
CELL = 352

ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
op = urllib.request.build_opener(urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=ctx))

WHO = "red horned dragon creature with white fur collar, white belly and white claws"
STYLE = ("Redraw this sprite sheet as HD-2D pixel art in the style of Octopath Traveler: crisp hard-edged pixels, "
         "no anti-aliasing, no photorealistic toy render. ")
CRITICAL = ("CRITICAL: preserve the exact {cols}x{rows} grid layout — every sprite stays inside its own cell, "
            "same position, same size, same facing direction, same pose phase as its source cell; do not move, "
            "merge, enlarge, add or remove any sprite. Plain flat light-grey background, no cast shadows. "
            "Keep the character design, colours and silhouette (white parts of the creature stay opaque white). No text.")

# job key: (sheet filename, action, cols, rows, cell list [(dir, frame index), ...], prompt)
jobs = []

for d in range(8):
    frames = ANIM[f"{2}_{d}"]["frames"]
    assert len(frames) == 9
    cells = [(d, i) for i in range(9)]
    prompt = (f"3x3 sprite sheet of the same {WHO}, facing direction {d} of 8. "
              "Reading order (left to right, top to bottom): cells 1-9 are nine DIFFERENT consecutive frames of one "
              "knockdown animation. Cell 1 is standing and struck; cells 2-3 recoil and stagger; cells 4-6 sink toward "
              "the floor; cells 7-8 are on the ground; cell 9 lies flat on the ground. Do not repeat the same pose: "
              "redraw every source cell individually and keep its own pose phase. ") + STYLE + CRITICAL.format(cols=3, rows=3)
    jobs.append((f"100373_{d}_D.png", 2, 3, 3, cells, prompt))

for d in range(8):
    frames = ANIM[f"{9}_{d}"]["frames"]
    assert len(frames) == 13
    cells = [(d, i) for i in range(13)] + [(d, 0)] * 3
    prompt = (f"4x4 sprite sheet of the same {WHO}, facing direction {d} of 8. "
              "Reading order (left to right, top to bottom): cells 1-13 are 13 consecutive frames of a disappointed, "
              "dejected capture-failure animation — the creature sighs, its head drops and it slumps down sheepishly. "
              "The remaining 3 cells repeat the first pose. Keep each frame's phase pose. ") + STYLE + CRITICAL.format(cols=4, rows=4)
    jobs.append((f"100373_{d}_F.png", 9, 4, 4, cells, prompt))

# single-frame actions: all eight directions in one 4x2 sheet
for action, kind, words in [
    (1, "H", "being hit / flinching in pain, recoiling from an impact"),
    (10, "G", "a defensive guarding stance — crouched, ready to take a blow"),
]:
    cells = [(d, 0) for d in range(8)]
    prompt = (f"4x2 sprite sheet of the same {WHO}, showing the SAME {words} pose viewed from 8 different directions. "
              "Reading order (left to right, top to bottom): cell 1 = direction 0 South (facing camera); "
              "cell 2 = direction 1 SW; cell 3 = direction 2 West; cell 4 = direction 3 NW; "
              "cell 5 = direction 4 North (facing away); cell 6 = direction 5 NE; cell 7 = direction 6 East; "
              "cell 8 = direction 7 SE. These are eight different facings — not an animation sequence. "
              "Preserve each cell's facing and pose. ") + STYLE + CRITICAL.format(cols=4, rows=2)
    jobs.append((f"100373_{kind}.png", action, 4, 2, cells, prompt))


def paste_cell(sheet, action, d, fi, i, cols):
    f = ANIM[f"{action}_{d}"]["frames"][fi]
    rgba = Image.open(FRAMES / "images" / f"{f['image']}.png").convert("RGBA")
    k = min((CELL - 22) / rgba.width, (CELL - 22) / rgba.height, 3.0)
    rgba = rgba.resize((max(1, round(rgba.width * k)), max(1, round(rgba.height * k))), Image.NEAREST)
    col, row = i % cols, i // cols
    sheet.paste(rgba, (col * CELL + (CELL - rgba.width) // 2, row * CELL + (CELL - rgba.height) // 2), rgba)



def make_image(dst, action, cols, rows, cells, prompt):
    # every job builds its own sheet from its action + per-cell direction/frame mapping
    sheet = Image.new("RGB", (cols * CELL, rows * CELL), (240, 240, 240))
    for i, (d, fi) in enumerate(cells):
        paste_cell(sheet, action, d, fi, i, cols)
    buf = io.BytesIO(); sheet.save(buf, "PNG")
    body = {"model": MODEL, "prompt": prompt,
            "image": "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode(),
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
            print("  API error", e.code, e.read().decode("utf-8", "replace")[:200].replace("\n", " "), flush=True)
            if attempt == 3: return False
            time.sleep(2)
            continue
        except Exception as e:
            print("  net error", repr(e)[:160], flush=True)
            if attempt == 3: return False
            time.sleep(2)
            continue
    dst.write_bytes(base64.b64decode(resp["data"][0]["b64_json"]))
    return True


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    manifest_path = OUT / "manifest_extra.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    for fn, action, cols, rows, cells, prompt in jobs:
        if only and only != fn:
            continue
        dst = OUT / fn
        key = fn[:-4]
        if dst.exists() and key in manifest:
            continue
        if key not in manifest and not dst.exists():
            print("call", fn, flush=True)
            ok = make_image(dst, action, cols, rows, cells, prompt)
            if not ok:
                print("FAILED", fn, flush=True); continue
            manifest[key] = {"anim": 100373, "action": action, "kind": fn[:-4].split("_")[-1],
                             "cols": cols, "rows": rows, "cells": [list(c) for c in cells], "file": fn}
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            print("saved", fn, flush=True)
        elif dst.exists() and key not in manifest:
            manifest[key] = {"anim": 100373, "action": action, "kind": fn[:-4].split("_")[-1],
                             "cols": cols, "rows": rows, "cells": [list(c) for c in cells], "file": fn}
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    print("done", flush=True)

if __name__ == "__main__":
    main()
