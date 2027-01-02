"""Runtime access to the game-content database.

This module deliberately has no dependency on the original client archives or
research tables. The game runtime uses the SQLite catalog as its only content
source, so only rows in this database can become content or an encounter.

The schema is created by ``tools/build_game_content.py``.
"""
from __future__ import annotations

import json
import math
import random
import sqlite3
import struct
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

KEY_NAMES = ("hp", "attack", "defence", "agility")
GROWTH_VERSION = 1
VARIATION = {
    "normal": {"total_sigma": 0.06, "stat_sigma": 0.04, "total_min": 0.82,
               "total_max": 1.18, "stat_min": 0.80, "stat_max": 1.20},
    "rare": {"total_sigma": 0.05, "stat_sigma": 0.032, "total_min": 0.82,
             "total_max": 1.18, "stat_min": 0.80, "stat_max": 1.20},
}


@dataclass
class MonsterRow:
    id: int
    name: str
    family_id: str | None
    anim_id: int | None
    level: int
    growth: float
    hp: int
    attack: int
    defence: int
    agility: int
    size: int
    rare: int


def _unit(state: int) -> tuple[int, float]:
    state = (state * 1664525 + 1013904223) & 0xFFFFFFFF
    return state, state / 4294967296.0


def roll_pet_profile(family: dict | None, monster: MonsterRow, seed: int) -> dict:
    """Pure copy of pet_growth.roll_pet_profile for the game-content catalog."""
    if family:
        raw = (family.get("pet_growth") or {}).get(str(monster.id)) or family.get("growth") or {}
        mean = {k: float(raw.get(k, 0) or 0) for k in KEY_NAMES}
        initial = family.get("initial") or {}
        initial = {k: float(initial.get(k, 0) or 0) for k in KEY_NAMES}
        source = "family"
    else:
        base = {"hp": float(monster.hp or 0), "attack": float(monster.attack or 0) * 0.6,
                "defence": float(monster.defence or 0), "agility": float(monster.agility or 0)}
        mean = {k: v * 0.07 for k, v in base.items()}
        initial = {k: max(0, int(v * 0.62)) for k, v in base.items()}
        source = "fallback"
    seed = int(seed) & 0xFFFFFFFF
    policy = VARIATION["rare" if monster.rare else "normal"]
    state = seed

    def draw() -> float:
        nonlocal state
        state, value = _unit(state)
        return value

    z_total = 2.0 * (draw() + draw() + draw() - 1.5)
    quality = max(policy["total_min"], min(policy["total_max"], 1.0 + policy["total_sigma"] * z_total))
    raw_stats = {}
    for key in KEY_NAMES:
        z = 2.0 * (draw() + draw() + draw() - 1.5)
        factor = max(policy["stat_min"], min(policy["stat_max"], 1.0 + policy["stat_sigma"] * z))
        raw_stats[key] = mean[key] * factor
    sum_mean = sum(mean.values())
    sum_raw = sum(raw_stats.values())
    scale = quality * sum_mean / sum_raw if sum_raw > 0 else 1.0
    growth = {k: math.floor(raw_stats[k] * scale * 10000.0 + 0.5) / 10000.0 for k in KEY_NAMES}
    return {"growth": growth, "initial": initial, "growthSeed": seed,
            "growthVersion": GROWTH_VERSION, "growthSource": source}


def stats_from_growth(initial: dict, growth: dict, level: int) -> dict[str, int]:
    lv = max(1, int(level or 1))
    return {k: int(math.floor(float(initial.get(k, 0) or 0)
                              + (lv - 1) * float(growth.get(k, 0) or 0) + 0.5))
            for k in KEY_NAMES}


class GameContent:
    """Read-only SQLite facade for game monsters, items, encounters and runtime content."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        if not self.path.is_file():
            raise FileNotFoundError(self.path)
        uri = self.path.resolve().as_posix()
        self.conn = sqlite3.connect(f"file:{uri}?mode=ro", uri=True, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._lock = threading.RLock()

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> "GameContent":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def _one(self, sql: str, params: Iterable = ()) -> sqlite3.Row | None:
        with self._lock:
            return self.conn.execute(sql, tuple(params)).fetchone()

    def _all(self, sql: str, params: Iterable = ()) -> list[sqlite3.Row]:
        with self._lock:
            return list(self.conn.execute(sql, tuple(params)).fetchall())

    def meta(self, key: str, default: str | None = None) -> str | None:
        row = self._one("SELECT value FROM meta WHERE key=?", (key,))
        return row["value"] if row else default

    def game_monster_ids(self) -> set[int]:
        return {int(r["id"]) for r in self._all("SELECT id FROM monsters")}

    def game_item_ids(self) -> set[int]:
        return {int(r["id"]) for r in self._all("SELECT id FROM items")}

    def game_monster_anim_ids(self) -> set[int]:
        return {int(r["anim_id"]) for r in self._all(
            "SELECT DISTINCT anim_id FROM monsters WHERE anim_id IS NOT NULL")}

    def player_anim_ids(self) -> set[int]:
        return {int(r["anim_id"]) for r in self._all(
            "SELECT DISTINCT anim_id FROM player_poses WHERE anim_id IS NOT NULL")}

    def player_preview_ids(self) -> tuple[int, ...]:
        return tuple(int(r["preview"]) for r in self._all(
            "SELECT preview FROM player_appearances ORDER BY id"))

    def game_shop_keys(self) -> set[str]:
        return {str(r["npc_key"]) for r in self._all("SELECT npc_key FROM shop_npcs")}

    def family(self, family_id: str | None) -> dict | None:
        if family_id is None:
            return None
        row = self._one("SELECT data_json FROM families WHERE id=?", (str(family_id),))
        return json.loads(row["data_json"]) if row else None

    def monsters(self) -> list[MonsterRow]:
        return [MonsterRow(**{k: r[k] for k in MonsterRow.__dataclass_fields__})
                for r in self._all("SELECT * FROM monsters ORDER BY id")]

    def monster(self, monster_id: int) -> MonsterRow | None:
        row = self._one("SELECT * FROM monsters WHERE id=?", (int(monster_id),))
        return MonsterRow(**{k: row[k] for k in MonsterRow.__dataclass_fields__}) if row else None

    def item_payload(self, row: sqlite3.Row) -> dict:
        return {
            "id": row["id"], "name": row["name"], "description": row["description"],
            "icon": row["icon"], "price": row["price"], "attack": row["attack"],
            "defence": row["defence"], "agility": row["agility"], "type": row["type"],
            "hp": row["hp"], "mp": row["mp"], "level": row["level"],
            "baseTier": row["base_tier"], "spiritName": row["spirit_name"],
            "spiritLevel": row["spirit_level"],
            "spell": json.loads(row["spell_json"]) if row["spell_json"] else None,
            "sellable": bool(row["sellable"]),
        }

    def items(self, ids: Iterable[int]) -> list[dict]:
        ids = [int(i) for i in ids]
        if not ids:
            return []
        found = {int(r["id"]): r for r in self._all(
            "SELECT * FROM items WHERE id IN (%s)" % ",".join("?" * len(ids)), ids)}
        return [self.item_payload(found[i]) for i in ids if i in found]

    def item(self, item_id: int) -> dict | None:
        row = self._one("SELECT * FROM items WHERE id=?", (int(item_id),))
        return self.item_payload(row) if row else None

    def all_items(self) -> list[dict]:
        return [self.item_payload(row) for row in
                self._all("SELECT * FROM items ORDER BY id")]

    def blob(self, name: str) -> dict | None:
        row = self._one("SELECT json_text FROM client_payloads WHERE name=?", (name,))
        return json.loads(row["json_text"]) if row else None

    def client_summary(self) -> dict:
        counts = {}
        for table in ("families", "monsters", "player_appearances", "player_poses",
                      "equipment_types", "equipment_items", "items",
                      "material_categories", "material_items", "equipment_recipes",
                      "recipe_outputs", "shop_npcs", "shop_inventory",
                      "monster_drop_categories", "encounter_zones",
                      "encounter_zone_groups", "encounter_groups",
                      "encounter_group_members", "maps"):
            counts[table] = int(self._one(f"SELECT COUNT(*) AS n FROM {table}")[0])
        return {"format": self.meta("format"), "version": self.meta("version"),
                "counts": counts,
                "encounters": self.blob("encounter_zones") or []}

    # -- game runtime content (maps, NPCs, skills, animation data) ----------
    # These tables are part of the same SQLite file.  The clean server has no
    # static copies of these payloads to fall back to.
    def runtime_map(self, map_id: int) -> tuple[str, bytes, str] | None:
        row = self._one("SELECT payload_json,layers_blob,battle_theme FROM runtime_maps WHERE map_id=?",
                        (int(map_id),))
        return (row["payload_json"], row["layers_blob"], row["battle_theme"] or "grass") if row else None

    def battle_theme(self, map_id: int, e: int, s: int) -> str:
        """Classify the ground under (e,s) using the original-art lookup."""
        row = self._one("SELECT layers_blob,battle_theme FROM runtime_maps WHERE map_id=?",
                        (int(map_id),))
        if row is None:
            return "grass"
        fallback = row["battle_theme"] or "grass"
        blob = row["layers_blob"]
        try:
            if not blob or len(blob) < 12:
                return fallback
            w, h, layers = struct.unpack_from("<HHB", blob, 4)
            if not (0 <= int(e) < w and 0 <= int(s) < h):
                return "grass"
            if layers < 1:
                return fallback
            offset = 12 + (int(s) * w + int(e)) * 2
            if offset + 2 > len(blob):
                return fallback
            tile_id = struct.unpack_from("<H", blob, offset)[0]
            mapping = getattr(self, "_tile_themes", None)
            if mapping is None:
                mapping = json.loads(self.runtime_blob("tile_themes") or "{}")
                self._tile_themes = mapping
            return mapping.get(str(tile_id)) or fallback
        except (TypeError, ValueError, struct.error, json.JSONDecodeError):
            return fallback

    def runtime_npc(self, map_id: int, e: int, s: int) -> str | None:
        row = self._one("SELECT payload_json FROM runtime_npcs WHERE map_id=? AND e=? AND s=?",
                        (int(map_id), int(e), int(s)))
        return row["payload_json"] if row else None

    def runtime_skill(self, level: int) -> str | None:
        row = self._one("SELECT payload_json FROM runtime_skills WHERE level=?", (int(level),))
        return row["payload_json"] if row else None

    def runtime_animation(self, anim_id: int, direction: int, action: int) -> str | None:
        row = self._one("SELECT payload_json FROM runtime_animations "
                        "WHERE anim_id=? AND direction=? AND action=?",
                        (int(anim_id), int(direction), int(action)))
        return row["payload_json"] if row else None

    def runtime_graphic(self, graphic_id: int) -> str | None:
        row = self._one("SELECT payload_json FROM runtime_graphics WHERE graphic_id=?",
                        (int(graphic_id),))
        return row["payload_json"] if row else None

    def runtime_townspawn(self, map_id: int) -> str | None:
        row = self._one("SELECT payload_json FROM runtime_townspawns WHERE map_id=?",
                        (int(map_id),))
        return row["payload_json"] if row else None

    def runtime_blob(self, name: str) -> str | None:
        row = self._one("SELECT json_text FROM runtime_blobs WHERE name=?", (str(name),))
        return row["json_text"] if row else None

    def runtime_asset(self, path: str) -> bool:
        return self._one("SELECT 1 FROM runtime_assets WHERE path=?", (str(path),)) is not None

    def encounter_zones(self, map_id: int | None = None) -> list[dict]:
        sql = "SELECT * FROM encounter_zones"
        params: tuple = ()
        if map_id is not None:
            sql += " WHERE map_id=?"
            params = (int(map_id),)
        sql += " ORDER BY zorder, id"
        return [dict(r) for r in self._all(sql, params)]

    def _map_info(self, map_id: int) -> dict:
        row = self._one("SELECT * FROM maps WHERE id=?", (int(map_id),))
        return dict(row) if row else {"id": map_id, "name": "", "region": "", "island": "", "wild_count": 0}

    def _map_encounter_zone(self, map_id: int, e: int, s: int) -> sqlite3.Row | None:
        return self._one(
            "SELECT * FROM encounter_zones WHERE map_id=? AND x1<=? AND ?<=x2 "
            "AND y1<=? AND ?<=y2 AND zorder>0 ORDER BY zorder DESC, id LIMIT 1",
            (int(map_id), int(e), int(e), int(s), int(s)),
        )

    def map_has_encounter(self, map_id: int) -> bool:
        return self._one("SELECT 1 FROM encounter_zones WHERE map_id=? LIMIT 1", (int(map_id),)) is not None

    def map_wild_ids(self, map_id: int) -> set[int]:
        return {int(r["monster_id"]) for r in self._all(
            "SELECT monster_id FROM map_wild_species WHERE map_id=?", (int(map_id),))}

    def wild_species_ids(self) -> set[int]:
        return {int(r["monster_id"]) for r in self._all("SELECT DISTINCT monster_id FROM map_wild_species")}

    def map_wild_monsters(self, map_id: int) -> list[dict]:
        return [{
            "id": int(r["id"]), "name": r["name"], "anim": r["anim_id"],
            "level_min": int(r["level_min"]), "level_max": int(r["level_max"]),
        } for r in self._all(
            "SELECT m.id, m.name, m.anim_id, MIN(gm.level_min) AS level_min, "
            "MAX(gm.level_max) AS level_max FROM encounter_zones z "
            "JOIN encounter_zone_groups zg ON zg.zone_id=z.id "
            "JOIN encounter_group_members gm ON gm.group_id=zg.group_id "
            "JOIN monsters m ON m.id=gm.monster_id WHERE z.map_id=? "
            "GROUP BY m.id ORDER BY m.id",
            (int(map_id),),
        )]

    def encounter_zone(self, map_id: int, e: int, s: int) -> dict | None:
        """Highest-zorder game-content zone containing this cell."""
        zone = self._map_encounter_zone(map_id, e, s)
        return dict(zone) if zone else None

    def test_encounter(self, monster_ids: str, player_level: int = 1) -> dict | None:
        """Fixed visual-test roster, restricted to the game monsters table."""
        picked = []
        for token in str(monster_ids or "").split(",")[:6]:
            if not token.strip().isdigit():
                continue
            row = self.monster(int(token))
            if row is not None and row.anim_id:
                picked.append(row)
        if not picked:
            return None
        level = max(1, int(player_level or 1))
        enemies = []
        for monster in picked:
            fam = self.family(monster.family_id)
            profile = roll_pet_profile(fam, monster, random.getrandbits(32))
            raw = stats_from_growth(profile["initial"], profile["growth"], level)
            hp = max(5, raw["hp"])
            enemies.append({
                "id": monster.id, "name": monster.name, "anim": monster.anim_id,
                "level": level, "hp": hp, "max_hp": hp,
                "attack": max(1, raw["attack"]), "defence": max(0, raw["defence"]),
                "agility": max(1, raw["agility"]),
                "family": {"id": fam["id"], "name": fam["name"],
                           "traits": fam.get("traits", []), "talent": fam.get("talent")}
                if fam else None,
                **profile,
            })
        return {"background": 3, "zone": None, "enemies": enemies}

    def encounter_group_candidates(self, map_id: int, e: int, s: int,
                                   held_items: set[int] | None = None) -> tuple[dict | None, list[dict]]:
        """Return the containing zone and its game-content groups (before item gates)."""
        zone = self._map_encounter_zone(map_id, e, s)
        if zone is None:
            return None, []
        held = set(held_items or set())
        rows = self._all(
            "SELECT g.id, g.name, g.appear_item, g.not_appear_item, zg.weight AS zone_weight "
            "FROM encounter_zone_groups zg JOIN encounter_groups g ON g.id=zg.group_id "
            "WHERE zg.zone_id=? AND zg.weight>0 ORDER BY zg.position",
            (zone["id"],),
        )
        groups = []
        for r in rows:
            if r["appear_item"] != -1 and r["appear_item"] not in held:
                continue
            if r["not_appear_item"] != -1 and r["not_appear_item"] in held:
                continue
            groups.append(dict(r))
        return dict(zone), groups

    def roll_encounter(self, map_id: int, e: int, s: int,
                       held_items: set[int] | None = None,
                       player_level: int | None = None) -> dict | None:
        """Original zone/group flow, but every source row is the game-content DB."""
        zone, groups = self.encounter_group_candidates(map_id, e, s, held_items)
        if zone is None or not groups:
            return None
        groups = [g for g in groups if g["id"]]
        if not groups:
            return None

        def weighted(rows: list[tuple]):
            total = sum(max(0, int(row[0])) for row in rows)
            roll = random.randrange(total)
            acc = 0
            for row in rows:
                acc += max(0, int(row[0]))
                if roll < acc:
                    return row
            return rows[-1]

        group_entries = []
        for group in groups:
            members = self._all(
                "SELECT gm.slot_index, gm.monster_id, gm.weight AS slot_weight, "
                "gm.level_min, gm.level_max, gm.create_max, m.* "
                "FROM encounter_group_members gm JOIN monsters m ON m.id=gm.monster_id "
                "WHERE gm.group_id=? ORDER BY gm.slot_index",
                (group["id"],),
            )
            entries = []
            for r in members:
                monster = MonsterRow(**{k: r[k] for k in MonsterRow.__dataclass_fields__})
                entries.append((int(r["slot_weight"]), monster, r))
            if entries and sum(x[0] for x in entries) > 0:
                group_entries.append((int(group["zone_weight"]), group, entries))
        if not group_entries:
            return None
        group_weight, selected_group, entries = weighted(group_entries)
        create_cap = sum(int(e[2]["create_max"]) for e in entries)
        target = random.randint(1, min(max(1, zone["max_enemies"]), max(1, create_cap)))
        # The DB keeps one row per original group slot, including duplicates.
        same_count = {e[1].id: sum(1 for x in entries if x[1].id == e[1].id) for e in entries}
        picked: dict[int, int] = {}
        big_count = 0
        chosen = []
        attempts = 0
        while len(chosen) < target and attempts < 100:
            attempts += 1
            row = weighted([(e[0], idx) for idx, e in enumerate(entries)])
            index = row[1]
            slot_weight, monster, member = entries[index]
            if picked.get(monster.id, 0) >= int(member["create_max"]) * same_count[monster.id]:
                continue
            if monster.size == 1:
                if big_count >= 5:
                    target = max(len(chosen), target - 1)
                    continue
                big_count += 1
            picked[monster.id] = picked.get(monster.id, 0) + 1
            chosen.append(monster)
        if not chosen:
            return None
        level_mode = str(zone.get("level_mode") or "monster")
        level_range = None
        if player_level is not None:
            base = max(1, int(player_level))
            if level_mode == "player":
                level_range = (base, base)
            elif level_mode == "near_player":
                level_range = (max(1, base - 1), base + 1)
        enemies = []
        for monster in chosen:
            if level_range is not None:
                lo, hi = level_range
            else:
                member = self._one(
                    "SELECT level_min, level_max FROM encounter_group_members "
                    "WHERE group_id=? AND monster_id=? LIMIT 1",
                    (selected_group["id"], monster.id),
                )
                lo, hi = max(1, int(member["level_min"])), max(1, int(member["level_max"]))
            level = random.randint(lo, hi)
            fam = self.family(monster.family_id)
            profile = roll_pet_profile(fam, monster, random.getrandbits(32))
            raw = stats_from_growth(profile["initial"], profile["growth"], level)
            enemies.append({
                "id": monster.id, "name": monster.name, "anim": monster.anim_id,
                "level": level, "level_min": lo, "level_max": hi,
                "hp": max(5, raw["hp"]), "max_hp": max(5, raw["hp"]),
                "attack": max(1, raw["attack"]), "defence": max(0, raw["defence"]),
                "agility": max(1, raw["agility"]),
                "family": {"id": fam["id"], "name": fam["name"],
                           "traits": fam.get("traits", []), "talent": fam.get("talent")}
                if fam else None,
                **profile,
            })
        map_info = self._map_info(map_id)
        levels = [x["level_min"] for x in enemies], [x["level_max"] for x in enemies]
        return {
            "background": 3,
            "zone": {"id": zone["id"], "floor": zone["map_id"],
                     "x1": zone["x1"], "y1": zone["y1"],
                     "x2": zone["x2"], "y2": zone["y2"],
                     "zorder": zone["zorder"], "rate_min": zone["rate_min"],
                     "rate_max": zone["rate_max"], "max_enemies": zone["max_enemies"],
                     "level_min": min(levels[0]), "level_max": max(levels[1])},
            "region": {"name": map_info.get("region", ""),
                       "island": map_info.get("island", ""),
                       "wild_count": map_info.get("wild_count", 0)},
            "wildRule": {"group_id": selected_group["id"], "group_name": selected_group["name"],
                         "group_weight": group_weight, "group_candidates": len(group_entries),
                         "entrymax": target, "zone_max_enemies": zone["max_enemies"]},
            "enemies": enemies,
        }
