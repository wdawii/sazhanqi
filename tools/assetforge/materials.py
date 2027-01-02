"""Local ordinary-equipment material catalog.

The source itemset stores each material as a leveled component item. This
module exposes the 14 original ordinary-material categories and their items so
future drop/crafting code can look them up without re-parsing descriptions.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CATALOG_PATH = ROOT / "assets-build" / "materials.json"


@lru_cache(maxsize=1)
def load_material_catalog() -> dict:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def material_category(name: str) -> dict | None:
    """Return a category by its drop name or alias (e.g. 土 -> 黏土)."""
    for category in load_material_catalog().get("categories", []):
        if name == category.get("name") or name in category.get("aliases", []):
            return category
    return None


def material_item(name: str, level: int) -> dict | None:
    category = material_category(name)
    if not category:
        return None
    for item in category.get("levels", []):
        if int(item.get("level", 0)) == int(level):
            return item
    return None
