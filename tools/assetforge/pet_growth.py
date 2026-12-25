"""Per-individual pet growth rolls (仿原版随机成长 v1).

The family database supplies a species/monster mean.  Each captured or starter
pet gets its own hidden four-stat growth vector once; it never rerolls on level
up.  The arithmetic is mirrored exactly in playpage.js so a seeded roll can be
reproduced in either layer.

Distribution v1:
* total quality: mean 1, sd 0.06, bounded 0.82..1.18
* each stat: multiplicative 4% noise (bounded 0.80..1.20), then normalized so
  the four-stat sum still equals quality * species mean sum.
"""
from __future__ import annotations

import math

GROWTH_VERSION = 1
KEYS = ("hp", "attack", "defence", "agility")
VARIATION = {
    "normal": {"total_sigma": 0.06, "stat_sigma": 0.04, "total_min": 0.82, "total_max": 1.18, "stat_min": 0.80, "stat_max": 1.20},
    "rare": {"total_sigma": 0.05, "stat_sigma": 0.032, "total_min": 0.82, "total_max": 1.18, "stat_min": 0.80, "stat_max": 1.20},
}

# Used only when a wild species has no row in the 28-family profile database.
# It linearizes the historical no-family encounter fallback:
# scale(level) = .55 + .07 * level, attack coefficient .6.
_FALLBACK_ATTACK_FACTOR = 0.6
_FALLBACK_SLOPE = 0.07


def _unit(state: int) -> tuple[int, float]:
    state = (state * 1664525 + 1013904223) & 0xFFFFFFFF
    return state, state / 4294967296.0


def _profile_mean(family: dict | None, monster) -> tuple[dict[str, float], dict[str, int] | float, str]:
    if family:
        raw = (family.get("pet_growth") or {}).get(str(monster.id)) or family.get("growth")
        try:
            mean = {k: float(raw.get(k, 0) or 0) for k in KEYS}
        except Exception:
            mean = {k: 0.0 for k in KEYS}
        if sum(mean.values()) > 0:
            initial = family.get("initial") or {}
            return mean, {k: float(initial.get(k, 0) or 0) for k in KEYS}, "family"
    # No family row: derive a linear pet profile from the raw enemybase values.
    base = {
        "hp": float(monster.hp or 0),
        "attack": float(monster.attack or 0) * _FALLBACK_ATTACK_FACTOR,
        "defence": float(monster.defence or 0),
        "agility": float(monster.agility or 0),
    }
    mean = {k: v * _FALLBACK_SLOPE for k, v in base.items()}
    initial = {k: max(0, int(v * 0.62)) for k, v in base.items()}
    return mean, initial, "fallback"


def roll_pet_profile(family: dict | None, monster, seed: int) -> dict:
    mean, initial, source = _profile_mean(family, monster)
    seed = int(seed) & 0xFFFFFFFF
    policy = VARIATION["rare" if getattr(monster, "rare", 0) else "normal"]
    state = seed

    def draw():
        nonlocal state
        state, value = _unit(state)
        return value

    z_total = 2.0 * (draw() + draw() + draw() - 1.5)
    quality = max(policy["total_min"], min(policy["total_max"], 1.0 + policy["total_sigma"] * z_total))
    raw: dict[str, float] = {}
    for key in KEYS:
        z = 2.0 * (draw() + draw() + draw() - 1.5)
        factor = max(policy["stat_min"], min(policy["stat_max"], 1.0 + policy["stat_sigma"] * z))
        raw[key] = mean[key] * factor
    sum_mean = sum(mean.values())
    sum_raw = sum(raw.values())
    scale = quality * sum_mean / sum_raw if sum_raw > 0 else 1.0
    growth = {k: math.floor(raw[k] * scale * 10000.0 + 0.5) / 10000.0 for k in KEYS}
    return {
        "growth": growth,
        "initial": initial,
        "growthSeed": seed,
        "growthVersion": GROWTH_VERSION,
        "growthSource": source,
    }


def stats_from_growth(initial: dict, growth: dict, level: int) -> dict[str, int]:
    lv = max(1, int(level or 1))
    return {k: int(math.floor(float(initial.get(k, 0) or 0) + (lv - 1) * float(growth.get(k, 0) or 0) + 0.5)) for k in KEYS}
