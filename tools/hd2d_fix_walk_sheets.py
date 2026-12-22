"""Regenerate the corrupted walk (and pet dir5 idle) sheets as dedicated single-action sheets."""
from __future__ import annotations

import json, sys
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(r"D:\stoneage\tools")))
import hd2d_actions_batch as B
from assetforge.formats.client import ClientCatalog

OUT = Path(r"D:\stoneage\research\hd2d_actions")
cat = ClientCatalog()
SHEETS = []


def prompt_walk(anim, d):
    who = ("blond spiky-haired boy hero with a small axe" if anim == 100021 else
           "red horned dragon creature with white fur collar, white belly and white claws")
    return (f"4x2 sprite sheet of the SAME {who}, facing direction {d} of 8. Reading order (left to right, top to bottom): "
            "cells 1-6 are six consecutive frames of one walk cycle (legs alternate, arms swing), cells 7-8 repeat the first two walk poses. "
            "Keep each cell's pose phase. Redraw as HD-2D pixel art like Octopath Traveler: crisp hard-edged pixels, no anti-aliasing, no toy render. "
            "CRITICAL: exact 4x2 grid, every sprite fully inside its own cell, same position, same size, same facing direction as its source cell; "
            "do not move, merge, enlarge, add or remove sprites. Plain flat light-grey background, no cast shadows. "
            "Keep the design, colours and silhouette (white parts of the creature stay opaque white). No text.")


def prompt_idle(anim, d):
    who = "red horned dragon creature with white fur collar, white belly and white claws"
    return (f"4x2 sprite sheet of the SAME {who}, facing direction {d} of 8. Reading order: 8 consecutive idle-breathing frames. "
            "Redraw as HD-2D pixel art like Octopath Traveler: crisp hard-edged pixels, no anti-aliasing, no toy render. "
            "CRITICAL: exact 4x2 grid, every sprite fully inside its own cell, same position, same size, same facing direction as its source cell; "
            "do not move, merge, enlarge, add or remove sprites. Plain flat light-grey background, no cast shadows. "
            "Keep the design, colours and silhouette (white parts stay opaque white). No text.")


def build_walk(anim, d):
    act = cat.sprite.find(anim, d, 4)
    sheet = Image.new("RGB", (4 * B.CELL, 2 * B.CELL), (240, 240, 240))
    for i, fi in enumerate([0, 1, 2, 3, 4, 5, 0, 1]):
        rgba = Image.fromarray(cat.rgba(act.frames[fi]), "RGBA")
        k = min((B.CELL - 22) / rgba.width, (B.CELL - 22) / rgba.height, 3.0)
        rgba = rgba.resize((round(rgba.width * k), round(rgba.height * k)), Image.NEAREST)
        c, r = i % 4, i // 4
        sheet.paste(rgba, (c * B.CELL + (B.CELL - rgba.width) // 2, r * B.CELL + (B.CELL - rgba.height) // 2), rgba)
    return sheet


def build_idle(anim, d):
    act = cat.sprite.find(anim, d, 3)
    sheet = Image.new("RGB", (4 * B.CELL, 2 * B.CELL), (240, 240, 240))
    for i, fi in enumerate(range(8)):
        rgba = Image.fromarray(cat.rgba(act.frames[fi]), "RGBA")
        k = min((B.CELL - 22) / rgba.width, (B.CELL - 22) / rgba.height, 3.0)
        rgba = rgba.resize((round(rgba.width * k), round(rgba.height * k)), Image.NEAREST)
        c, r = i % 4, i // 4
        sheet.paste(rgba, (c * B.CELL + (B.CELL - rgba.width) // 2, r * B.CELL + (B.CELL - rgba.height) // 2), rgba)
    return sheet


jobs = [("W", 100021, 0), ("W", 100021, 4), ("W", 100021, 2), ("W", 100021, 6), ("W", 100373, 5), ("I", 100373, 5)]
for kind, anim, d in jobs:
    dst = OUT / f"{anim}_{d}_{kind}.png"
    if dst.exists():
        print("skip", dst.name); continue
    sheet = build_walk(anim, d) if kind == "W" else build_idle(anim, d)
    p = prompt_walk(anim, d) if kind == "W" else prompt_idle(anim, d)
    print("call", anim, d, kind, flush=True)
    ok = B.call(sheet, p, 4, 2, dst)
    print("  ", "ok" if ok else "FAILED", flush=True)
cat.close()
print("done")
