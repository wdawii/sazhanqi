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
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from assetforge import config
from assetforge.server.tables import load_server_data

ELEMENTS = ("earth", "water", "fire", "wind")
ELEMENT_NAMES = {"earth": "地", "water": "水", "fire": "火", "wind": "风"}
STATS = ("hp", "attack", "defence", "agility")
BIAS_STRENGTH = Decimal("0.15")
# HP growth is naturally much larger than attack/defence/agility growth.
# The 28 families average about 6.36x, so HP receives a 6x coefficient before
# strength/share are applied. This keeps Water's HP bias comparable to the
# primary-stat bias of Earth/Fire/Wind without changing the combat zero-sum.
HP_BIAS_SCALE = Decimal("6")
# Element -> stat vector, before multiplying by strength and element share.
# Water is the HP element and does not change the three combat stats. Earth /
# fire / wind each give their primary stat +1 and take 1/2 from each of the other
# two combat stats, so every pet's 攻+防+敏 sum stays unchanged.
BIAS_MATRIX = {
    "earth": {"hp": "0", "attack": "-0.5", "defence": "1", "agility": "-0.5"},
    "water": {"hp": "1", "attack": "0", "defence": "0", "agility": "0"},
    "fire": {"hp": "0", "attack": "1", "defence": "-0.5", "agility": "-0.5"},
    "wind": {"hp": "0", "attack": "-0.5", "defence": "-0.5", "agility": "1"},
}


def format_profile(elements: dict[str, int]) -> str:
    parts = [f"{ELEMENT_NAMES[k]}{elements.get(k, 0)}" for k in ELEMENTS if elements.get(k, 0)]
    return "/".join(parts) if parts else "无"


def _raw_bias(elements: dict[str, int]) -> dict[str, Decimal]:
    out = {k: Decimal(0) for k in STATS}
    for element in ELEMENTS:
        share = Decimal(str(elements.get(element, 0))) / Decimal(100)
        for stat in STATS:
            scale = HP_BIAS_SCALE if stat == "hp" else Decimal(1)
            out[stat] += BIAS_STRENGTH * share * Decimal(BIAS_MATRIX[element][stat]) * scale
    return out


def _q(value: Decimal) -> float:
    # High precision keeps the per-family mean and 三围 sum stable; UI/report
    # values are rounded for display only.
    return float(value.quantize(Decimal("0.000000001"), rounding=ROUND_HALF_UP))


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
        eligible = [m for m in members if m.name in original and m.pet_flag]
        raw_by_id = {}
        for m in eligible:
            elements = {k: int(m.elements.get(k, 0)) for k in ELEMENTS}
            raw_by_id[m.id] = _raw_bias(elements)
        means = {k: sum((raw_by_id[m.id][k] for m in eligible), Decimal(0)) / len(eligible)
                 for k in STATS} if eligible else {k: Decimal(0) for k in STATS}
        profiles = defaultdict(list)
        out_members = []
        for m in members:
            elements = {k: int(m.elements.get(k, 0)) for k in ELEMENTS}
            label = format_profile(elements)
            profiles[label].append(m)
            is_eligible = m.id in raw_by_id
            bias = {k: raw_by_id[m.id][k] - means[k] for k in STATS} if is_eligible else None
            growth = {k: Decimal(str(family["growth"][k])) + bias[k] for k in STATS} if is_eligible else None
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
                "bias_eligible": is_eligible,
                "elements": elements,
                "element_total": sum(elements.values()),
                "element_profile": label,
                "growth_bias": {k: _q(bias[k]) for k in STATS} if bias is not None else None,
                "growth": {k: _q(growth[k]) for k in STATS} if growth is not None else None,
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
            "bias_eligible_count": len(eligible),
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
        "bias_rule": {
            "strength": float(BIAS_STRENGTH),
            "hp_scale": float(HP_BIAS_SCALE),
            "target": "growth",
            "initial_changed": False,
            "eligible": "is_original && pet_flag",
            "mean_preserving": True,
            "three_stat_zero_sum": True,
            "matrix": {e: {k: float(v) for k, v in row.items()} for e, row in BIAS_MATRIX.items()},
            "note": "每项元素占比 × strength × matrix；HP 额外乘 hp_scale，再减去该族 eligible 宠物的均值；初始值不变。"
        },
        "totals": {
            "families": len(by_family),
            "members": sum(f["member_count"] for f in by_family),
            "pets": sum(f["pet_count"] for f in by_family),
            "unique_profiles": sum(f["unique_profile_count"] for f in by_family),
            "bias_eligible": sum(f["bias_eligible_count"] for f in by_family),
        },
        "families": by_family,
    }


def render_report(db: dict) -> str:
    lines = [
        "# 族内宠物元素属性数据库",
        "",
        "> 由 `tools/build_family_elements.py` 生成。族基准来自 `assets-build/families.json`，每只宠物的地/水/火/风来自原版 `enemybase.txt`。",
        "",
        "> 代表图和逐成员元素/成长展示见 [大族图鉴](family-gallery.html)。",
        ">",
        f"> 水属性 HP 偏差按 {db.get('bias_rule', {}).get('hp_scale', 1):g}× 补偿系数计算；详细规则见 [原版宠物元素成长偏向](family-element-bias.md)。",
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
        "元素成长偏向规则与结果见 [原版宠物元素成长偏向](family-element-bias.md)。",
        "",
    ]
    return "\n".join(lines)


def _fmt3(value) -> str:
    return f"{float(value):.3f}"


def render_bias_report(db: dict) -> str:
    rule = db["bias_rule"]
    lines = [
        "# 原版宠物元素成长偏向",
        "",
        "> 由 `tools/build_family_elements.py` 生成。本轮只修改 `is_original && pet_flag=1` 的原版宠物成长；初始值不变；事件/NPC 变体保持族基准。",
        "",
        "## 规则",
        "",
        f"- 强度：100% 元素占比对应主属性成长 `+{rule['strength']:.2f}`；每个元素按元素占比加权。",
        f"- HP 补偿：HP 成长基数天然大于攻防敏，HP 项额外乘 `{rule.get('hp_scale', 1):g}`；水属性按 HP 参与，地/火/风仍只影响攻防敏。",
        "- 目标：只改成长（HP / 攻击 / 防御 / 敏捷），初始值不改。",
        "- 均值：每个族的偏向减去该族 eligible 宠物的平均值，所以族平均值仍等于族基准。",
        "- 三围：地 / 火 / 风的主属性 +1、另外两项各 -0.5（再乘强度与占比），因此每只宠物的攻+防+敏合计不变。",
        "- 水：只给体力，不参与三围零和；体力同样在族内再做均值校正。",
        "- 适用范围：仅 `is_original && pet_flag=1`；排除事件/NPC 变体。",
        "",
        "### 偏向矩阵（乘强度 0.15 与元素占比）",
        "",
        "| 元素 | 体力 | 攻击 | 防御 | 敏捷 |",
        "|---|---:|---:|---:|---:|",
    ]
    for element in ELEMENTS:
        row = BIAS_MATRIX[element]
        lines.append(f"| {ELEMENT_NAMES[element]} | {row['hp']} | {row['attack']} | {row['defence']} | {row['agility']} |")
    lines += [
        "",
        "## 概览",
        "",
        "| 族 | 基准成长（血/攻/防/敏） | eligible 数 | 原版宠物三围合计（每只相同） |",
        "|---|---:|---:|---:|",
    ]
    for fam in db["families"]:
        g = fam["baseline"]["growth"]
        total = float(g["attack"]) + float(g["defence"]) + float(g["agility"])
        lines.append(
            f"| {fam['name']} | {_fmt3(g['hp'])}/{_fmt3(g['attack'])}/{_fmt3(g['defence'])}/{_fmt3(g['agility'])} | {fam['bias_eligible_count']} | {_fmt3(total)} |"
        )
    lines += ["", "## 逐只结果", ""]
    for fam in db["families"]:
        pets = [m for m in fam["members"] if m["bias_eligible"]]
        if not pets:
            continue
        lines += [f"### {fam['name']}", ""]
        lines += [
            "| 宠物（ID） | 元素 | 血成长 | 攻成长 | 防成长 | 敏成长 | 三围合计 |",
            "|---|---|---:|---:|---:|---:|---:|",
        ]
        for m in pets:
            g = m["growth"]
            total = g["attack"] + g["defence"] + g["agility"]
            lines.append(
                f"| {m['name']}（{m['id']}） | {m['element_profile']} | {_fmt3(g['hp'])} | {_fmt3(g['attack'])} | {_fmt3(g['defence'])} | {_fmt3(g['agility'])} | {_fmt3(total)} |"
            )
        lines.append("")
    lines += [
        "数值按 9 位小数存储，报告中显示 3 位；族均值与三围零和以存储精度为准。",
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
    ap.add_argument("--bias-report", type=Path, default=root / "docs" / "family-element-bias.md")
    args = ap.parse_args()
    data = load_server_data(args.server_data)
    family_data = json.loads(args.families.read_text(encoding="utf-8"))
    db = build_database(data, family_data)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(db, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(render_report(db), encoding="utf-8")
    args.bias_report.parent.mkdir(parents=True, exist_ok=True)
    args.bias_report.write_text(render_bias_report(db), encoding="utf-8")
    print(f"wrote {args.out}")
    print(f"wrote {args.report}")
    print(f"wrote {args.bias_report}")
    print(db["totals"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
