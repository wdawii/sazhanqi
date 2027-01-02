"""Build the clean runtime's tile-id -> battle-biome lookup.

The browser game classifies the ground under the party from the original
ADRN bitmap.  The clean runtime has no original client archives, so this
build-time helper records that classification for every ground tile used by
the 187 runtime maps.  Keep ``_biome`` in sync with
``BrowserApp.play_battle_theme``.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import struct
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / ".tools" / "upscale-deps"))


def _biome(rgba: np.ndarray) -> str:
    opaque = rgba[rgba[..., 3] > 127]
    if not len(opaque):
        return "grass"
    r, g, b = (float(x) for x in opaque[:, :3].mean(axis=0))
    bright = (r + g + b) / 3.0
    if r > g * 1.55 and r > b * 1.8 and r > 110:
        return "lava"
    if b > r + 22 and b > g * 0.98 and b > 120:
        return "water"
    if bright < 112 and abs(r - g) < 28 and abs(g - b) < 28:
        return "cave"
    if bright > 185 and max(r, g, b) - min(r, g, b) < 48:
        return "snow"
    if r > g + 8 and g > b + 10 and bright > 145:
        return "sand"
    if g > r + 8 and g > b + 8:
        return "grass"
    if bright < 142:
        return "cave"
    if r >= g and g >= b:
        return "sand"
    if g > r:
        return "grass"
    return "water"


def _ground_tile_ids(db: Path) -> set[int]:
    con = sqlite3.connect(db)
    ids: set[int] = set()
    try:
        for (blob,) in con.execute("SELECT layers_blob FROM runtime_maps"):
            if not blob or len(blob) < 12:
                continue
            w, h, layers = struct.unpack_from("<HHB", blob, 4)
            if not w or not h or not layers:
                continue
            ground = np.frombuffer(blob[12:12 + w * h * 2], dtype="<u2")
            ids.update(int(tid) for tid in np.unique(ground) if tid)
    finally:
        con.close()
    return ids


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", type=Path, default=ROOT / "clean-game" / "content.db")
    parser.add_argument("--out", type=Path, default=ROOT / "tools" / "data" / "tile_themes.json")
    args = parser.parse_args()

    from assetforge.formats.client import ClientCatalog

    cat = ClientCatalog()
    mapping: dict[str, str] = {}
    try:
        for tid in sorted(_ground_tile_ids(args.db)):
            index = cat.adrn.by_map_id.get(tid)
            if index is None:
                continue
            mapping[str(tid)] = _biome(cat.rgba(index))
    finally:
        cat.close()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(mapping, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"wrote {len(mapping)} tile themes -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
