"""Build the playable world atlas + regional wild-pet table.

Run from the repo root on the full dynamic checkout:

    python tools/build_world_atlas.py

Sources:
* our original 2.5 map bits, warp table, NPC scripts and encount/group tables;
* OpenSA's checked-in Chinese floor labels and curated wild-pet level ranges,
  matched strictly to our own monsters by (name, animation id).  Only metadata
  is copied; the game still renders our original 2.5 maps and units.
"""
from __future__ import annotations

import json
import sys
import time
from collections import defaultdict, deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from assetforge.webapp import BrowserApp

OPENSA = ROOT / "research" / "opensa-web" / "game" / "src" / "data"


def main() -> int:
    app = BrowserApp()
    valid = set(app.valid_maps)
    by_anim_name = {}
    by_name = defaultdict(list)
    for m in app.data.monsters.values():
        if not m.anim_id:
            continue
        by_anim_name[(m.name, m.anim_id)] = m
        by_name[m.name].append(m)

    floor_region = json.loads((OPENSA / "floor_region.json").read_text(encoding="utf-8"))
    floor_island = json.loads((OPENSA / "floor_island.json").read_text(encoding="utf-8"))
    curated = json.loads((OPENSA / "encounter.json").read_text(encoding="utf-8"))["floors"]

    # OpenSA floor-wide curated list -> our monster ids, matched by name+animation.
    wild_by_map = {}
    matched_curated = unmatched = 0
    for floor_s, entries in curated.items():
        floor = int(floor_s)
        if floor not in valid:
            continue
        got = {}
        for p in entries:
            m = by_anim_name.get((p.get("name", ""), int(p.get("gfx") or 0)))
            if m is None:
                cands = by_name.get(p.get("name", ""), [])
                m = next((x for x in cands if x.anim_id), None)
            if m is None:
                unmatched += 1
                continue
            matched_curated += 1
            lo = max(1, int(p.get("lvMin") or m.level or 1))
            hi = max(lo, int(p.get("lvMax") or lo))
            prev = got.get(m.id)
            if prev:
                prev["level_min"] = min(prev["level_min"], lo)
                prev["level_max"] = max(prev["level_max"], hi)
            else:
                got[m.id] = {"id": m.id, "name": m.name, "anim": m.anim_id,
                             "level_min": lo, "level_max": hi}
        if got:
            wild_by_map[floor] = list(got.values())

    # Fallback: correctly expanded original encount -> group table.
    local_wild = defaultdict(dict)
    for z in app.data.encounters:
        if z.floor not in valid:
            continue
        for gid in z.group_ids:
            g = app.data.groups.get(gid)
            if g is None or g.appear_item != -1 or g.not_appear_item != -1:
                continue
            for mid in g.enemies:
                m = app.data.monsters.get(mid)
                if m and m.anim_id:
                    local_wild[z.floor][m.id] = {"id": m.id, "name": m.name, "anim": m.anim_id,
                                                  "level_min": max(1, m.level), "level_max": max(1, m.level)}
    local_only = 0
    for floor, got in local_wild.items():
        if floor not in wild_by_map:
            wild_by_map[floor] = list(got.values())
            local_only += 1

    # Original warp/NPC-warp reachability from the starting town (before atlas travel).
    adj = defaultdict(set)
    for w in app.data.warps:
        if w.src_map in valid and w.dst_map in valid:
            adj[w.src_map].add(w.dst_map)
    for n in app.data.npcs:
        enemy = n.enemy_file or ""
        if enemy.startswith("npcgen_warp"):
            parts = enemy.split("|")
            if len(parts) >= 4 and parts[1].isdigit() and parts[2].isdigit() and parts[3].isdigit():
                if n.floor in valid and int(parts[1]) in valid:
                    adj[n.floor].add(int(parts[1]))
    reach = set()
    start = 1000
    if start in valid:
        q = deque([start]); reach.add(start)
        while q:
            for v in adj[q.popleft()]:
                if v not in reach:
                    reach.add(v); q.append(v)

    maps = []
    failed = []
    for mid in sorted(valid):
        try:
            md = app.map_data(mid)
            if md is None:
                failed.append(mid); continue
            region = (floor_region.get(str(mid)) or "").strip()
            island = (floor_island.get(str(mid)) or "").strip()
            if not region:
                region = island or "未分区域"
            if not island:
                island = region or "其他区域"
            name = app.MAP_NAMES.get(mid) or region or f"地图 {mid}"
            npcs = [n for n in app.data.npcs if n.floor == mid]
            sp = app.town_spawn(mid)
            travelable = bool(sp and app._play_walkable(md, sp["e"], sp["s"]))
            maps.append({
                "id": mid, "name": name, "region": region, "island": island,
                "width": md.width, "height": md.height,
                "travelable": travelable,
                "npc_count": len(npcs),
                "portal_count": sum(1 for n in npcs if not n.graphic and (n.enemy_file or "").startswith("npcgen_warp")),
                "wild": sorted(wild_by_map.get(mid), key=lambda x: (x["level_min"], x["name"], x["id"]))
                        if mid in wild_by_map else [],
                "has_encounters": mid in wild_by_map,
                "original_reachable": mid in reach,
            })
        except Exception as exc:  # noqa: BLE001
            failed.append(mid)
            print("map failed", mid, type(exc).__name__, str(exc)[:100])

    regions = defaultdict(lambda: {"maps": 0, "npcs": 0, "wild_maps": 0})
    for m in maps:
        r = regions[m["island"]]
        r["maps"] += 1
        r["npcs"] += m["npc_count"]
        if m["wild"]:
            r["wild_maps"] += 1
    data = {
        "version": 1,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "source_labels": "OpenSA community floor labels + curated encounter level ranges, matched by local 2.5 monster name+animation",
        "summary": {
            "maps": len(maps),
            "islands": len(regions),
            "npcs": sum(m["npc_count"] for m in maps),
            "portals": sum(m["portal_count"] for m in maps),
            "wild_maps": sum(1 for m in maps if m["wild"]),
            "wild_species": len({w["id"] for m in maps for w in m["wild"]}),
            "travelable_maps": sum(1 for m in maps if m["travelable"]),
            "original_reachable_maps": len(reach),
            "curated_floor_pets": matched_curated,
            "unmatched_curated_entries": unmatched,
            "local_only_wild_maps": local_only,
            "failed_maps": failed,
        },
        "regions": [{"island": k, **v} for k, v in sorted(regions.items(), key=lambda kv: (-kv[1]["maps"], kv[0]))],
        "maps": maps,
    }
    out = ROOT / "assets-build" / "world-atlas.json"
    out.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps(data["summary"], ensure_ascii=False))
    print("atlas", out, out.stat().st_size, "bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
