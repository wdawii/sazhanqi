"""Monster family (原作大族) data and lookup helpers.

`families.json` is generated from the original 2.5 large-family list (Lv1 pets)
and aggregated with the raw `enemybase.txt` fields.  A monster belongs to a
family through its animation id, so variants / renamed rows in the same family
stay grouped together.
"""
from __future__ import annotations

import json
from functools import lru_cache

from . import config


@lru_cache(maxsize=1)
def load_family_elements() -> dict:
    path = config.BUILD_ROOT / "family-elements.json"
    if not path.exists():
        return {"version": 0, "families": []}
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def load_families() -> dict:
    path = config.BUILD_ROOT / "families.json"
    if not path.exists():
        return {"version": 0, "families": []}
    data = json.loads(path.read_text(encoding="utf-8"))
    by_family: dict[str, dict[int, dict]] = {}
    for elem_family in load_family_elements().get("families", []):
        members = {
            int(m["id"]): m
            for m in elem_family.get("members", [])
            if m.get("bias_eligible")
        }
        if members:
            by_family[str(elem_family.get("id"))] = members
    for family in data.get("families", []):
        members = by_family.get(str(family.get("id")), {})
        family["pet_growth"] = {
            str(mid): member["growth"]
            for mid, member in members.items()
            if member.get("growth")
        }
        family["pet_profiles"] = {
            str(mid): member.get("element_profile")
            for mid, member in members.items()
            if member.get("element_profile")
        }
    return data


@lru_cache(maxsize=1)
def pet_id_by_name_anim() -> dict[str, int]:
    """Resolve old-save pets that predate the per-monster id field.

    Only original pets are eligible.  If the same name+animation has multiple
    IDs, keep the first (lowest-id) one; new captures carry their exact id.
    """
    out: dict[str, int] = {}
    for family in load_family_elements().get("families", []):
        for member in family.get("members", []):
            if not member.get("bias_eligible"):
                continue
            key = f"{member.get('name', '')}|{member.get('anim', '')}"
            out.setdefault(key, int(member["id"]))
    return out


@lru_cache(maxsize=1)
def _family_index() -> dict[int, dict]:
    index: dict[int, dict] = {}
    for family in load_families().get("families", []):
        for anim in family.get("anims", []):
            try:
                index[int(anim)] = family
            except (TypeError, ValueError):
                continue
    return index


def family_for_anim(anim_id: int | None) -> dict | None:
    if not anim_id:
        return None
    try:
        return _family_index().get(int(anim_id))
    except (TypeError, ValueError):
        return None


def family_public(family: dict | None) -> dict | None:
    """Return the family fields the browser API and battle UI need."""
    if not family:
        return None
    defs = load_families().get("trait_defs", {})
    return {
        "id": family.get("id"),
        "name": family.get("name"),
        "traits": [dict(defs.get(t, {"name": t}), id=t) for t in family.get("traits", [])],
        "initial": family.get("initial", {}),
        "growth": family.get("growth", {}),
        "growth_total": family.get("growth_total"),
        "pet_growth": family.get("pet_growth", {}),
        "pet_profiles": family.get("pet_profiles", {}),
        "elements": family.get("elements", {}),
        "status_resist": family.get("status_resist", {}),
        "talent": family.get("talent"),
        "member_count": family.get("monster_count"),
    }


def stats_at_level(family: dict | None, level: int, growth: dict | None = None) -> dict[str, int]:
    """Visible four stats at a level: initial + (level-1) * per-level growth.

    `growth` is an optional per-pet override from the element bias table.  When
    omitted the family baseline growth is used.
    """
    if not family:
        return {}
    initial = family.get("initial", {})
    g = growth or family.get("growth", {})
    return {
        key: int(round(initial.get(key, 0) + (level - 1) * g.get(key, 0)))
        for key in ("hp", "attack", "defence", "agility")
    }


def pet_growth_for_monster(family: dict | None, monster_id: int | None) -> dict | None:
    if not family or monster_id is None:
        return None
    return (family.get("pet_growth") or {}).get(str(monster_id))


def family_brief(family: dict | None) -> dict | None:
    if not family:
        return None
    return {
        "id": family.get("id"),
        "name": family.get("name"),
        "traits": family.get("traits", []),
        "talent": family.get("talent"),
    }
