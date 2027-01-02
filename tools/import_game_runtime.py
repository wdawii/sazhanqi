"""Import the game's runtime content into the SQLite game-content database.

After the static/asset export has produced clean-game/web, this moves maps,
layers, NPCs, skills, animations, graphics, world/town/weapon-shop payloads into
the database and removes those content files from web/.  Only runtime code and
media files remain on disk, and every remaining file is registered in the
database's ``runtime_assets`` manifest.  The clean server then serves content
exclusively from the DB.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SCHEMA = """
CREATE TABLE IF NOT EXISTS runtime_maps (
    map_id INTEGER PRIMARY KEY, payload_json TEXT NOT NULL, layers_blob BLOB NOT NULL,
    battle_theme TEXT
);
CREATE TABLE IF NOT EXISTS runtime_npcs (
    map_id INTEGER, e INTEGER, s INTEGER, payload_json TEXT NOT NULL,
    PRIMARY KEY (map_id, e, s)
);
CREATE TABLE IF NOT EXISTS runtime_skills (
    level INTEGER PRIMARY KEY, payload_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS runtime_animations (
    anim_id INTEGER, direction INTEGER, action INTEGER, payload_json TEXT NOT NULL,
    PRIMARY KEY (anim_id, direction, action)
);
CREATE TABLE IF NOT EXISTS runtime_graphics (
    graphic_id INTEGER PRIMARY KEY, payload_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS runtime_townspawns (
    map_id INTEGER PRIMARY KEY, payload_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS runtime_blobs (
    name TEXT PRIMARY KEY, json_text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS runtime_assets (
    path TEXT PRIMARY KEY, size INTEGER NOT NULL, sha256 TEXT NOT NULL, kind TEXT NOT NULL
);
"""

CONTENT_DIRS = (
    "api/play/map", "api/play/layers", "api/play/npc", "api/play/skills",
    "api/play/anim", "api/play/graphic", "api/play/townspawn",
    "api/play/items", "api/play/test-encounter", "api/play/encounter",
)
CONTENT_FILES = (
    "api/play/world", "api/play/towns", "api/play/weapon-shop.json",
)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            block = f.read(4 * 1024 * 1024)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def _register_assets(con: sqlite3.Connection, web_root: Path) -> int:
    """Record every remaining page/media file in the runtime manifest."""
    con.execute("DELETE FROM runtime_assets")
    assets = 0
    for f in sorted(web_root.rglob("*")):
        if not f.is_file():
            continue
        rel = f.relative_to(web_root).as_posix()
        kind = "code" if rel in ("play/index.html", "index.html") else "media"
        con.execute("INSERT INTO runtime_assets VALUES (?,?,?,?)",
                    (rel, f.stat().st_size, _sha256(f), kind))
        assets += 1
    return assets


def import_runtime(db_path: Path, web_root: Path) -> dict:
    con = sqlite3.connect(db_path)
    con.executescript(SCHEMA)
    for table in ("runtime_maps", "runtime_npcs", "runtime_skills",
                  "runtime_animations", "runtime_graphics", "runtime_townspawns",
                  "runtime_blobs", "runtime_assets"):
        con.execute(f"DELETE FROM {table}")

    maps = 0
    for map_file in sorted((web_root / "api" / "play" / "map").glob("*.json")):
        map_id = int(map_file.stem)
        payload = map_file.read_text(encoding="utf-8")
        layers = web_root / "api" / "play" / "layers" / f"{map_id}.bin"
        if not layers.is_file():
            raise RuntimeError(f"missing map layers for {map_id}")
        data = json.loads(payload)
        con.execute("INSERT INTO runtime_maps VALUES (?,?,?,?)",
                    (map_id, payload, layers.read_bytes(), data.get("battle_theme") or "grass"))
        maps += 1

    npcs = 0
    for f in (web_root / "api" / "play" / "npc").rglob("*"):
        if not f.is_file():
            continue
        rel = f.relative_to(web_root / "api" / "play" / "npc")
        if len(rel.parts) != 3:
            continue
        map_id, e, s = (int(x) for x in rel.parts)
        con.execute("INSERT INTO runtime_npcs VALUES (?,?,?,?)",
                    (map_id, e, s, f.read_text(encoding="utf-8")))
        npcs += 1

    skills = 0
    for f in (web_root / "api" / "play" / "skills").glob("*.json"):
        con.execute("INSERT INTO runtime_skills VALUES (?,?)",
                    (int(f.stem), f.read_text(encoding="utf-8")))
        skills += 1

    anims = 0
    for d in (web_root / "api" / "play" / "anim").iterdir():
        if not d.is_dir() or not d.name.isdigit():
            continue
        anim_id = int(d.name)
        for df in d.iterdir():
            if not df.is_dir() or not df.name.isdigit():
                continue
            direction = int(df.name)
            for af in df.glob("*.json"):
                if af.stem.isdigit():
                    con.execute("INSERT INTO runtime_animations VALUES (?,?,?,?)",
                                (anim_id, direction, int(af.stem), af.read_text(encoding="utf-8")))
                    anims += 1

    graphics = 0
    for f in (web_root / "api" / "play" / "graphic").iterdir():
        if f.is_file() and f.name.isdigit():
            con.execute("INSERT INTO runtime_graphics VALUES (?,?)",
                        (int(f.name), f.read_text(encoding="utf-8")))
            graphics += 1

    townspawns = 0
    for f in (web_root / "api" / "play" / "townspawn").iterdir():
        if f.is_file() and f.name.isdigit():
            con.execute("INSERT INTO runtime_townspawns VALUES (?,?)",
                        (int(f.name), f.read_text(encoding="utf-8")))
            townspawns += 1

    blobs = 0
    for name, rel in (("world", "api/play/world"), ("towns", "api/play/towns"),
                      ("weapon-shop", "api/play/weapon-shop.json")):
        f = web_root / rel
        if f.is_file():
            con.execute("INSERT INTO runtime_blobs VALUES (?,?)",
                        (name, f.read_text(encoding="utf-8")))
            blobs += 1
    # Per-cell battle biome lookup generated from the original client art.
    # The clean runtime has no client archives, so the build records the
    # classification alongside the imported map layers.
    tile_themes = ROOT / "tools" / "data" / "tile_themes.json"
    if tile_themes.is_file():
        con.execute("INSERT INTO runtime_blobs VALUES (?,?)",
                    ("tile_themes", tile_themes.read_text(encoding="utf-8")))
        blobs += 1

    # The content is now in the DB. Remove the duplicate static files so the
    # game cannot silently fall back to them.
    for rel in CONTENT_DIRS:
        shutil.rmtree(web_root / rel, ignore_errors=True)
    for rel in CONTENT_FILES:
        try:
            (web_root / rel).unlink()
        except FileNotFoundError:
            pass

    assets = _register_assets(con, web_root)

    con.executemany("INSERT OR REPLACE INTO meta VALUES (?,?)", [
        ("runtime_content_format", "game-runtime-v1"),
        ("runtime_counts", json.dumps({
            "maps": maps, "npcs": npcs, "skills": skills, "animations": anims,
            "graphics": graphics, "townspawns": townspawns, "blobs": blobs,
            "assets": assets,
        }, ensure_ascii=False, separators=(",", ":"))),
    ])
    con.commit()
    con.close()
    return {"maps": maps, "npcs": npcs, "skills": skills, "animations": anims,
            "graphics": graphics, "townspawns": townspawns, "blobs": blobs,
            "assets": assets}


def refresh_runtime_assets(db_path: Path, web_root: Path) -> dict:
    """Refresh the file manifest after the DB-backed runtime has been assembled."""
    con = sqlite3.connect(db_path)
    try:
        row = con.execute(
            "SELECT value FROM meta WHERE key='runtime_counts'").fetchone()
        if row is None:
            raise RuntimeError("runtime content is not imported in this database")
        counts = json.loads(row[0])
        counts["assets"] = _register_assets(con, web_root)
        con.execute("INSERT OR REPLACE INTO meta VALUES ('runtime_counts',?)",
                    (json.dumps(counts, ensure_ascii=False, separators=(",", ":")),))
        con.commit()
        return counts
    finally:
        con.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", type=Path, default=ROOT / "clean-game" / "content.db")
    parser.add_argument("--web", type=Path, default=ROOT / "clean-game" / "web")
    args = parser.parse_args()
    result = import_runtime(args.db, args.web)
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
