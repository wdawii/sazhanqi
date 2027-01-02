"""Build the game-content SQLite database used by the game runtime.

Only content already present in the curated game (the 28-family gallery's 140
ordinary pets, the 48 player looks, the live shop catalog, the current
equipment/material recipes, and the current first-10-tier equipment recipes)
is admitted.  The raw itemset/enemybase tables are used only as lookup sources
while building; the resulting database, not those tables, is the runtime
authority for encounters and drops.

Usage:
    python tools/build_game_content.py
    python tools/build_game_content.py --out assets-build/game-content.db
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
import time
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from assetforge.families import family_public, load_families  # noqa: E402
from assetforge.webapp import BrowserApp  # noqa: E402

EQUIP_CODES = {0, 1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 13, 15, 17, 18, 27}
TYPE_FALLBACK = {
    0: ("arm", "拳套"), 1: ("arm", "斧"), 2: ("arm", "棒"), 3: ("arm", "枪/矛"),
    4: ("arm", "弓"), 6: ("head", "头盔"), 7: ("body", "铠甲"),
    8: ("decoration", "手镯"), 9: ("decoration", "乐器"), 10: ("decoration", "项链"),
    11: ("decoration", "戒指"), 13: ("decoration", "耳环"), 15: ("decoration", "护符"),
    17: ("arm", "回旋镖"), 18: ("arm", "投掷斧"), 27: ("arm", "其他武器"),
}
SLOT_KEYS = {"武器": "arm", "头部": "head", "身体": "body", "饰品": "decoration"}
LOOK_TYPES = [
    ("male", "男角色", ["豆丁", "赛亚人", "辫子男孩", "酷哥", "熊皮男", "大个"]),
    ("female", "女角色", ["豆丁妹", "熊皮妹", "帽子妹", "短发妹", "手套女", "辣妹"]),
]
COLOR_NAMES = ["配色一", "配色二", "配色三", "配色四"]
STARTER_ITEM_IDS = {0, 2080}  # starting 小斧头一 + 药草1 in the current new-game kit

# v8.95: the 8.0 server tables replaced the original 2.5 village-outskirt
# groups with later animals that the 2.5 client cannot render.  The builder's
# normal filter drops those groups and left Samgir with no encounters.  These
# 2.5 areas and species come from
# research/opensa-web/game/src/data/encounter.json; only species already in
# this game's 140-pet content set are used.  Zone rectangles/zorder/rates stay
# those of the original encounter table.
SAMGIR_25_ZONE_GROUPS = {
    21: (1, 3, [(6001, 100)]),
    22: (1, 3, [(6001, 100)]),
    23: (2, 5, [(6002, 100)]),
    24: (1, 5, [(6005, 36), (6002, 24)]),
    25: (4, 6, [(6006, 100)]),
    26: (4, 6, [(6006, 100)]),
    27: (3, 6, [(6006, 50), (6003, 50)]),
    40: (9, 12, [(6007, 100)]),
    65: (2, 3, [(6004, 100)]),
}
# group id -> (name, [(monster_id, weight, level_min, level_max, create_max)])
SAMGIR_25_GROUPS = {
    6001: ("25_samgir_kaibi_1_3", [(113, 50, 1, 3, 2), (114, 50, 1, 3, 2)]),
    6002: ("25_samgir_kaibi_2_5", [(113, 50, 2, 5, 3), (114, 50, 2, 5, 3)]),
    6003: ("25_samgir_kaibi_3_5", [(113, 50, 3, 5, 3), (114, 50, 3, 5, 3)]),
    6004: ("25_samgir_kaibi_2_3", [(113, 50, 2, 3, 2), (114, 50, 2, 3, 2)]),
    6005: ("25_samgir_turtle_1_4", [(51, 50, 1, 4, 2), (52, 50, 1, 4, 2)]),
    6006: ("25_samgir_turtle_4_6", [(51, 50, 4, 6, 3), (52, 50, 4, 6, 3)]),
    6007: ("25_samgir_bubi_9_12", [(11, 50, 9, 11, 3), (13, 50, 10, 12, 3)]),
}

SCHEMA = """
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE families (id TEXT PRIMARY KEY, name TEXT NOT NULL, data_json TEXT NOT NULL);
CREATE TABLE monsters (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, family_id TEXT, anim_id INTEGER,
    level INTEGER, growth REAL, hp INTEGER, attack INTEGER, defence INTEGER,
    agility INTEGER, size INTEGER, pet_flag INTEGER, rare INTEGER,
    is_original INTEGER, elements_json TEXT
);
CREATE TABLE player_appearances (
    id INTEGER PRIMARY KEY, who INTEGER, color INTEGER, name TEXT, short_name TEXT,
    gender TEXT, gender_label TEXT, preview INTEGER
);
CREATE TABLE player_poses (
    appearance_id INTEGER, pose TEXT, offset INTEGER, anim_id INTEGER,
    PRIMARY KEY (appearance_id, pose)
);
CREATE TABLE equipment_types (
    type_code INTEGER, slot TEXT, name TEXT, PRIMARY KEY (type_code, slot, name)
);
CREATE TABLE equipment_items (
    item_id INTEGER PRIMARY KEY, type_code INTEGER, slot TEXT, type_name TEXT,
    base_tier INTEGER
);
CREATE TABLE material_categories (
    key TEXT PRIMARY KEY, name TEXT NOT NULL, level_count INTEGER
);
CREATE TABLE material_items (
    item_id INTEGER PRIMARY KEY, category_key TEXT NOT NULL, level INTEGER,
    name TEXT, price INTEGER, icon INTEGER, description TEXT
);
CREATE TABLE equipment_recipes (
    key TEXT PRIMARY KEY, name TEXT, type INTEGER, ingredients_json TEXT NOT NULL
);
CREATE TABLE recipe_outputs (
    recipe_key TEXT, tier INTEGER, item_id INTEGER, PRIMARY KEY (recipe_key, tier)
);
CREATE TABLE items (
    id INTEGER PRIMARY KEY, name TEXT, description TEXT, icon INTEGER, price INTEGER,
    attack INTEGER, defence INTEGER, agility INTEGER, hp INTEGER, mp INTEGER,
    type INTEGER, level INTEGER, base_tier INTEGER, spirit_name TEXT,
    spirit_level INTEGER, spell_json TEXT, sellable INTEGER
);
CREATE TABLE shop_npcs (
    npc_key TEXT PRIMARY KEY, floor INTEGER, e INTEGER, s INTEGER, name TEXT,
    enemy_file TEXT, kind TEXT, buy_rate REAL, sell_rate REAL, special_rate REAL,
    special_ranges_json TEXT
);
CREATE TABLE shop_inventory (
    npc_key TEXT, position INTEGER, item_id INTEGER, price INTEGER,
    PRIMARY KEY (npc_key, position)
);
CREATE TABLE monster_drop_categories (
    monster_id INTEGER, category_key TEXT, PRIMARY KEY (monster_id, category_key)
);
CREATE TABLE encounter_zones (
    id INTEGER PRIMARY KEY, map_id INTEGER, x1 INTEGER, y1 INTEGER, x2 INTEGER,
    y2 INTEGER, min_level INTEGER, max_level INTEGER, rate_min INTEGER,
    rate_max INTEGER, max_enemies INTEGER, zorder INTEGER
);
CREATE TABLE encounter_zone_groups (
    zone_id INTEGER, position INTEGER, group_id INTEGER, weight INTEGER,
    PRIMARY KEY (zone_id, position)
);
CREATE TABLE encounter_groups (
    id INTEGER PRIMARY KEY, name TEXT, appear_item INTEGER, not_appear_item INTEGER
);
CREATE TABLE encounter_group_members (
    group_id INTEGER, slot_index INTEGER, monster_id INTEGER, weight INTEGER,
    level_min INTEGER, level_max INTEGER, create_max INTEGER,
    PRIMARY KEY (group_id, slot_index)
);
CREATE TABLE map_wild_species (
    map_id INTEGER, monster_id INTEGER, PRIMARY KEY (map_id, monster_id)
);
CREATE TABLE maps (
    id INTEGER PRIMARY KEY, name TEXT, region TEXT, island TEXT, wild_count INTEGER
);
CREATE TABLE client_payloads (name TEXT PRIMARY KEY, json_text TEXT NOT NULL);
"""


def _catalog_types() -> dict[int, tuple[str, str]]:
    html = (ROOT / "docs" / "equipment-catalog.html").read_text(encoding="utf-8")
    m = re.search(r"const DATA = (\[.*?\]);", html, re.S)
    out = {}
    if m:
        for row in json.loads(m.group(1)):
            out[int(row["id"])] = (str(row.get("slot") or ""), str(row.get("type") or ""))
    return out


def _json(value) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def build(out_path: Path) -> dict:
    app = BrowserApp()
    family_elements = json.loads((ROOT / "assets-build" / "family-elements.json").read_text(encoding="utf-8"))
    game_members = [m for f in family_elements["families"]
                        for m in f["members"] if m.get("bias_eligible")]
    game_ids = {int(m["id"]) for m in game_members}
    family_id_by_member = {
        int(m["id"]): str(f["id"]) for f in family_elements["families"]
        for m in f["members"] if m.get("bias_eligible")
    }
    # Gallery sources are the approval boundary for monsters.
    if len(game_members) != 140 or len(game_ids) != 140:
        raise RuntimeError(f"expected 140 game gallery pets, got {len(game_members)}/{len(game_ids)}")

    # Current public shop flow, including the generated weapon merchant.
    shops = []
    shop_item_ids = set()
    seen_shop_keys = set()
    for npc in app.data.npcs:
        npc_key = f"{npc.floor}:{npc.x}:{npc.y}"
        if npc_key in seen_shop_keys:
            continue
        payload = app.play_npc(npc.floor, npc.x, npc.y)
        if not payload or payload.get("kind") != "shop":
            continue
        seen_shop_keys.add(npc_key)
        shop = payload.get("shop") or []
        shop_item_ids.update(int(x["id"]) for x in shop)
        trade = payload.get("trade") or {}
        shops.append((npc, payload, shop, trade))

    weapon_shop = app.play_weapon_shop()
    weapon_ids = {int(x["id"]) for x in weapon_shop}
    materials = json.loads((ROOT / "assets-build" / "materials.json").read_text(encoding="utf-8"))
    recipes = json.loads((ROOT / "assets-build" / "recipes.json").read_text(encoding="utf-8"))
    material_ids = {int(lv["itemId"]) for cat in materials["categories"] for lv in cat["levels"]}
    recipe_ids = {int(o["itemId"]) for r in recipes["recipes"] for o in r["outputs"]}
    game_item_ids = shop_item_ids | weapon_ids | material_ids | recipe_ids | STARTER_ITEM_IDS
    missing_items = sorted(i for i in game_item_ids if i not in app.data.items)
    if missing_items:
        raise RuntimeError(f"game item ids missing from item table: {missing_items[:20]}")

    catalog = _catalog_types()
    equipment_rows = []
    equipment_types = set()
    for item_id in sorted(game_item_ids):
        item = app.data.items[item_id]
        if item.type not in EQUIP_CODES or item_id not in (shop_item_ids | weapon_ids | recipe_ids | STARTER_ITEM_IDS):
            continue
        catalog_slot, catalog_type = catalog.get(item_id, ("", ""))
        fallback_slot, fallback_type = TYPE_FALLBACK.get(item.type, ("decoration", "其他装备"))
        slot = SLOT_KEYS.get(catalog_slot, fallback_slot)
        type_name = catalog_type or fallback_type
        equipment_rows.append((item_id, item.type, slot, type_name, item.base_tier))
        equipment_types.add((item.type, slot, type_name))

    # Player appearances and the five visible weapon-pose animations per look.
    appearances = []
    poses = []
    who = index = 0
    for gender, gender_label, styles in LOOK_TYPES:
        for style in styles:
            for color in range(4):
                base = 100000 + who * 20 + color * 5
                preview = 10201 + index * 1528
                appearances.append((base, who, color, f"{style}·{COLOR_NAMES[color]}", style,
                                    gender, gender_label, preview))
                for offset, pose in enumerate(("fist", "axe", "club", "spear", "bow")):
                    poses.append((base, pose, offset, base + offset))
                index += 1
            who += 1

    # Current game gallery families, with the ordinary pets inside.
    families_output = load_families()
    game_by_family = defaultdict(list)
    for member in game_members:
        game_by_family[str(family_id_by_member[int(member["id"])])].append(member)
    families_rows = []
    family_library_by_id = {}
    for family in families_output["families"]:
        fid = str(family["id"])
        members = game_by_family.get(fid, [])
        f = dict(family)
        f["pet_growth"] = {str(int(m["id"])): family.get("pet_growth", {}).get(str(int(m["id"])))
                          for m in members if family.get("pet_growth", {}).get(str(int(m["id"])))}
        f["pet_profiles"] = {str(int(m["id"])): family.get("pet_profiles", {}).get(str(int(m["id"])))
                             for m in members if family.get("pet_profiles", {}).get(str(int(m["id"])))}
        f["anims"] = sorted({int(m["anim"]) for m in members})
        f["monster_count"] = len(members)
        f.pop("original_names", None)
        families_rows.append((fid, f["name"], _json(f)))
        public = family_public(f)
        if public:
            family_library_by_id[str(fid)] = public

    # Drops owned by game-content monsters and the 14 material categories.
    game_material_names = {str(c["name"]): str(c["key"]) for c in materials["categories"]}
    raw_drops = json.loads((ROOT / "assets-build" / "monster-drops.json").read_text(encoding="utf-8"))["monsters"]
    drop_pairs = []
    drop_payload = {}
    for mid in sorted(game_ids):
        names = raw_drops.get(str(mid), [])
        keys = []
        for name in names:
            key = game_material_names.get(str(name))
            if key and key not in keys:
                keys.append(key)
                drop_pairs.append((mid, key))
        if keys:
            drop_payload[str(mid)] = [next(c["name"] for c in materials["categories"] if c["key"] == key)
                                      for key in keys]

    # Current encounter tables, reduced to the game's monsters and reachable item gates.
    raw_zones = {}
    raw_groups = {}
    raw_zone_groups = {}
    raw_members = {}
    map_species = defaultdict(set)
    for zone in app.data.encounters:
        if zone.zorder <= 0:
            continue
        zgroups = []
        for pos, (gid, gw) in enumerate(zip(zone.group_ids, zone.group_weights)):
            if gw <= 0:
                continue
            group = app.data.groups.get(gid)
            if group is None:
                continue
            game_slots = [(idx, int(mid), int(weight))
                              for idx, (mid, weight) in enumerate(zip(group.enemies, group.weights))
                              if int(mid) in game_ids]
            if not game_slots:
                continue
            appear = int(group.appear_item)
            if appear != -1 and appear not in game_item_ids:
                # No game item can provide this key: the group could never fire.
                continue
            not_appear = int(group.not_appear_item)
            if not_appear != -1 and not_appear not in game_item_ids:
                not_appear = -1
            raw_groups[gid] = (gid, group.name, appear, not_appear)
            if gid not in raw_members:
                members = []
                for idx, mid, weight in game_slots:
                    meta = app.data.enemy_wild.get(mid)
                    if meta:
                        lo, hi, cap = int(meta[0]), int(meta[1]), int(meta[2])
                    else:
                        m = app.data.monsters[mid]
                        lo = hi = max(1, int(m.level))
                        cap = 1
                    members.append((gid, idx, mid, weight, lo, hi, cap))
                raw_members[gid] = members
            raw_zone_groups.setdefault(zone.id, []).append((gid, int(gw)))
            for _idx, mid, _weight in game_slots:
                map_species[int(zone.floor)].add(mid)
            zgroups.append(gid)
        if zgroups:
            raw_zones[zone.id] = (zone.id, zone.floor, zone.x1, zone.y1, zone.x2, zone.y2,
                                  zone.min_level, zone.max_level, zone.rate_min, zone.rate_max,
                                  zone.max_enemies, zone.zorder)

    # Restore the 2.5 Samgir outskirts.  These zones had only 8.0
    # monster groups in the raw table and were therefore filtered out above.
    raw_zone_by_id = {z.id: z for z in app.data.encounters if z.floor == 100}
    for zone_id, (lo, hi, zone_groups) in SAMGIR_25_ZONE_GROUPS.items():
        if zone_id in raw_zones:
            continue
        raw = raw_zone_by_id.get(zone_id)
        if raw is None:
            raise RuntimeError(f"missing raw Samgir encounter zone {zone_id}")
        raw_zones[zone_id] = (zone_id, 100, raw.x1, raw.y1, raw.x2, raw.y2,
                              lo, hi, raw.rate_min, raw.rate_max, raw.max_enemies, raw.zorder)
        raw_zone_groups[zone_id] = list(zone_groups)
        for group_id, _weight in zone_groups:
            name, members = SAMGIR_25_GROUPS[group_id]
            raw_groups[group_id] = (group_id, name, -1, -1)
            rows = []
            for slot, (mid, weight, level_lo, level_hi, create_max) in enumerate(members):
                if mid not in game_ids:
                    raise RuntimeError(f"Samgir 2.5 encounter monster missing from game: {mid}")
                rows.append((group_id, slot, mid, weight, level_lo, level_hi, create_max))
                map_species[100].add(mid)
            raw_members[group_id] = rows

    # World map labels used by the generated encounter response.
    maps_rows = []
    for m in app._world_atlas.get("maps", []):
        mid = int(m["id"])
        maps_rows.append((mid, m.get("name", ""), m.get("region", ""),
                          m.get("island", ""), len(map_species.get(mid, set()))))

    material_payload = materials
    pet_id_by_name_anim = {}
    for member in game_members:
        pet_id_by_name_anim.setdefault(f'{member["name"]}|{member["anim"]}', int(member["id"]))
    client_payloads = {
        "family_library": _json({
            "byId": family_library_by_id,
            "byAnim": {str(int(m["anim"])): str(family_id_by_member[int(m["id"])])
                       for m in game_members},
            "petIdByNameAnim": pet_id_by_name_anim,
        }),
        "materials": _json(material_payload),
        "recipes": _json(recipes),
        "monster_drops": _json({
            "version": 1,
            "source": "game-content.db:monster_drop_categories",
            "note": "Monsters and material categories from this game-content database.",
            "monsterCount": len(drop_payload),
            "monsters": drop_payload,
        }),
        "encounter_zones": _json([{
            "id": z[0], "map_id": z[1], "x1": z[2], "y1": z[3], "x2": z[4], "y2": z[5],
            "zorder": z[11],
        } for z in sorted(raw_zones.values())]),
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(out_path.suffix + ".tmp")
    if tmp.exists():
        tmp.unlink()
    con = sqlite3.connect(tmp)
    con.executescript(SCHEMA)
    con.executemany("INSERT INTO families VALUES (?,?,?)", families_rows)
    con.executemany(
        "INSERT INTO monsters VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        [(int(m["id"]), m["name"], str(family_id_by_member[int(m["id"])]),
          int(m["anim"]), int(m["level"]), float(sum((m.get("growth") or {}).values())),
          0, 0, 0, 0, 0, int(m.get("pet_flag") or 0), int(m.get("rare") or 0),
          1 if m.get("is_original") else 0, _json(m.get("elements", {})))
         for m in game_members],
    )
    # Fill the base raw stats used only by the no-family fallback; game
    # monsters all have a family, but storing them keeps rows self-describing.
    for mid, name, fid, anim, level, growth, _hp, _atk, _def, _agi, _size, pflag, rare, orig, elems in con.execute(
            "SELECT id,name,family_id,anim_id,level,growth,hp,attack,defence,agility,size,pet_flag,rare,is_original,elements_json FROM monsters").fetchall():
        m = app.data.monsters[mid]
        con.execute("UPDATE monsters SET hp=?,attack=?,defence=?,agility=?,size=? WHERE id=?",
                    (m.hp, m.attack, m.defence, m.agility, m.size, mid))
    con.executemany("INSERT INTO player_appearances VALUES (?,?,?,?,?,?,?,?)", appearances)
    con.executemany("INSERT INTO player_poses VALUES (?,?,?,?)", poses)
    con.executemany("INSERT INTO equipment_types VALUES (?,?,?)", sorted(equipment_types))
    con.executemany("INSERT INTO equipment_items VALUES (?,?,?,?,?)", equipment_rows)
    con.executemany("INSERT INTO material_categories VALUES (?,?,?)",
                    [(c["key"], c["name"], len(c.get("levels", []))) for c in materials["categories"]])
    con.executemany("INSERT INTO material_items VALUES (?,?,?,?,?,?,?)",
                    [(int(lv["itemId"]), c["key"], int(lv["level"]), lv["itemName"],
                      int(lv.get("price", 0)), int(lv.get("icon") or 0), lv.get("description", ""))
                     for c in materials["categories"] for lv in c["levels"]])
    con.executemany("INSERT INTO equipment_recipes VALUES (?,?,?,?)",
                    [(r["key"], r["name"], int(r["type"]), _json(r["ingredients"])) for r in recipes["recipes"]])
    con.executemany("INSERT INTO recipe_outputs VALUES (?,?,?)",
                    [(r["key"], int(o["tier"]), int(o["itemId"])) for r in recipes["recipes"] for o in r["outputs"]])
    for npc, payload, shop, trade in shops:
        enemy_file = npc.enemy_file or (npc.raw or {}).get("enemy_file", "")
        npc_key = f"{npc.floor}:{npc.x}:{npc.y}"
        con.execute("INSERT OR REPLACE INTO shop_npcs VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (npc_key, npc.floor, npc.x, npc.y, payload.get("name") or npc.name,
                     enemy_file, payload.get("kind", "shop"),
                     float(trade.get("buy_rate", 1) or 0), float(trade.get("sell_rate", 0.5) or 0),
                     float(trade.get("special_rate", 0.5) or 0),
                     _json(trade.get("special_ranges", []))))
        for pos, item in enumerate(shop):
            con.execute("INSERT INTO shop_inventory VALUES (?,?,?,?)",
                        (npc_key, pos, int(item["id"]), int(item.get("price", 0))))
    for item_id in sorted(game_item_ids):
        it = app.data.items[item_id]
        con.execute("INSERT INTO items VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    (it.id, it.display_name or it.name, it.description, it.icon, it.price,
                     it.attack, it.defence, it.agility, it.hp, it.mp, it.type, it.level,
                     it.base_tier, it.spirit_name, it.spirit_level,
                     _json(app._spell_payload(it)), 1 if it.price > 0 else 0))
    con.executemany("INSERT OR IGNORE INTO monster_drop_categories VALUES (?,?)", drop_pairs)
    con.executemany("INSERT INTO encounter_zones VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", raw_zones.values())
    for zone_id, groups_for_zone in raw_zone_groups.items():
        for pos, (gid, weight) in enumerate(groups_for_zone):
            con.execute("INSERT INTO encounter_zone_groups VALUES (?,?,?,?)", (zone_id, pos, gid, weight))
    con.executemany("INSERT INTO encounter_groups VALUES (?,?,?,?)", raw_groups.values())
    for members in raw_members.values():
        con.executemany("INSERT INTO encounter_group_members VALUES (?,?,?,?,?,?,?)", members)
    con.executemany("INSERT INTO map_wild_species VALUES (?,?)",
                    sorted((map_id, mid) for map_id, ids in map_species.items() for mid in ids))
    con.executemany("INSERT INTO maps VALUES (?,?,?,?,?)", maps_rows)
    con.executemany("INSERT INTO client_payloads VALUES (?,?)", client_payloads.items())

    meta = {
        "format": "game-content-v1",
        "version": "1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "builder": "tools/build_game_content.py",
        "monster_content_scope": "current family gallery bias_eligible ordinary pets (140)",
        "monster_source": "assets-build/family-elements.json",
        "item_content_sources": "current shops + weapon shop + current equipment recipes + 14 material categories",
        "recipe_scope": "current 11 equipment recipes (1-10 tiers); no cooking recipes or raw ingredients",
        "encounter_scope": "current encount groups using only the game's monsters and reachable item gates",
        "source_raw_monsters": str(len(app.data.monsters)),
        "source_raw_items": str(len(app.data.items)),
        "source_raw_groups": str(len(app.data.groups)),
        "source_monster_rows_not_in_game": str(len(app.data.monsters) - len(game_ids)),
        "source_item_rows_not_in_game": str(len(app.data.items) - len(game_item_ids)),
        "counts": _json({
            "monsters": len(game_members), "families": len(families_rows),
            "player_appearances": len(appearances), "equipment_items": len(equipment_rows),
            "items": len(game_item_ids), "materials": len(material_ids),
            "shops": len(shops), "recipes": len(recipes["recipes"]),
            "encounter_zones": len(raw_zones), "encounter_groups": len(raw_groups),
        }),
    }
    con.executemany("INSERT INTO meta VALUES (?,?)", meta.items())
    con.commit()
    con.close()
    app.close()
    if out_path.exists():
        out_path.unlink()
    tmp.replace(out_path)
    return {
        "path": out_path, "monsters": len(game_members), "families": len(families_rows),
        "items": len(game_item_ids), "equipment_items": len(equipment_rows),
        "player_appearances": len(appearances), "materials": len(material_ids),
        "shops": len(shops), "recipes": len(recipes["recipes"]),
        "zones": len(raw_zones), "groups": len(raw_groups),
        "group_rows": sum(len(v) for v in raw_zone_groups.values()),
        "drop_monsters": len(drop_payload),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=ROOT / "assets-build" / "game-content.db")
    args = parser.parse_args()
    result = build(args.out)
    print(json.dumps({**result, "path": str(result["path"])}, ensure_ascii=False, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
