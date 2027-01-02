"""Assemble the self-contained database-backed game runtime.

- imports maps/NPCs/skills/animations/graphics/towns into SQLite
- removes those content files from web/ and registers remaining assets
- copies the final DB and stdlib-only access module into clean-game/
- verifies the page has no static-content shim
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from import_game_runtime import import_runtime, refresh_runtime_assets  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", type=Path, default=ROOT / "assets-build" / "game-content.db")
    parser.add_argument("--clean", type=Path, default=ROOT / "clean-game")
    args = parser.parse_args()
    clean = args.clean
    web = clean / "web"
    page = web / "play" / "index.html"
    if not page.is_file():
        raise SystemExit(f"clean web export missing: {page}")
    clean.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(args.db, clean / "content.db")

    # A fresh static export contains the JSON/layers content; import it. If
    # the web tree has already been converted, refresh the file manifest so
    # page/media changes stay reflected in the DB (including its hashes).
    if (web / "api" / "play" / "map").is_dir():
        counts = import_runtime(clean / "content.db", web)
    else:
        counts = refresh_runtime_assets(clean / "content.db", web)
    # The development copy and the shipped runtime DB stay byte-identical.
    shutil.copyfile(clean / "content.db", args.db)

    html = page.read_text(encoding="utf-8")
    if "window.__STATIC__ = true" in html or "function rewrite(u)" in html:
        raise SystemExit("play/index.html still uses the static-content shim")
    shutil.copyfile(ROOT / "tools" / "assetforge" / "game_content.py",
                    clean / "game_content.py")
    web_manifest = web / "manifest.json"
    maps = []
    if web_manifest.is_file():
        maps = json.loads(web_manifest.read_text(encoding="utf-8")).get("maps", [])
    files = sum(1 for p in clean.rglob("*") if p.is_file())
    size = sum(p.stat().st_size for p in clean.rglob("*") if p.is_file())
    print(json.dumps({
        "clean": str(clean), "maps": len(maps), "files": files,
        "mb": round(size / 1048576, 1),
        "content_db_bytes": (clean / "content.db").stat().st_size,
        "runtime": counts,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
