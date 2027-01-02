# assetforge

sazhanqi asset & data pipeline. It decodes the retail client's packed
256-colour art and imports the community server's GBK text tables into one
validated catalog, then serves a local browser to inspect everything.

No third-party service, no build step — only Python 3.10+ with Pillow and numpy.

## Game content database

The actual game is `clean-game/`, and `clean-game/content.db` is its only
content source. It holds maps/layers, NPCs, skills, animation definitions,
graphics, towns, items, equipment, materials, shops, recipes, drops and
encounters. Media files remain on disk but are individually registered in the
database's `runtime_assets` table. `clean-game/server.py` has no static content
fallback and does not read original client/server tables.

`assets-build/game-content.db` is the development build of the same base
content. `BrowserApp` reads it through `assetforge.game_content`. Build it with
`python tools/build_game_content.py`; the export/import pipeline then moves
runtime payloads into the DB with `tools/import_game_runtime.py` and
`tools/build_clean_game.py`. The original tables under `research/` and
`stoneage2.5/` are development/build inputs only.

## Quick start

```bash
cd tools
python -m assetforge stats          # inventory of client + server data
python -m assetforge serve          # http://127.0.0.1:8777/
python -m assetforge audit          # decode all 285,290 images + verify references
python -m assetforge export         # assets-build/content.json
```

Paths default to this workspace and can be overridden:

| Variable | Default |
|---|---|
| `SA_CLIENT_ROOT` | `../stoneage2.5` |
| `SA_SERVER_DATA` | `../research/sa25-server/stone-age-master/gmsv/data` |
| `SA_BUILD_ROOT` | `../assets-build` |

## Commands

| Command | Purpose |
|---|---|
| `stats` | print counts (images / animations / maps / monsters / items …) |
| `audit [--no-verify]` | full decode + cross-reference check, writes `assets-build/audit.json` and `P0-audit.md` |
| `serve [--port 8777]` | local asset browser (maps, monsters, animations, items, NPCs) |
| `export [--out]` | write the imported content tables as `content.json` |
| `shot map <id> --out x.png` | render a map region |
| `shot anim <id> --dir 0 --action 0 --out x.png` | render an animation strip |

## What is verified

- `real_15.bin` — 285,290 image records, 8-bit palette indices, JSS RLE.
- `adrn_15.bin` — 80-byte records; 10,158 tile/object ids (514 duplicates).
- `spr_4.bin` / `spradrn_5.bin` — 981 index records (975 unique ids), 83,841 actions.
- `map/*.DAT` — 1,008 map files, 8,354,525 cells; 7,326 distinct ground/object tiles.
- `pal/*.sap` — 16 palettes; 0..15 and 240..255 are fixed system colours.
- Server tables — 952 monsters, 12,622 items, 181 skills, 665 encounter zones,
  177 NPC spawns, 2,981 warps.

## Format notes

- **Bitmaps are stored bottom-up**: every decoded image must be flipped
  vertically (the client does this on load). Without the flip the world looks
  upside down.
- **Palette**: `Palet_*.sap` holds 224 colours in **BGR** order for indices
  16..239; 240..255 are a fixed warm ramp (skin / stone / UI). Index 168 is
  forced to black.
- **ADRN**: 80 bytes; `ex, ey` at 28/29, `hit` is a uint16 at 30 with
  `priority = hit // 100`, `hit %= 100` (0 = blocked, 2 = walkable). Map ids are
  `map_id & 0xffff`, and **the last record wins** (the client overwrites them).
- **Map ids ≤ 99 are invisible system tiles** (blocked markers): never drawn;
  `0,1,2,5,6,9,10` block the ground, `1,2,5,6,9,10` block an object cell.
- The RLE fill opcodes (`8n`/`9n`/`An`) store the **colour byte first**, then the
  length byte(s). This is the opposite order from the widely copied table and
  was the reason a naive decoder fails from the second image onwards.
- Some index records are placeholders with a negative height; they decode to a
  1×1 transparent image instead of raising.
- Animation frames carry their own `(x, y)` anchor (10-byte frame record); use
  those, not the ADRN offsets, when drawing characters.
- Server `.txt` files are mostly GBK but a few rows were edited as UTF-8, so
  tables are decoded line by line.
- `npc/*.create` blocks may use `borncenter=x,y` or `borncorner=x1,y1,x2,y2`.

## Layout

```
assetforge/
├─ config.py          paths, isometric constants, system palette
├─ formats/           adrn, real (RLE), spr, map, sab, palette, catalog
├─ server/            GBK table importers
├─ render.py          CPU renderers for map regions and animation strips
├─ audit.py           full decode + reference validation + report
├─ webapp.py          local browser (stdlib HTTP server, zero JS deps)
└─ cli.py
tests/                golden-sample unit tests
```

## Tests

```bash
cd tools
python -m unittest discover -s tests -t .
```
