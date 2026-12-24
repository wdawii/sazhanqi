#!/usr/bin/env python3
"""Build the family/per-pet element database.

The family table keeps the aggregate baseline. This script records the
earth/water/fire/wind values of every monster row that belongs to a family
(family membership is resolved through family.anims), so later balance work can
give individual pets element-based stat biases without losing the family
baseline.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

from assetforge import config
from assetforge.server.tables import load_server_data

ELEMENTS = ("earth", "water", "fire", "wind")
ELEMENT_NAMES = {"earth": "地", "water": "水", "fire": "火", "wind": "风"}


def format_profile(elements: dict[str, int]) -> str:
    parts = [f"{ELEMENT_NAMES[k]}{elements.get(k, 0)}" for k in ELEMENTS if elements.get(k, 0)]
    return "/".join(parts) if parts else "无"


def build_database(server_data, family_data: dict) -> dict:
    families = family_data["families"]
    monsters = list(server_data.monsters.values())
    by_family = []
    for family in families:
        anims = {int(a) for a in family.get("anims", [])}
        original = set(family.get("original_names", []))
        members = sorted(
            (m for m in monsters if m.anim_id in anims),
            key=lambda m: (m.id, m.name),
        )
        profiles = defaultdict(list)
        out_members = []
        for m in members:
            elements = {k: int(m.elements.get(k, 0)) for k in ELEMENTS}
            label = format_profile(elements)
            profiles[label].append(m)
            out_members.append({
                "id": m.id,
                "name": m.name,
                "anim": m.anim_id,
                "level": m.level,
                "pet_flag": m.pet_flag,
                "is_pet": bool(m.pet_flag),
                "rare": m.rare,
                "limit_level": m.limit_level,
                "is_original": m.name in original,
                "elements": elements,
                "element_total": sum(elements.values()),
                "element_profile": label,
            })
        out_profiles = []
        for label, arr in sorted(profiles.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            first = arr[0].elements
            out_profiles.append({
                "element_profile": label,
                "elements": {k: int(first.get(k, 0)) for k in ELEMENTS},
                "count": len(arr),
                "pet_count": sum(1 for m in arr if m.pet_flag),
                "member_ids": [m.id for m in arr],
                "names": [m.name for m in arr],
            })
        by_family.append({
            "id": family.get("id"),
            "name": family.get("name"),
            "baseline": {
                "elements": family.get("elements", {}),
                "initial": family.get("initial", {}),
                "growth": family.get("growth", {}),
                "growth_total": family.get("growth_total"),
                "traits": family.get("traits", []),
                "original_names": family.get("original_names", []),
            },
            "member_count": len(members),
            "pet_count": sum(1 for m in members if m.pet_flag),
            "original_member_count": sum(1 for m in members if m.name in original),
            "unique_profile_count": len(out_profiles),
            "profiles": out_profiles,
            "members": out_members,
        })
    return {
        "version": 1,
        "source": {
            "family_file": "assets-build/families.json",
            "monster_file": "enemybase.txt",
            "note": "族基准取 families.json；每只宠物的元素取 enemybase.txt 的地/水/火/风四列。"
        },
        "element_order": list(ELEMENTS),
        "element_names": ELEMENT_NAMES,
        "totals": {
            "families": len(by_family),
            "members": sum(f["member_count"] for f in by_family),
            "pets": sum(f["pet_count"] for f in by_family),
            "unique_profiles": sum(f["unique_profile_count"] for f in by_family),
        },
        "families": by_family,
    }


def render_report(db: dict) -> str:
    lines = [
        "# 族内宠物元素属性数据库",
        "",
        "> 由 `tools/build_family_elements.py` 生成。族基准来自 `assets-build/families.json`，每只宠物的地/水/火/风来自原版 `enemybase.txt`。",
        "",
        "## 说明",
        "",
        "- `pet_flag=1` 表示 enemybase 中的宠物标记；`pet_flag=0` 多为事件/ NPC 变体，仍保留在数据库里供筛选。",
        "- `is_original=true` 表示名字出现在该族的 `original_names` 中；族基准统计使用这组名字。",
        "- 同族可能有多个怪物 ID 使用同一套元素配置，报告按元素配置合并，JSON 中保留每个 ID。",
        "- 元素值为地/水/火/风四项，通常合计 100。",
        "",
        "## 概览",
        "",
        "| 族 | 基准元素 | 成员数 | 宠物数 | 不同元素配置 |",
        "|---|---:|---:|---:|---:|",
    ]
    for fam in db["families"]:
        baseline = fam["baseline"]["elements"]
        base_label = format_profile({k: int(baseline.get(k, 0)) for k in ELEMENTS})
        lines.append(
            f"| {fam['name']} | {base_label} | {fam['member_count']} | {fam['pet_count']} | {fam['unique_profile_count']} |"
        )
    lines += ["", "## 各族的元素配置", ""]
    for fam in db["families"]:
        lines += [f"### {fam['name']}", ""]
        lines += [
            "| 元素配置 | 数量 | 宠物/变体（ID） |",
            "|---|---:|---|",
        ]
        for prof in fam["profiles"]:
            # Keep names readable while preserving duplicate IDs. pet_flag=0 is marked with *.
            by_id = {m["id"]: m for m in fam["members"]}
            parts = []
            for mid in prof["member_ids"]:
                m = by_id[mid]
                mark = "" if m["pet_flag"] else "*"
                parts.append(f"{m['name']}（{mid}）{mark}")
            lines.append(f"| {prof['element_profile']} | {prof['count']} | {'、'.join(parts)} |")
        lines.append("")
    lines += [
        "\\* `pet_flag=0` 的事件/NPC 变体。",
        "",
        "数据库完整结构见 `assets-build/family-elements.json`。",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    ap = argparse.ArgumentParser()
    ap.add_argument("--server-data", type=Path, default=config.SERVER_DATA)
    ap.add_argument("--families", type=Path, default=root / "assets-build" / "families.json")
    ap.add_argument("--out", type=Path, default=root / "assets-build" / "family-elements.json")
    ap.add_argument("--report", type=Path, default=root / "docs" / "family-elements.md")
    args = ap.parse_args()
    data = load_server_data(args.server_data)
    family_data = json.loads(args.families.read_text(encoding="utf-8"))
    db = build_database(data, family_data)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(db, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(render_report(db), encoding="utf-8")
    print(f"wrote {args.out}")
    print(f"wrote {args.report}")
    print(db["totals"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
