"""Full-pipeline audit: decode every image, check every reference, write a report."""
from __future__ import annotations

import json
import os
import time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from . import config
from .formats.client import AdrnArchive, RealArchive, load_map, map_ids
from .server.tables import load_server_data

_W: dict[str, object] = {}


def _worker_init() -> None:
    _W["adrn"] = AdrnArchive(config.ADRN)
    _W["real"] = RealArchive(config.REAL)


def _worker_check(indices: list[int]) -> tuple[int, list[tuple[int, str]]]:
    adrn: AdrnArchive = _W["adrn"]  # type: ignore[assignment]
    real: RealArchive = _W["real"]  # type: ignore[assignment]
    failures: list[tuple[int, str]] = []
    for i in indices:
        rec = adrn[i]
        try:
            block = real.decode(rec.offset)
            if len(block.indices) != block.width * block.height:
                failures.append((i, "pixel count mismatch"))
        except Exception as exc:  # noqa: BLE001 - report, never abort
            failures.append((i, f"{type(exc).__name__}: {exc}"))
    return len(indices), failures


def verify_images(processes: int | None = None, chunk: int = 2000) -> dict:
    adrn = AdrnArchive(config.ADRN)
    total = len(adrn)
    started = time.time()
    failures: list[tuple[int, str]] = []

    # The Windows sandbox used during development forbids the named pipes
    # multiprocessing needs, so fall back to an in-process sweep.
    pool = None
    try:
        from multiprocessing import Pool

        processes = processes or min(8, os.cpu_count() or 4)
        if processes > 1:
            pool = Pool(processes=processes, initializer=_worker_init)
    except (PermissionError, OSError):
        pool = None

    if pool is None:
        real = RealArchive(config.REAL)
        for i in range(total):
            rec = adrn[i]
            try:
                block = real.decode(rec.offset)
                if len(block.indices) != block.width * block.height:
                    failures.append((i, "pixel count mismatch"))
            except Exception as exc:  # noqa: BLE001
                failures.append((i, f"{type(exc).__name__}: {exc}"))
            if i and i % 20000 == 0:
                print(f"  decoded {i:,}/{total:,} ({time.time() - started:.0f}s)", flush=True)
        real.close()
        return {
            "total": total,
            "decoded": total,
            "failures": len(failures),
            "failure_sample": failures[:50],
            "seconds": round(time.time() - started, 1),
            "processes": 1,
        }

    chunks = [list(range(start, min(start + chunk, total))) for start in range(0, total, chunk)]
    done = 0
    try:
        with pool:
            for count, bad in pool.imap_unordered(_worker_check, chunks, chunksize=1):
                done += count
                failures.extend(bad)
                if done % 20000 < chunk:
                    print(f"  decoded {done:,}/{total:,} ({time.time() - started:.0f}s)", flush=True)
    finally:
        pool.terminate()
    return {
        "total": total,
        "decoded": done,
        "failures": len(failures),
        "failure_sample": failures[:50],
        "seconds": round(time.time() - started, 1),
        "processes": processes or 1,
    }


def audit_maps(known_map_ids: set[int]) -> dict:
    ids = map_ids(config.MAP_DIR)
    total_cells = 0
    unique_tiles: set[int] = set()
    unresolved: set[int] = set()
    per_map_unresolved: list[tuple[int, int]] = []
    layer_counts = Counter()
    missing_map: list[int] = []
    for mid in ids:
        data = load_map(config.MAP_DIR, mid)
        if data is None:
            missing_map.append(mid)
            continue
        total_cells += data.cell_count
        for layer in (data.ground, data.objects):
            arr = np.array(layer, dtype=np.uint16)
            non_zero = arr[arr != 0]
            layer_counts["cells"] += int(arr.size)
            layer_counts["non_zero"] += int(non_zero.size)
            unique_tiles.update(int(x) for x in np.unique(non_zero).tolist())
        bad = [t for t in unique_tiles if t not in known_map_ids and t != 0]
        # recompute per-map against the global known table
        local_bad = 0
        for layer in (data.ground, data.objects):
            arr = np.array(layer, dtype=np.uint16)
            nz = np.unique(arr[arr != 0])
            local_bad += int(sum(1 for t in nz.tolist() if t not in known_map_ids))
        if local_bad:
            per_map_unresolved.append((mid, local_bad))
        unresolved.update(bad)
    per_map_unresolved.sort(key=lambda t: -t[1])
    return {
        "maps": len(ids),
        "missing_map_data": missing_map[:20],
        "cells": total_cells,
        "unique_tiles": len(unique_tiles),
        "unresolved_tiles": sorted(unresolved)[:50],
        "unresolved_tile_count": len(unresolved),
        "maps_with_unresolved": len(per_map_unresolved),
        "worst_maps": per_map_unresolved[:10],
        "layer_counts": dict(layer_counts),
    }


def audit_assets() -> dict:
    adrn = AdrnArchive(config.ADRN)
    from .formats.client import SpriteArchive

    sprite = SpriteArchive(config.SPR, config.SPR_ADRN)
    frames = 0
    unique_frames: set[int] = set()
    bad_frames = 0
    sentinel_frames = 0
    actions = 0
    for anim in sprite.anims.values():
        actions += len(anim)
        for act in anim:
            for fid in act.frames:
                if fid == 0xFFFFFFFF:
                    sentinel_frames += 1
                    continue
                frames += 1
                unique_frames.add(fid)
                if fid >= len(adrn) or fid < 0:
                    bad_frames += 1
    versions: Counter[int] = Counter()
    real = RealArchive(config.REAL)
    for i in range(0, len(adrn), max(1, len(adrn) // 500)):
        try:
            block = real.decode(adrn[i].offset)
            versions[block.version] += 1
        except Exception:  # noqa: BLE001
            versions["error"] += 1
    real.close()
    return {
        "images": len(adrn),
        "map_ids": len(adrn.by_map_id),
        "map_id_duplicates": adrn.map_id_duplicates,
        "animations": len(sprite.anims),
        "actions": actions,
        "frames": frames,
        "unique_frames": len(unique_frames),
        "bad_frame_refs": bad_frames,
        "sentinel_frames": sentinel_frames,
        "version_sample": dict(versions),
        "palettes": len(list(config.PAL_DIR.glob("*.sap"))),
    }


def audit_server(map_files: set[int]) -> dict:
    data = load_server_data()
    from .formats.client import SpriteArchive

    sprite = SpriteArchive(config.SPR, config.SPR_ADRN)
    maps = map_files
    anim_ids = set(sprite.anims)
    image_count = len(AdrnArchive(config.ADRN))

    monsters_no_anim = [m.id for m in data.monsters.values() if not m.anim_id]
    monsters_bad_anim = [m.id for m in data.monsters.values() if m.anim_id and m.anim_id not in anim_ids]
    npc_static = [n for n in data.npcs if n.graphic and n.graphic not in anim_ids and 0 <= n.graphic < image_count]
    npc_anim = sum(1 for n in data.npcs if n.graphic and n.graphic in anim_ids)
    npcs_bad_graphics = [
        n.name or n.source for n in data.npcs
        if n.graphic and n.graphic not in anim_ids and not (0 <= n.graphic < image_count)
    ]
    npcs_missing_floor = [f"{n.name}@{n.floor}" for n in data.npcs if n.floor not in maps]
    enc_bad_floor = sorted({e.floor for e in data.encounters if e.floor not in maps})
    enc_bad_enemy = sorted({eid for e in data.encounters for eid in e.enemies if eid not in data.monsters})
    warp_bad = sum(1 for w in data.warps if w.src_map not in maps or w.dst_map not in maps)
    items_no_icon = sum(1 for it in data.items.values() if not it.icon)
    return {
        "counts": data.counts,
        "monsters_without_anim": len(monsters_no_anim),
        "monsters_bad_anim": len(monsters_bad_anim),
        "monsters_bad_anim_sample": monsters_bad_anim[:20],
        "npcs_bad_graphics": len(npcs_bad_graphics),
        "npcs_bad_graphics_sample": npcs_bad_graphics[:10],
        "npcs_static_images": len(npc_static),
        "npcs_anim": npc_anim,
        "npcs_missing_floor": len(npcs_missing_floor),
        "npcs_missing_floor_sample": npcs_missing_floor[:10],
        "encounters_bad_floor": len(enc_bad_floor),
        "encounters_bad_enemy": len(enc_bad_enemy),
        "encounters_bad_enemy_sample": enc_bad_enemy[:20],
        "warps_bad_map": warp_bad,
        "items_without_icon": items_no_icon,
        "missing_files": data.missing,
    }


def build_report(verify: bool = True, processes: int | None = None) -> dict:
    started = time.time()
    client = audit_assets()
    tile_ids = set(AdrnArchive(config.ADRN).by_map_id)
    map_files = set(map_ids(config.MAP_DIR))
    client["map_files"] = len(map_files)
    maps = audit_maps(tile_ids)
    server = audit_server(map_files)
    result: dict = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "client": client,
        "maps": maps,
        "server": server,
    }
    if verify:
        print("full image verification...", flush=True)
        result["verify"] = verify_images(processes)
    result["seconds"] = round(time.time() - started, 1)
    result["gaps"] = _gaps(client, maps, server, result.get("verify"))
    return result


def _gaps(client: dict, maps: dict, server: dict, verify: dict | None) -> list[str]:
    gaps = []
    if verify and verify["failures"]:
        gaps.append(f"{verify['failures']} 张图片解码失败（见 failure_sample）")
    if maps["unresolved_tile_count"]:
        gaps.append(f"{maps['unresolved_tile_count']} 种地图地块在图片表中找不到")
    if maps["missing_map_data"]:
        gaps.append(f"{len(maps['missing_map_data'])} 张地图缺少 DAT")
    if server["monsters_bad_anim"]:
        gaps.append(f"{server['monsters_bad_anim']} 个怪物引用了不存在的动画")
    if server["npcs_bad_graphics"]:
        gaps.append(f"{server['npcs_bad_graphics']} 个 NPC 外观动画缺失")
    if server["npcs_missing_floor"]:
        gaps.append(f"{server['npcs_missing_floor']} 个 NPC 所在地图缺失")
    if server["encounters_bad_floor"]:
        gaps.append(f"{server['encounters_bad_floor']} 个遇敌区域的地图号缺失")
    if server["encounters_bad_enemy"]:
        gaps.append(f"{server['encounters_bad_enemy']} 个遇敌引用了不存在的怪物")
    if server["warps_bad_map"]:
        gaps.append(f"{server['warps_bad_map']} 条传送指向缺失地图")
    return gaps


def write_report(report: dict, out_dir: Path | None = None) -> tuple[Path, Path]:
    out_dir = out_dir or config.BUILD_ROOT
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "audit.json"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    c = report["client"]
    m = report["maps"]
    s = report["server"]
    lines = [
        "# P0 资产与数据审计报告",
        "",
        f"生成时间：{report['generated_at']}    耗时：{report['seconds']}s",
        "",
        "## 客户端",
        "",
        f"- 图片记录：{c['images']:,}",
        f"- 地图编号条目（地块/物件 ID）：{c['map_ids']:,}（重复 {c['map_id_duplicates']}）",
        f"- 地图文件：{c.get('map_files', 0):,}",
        f"- 动画：{c['animations']:,} 套 / {c['actions']:,} 个动作 / {c['frames']:,} 帧（唯一 {c['unique_frames']:,}）",
        f"- 空帧占位（0xFFFFFFFF）：{c.get('sentinel_frames', 0):,}",
        f"- 调色板：{c['palettes']} 套",
        f"- 动画帧越界引用：{c['bad_frame_refs']}",
        "",
        "## 地图",
        "",
        f"- 地图文件：{m['maps']:,}，格子总数：{m['cells']:,}",
        f"- 唯一种类地块：{m['unique_tiles']:,}",
        f"- 无法解析的地块种类：{m['unresolved_tile_count']}",
        f"- 含未解析地块的地图：{m['maps_with_unresolved']}",
        "",
        "## 服务端数据",
        "",
        f"- 怪物 {s['counts']['monsters']:,} / 道具 {s['counts']['items']:,} / 技能 {s['counts']['skills']:,}",
        f"- 遇敌区域 {s['counts']['encounters']:,} / NPC {s['counts']['npcs']:,} / 传送 {s['counts']['warps']:,}",
        f"- 无动画怪物：{s['monsters_without_anim']}；动画缺失：{s['monsters_bad_anim']}",
        f"- NPC 外观：动画 {s['npcs_anim']} / 静态图 {s['npcs_static_images']} / 缺失 {s['npcs_bad_graphics']}",
        f"- NPC 所在地图缺失：{s['npcs_missing_floor']}",
        f"- 遇敌地图缺失：{s['encounters_bad_floor']}；遇敌怪物缺失：{s['encounters_bad_enemy']}",
        f"- 传送目标缺失：{s['warps_bad_map']}",
        "",
    ]
    if "verify" in report:
        v = report["verify"]
        lines += [
            "## 全量解码",
            "",
            f"- 解码 {v['decoded']:,}/{v['total']:,}，失败 {v['failures']}，用时 {v['seconds']}s（{v['processes']} 进程）",
            "",
        ]
    lines.append("## 缺口清单")
    lines.append("")
    if report["gaps"]:
        lines += [f"- {g}" for g in report["gaps"]]
    else:
        lines.append("- 无")
    md_path = out_dir / "P0-audit.md"
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return json_path, md_path
