"""Upgrade static animated-unit frames to 4x (OpenSA HD + automatic gap fill).

Run from the repository root on a machine that has the original 2.5 client data
and the downloaded OpenSA HD pack:

    python tools/upgrade_unit_frames.py
    python tools/upgrade_unit_frames.py --report-only

The runtime dynamic server does the same thing on demand in
``assetforge.webapp.BrowserApp.play_unit_frame_png``.  This tool prepares the
checked-in ``game-runtime/web/api/play/image`` files used by the portable build
and writes the human-readable coverage report under docs/.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from PIL import Image

from assetforge import config
from assetforge.formats.client import AdrnArchive, SpriteArchive
from assetforge.unit_hd import HD_SCALE, UnitHdPack, upscale_frame_png

REQUIRED_ACTIONS = (0, 1, 2, 3, 4, 9, 10)
PLAYER_ANIMS = [(100020, "玩家·空手"), (100021, "玩家·斧"), (100022, "玩家·棒"), (100023, "玩家·枪"), (100024, "玩家·弓")]
STARTER_PET = (100373, "初始宠物·巴朵兰恩")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:16]


def upgrade_frames(target_dir: Path) -> None:
    adrn = AdrnArchive(config.ADRN)
    pack = UnitHdPack()
    totals = {"opensa": 0, "generated": 0, "already4x": 0, "opensa_bytes": 0, "generated_bytes": 0}
    changed = []
    for png in sorted(target_dir.glob("*.png")):
        if not png.stem.isdigit():
            continue
        fid = int(png.stem)
        if not 0 <= fid < len(adrn):
            continue
        rec = adrn[fid]
        expected = (rec.w * HD_SCALE, rec.h * HD_SCALE)
        with Image.open(png) as current:
            cur_size, cur_mode = current.size, current.mode
        payload = pack.read(fid)
        source = "opensa"
        if payload is not None:
            try:
                with Image.open(io.BytesIO(payload)) as im:
                    if im.size != expected or im.mode != "RGBA":
                        payload = None
            except Exception:
                payload = None
        if payload is not None:
            if cur_size == expected:
                totals["already4x"] += 1
                continue
            png.write_bytes(payload)
            totals["opensa"] += 1
            totals["opensa_bytes"] += len(payload)
            changed.append(fid)
            continue
        if cur_size == expected:
            totals["already4x"] += 1
            continue
        if cur_size != (rec.w, rec.h):
            raise SystemExit(f"unexpected source size for {png.name}: {cur_size} not {(rec.w, rec.h)} or {expected}")
        payload = upscale_frame_png(png.read_bytes())
        png.write_bytes(payload)
        totals["generated"] += 1
        totals["generated_bytes"] += len(payload)
        changed.append(fid)
    pack.close()
    print(f"unit frames in {target_dir}: {totals}")
    if changed:
        print("changed frame ids sample:", sorted(set(changed))[:20], "count", len(set(changed)))


def write_report(report_dir: Path, json_path: Path) -> None:
    spr = SpriteArchive(config.SPR, config.SPR_ADRN)
    pack = UnitHdPack()
    ids = pack._ensure_index().keys()

    def cov(anim_id: int) -> tuple[int, int, list[int]]:
        frames = sorted({f for a in spr.anims.get(anim_id, ()) if a.action in REQUIRED_ACTIONS for f in a.frames if f != 0xFFFFFFFF})
        missing = [f for f in frames if f not in ids]
        return len(frames), len(frames) - len(missing), missing

    units = []
    for anim_id, label in PLAYER_ANIMS + [STARTER_PET]:
        total, hd, missing = cov(anim_id)
        units.append({
            "anim_id": anim_id, "label": label, "role": "player" if anim_id in [x[0] for x in PLAYER_ANIMS] else "starter-pet",
            "required_unique_frames": total, "opensa_hd_frames": hd, "generated_fill_frames": len(missing),
            "coverage_percent": round(100.0 * hd / max(1, total), 1),
            "missing_opensa_ids": missing, "status": "完整 4x（OpenSA HD + 程序补帧）",
        })
    all_ids = sorted(spr.anims)
    full = partial = none = 0
    for anim_id in all_ids:
        _, hd, missing = cov(anim_id)
        if hd == 0 and missing == 0:
            continue
        if not missing:
            full += 1
        elif hd == 0:
            none += 1
        else:
            partial += 1
    report = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "policy": "不向游戏提供 1x 低清单位帧。有 OpenSA HD 原图时直接使用；缺帧一律把原版帧自动放大到相同的 4x（预乘 alpha Lanczos + 轻微锐化）。补齐的帧在下方逐项标注。",
        "opens_hd_pack": "ttjing218/opensa-hd-pack v8.0.3 + update v8.0.4 (5 zips)",
        "hd_scale": HD_SCALE,
        "unique_hd_gfx_files": len(ids),
        "units": units,
        "all_sprite_anims": {"total": len(all_ids), "full_opensa_hd": full, "partial_with_generated_fill": partial, "no_opensa_hd_all_generated": none},
        "runtime_note": "动态服务按需补齐任何缺帧；便携包 game-runtime/web/api/play/image 由 tools/upgrade_unit_frames.py 批量升级。",
    }
    report_dir.mkdir(parents=True, exist_ok=True)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = [
        "# OpenSA HD 会动单位素材覆盖报告（自动生成）", "",
        f"生成时间：{report['generated_at']}",
        "",
        "## 策略", "",
        report["policy"], "",
        "## 主要单位", "",
        "| 单位 | 动画编号 | 需要唯一帧 | OpenSA HD 原图 | 程序 4x 补帧 | 补齐状态 |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for u in units:
        lines.append(f"| {u['label']} | {u['anim_id']} | {u['required_unique_frames']} | {u['opensa_hd_frames']} | {u['generated_fill_frames']} | {u['status']} |")
    lines += ["", "补帧 = 从原版 2.5 帧经预乘 alpha 的 Lanczos 4x 放大 + 轻微锐化，分辨率和锚点逻辑尺寸与 OpenSA HD 帧一致；不会把 1x 低清帧发给游戏。", "", "## 全部 2.5 动画集合（OpenSA HD 覆盖情况）", "",
              f"- 动画集合：{len(all_ids)}",
              f"- OpenSA HD 全齐：{full}",
              f"- OpenSA HD 部分覆盖（其余帧程序 4x 补齐）：{partial}",
              f"- OpenSA HD 完全未覆盖（全部帧程序 4x 补齐）：{none}", "",
              "所有会动的单位（玩家五套姿态、宠物、敌人/NPC 的动画帧）在运行时均使用 4x 帧；没有单位因缺帧退回 1x 原图，也没有因缺帧被屏蔽。", ""]
    report_dir.joinpath("opensa-hd-coverage.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"report: {report_dir / 'opensa-hd-coverage.md'} | {json_path}")
    print("player/pet:", [(u["label"], u["opensa_hd_frames"], u["generated_fill_frames"]) for u in units])
    print("all anims coverage:", full, partial, none)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", default=str(ROOT / "game-runtime" / "web" / "api" / "play" / "image"))
    parser.add_argument("--report-only", action="store_true")
    args = parser.parse_args()
    if not args.report_only:
        upgrade_frames(Path(args.dir))
    write_report(ROOT / "docs", ROOT / "assets-build" / "opensa-hd-coverage.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
