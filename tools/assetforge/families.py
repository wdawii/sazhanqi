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


_ELEMENT_KEYS = ("earth", "water", "fire", "wind")
_ELEMENT_LABEL = {"earth": "地", "water": "水", "fire": "火", "wind": "风"}


def _parse_element_profile(profile) -> dict[str, float]:
    out = {k: 0.0 for k in _ELEMENT_KEYS}
    if isinstance(profile, str):
        import re
        for part in re.split(r"[\/、,，\s]+", profile):
            m = re.match(r"^([地水火风])\s*(\d+(?:\.\d+)?)$", part)
            if m:
                key = {"地": "earth", "水": "water", "火": "fire", "风": "wind"}[m.group(1)]
                out[key] = float(m.group(2))
    elif isinstance(profile, dict):
        for k in _ELEMENT_KEYS:
            try:
                out[k] = float(profile.get(k, 0) or 0)
            except (TypeError, ValueError):
                out[k] = 0.0
    return out


def _elements10(profile) -> dict[str, int]:
    """Normalize any source profile to ten integer points, sum exactly 10."""
    vals = _parse_element_profile(profile)
    total = sum(vals.values())
    if total <= 0:
        return {"earth": 10, "water": 0, "fire": 0, "wind": 0}
    raw = {k: vals[k] * 10.0 / total for k in _ELEMENT_KEYS}
    out = {k: int(raw[k]) for k in _ELEMENT_KEYS}
    left = 10 - sum(out.values())
    for k in sorted(_ELEMENT_KEYS, key=lambda k: (-(raw[k] - out[k]), _ELEMENT_KEYS.index(k)))[:left]:
        out[k] += 1
    return out


def _elements10_profile(profile) -> str:
    vals = _elements10(profile)
    parts = [f"{_ELEMENT_LABEL[k]}{vals[k]}" for k in _ELEMENT_KEYS if vals[k] > 0]
    return "/".join(parts) if parts else "地10"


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
        "pet_profiles": {str(k): _elements10_profile(v) for k, v in (family.get("pet_profiles") or {}).items()},
        "elements": _elements10(family.get("elements", {})),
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
