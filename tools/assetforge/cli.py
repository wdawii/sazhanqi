"""Command line entry point for assetforge."""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from . import config
from .audit import build_report, write_report
from .formats.client import ClientCatalog, load_map, map_ids
from .render import render_anim_strip, render_map_region
from .families import load_families
from .server.tables import load_server_data


def cmd_stats(args: argparse.Namespace) -> int:
    cat = ClientCatalog(args.palette)
    data = load_server_data()
    ids = map_ids(config.MAP_DIR)
    print(f"client : {config.CLIENT_ROOT}")
    print(f"  images      {len(cat.adrn):,}")
    print(f"  map ids     {len(cat.adrn.by_map_id):,}")
    print(f"  animations  {len(cat.sprite):,}")
    print(f"  palettes    {len(list(config.PAL_DIR.glob('*.sap')))}")
    print(f"  maps        {len(ids):,}")
    print(f"server : {config.SERVER_DATA}")
    for key, value in data.counts.items():
        print(f"  {key:<11} {value:,}")
    print(f"  monsters with animation: {sum(1 for m in data.monsters.values() if m.anim_id):,}")
    missing = [m.name for m in data.monsters.values() if m.anim_id and m.anim_id not in cat.sprite.anims]
    print(f"  monsters with unknown animation: {len(missing)}")
    if missing:
        print("   ", ", ".join(missing[:10]))
    cat.close()
    return 0


def cmd_audit(args: argparse.Namespace) -> int:
    started = time.time()
    report = build_report(verify=not args.no_verify, processes=args.processes)
    json_path, md_path = write_report(report)
    print(f"report: {json_path}")
    print(f"        {md_path}")
    print(f"gaps: {len(report['gaps'])}")
    for gap in report["gaps"]:
        print("  -", gap)
    print(f"done in {time.time() - started:.1f}s")
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    from .webapp import serve

    serve(port=args.port, host=args.host)
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    cat = ClientCatalog(args.palette)
    data = load_server_data()
    out = Path(args.out) if args.out else config.BUILD_ROOT / "content.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "client": {
            "images": len(cat.adrn),
            "animations": len(cat.sprite),
            "palettes": len(list(config.PAL_DIR.glob("*.sap"))),
        },
        "monsters": [
            {
                "id": m.id, "name": m.name, "level": m.level, "growth": m.growth,
                "anim": m.anim_id, "hp": m.hp, "attack": m.attack,
                "defence": m.defence, "agility": m.agility, "drops": m.drops,
                "elements": m.elements, "status_resist": m.status_resist,
                "pet_skills": m.pet_skills, "rare": m.rare, "critical": m.critical,
                "counter": m.counter, "slot": m.slot, "pet_flag": m.pet_flag,
                "size": m.size, "limit_level": m.limit_level,
            }
            for m in (data.monsters[k] for k in sorted(data.monsters))
        ],
        "items": [
            {
                "id": i.id, "name": i.name, "description": i.description,
                "icon": i.icon, "price": i.price, "attack": i.attack,
                "defence": i.defence, "agility": i.agility, "type": i.type,
                "hp": i.hp, "mp": i.mp, "level": i.level,
            }
            for i in (data.items[k] for k in sorted(data.items))
        ],
        "skills": [
            {"id": s.id, "name": s.name, "description": s.description,
             "code": s.code, "power": s.power, "level": s.level}
            for s in (data.skills[k] for k in sorted(data.skills))
        ],
        "encounters": [
            {"id": e.id, "floor": e.floor, "x1": e.x1, "y1": e.y1, "x2": e.x2,
             "y2": e.y2, "level_min": e.min_level, "level_max": e.max_level,
             "enemies": e.enemies, "weights": e.weights}
            for e in data.encounters
        ],
        "npcs": [
            {"floor": n.floor, "x": n.x, "y": n.y, "graphic": n.graphic,
             "name": n.name, "source": n.source}
            for n in data.npcs
        ],
        "warps": [
            {"src_map": w.src_map, "src_x": w.src_x, "src_y": w.src_y,
             "dst_map": w.dst_map, "dst_x": w.dst_x, "dst_y": w.dst_y}
            for w in data.warps
        ],
        "races": data.race_by_anim,
        "families": load_families(),
        "exp": data.exp_table,
        "maps": [{"id": mid} for mid in map_ids(config.MAP_DIR)],
    }
    out.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {out} ({out.stat().st_size / 1e6:.1f} MB)")
    cat.close()
    return 0


def cmd_shot(args: argparse.Namespace) -> int:
    cat = ClientCatalog(args.palette)
    out = Path(args.out)
    if args.kind == "map":
        data = load_map(config.MAP_DIR, args.id)
        if data is None:
            print("no such map")
            return 2
        img = render_map_region(
            cat, data, args.cx, args.cy, args.w, args.h, scale=args.scale
        )
    else:
        img = render_anim_strip(cat, args.id, args.dir, args.action, scale=args.scale)
        if img is None:
            print("no such animation/action")
            return 2
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    print(f"wrote {out} {img.width}x{img.height}")
    cat.close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="assetforge", description="StoneAge 2.5 asset & data pipeline")
    parser.add_argument("--palette", default="Palet_1.sap", help="palette used for rendering")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("stats", help="print a quick inventory")
    p.set_defaults(func=cmd_stats)

    p = sub.add_parser("audit", help="verify every image and every cross reference")
    p.add_argument("--no-verify", action="store_true", help="skip the full image decode")
    p.add_argument("--processes", type=int, default=None)
    p.set_defaults(func=cmd_audit)

    p = sub.add_parser("serve", help="start the local asset browser")
    p.add_argument("--port", type=int, default=8777)
    p.add_argument("--host", default="127.0.0.1")
    p.set_defaults(func=cmd_serve)

    p = sub.add_parser("export", help="export the imported content tables")
    p.add_argument("--out", default=None)
    p.set_defaults(func=cmd_export)

    p = sub.add_parser("shot", help="render a map region or an animation strip")
    p.add_argument("kind", choices=("map", "anim"))
    p.add_argument("id", type=int)
    p.add_argument("--out", required=True)
    p.add_argument("--cx", type=int, default=40)
    p.add_argument("--cy", type=int, default=60)
    p.add_argument("--w", type=int, default=44)
    p.add_argument("--h", type=int, default=34)
    p.add_argument("--dir", type=int, default=0)
    p.add_argument("--action", type=int, default=0)
    p.add_argument("--scale", type=int, default=2)
    p.set_defaults(func=cmd_shot)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
