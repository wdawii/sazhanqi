"""Importers for the community server's GBK text tables.

The tables live in `gmsv/data/` of chenmingbiao/stone-age.  They are plain
comma separated text with a variable number of trailing empty columns, so the
importers keep the raw field list and expose the columns we have verified.
"""
from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from .. import config

_CJK = re.compile(r"[\u4e00-\u9fff]")


def decode_text(raw: bytes) -> str:
    """Decode a table file: UTF-8 if it is valid UTF-8, otherwise GBK."""
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("gbk", errors="replace")


def read_rows(path: Path) -> list[list[str]]:
    """Read a table line by line.

    The community data is mostly GBK but a few rows were later edited as UTF-8,
    so each line is decoded independently instead of picking one codec for the
    whole file.
    """
    rows: list[list[str]] = []
    for raw_line in path.read_bytes().splitlines():
        if not raw_line.strip():
            continue
        try:
            line = raw_line.decode("utf-8-sig")
        except UnicodeDecodeError:
            line = raw_line.decode("gbk", errors="replace")
        if not line.strip():
            continue
        rows.append(line.split(","))
    return rows


def _int(value: str, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        try:
            return int(float(value))
        except (TypeError, ValueError):
            return default


def _float(value: str, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


@dataclass
class Monster:
    id: int
    name: str
    level: int
    growth: float
    anim_id: int | None
    hp: int
    attack: int
    defence: int
    agility: int
    drops: list[str]
    raw: list[str] = field(repr=False, default_factory=list)
    # Extra enemybase.txt fields: element affinities, status resistances and
    # pet/skill flags. They are unused by the current simple battle but are
    # needed by the monster family table and later skill/status work.
    elements: dict[str, int] = field(default_factory=dict)
    status_resist: dict[str, int] = field(default_factory=dict)
    pet_skills: list[str] = field(default_factory=list)
    rare: int = 0
    critical: int = 0
    counter: int = 0
    slot: int = 0
    pet_flag: int = 0
    size: int = 0
    limit_level: int = 0


@dataclass
class Item:
    id: int
    name: str
    description: str
    icon: int | None
    price: int
    attack: int
    defence: int
    agility: int
    type: int = 0
    hp: int = 0
    mp: int = 0
    level: int = 0
    raw: list[str] = field(repr=False, default_factory=list)
    display_name: str = ""
    base_tier: int = 0
    spirit_name: str = ""
    spirit_level: int = 0
    magic_id: int = -1
    magic_mp: int = 0


@dataclass
class Skill:
    id: int
    name: str
    description: str
    code: str
    power: int
    level: int
    raw: list[str] = field(repr=False, default_factory=list)
    magic_id: int = -1
    field_type: int = 0
    target_type: int = 0
    dead_target: bool = False
    effect_kind: str = ""
    effect_status: str = ""
    effect_duration: int = 0
    effect_chance: int = 0
    effect_power: int = 0
    effect_option: str = ""
    effect_element: str = ""


@dataclass
class Encounter:
    id: int
    floor: int
    x1: int
    y1: int
    x2: int
    y2: int
    min_level: int
    max_level: int
    enemies: list[int]
    weights: list[int]
    # v8.50: the original encount.txt columns 11-20 are *group ids* and
    # columns 21-30 are their roll weights.  groups.txt then expands each
    # group to monster ids + spawn weights.  Keep both levels explicit so
    # region wild-pet lists and battle generation can be audited.
    group_ids: list[int] = field(default_factory=list)
    group_weights: list[int] = field(default_factory=list)
    rate_min: int = 0
    rate_max: int = 0
    max_enemies: int = 1
    zorder: int = 0
    raw: list[str] = field(repr=False, default_factory=list)


@dataclass
class EncounterGroup:
    id: int
    name: str
    appear_item: int
    not_appear_item: int
    enemies: list[int]
    weights: list[int]
    raw: list[str] = field(repr=False, default_factory=list)


@dataclass
class NpcSpawn:
    source: str
    floor: int
    x: int
    y: int
    graphic: int | None
    name: str
    enemy_file: str | None
    raw: dict[str, str] = field(repr=False, default_factory=dict)


@dataclass
class Warp:
    src_map: int
    src_x: int
    src_y: int
    dst_map: int
    dst_x: int
    dst_y: int


@dataclass
class ServerData:
    monsters: dict[int, Monster]
    items: dict[int, Item]
    skills: dict[int, Skill]
    encounters: list[Encounter]
    npcs: list[NpcSpawn]
    warps: list[Warp]
    race_by_anim: dict[int, str]
    exp_table: dict[int, int]
    map_ids: set[int]
    counts: dict[str, int]
    missing: list[str]
    groups: dict[int, EncounterGroup] = field(default_factory=dict)
    enemy_wild: dict[int, tuple[int, int, int, int]] = field(default_factory=dict)

    def monster_list(self) -> list[Monster]:
        return [self.monsters[k] for k in sorted(self.monsters)]

    def item_list(self) -> list[Item]:
        return [self.items[k] for k in sorted(self.items)]


def _parse_monsters(rows: list[list[str]]) -> dict[int, Monster]:
    out: dict[int, Monster] = {}
    for f in rows:
        if len(f) < 40:
            continue
        mid = _int(f[6], -1)
        if mid < 0:
            continue
        anim = None
        for col in (36, 37, 38, 39):
            # Keep Monster.anim_id restricted to animations this 2.5 client
            # archive can render. Later 8.0 variants are not part
            # of the game-content database.
            if col < len(f) and f[col].isdigit() and len(f[col]) == 6 and f[col].startswith("100"):
                anim = int(f[col])
                break

        def col(i: int) -> str:
            return f[i] if i < len(f) else ""

        out[mid] = Monster(
            id=mid,
            name=f[0].strip(),
            level=_int(f[7]),
            growth=_float(f[8]),
            anim_id=anim,
            hp=_int(f[9]),
            attack=_int(f[10]),
            defence=_int(f[11]),
            agility=_int(f[12]),
            drops=[x.strip() for x in f[1:6] if x.strip()],
            raw=f,
            elements={
                "earth": _int(col(15)),
                "water": _int(col(16)),
                "fire": _int(col(17)),
                "wind": _int(col(18)),
            },
            status_resist={
                "poison": _int(col(19)),
                "paralysis": _int(col(20)),
                "sleep": _int(col(21)),
                "stone": _int(col(22)),
                "drunk": _int(col(23)),
                "confusion": _int(col(24)),
            },
            pet_skills=[x.strip() for x in (col(25), col(26), col(27), col(28), col(29), col(30), col(31))
                        if x.strip() and x.strip() not in ("-1", "-100")],
            rare=_int(col(32)),
            critical=_int(col(33)),
            counter=_int(col(34)),
            slot=_int(col(35)),
            pet_flag=_int(col(37)),
            size=_int(col(38)),
            limit_level=_int(col(54)),
        )
    return out


# v8.46: ranged role rebalance. Bow is now the high-attack single-target
# ranged weapon; its raw attack is doubled so the top bow (66) sits above the
# top throwing axe (62), instead of being much lower as in the original table.
_BOW_ATTACK_MULTIPLIER = 2
_ATTACK_TEXT_RE = re.compile(r"(攻\s*)[+-]?\s*\d+")
_DEFENCE_TEXT_RE = re.compile(r"(防\s*)[+-]?\s*\d+")
_AGILITY_TEXT_RE = re.compile(r"(敏\s*)[+-]?\s*\d+")

# v8.47: standard crafted-weapon tiers. Each tier has one fixed standard
# value. Original shop equipment is mapped separately below; quest-only
# equipment keeps its original values. Endpoints are (attack, defence, agility).
_CRAFT_WEAPON_ENDPOINTS: dict[int, tuple[tuple[int, int, int], tuple[int, int, int]]] = {
    0: ((2, 0, 1), (50, 0, 15)),    # 拳套
    1: ((5, -2, -2), (100, -30, -30)),  # 斧
    2: ((3, 0, 0), (60, 0, 0)),     # 棒
    3: ((4, 0, -2), (80, 0, -30)),  # 枪
    4: ((3, -1, 0), (70, -20, 0)),  # 弓
    17: ((3, 0, 0), (60, 0, 0)),    # 回旋镖（与棒相同）
    18: ((3, 0, -1), (60, 0, -10)), # 投掷斧
}
_CRAFT_WEAPON_PREFIX = {
    0: "合成爪",
    1: "合成斧头",
    2: "合成棍棒",
    3: "合成枪",
    4: "合成弓箭",
    17: "合成回旋标",
    18: "合成投掷斧头",
}
_CRAFT_ARMOR_ENDPOINTS: dict[str, tuple[tuple[int, int], tuple[int, int]]] = {
    "合成兜": ((2, -1), (36, -9)),
    "合成帽": ((1, 0), (27, 0)),
    "合成铠": ((3, -2), (72, -22)),
    "合成服": ((2, 0), (50, 0)),
}
_CRAFT_ARMOR_RENAME = {
    "合成防具": "合成帽",
}

# v8.49: 10-tier hand-ring (合成手环) branch templates. The original table
# stores a min/max range for each stat; the descriptions show the midpoint.
# Each tier has three branches (unique-sign stat in the original row) and
# where two strength groups exist, the stronger midpoint group is used.
_CRAFT_BRACER_PREFIX = "合成手环"
# The original hand-ring rows are tradeoff patterns (one unique sign across
# attack/defence/agility), not literal attack/defence/agility branches.  The
# standard below uses the positive midpoint magnitude of each tier as a
# single-stat bonus, so an "attack branch" actually increases attack.
_CRAFT_BRACER_VALUES: dict[int, int] = {
    1: 1,
    2: 4,
    3: 7,
    4: 11,
    5: 14,
    6: 17,
    7: 20,
    8: 24,
    9: 27,
    10: 30,
}
_CRAFT_BRACER_TEMPLATES: dict[int, tuple[tuple[int, int, int], ...]] = {
    tier: ((value, 0, 0), (0, value, 0), (0, 0, value))
    for tier, value in _CRAFT_BRACER_VALUES.items()
}


def _round_half_away(value: float) -> int:
    return math.floor(value + 0.5) if value >= 0 else math.ceil(value - 0.5)


def _tier_from_prefix(name: str, prefix: str) -> int | None:
    if not prefix or not name.startswith(prefix):
        return None
    rest = name[len(prefix):].strip()
    match = re.match(r"(\d+)", rest)
    if not match:
        return None
    tier = int(match.group(1))
    return tier if 1 <= tier <= 20 else None


def _craft_tier(item_type: int, name: str) -> int | None:
    prefix = _CRAFT_WEAPON_PREFIX.get(item_type)
    return _tier_from_prefix(name, prefix) if prefix else None


def _normalize_craft_armor_name(name: str) -> str:
    """Rename the old light-head prefix to 合成帽 without touching item ids."""
    for old, new in _CRAFT_ARMOR_RENAME.items():
        if old in name:
            name = name.replace(old, new)
    return name


def _craft_armor_stats(name: str) -> tuple[int, int, int] | None:
    """Return (attack, defence, agility) for a synthesized armor base tier."""
    for prefix, endpoints in _CRAFT_ARMOR_ENDPOINTS.items():
        tier = _tier_from_prefix(name, prefix)
        if tier is None:
            continue
        start, end = endpoints
        ratio = (tier - 1) / 19
        defence = _round_half_away(start[0] + (end[0] - start[0]) * ratio)
        agility = _round_half_away(start[1] + (end[1] - start[1]) * ratio)
        return 0, defence, agility
    return None


def _bracer_branch(attack: int, defence: int, agility: int) -> int | None:
    """Return the branch index (0/1/2) by the stat whose sign is unique."""
    values = (attack, defence, agility)
    signs = [(1 if value > 0 else -1 if value < 0 else 0) for value in values]
    for index, sign in enumerate(signs):
        if sign == 0:
            continue
        other = [signs[j] for j in range(3) if j != index]
        if all(sign != value for value in other):
            return index
    return None


def _craft_bracer_stats(name: str, attack: int, defence: int, agility: int) -> tuple[int, int, int] | None:
    """Return the standardized (attack, defence, agility) for a 合成手环."""
    tier = _tier_from_prefix(name, _CRAFT_BRACER_PREFIX)
    if tier is None or tier not in _CRAFT_BRACER_TEMPLATES:
        return None
    branch = _bracer_branch(attack, defence, agility)
    if branch is None:
        return None
    return _CRAFT_BRACER_TEMPLATES[tier][branch]


def _craft_weapon_stats(item_type: int, tier: int) -> tuple[int, int, int] | None:
    endpoints = _CRAFT_WEAPON_ENDPOINTS.get(item_type)
    if not endpoints or not 1 <= tier <= 20:
        return None
    start, end = endpoints
    ratio = (tier - 1) / 19
    return tuple(_round_half_away(start[i] + (end[i] - start[i]) * ratio) for i in range(3))


def _set_stat_text(description: str, regex: re.Pattern[str], value: int) -> str:
    def repl(match: re.Match[str]) -> str:
        sign = "+" if value > 0 else ""
        return match.group(1) + sign + str(value)
    return regex.sub(repl, description)


_CHARM_TEXT_RE = re.compile(r"\s*魅(?:力)?\s*[+-]?\s*\d+\??")


def _strip_charm_text(description: str) -> str:
    """Remove the charm text from a hand-ring description."""
    return _CHARM_TEXT_RE.sub("", description or "")


_CN_DIGITS = "零一二三四五六七八九"
_SPIRIT_EXTRACT_RE = re.compile(r"([\u4e00-\u9fff]+?)精灵(?:\(([^)]*)\))?(?:\s*Lv\s*(\d+))?")
_ELEMENT_GEAR_RE = re.compile(r"\[[地水火风]\]")
_TYPE_DISPLAY = {
    "斧头": "斧", "棍棒": "棒", "枪": "枪", "弓箭": "弓", "爪": "爪",
    "回旋标": "回旋镖", "投掷斧头": "投掷斧",
    "兜": "兜", "帽子": "帽", "铠": "铠", "服": "服",
}


def _chinese_tier(n: int) -> str:
    n = int(n)
    if n <= 0:
        return ""
    if n < 10:
        return _CN_DIGITS[n]
    if n == 10:
        return "十"
    if n < 20:
        return "十" + _CN_DIGITS[n - 10]
    if n == 20:
        return "二十"
    return str(n)


def _strip_element_suffix(name: str) -> str:
    return re.sub(r"\s*\[[^\]]+\]\s*$", "", name or "").strip()


def _extract_spirit(description: str) -> tuple[str, int]:
    match = _SPIRIT_EXTRACT_RE.search(description or "")
    if not match:
        return "", 0
    name = match.group(1)
    for suffix in ("的", "之"):
        if name.endswith(suffix):
            name = name[:-1]
            break
    name = name.strip()
    if match.group(2):
        name += "(" + match.group(2) + ")"
    return name, _int(match.group(3) or 0)


def _stat_text(attack: int, defence: int, agility: int, item_type: int) -> str:
    def one(label: str, value: int) -> str:
        sign = "+" if value > 0 else ""
        return f"{label} {sign}{value}"

    if item_type in (6, 7):
        return f"{one('防', defence)} {one('敏', agility)}"
    if item_type == 8:
        return f"{one('攻', attack)} {one('防', defence)} {one('敏', agility)}"
    return f"{one('攻', attack)} {one('防', defence)} {one('敏', agility)}"


def _display_name(name: str, base_tier: int, synthetic: bool = False) -> str:
    raw = _strip_element_suffix(name)
    if synthetic:
        base = re.sub(r"\s*\d+\s*$", "", raw).strip()
        return base + _chinese_tier(base_tier)
    match = re.match(r"^(.*?)Lv\s*\d+(.*)$", raw)
    if match:
        prefix = match.group(1).strip().replace("芙雷雅", "芙蕾雅")
        tail = re.sub(r"\s*\d+\s*$", "", match.group(2).strip()).strip()
        kind = _TYPE_DISPLAY.get(tail, tail)
        return f"{prefix}之{kind}{_chinese_tier(base_tier)}"
    base = re.sub(r"\s*\d+\s*$", "", raw).strip()
    return base + _chinese_tier(base_tier)


def _decorate_standard_item(item: Item, base_tier: int, synthetic: bool = False) -> None:
    item.base_tier = base_tier
    spirit_name, spirit_level = _extract_spirit(item.description)
    if spirit_name or not item.spirit_name:
        item.spirit_name, item.spirit_level = spirit_name, spirit_level
    item.display_name = _display_name(item.name, base_tier, synthetic=synthetic)
    item.description = _stat_text(item.attack, item.defence, item.agility, item.type)


def _synthetic_base_tier(item: Item) -> int | None:
    if item.type in _CRAFT_WEAPON_PREFIX:
        return _craft_tier(item.type, item.name)
    if item.type in (6, 7):
        for prefix in _CRAFT_ARMOR_ENDPOINTS:
            tier = _tier_from_prefix(item.name, prefix)
            if tier is not None:
                return tier
        return None
    if item.type == 8:
        return _tier_from_prefix(item.name, _CRAFT_BRACER_PREFIX)
    return None


# Low-tier original hand rings sold in the demo shops.  Their original price
# groups mirror the synthesized hand-ring tiers; colour identifies the branch.
_ORIGINAL_BRACER_SERIES = (("双重", 1), ("皮的手环", 1), ("玉", 2), ("石", 2), ("牙", 3))


def _original_bracer_tier(name: str) -> int | None:
    for marker, tier in _ORIGINAL_BRACER_SERIES:
        if marker in name:
            return tier
    return None


def _original_bracer_branch(name: str) -> int | None:
    if "红" in name or "黄" in name:
        return 0
    if "绿" in name or "碧" in name:
        return 1
    if "青" in name or "苍" in name or "蓝" in name:
        return 2
    return None


# Shop equipment uses the same 20-tier standard as crafted gear.  Original
# weapons/armour do not carry a tier in their name, so their original required
# level identifies the tier (0 -> 1, 10 -> 2, 15 -> 3, 20 -> 4, 25 -> 5, ...).
_STANDARD_TIER_LEVELS = (0, 10, 15, 20, 25, 30, 35, 40, 50, 60, 65, 70, 75, 80, 85, 90, 95, 100, 105, 110)
_SHOP_ARMOR_PREFIXES = (("兜", "合成兜"), ("帽", "合成帽"), ("铠", "合成铠"), ("服", "合成服"))


# Equipment type ids from itemset.txt (weapons, armour, accessories, gloves).
_EQUIPMENT_TYPES = frozenset({0, 1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 13, 15, 17, 18, 27})


def is_spirit_equipment(item: Item) -> bool:
    """True for equipment carrying an elemental spirit effect.

    Spirit weapons and armour are sold again; spirit accessories remain hidden
    until their battle effects are implemented.
    """
    return item.type in _EQUIPMENT_TYPES and (
        bool(item.spirit_name) or "精灵" in (item.description or "")
    )


_WEAPON_ARMOR_TYPES = frozenset(set(_CRAFT_WEAPON_PREFIX) | {6, 7})


def is_hidden_spirit_equipment(item: Item) -> bool:
    """Spirit accessories remain hidden; spirit weapons and armour are sold.

    Weapon and armour spirits are now part of the standard shop flow.  Spirit
    accessories (necklaces, instruments, etc.) stay hidden until their battle
    effects are wired up.
    """
    return is_spirit_equipment(item) and item.type not in _WEAPON_ARMOR_TYPES


def _standard_tier_for_level(level: int) -> int:
    """Map an original equipment level to the nearest 1..20 standard tier."""
    level = max(0, int(level or 0))
    return min(range(1, 21), key=lambda t: (abs(_STANDARD_TIER_LEVELS[t - 1] - level), t))


def _standard_armor_prefix(name: str) -> str | None:
    for marker, prefix in _SHOP_ARMOR_PREFIXES:
        if marker in name:
            return prefix
    return None


def standardize_shop_item(item: Item) -> bool:
    """Map one original NPC-shop weapon/armour onto the 20-tier standard.

    The caller only invokes this for items present in an NPC shop's ItemList;
    synthetic items and accessories are left alone.  Original names remain as
    the internal lookup key; display names and clean stat descriptions are
    written separately.
    """
    if item.type in _CRAFT_WEAPON_PREFIX:
        if _craft_tier(item.type, item.name) is not None:
            return False
        stats = _craft_weapon_stats(item.type, _standard_tier_for_level(item.level))
        if stats is None:
            return False
        attack, defence, agility = stats
        item.description = _set_stat_text(item.description, _ATTACK_TEXT_RE, attack)
        item.description = _set_stat_text(item.description, _DEFENCE_TEXT_RE, defence)
        item.description = _set_stat_text(item.description, _AGILITY_TEXT_RE, agility)
        item.attack, item.defence, item.agility = stats
        _decorate_standard_item(item, _standard_tier_for_level(item.level), synthetic=False)
        return True
    if item.type in (6, 7):
        prefix = _standard_armor_prefix(item.name)
        if prefix is None or _craft_armor_stats(item.name) is not None:
            return False
        stats = _craft_armor_stats(f"{prefix} {_standard_tier_for_level(item.level)}")
        if stats is None:
            return False
        _attack, defence, agility = stats
        item.description = _set_stat_text(item.description, _DEFENCE_TEXT_RE, defence)
        item.description = _set_stat_text(item.description, _AGILITY_TEXT_RE, agility)
        item.attack, item.defence, item.agility = 0, defence, agility
        _decorate_standard_item(item, _standard_tier_for_level(item.level), synthetic=False)
        return True
    if item.type == 8:
        if item.name.startswith(_CRAFT_BRACER_PREFIX):
            return False
        tier = _original_bracer_tier(item.name)
        branch = _original_bracer_branch(item.name)
        if tier is None or branch is None:
            return False
        stats = _CRAFT_BRACER_TEMPLATES[tier][branch]
        item.description = _set_stat_text(item.description, _ATTACK_TEXT_RE, stats[0])
        item.description = _set_stat_text(item.description, _DEFENCE_TEXT_RE, stats[1])
        item.description = _set_stat_text(item.description, _AGILITY_TEXT_RE, stats[2])
        item.description = _strip_charm_text(item.description)
        item.attack, item.defence, item.agility = stats
        _decorate_standard_item(item, tier, synthetic=False)
        return True
    return False


def _itemlist_ranges(spec: str) -> list[list[int]]:
    out: list[list[int]] = []
    for part in str(spec or "").replace(" ", "").split(","):
        if not part:
            continue
        if "-" in part:
            bits = part.split("-", 1)
            if not bits[0].isdigit() or not bits[1].isdigit():
                continue
            a, b = int(bits[0]), int(bits[1])
            if a > b:
                a, b = b, a
            out.append([a, b])
        elif part.isdigit():
            value = int(part)
            out.append([value, value])
    return out


def _shop_script_values(npc: NpcSpawn, root: Path) -> dict[str, str]:
    """Read the original NPC script values used by item-shop merchants."""
    enemy = npc.enemy_file or ""
    if "file:" not in enemy:
        return {}
    rel = enemy.split("file:", 1)[1].strip().replace("/", os.sep)
    path = root / "npc" / rel
    if not path.exists():
        return {}
    values: dict[str, str] = {}
    for line in decode_text(path.read_bytes()).splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or ":" not in stripped:
            continue
        key, value = stripped.split(":", 1)
        values[key.strip().lower()] = value.strip()
    return values


def _collect_shop_equipment_ids(npcs: list[NpcSpawn], root: Path) -> set[int]:
    ids: set[int] = set()
    for npc in npcs:
        enemy = npc.enemy_file or ""
        if not (enemy.startswith("npcgen_shop") or enemy.startswith("npcgen_limitshop")):
            continue
        specs = [npc.raw.get("itemlist", ""), _shop_script_values(npc, root).get("itemlist", "")]
        for spec in specs:
            for start, end in _itemlist_ranges(spec):
                ids.update(range(start, end + 1))
    return ids


def _standardize_shop_equipment(items: dict[int, Item], npcs: list[NpcSpawn], root: Path) -> int:
    count = 0
    for item_id in _collect_shop_equipment_ids(npcs, root):
        item = items.get(item_id)
        if item is not None and standardize_shop_item(item):
            count += 1
    return count


def _is_element_equipment_name(name: str, item_type: int) -> bool:
    return item_type in _EQUIPMENT_TYPES and bool(_ELEMENT_GEAR_RE.search(name or ""))


def _bow_attack_text(description: str, attack: int) -> str:
    return _set_stat_text(description, _ATTACK_TEXT_RE, attack)


def _parse_items(rows: list[list[str]]) -> dict[int, Item]:
    out: dict[int, Item] = {}
    for f in rows:
        if len(f) < 43:
            continue
        iid = _int(f[16], -1)
        if iid < 0:
            continue
        icon = _int(f[17], 0) or None
        item_type = _int(f[19]) if len(f) > 19 else 0
        # 投石（type 19）已从本作彻底删除；原版数据仍可能包含该类型。
        if item_type == 19:
            continue
        description = f[2].strip() if len(f) > 2 else ""
        attack = _int(f[37]) if len(f) > 37 else 0
        defence = _int(f[39]) if len(f) > 39 else 0
        agility = _int(f[41]) if len(f) > 41 else 0
        name = _normalize_craft_armor_name(f[0].strip())
        if _is_element_equipment_name(name, item_type):
            continue
        if item_type == 4:
            attack *= _BOW_ATTACK_MULTIPLIER
            description = _bow_attack_text(description, attack)
        tier = _craft_tier(item_type, name)
        if tier is not None:
            stats = _craft_weapon_stats(item_type, tier)
            if stats:
                attack, defence, agility = stats
                description = _set_stat_text(description, _ATTACK_TEXT_RE, attack)
                description = _set_stat_text(description, _DEFENCE_TEXT_RE, defence)
                description = _set_stat_text(description, _AGILITY_TEXT_RE, agility)
        if item_type in (6, 7):
            armor_stats = _craft_armor_stats(name)
            if armor_stats is not None:
                attack, defence, agility = armor_stats
                description = _set_stat_text(description, _DEFENCE_TEXT_RE, defence)
                description = _set_stat_text(description, _AGILITY_TEXT_RE, agility)
        if item_type == 8:
            bracer_stats = _craft_bracer_stats(name, attack, defence, agility)
            if bracer_stats is not None:
                attack, defence, agility = bracer_stats
                description = _set_stat_text(description, _ATTACK_TEXT_RE, attack)
                description = _set_stat_text(description, _DEFENCE_TEXT_RE, defence)
                description = _set_stat_text(description, _AGILITY_TEXT_RE, agility)
            description = _strip_charm_text(description)
        item = Item(
            id=iid,
            name=name,
            description=description,
            icon=icon,
            price=_int(f[18]),
            attack=attack,
            defence=defence,
            agility=agility,
            type=item_type,
            hp=_int(f[43]) if len(f) > 43 else 0,
            mp=_int(f[45]) if len(f) > 45 else 0,
            level=_int(f[22]) if len(f) > 22 else 0,
            raw=f,
            magic_id=_int(f[55], -1) if len(f) > 55 else -1,
            magic_mp=_int(f[57]) if len(f) > 57 else 0,
        )
        item.spirit_name, item.spirit_level = _extract_spirit(description)
        base_tier = _synthetic_base_tier(item)
        if base_tier is not None:
            _decorate_standard_item(item, base_tier, synthetic=True)
        out[iid] = item
    return out


_MAGIC_STATUS_TOKEN = {
    "毒": "poison", "石": "stone", "乱": "confusion", "眠": "sleep",
    "醉": "drunk", "麻": "paralysis", "虚": "weaken", "剧": "deepPoison",
    "障": "barrier", "默": "silence",
}


def _parse_magic_effect(code: str, option: str, power: int) -> tuple[str, str, int, int, int]:
    """Return kind, status, duration, chance, power from a magic table row."""
    code = (code or "").strip()
    option = (option or "").strip()
    if code in ("MAGIC_Recovery", "MAGIC_OtherRecovery"):
        return "heal", "", 0, 0, _int(option, power)
    if code == "MAGIC_Ressurect":
        return "revive", "", 0, 0, _int(option, power)
    if code == "MAGIC_StatusRecovery":
        token = option[:1]
        status = _MAGIC_STATUS_TOKEN.get(token, "all" if token == "全" else "")
        return "cleanse", status, 0, 0, 0
    if code == "MAGIC_StatusChange":
        first = (option.split() or [""])[0]
        status = _MAGIC_STATUS_TOKEN.get(first[:1], "")
        duration = 0
        chance = 0
        m = re.search(r"turn\s*(\d+)", option)
        if m:
            duration = int(m.group(1))
        m = re.search(r"成\s*(\d+)", option)
        if m:
            chance = int(m.group(1))
        return "status", status, duration, chance, 0
    if code == "MAGIC_FieldAttChange":
        return "field", "", 0, 0, 0
    if code in ("MAGIC_MagicDef", "MAGIC_ResAndDef"):
        return "defense", "", 0, 0, 0
    if code == "MAGIC_AttReverse":
        return "reverse", "", 0, 0, 0
    return "unsupported", "", 0, 0, 0


_SPIRIT_MP_TABLE = {
    "治愈": (5, 8, 11, 14, 17),
    "滋润": (8, 12, 16, 20, 24),
    "恩惠": (20, 30, 40, 50, 60),
    "复活": (20, 35, 50, 65),
    "单状态": (0, 2, 4, 6, 8),
    "毒雾": (6, 8, 10, 12, 14),
    "石化": (5, 7, 9, 11, 13),
    "混迷": (4, 6, 8, 10, 12),
    "昏睡": (6, 8, 10, 12, 14),
    "酩酊": (4, 6, 8, 10, 12),
    "净化": (3, 9),
    "高等净化": (10, 21),
    "净化特殊": (10, 15),
    "场地": (2, 4, 6, 8, 10),
    "调和": (2,),
    "彩虹": (20,),
    "极光": (40,),
}


def _standard_spirit_mp(skill: Skill) -> int | None:
    """Fixed MP cost by spirit family and level for supported spirit types."""
    if skill is None:
        return None
    name = skill.name or ""
    kind = skill.effect_kind
    m = re.search(r"Lv\s*(\d+)", name)
    level = int(m.group(1)) if m else 0
    def pick(key: str) -> int | None:
        costs = _SPIRIT_MP_TABLE.get(key)
        if not costs:
            return None
        idx = max(1, level) - 1
        if idx >= len(costs):
            idx = len(costs) - 1
        return costs[idx]
    if kind == "heal":
        if name.startswith("治愈"):
            return pick("治愈")
        if name.startswith("滋润"):
            return pick("滋润")
        if name.startswith("恩惠"):
            return pick("恩惠")
        return None
    if kind == "revive":
        if name.startswith("复活精灵"):
            return pick("复活")
        return None
    if kind == "cleanse":
        if name.startswith("高等净化"):
            return pick("高等净化")
        if name.startswith("净化精灵"):
            token = re.search(r"净化精灵\(([^)]+)\)", name)
            if token and token.group(1) in ("剧毒", "虚弱", "魔障", "沉默"):
                return pick("净化特殊")
            return pick("净化")
        return None
    if kind == "status":
        if name.startswith("猛毒") or name.startswith("硬化") or name.startswith("混乱") or name.startswith("睡眠") or name.startswith("酒"):
            return pick("单状态")
        if name.startswith("毒雾") or name.startswith("昏睡"):
            return pick("毒雾")
        if name.startswith("石化"):
            return pick("石化")
        if name.startswith("混迷"):
            return pick("混迷")
        if name.startswith("酩酊"):
            return pick("酩酊")
        return None
    if kind == "field":
        if name.startswith("调和"):
            return pick("调和")
        if name.startswith("大地") or name.startswith("水") or name.startswith("火炎") or name.startswith("疾风"):
            return pick("场地")
        return None
    if kind == "reverse":
        if name.startswith("彩虹"):
            return pick("彩虹")
        if name.startswith("极光"):
            return pick("极光")
        return None
    return None


def _standardize_spirit_mp(items: dict[int, Item], skills: dict[int, Skill]) -> None:
    by_magic = {sk.magic_id: sk for sk in skills.values() if sk.magic_id >= 0}
    for item in items.values():
        skill = by_magic.get(item.magic_id)
        if skill is None:
            continue
        mp = _standard_spirit_mp(skill)
        if mp is not None:
            item.magic_mp = mp


def _parse_skills(rows: list[list[str]]) -> dict[int, Skill]:
    out: dict[int, Skill] = {}
    for i, f in enumerate(rows):
        if len(f) < 5:
            continue
        code = f[2].strip()
        option = f[3].strip()
        power = _int(option)
        kind, status, duration, chance, effect_power = _parse_magic_effect(code, option, power)
        effect_element = ""
        if kind == "field":
            mfield = re.match(r"^\s*([地水火风无])\s*(\d+)?\s*(?:turn\s*(\d+))?", option)
            if mfield:
                token = mfield.group(1)
                if token == "无":
                    effect_element = "none"
                    effect_power = 0
                    duration = 0
                else:
                    effect_element = {"地": "earth", "水": "water", "火": "fire", "风": "wind"}[token]
                    effect_power = int(mfield.group(2) or 0)
                    duration = int(mfield.group(3) or 0)
        out[i] = Skill(
            id=i,
            name=f[0].strip(),
            description=f[1].strip(),
            code=code,
            power=power,
            level=_int(f[4]),
            raw=f,
            magic_id=_int(f[4], -1),
            field_type=_int(f[5]) if len(f) > 5 else 0,
            target_type=_int(f[6]) if len(f) > 6 else 0,
            dead_target=bool(_int(f[7]) if len(f) > 7 else 0),
            effect_kind=kind,
            effect_status=status,
            effect_duration=duration,
            effect_chance=chance,
            effect_power=effect_power,
            effect_option=option,
            effect_element=effect_element,
        )
    return out


def _parse_encounter_groups(rows: list[list[str]]) -> dict[int, EncounterGroup]:
    """Parse groups.txt: name,group id,appear item,not-appear item,10 enemies,10 weights."""
    out: dict[int, EncounterGroup] = {}
    for f in rows:
        if len(f) < 24:
            continue
        gid = _int(f[1], -1)
        if gid <= 0:
            continue
        enemies: list[int] = []
        weights: list[int] = []
        for i in range(10):
            mid = _int(f[4 + i], -1)
            if mid <= 0:
                continue
            enemies.append(mid)
            weights.append(max(1, _int(f[14 + i], 1)))
        if not enemies:
            continue
        out[gid] = EncounterGroup(
            id=gid,
            name=f[0].strip(),
            appear_item=_int(f[2], -1),
            not_appear_item=_int(f[3], -1),
            enemies=enemies,
            weights=weights,
            raw=f,
        )
    return out


def _parse_wild_enemy_meta(rows: list[list[str]]) -> dict[int, tuple[int, int, int, int]]:
    """enemy.txt: enemy id, level min, level max, per-entry spawn max, tempno.

    These are the fields the original ENEMY_createEnemy / ENEMY_getEnemy
    functions use for wild battles. enemybase.txt (parsed as Monster) only
    stores one display/base level and cannot reproduce wild level ranges.
    """
    out: dict[int, tuple[int, int, int, int]] = {}
    for f in rows:
        if len(f) < 8:
            continue
        try:
            mid = int(f[3])
            tempno = int(f[4])
            lo = int(f[5])
            hi = int(f[6])
            cap = int(f[7])
        except (TypeError, ValueError):
            continue
        if mid <= 0:
            continue
        if lo == 0:
            lo = hi
        lo, hi = sorted((max(1, lo), max(1, hi)))
        out[mid] = (lo, hi, max(1, cap), tempno)
    return out


def _parse_encounters(
    rows: list[list[str]], groups: dict[int, EncounterGroup] | None = None
) -> list[Encounter]:
    """Parse encount.txt and resolve unconditional groups to local monsters."""
    groups = groups or {}
    out: list[Encounter] = []
    for f in rows:
        if len(f) < 12:
            continue
        try:
            eid = _int(f[0], -1)
            floor = _int(f[1], -1)
            x1, y1, x2, y2 = (_int(f[i]) for i in range(2, 6))
        except ValueError:
            continue
        if eid < 0 or floor < 0:
            continue
        rate_a, rate_b = _int(f[6]), _int(f[7])
        rate_min, rate_max = sorted((max(0, rate_a), max(0, rate_b)))
        group_ids: list[int] = []
        group_weights: list[int] = []
        expanded: dict[int, int] = {}
        for i in range(10):
            gid = _int(f[10 + i], -1) if 10 + i < len(f) else -1
            gw = _int(f[20 + i], 0) if 20 + i < len(f) else 0
            if gid <= 0 or gw <= 0:
                continue
            group_ids.append(gid)
            group_weights.append(gw)
            group = groups.get(gid)
            # Item-gated groups are intentionally omitted from the unrestricted
            # wild pool; a later quest system can supply the held-item checks.
            if group is None or group.appear_item != -1 or group.not_appear_item != -1:
                continue
            for mid, mw in zip(group.enemies, group.weights):
                expanded[mid] = max(expanded.get(mid, 0), gw * mw)
        ids = sorted(expanded)
        weights = [expanded[mid] for mid in ids]
        out.append(
            Encounter(
                id=eid,
                floor=floor,
                x1=min(x1, x2), y1=min(y1, y2),
                x2=max(x1, x2), y2=max(y1, y2),
                min_level=0,
                max_level=0,
                enemies=ids,
                weights=weights,
                group_ids=group_ids,
                group_weights=group_weights,
                rate_min=rate_min,
                rate_max=rate_max,
                max_enemies=max(1, _int(f[8], 1)),
                zorder=_int(f[9]),
                raw=f,
            )
        )
    return out


_CREATE_KEY = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$")


def _parse_npcs(root: Path) -> list[NpcSpawn]:
    out: list[NpcSpawn] = []
    if not root.is_dir():
        return out
    for path in sorted(root.rglob("*.create")):
        text = decode_text(path.read_bytes())
        block: list[str] | None = None
        for line in text.splitlines():
            stripped = line.strip()
            # One NPCCREATE file can contain hundreds of independent `{...}`
            # spawn blocks (e.g. genout/shop_m.create).  The old parser stopped
            # after the first closing brace, silently dropping the meat shop
            # and most other NPCs in multi-block files.
            if stripped == "{" and block is None:
                block = []
                continue
            if block is None:
                continue
            if stripped.startswith("}"):
                spawn = _npc_from_block(block, path, root)
                if spawn is not None:
                    out.append(spawn)
                block = None
                continue
            block.append(line)
    return out


def _npc_from_block(block: list[str], path: Path, root: Path) -> NpcSpawn | None:
    kv: dict[str, str] = {}
    for line in block:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        m = _CREATE_KEY.match(stripped)
        if m:
            kv[m.group(1).lower()] = m.group(2)
    if "floorid" not in kv:
        return None
    # `borncenter=x,y` for single spawns, `borncorner=x1,y1,x2,y2` for areas.
    position = kv.get("borncenter") or kv.get("borncorner")
    if not position:
        return None
    centre = [x.strip() for x in position.split(",")]
    if len(centre) < 2:
        return None
    graphic = kv.get("graphicname", "")
    return NpcSpawn(
        source=str(path.relative_to(root)),
        floor=_int(kv.get("floorid", "0")),
        x=_int(centre[0]),
        y=_int(centre[1]),
        graphic=int(graphic) if graphic.isdigit() else None,
        name=kv.get("name", "").strip(),
        enemy_file=kv.get("enemy"),
        raw=kv,
    )


def _parse_warps(path: Path) -> list[Warp]:
    out: list[Warp] = []
    if not path.exists():
        return out
    text = decode_text(path.read_bytes())
    for line in text.splitlines():
        parts = line.strip().split(":")
        if len(parts) < 4:
            continue
        src, dst = parts[2], parts[3]
        s = src.split(",")
        d = dst.split(",")
        if len(s) != 3 or len(d) != 3:
            continue
        try:
            out.append(Warp(_int(s[0]), _int(s[1]), _int(s[2]), _int(d[0]), _int(d[1]), _int(d[2])))
        except ValueError:
            continue
    return out


def _parse_exp(path: Path) -> dict[int, int]:
    table: dict[int, int] = {}
    if not path.exists():
        return table
    for line in decode_text(path.read_bytes()).splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[0].lstrip("-").isdigit():
            table[_int(parts[0])] = _int(parts[1])
    return table


def _parse_races(path: Path) -> dict[int, str]:
    out: dict[int, str] = {}
    if not path.exists():
        return out
    for line in decode_text(path.read_bytes()).splitlines():
        parts = line.split("|")
        if len(parts) >= 3 and parts[2].strip().isdigit():
            out[int(parts[2].strip())] = parts[1].strip()
    return out


def _parse_mapset_ids(path: Path) -> set[int]:
    ids: set[int] = set()
    if not path.exists():
        return ids
    for line in decode_text(path.read_bytes()).splitlines():
        parts = line.split()
        if parts and parts[0].isdigit():
            ids.add(int(parts[0]))
    return ids


def load_server_data(root: Path | None = None) -> ServerData:
    root = root or config.SERVER_DATA
    missing: list[str] = []

    def rows(name: str) -> list[list[str]]:
        p = root / name
        if not p.exists():
            missing.append(name)
            return []
        return read_rows(p)

    monsters = _parse_monsters(rows("enemybase.txt"))
    items = _parse_items(rows("itemset.txt"))
    skills = _parse_skills(rows("magic.txt"))
    _standardize_spirit_mp(items, skills)
    groups = _parse_encounter_groups(rows("group.txt"))
    enemy_wild = _parse_wild_enemy_meta(rows("enemy.txt"))
    encounters = _parse_encounters(rows("encount.txt"), groups)
    # The shared data set contains later 8.0 group references whose monster rows
    # do not exist in the 2.5 enemybase.  Keep only locally resolvable entries
    # in the expanded view; raw/group ids remain available for auditing.
    for enc in encounters:
        kept = [(mid, w) for mid, w in zip(enc.enemies, enc.weights) if mid in monsters]
        enc.enemies = [mid for mid, _w in kept]
        enc.weights = [w for _mid, w in kept]
        levels = [max(1, monsters[mid].level) for mid in enc.enemies]
        enc.min_level = min(levels, default=0)
        enc.max_level = max(levels, default=0)
    npcs = _parse_npcs(root / "npc")
    _standardize_shop_equipment(items, npcs, root)
    warps = _parse_warps(root / "map" / "mapwarp.txt")
    race_by_anim = _parse_races(root / "raceman.txt")
    exp_table = _parse_exp(root / "exp.txt")
    mapset_ids = _parse_mapset_ids(root / "map" / "mapset.txt")

    if not (root / "map" / "mapwarp.txt").exists():
        missing.append("map/mapwarp.txt")
    if not (root / "npc").is_dir():
        missing.append("npc/")

    return ServerData(
        monsters=monsters,
        items=items,
        skills=skills,
        encounters=encounters,
        enemy_wild=enemy_wild,
        npcs=npcs,
        warps=warps,
        race_by_anim=race_by_anim,
        exp_table=exp_table,
        map_ids=mapset_ids,
        counts={
            "monsters": len(monsters),
            "items": len(items),
            "skills": len(skills),
            "encounters": len(encounters),
            "npcs": len(npcs),
            "warps": len(warps),
            "encounter_groups": len(groups),
        },
        missing=missing,
        groups=groups,
    )
