"""Export the playable demo as a self-contained static site.

The client keeps calling `/api/play/...`; a small shim injected into the page
rewrites dynamic URLs (battle floor, encounter, items, skills, minimap) to the
pre-exported files. Everything else is saved under the same path.

The checked-in output lives in game-runtime/web, so a fresh clone can run the
game without the original 1.29 GB client pack or the server tables.

Usage:
    cd tools && python -m assetforge serve --port 8777   # in another shell
    python tools/export_static.py --base http://127.0.0.1:8777 \
        --out game-runtime/web --expand 187
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import shutil
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "game-runtime" / "web"
UI_ART_DIR = ROOT / "docs" / "assets" / "ui"
UI_ART_SRC = (ROOT / ".tools" / "ui-hd-4x") if (ROOT / ".tools" / "ui-hd-4x").is_dir() else UI_ART_DIR
HD_DIR = ROOT / "docs" / "assets" / "hd"

DEMO_MAPS = [1000, 100, 1001, 1002, 1003, 1004, 1005, 1006]
# Player weapon appearances (unarmed/axe/club/spear/bow), starter pet 巴朵兰恩
# and the alternate player/pet sets all need their world + battle actions.
PLAYER_ANIMS = [100001, 100250, 100373, 100020, 100021, 100022, 100023, 100024]
# 20 selectable player portraits now use the styled unit-image namespace.
PLAYER_PREVIEW_ANIMS = (10201, 11729, 13257, 14785, 16313, 17841, 19369, 20897, 22425, 23953,
                         25481, 27009, 28537, 30065, 31593, 33121, 34649, 36177, 37705, 39233)
# 0 attack, 3 idle, 4 walk, plus battle reactions: 1 hurt, 2 down, 9 fail, 10 guard.
ACTIONS = (0, 1, 2, 3, 4, 9, 10, 12)  # 12 = original THROW (thrown axe)
BGM = ["sabgm_s0", "sabgm_f0", "sabgm_b0"]
SE = ["sap_02", "sad_01"]
# Smoke-test / visual-test roster. The dynamic endpoint is random; the static
# bundle keeps one deterministic response under /api/play/test-encounter/.
TEST_ENCOUNTER = "251,261"

SHIM = r"""
<script>
(function () {
  window.__STATIC__ = true;
  function rewrite(u) {
    try {
      var url = new URL(u, location.href), p = url.pathname, q = url.searchParams, m;
      if ((m = p.match(/^\/api\/play\/battle\/bg\/(\d+)\/\d+\/\d+\.png$/)))
        return '/api/play/battle/bg/' + m[1] + '/default.png';
      if ((m = p.match(/^\/api\/play\/encounter\/(\d+)\/\d+\/\d+$/)))
        return '/api/play/encounter/' + m[1] + '/default.json';
      if ((m = p.match(/^\/api\/play\/test-encounter\/[0-9,]+$/)))
        return '/api/play/test-encounter/default.json';
      if ((m = p.match(/^\\/api\\/play\\/map\\/(\\d+)$/))) return '/api/play/map/' + m[1] + '.json';
      if ((m = p.match(/^\\/api\\/play\\/map\\/(\\d+)\\/layers\\.bin$/)))
        return '/api/play/layers/' + m[1] + '.bin';
      if (p === '/api/play/items') return '/api/play/items/all.json';
      if (p === '/api/play/weapon-shop') return '/api/play/weapon-shop.json';
      if (p === '/api/play/skills') {
        var lv = Math.max(1, Math.min(30, parseInt(q.get('lv') || '1', 10) || 1));
        return '/api/play/skills/' + lv + '.json';
      }
      if ((m = p.match(/^\/api\/play\/minimap\/(\d+)\.png$/))) {
        return '/api/play/minimap/' + m[1] + '/' + (q.get('size') === '620' ? '620' : '132') + '.png';
      }
    } catch (e) {}
    return u;
  }
  var of = window.fetch.bind(window);
  window.fetch = function (u, o) { return of(typeof u === 'string' ? rewrite(u) : u, o); };
  var d = Object.getOwnPropertyDescriptor(HTMLImageElement.prototype, 'src');
  Object.defineProperty(HTMLImageElement.prototype, 'src', {
    configurable: true,
    get: function () { return d.get.call(this); },
    set: function (v) { d.set.call(this, rewrite(v)); }
  });
})();
</script>
"""


OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
_FETCH_CACHE: dict[str, bytes | None] = {}


def fetch(base: str, path: str) -> bytes | None:
    key = base + path
    if key in _FETCH_CACHE:
        return _FETCH_CACHE[key]
    try:
        req = urllib.request.Request(base + path, headers={"User-Agent": "assetforge-export"})
        with OPENER.open(req, timeout=120) as r:
            data = r.read()
    except urllib.error.HTTPError:
        data = None
    except Exception:
        data = None
    _FETCH_CACHE[key] = data
    return data


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="http://127.0.0.1:8777")
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--html-only", action="store_true", help="只刷新页面，不重新抓取素材")
    parser.add_argument("--expand", type=int, default=0, help="从 Demo 城镇沿传送点扩展 N 张地图")
    args = parser.parse_args()
    base = args.base.rstrip("/")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    saved = 0
    if args.html_only:
        html = fetch(base, "/play")
        if not html:
            raise SystemExit("无法获取 /play 页面")
        text = html.decode("utf-8").replace("<body>", "<body>\n" + SHIM, 1)
        (out / "play").mkdir(parents=True, exist_ok=True)
        (out / "play" / "index.html").write_text(text, encoding="utf-8")
        print("已刷新静态页面：", out / "play" / "index.html")
        return 0
    jobs: list[tuple[str, bytes, str]] = []
    written: set[str] = set()

    def put(path: str, data: bytes | None, ctype: str = "application/octet-stream") -> bool:
        nonlocal saved
        if not data:
            return False
        if path in written:
            return True
        target = out / path.lstrip("/")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        written.add(path)
        saved += 1
        return True

    # 100504 is the original flying-axe projectile effect used by action12 THROW.
    anim_ids: set[int] = set(PLAYER_ANIMS) | {100504}
    item_ids: set[int] = {0, 2080}
    maps_meta: dict[int, dict] = {}
    map_raw: dict[int, bytes] = {}

    def map_bytes(mid: int) -> bytes | None:
        if mid not in map_raw:
            data = fetch(base, f"/api/play/map/{mid}")
            if data:
                map_raw[mid] = data
        return map_raw.get(mid)

    if args.expand:
        order: list[int] = []
        queue: list[int] = list(DEMO_MAPS)
        while queue and len(order) < args.expand:
            mid = queue.pop(0)
            if mid in order:
                continue
            data = map_bytes(mid)
            if not data:
                continue
            order.append(mid)
            try:
                for w in json.loads(data).get("warps", []):
                    dst = w.get("dst_map")
                    if dst and dst not in order:
                        queue.append(int(dst))
            except Exception:
                pass
        print(f"扩展地图 {len(order)} 张：{order}")
    else:
        order = list(DEMO_MAPS)

    for map_id in order:
        raw = map_bytes(map_id)
        if not raw:
            continue
        put(f"/api/play/map/{map_id}.json", raw, "application/json")
        put(f"/api/play/layers/{map_id}.bin", fetch(base, f"/api/play/map/{map_id}/layers.bin"))
        info = json.loads(raw)
        maps_meta[map_id] = info
        for tid in info.get("tiles", {}):
            put(f"/api/play/tile/{tid}.png", fetch(base, f"/api/play/tile/{tid}.png"), "image/png")
        for npc in info.get("npcs", []):
            e, s = npc["e"], npc["s"]
            npc_raw = fetch(base, f"/api/play/npc/{map_id}/{e}/{s}")
            if npc_raw:
                put(f"/api/play/npc/{map_id}/{e}/{s}", npc_raw, "application/json")
                try:
                    d = json.loads(npc_raw)
                    for it in d.get("shop", []):
                        item_ids.add(int(it["id"]))
                except Exception:
                    pass
            g = npc.get("graphic")
            if g:
                graw = fetch(base, f"/api/play/graphic/{g}")
                if graw:
                    put(f"/api/play/graphic/{g}", graw, "application/json")
                    try:
                        img = json.loads(graw).get("image")
                        if img is not None:
                            put(f"/api/play/image/{img}.png", fetch(base, f"/api/play/image/{img}.png"), "image/png")
                            if json.loads(graw).get("unitStyle") == "soft-focus":
                                put(f"/api/play/unit-image/{img}.png", fetch(base, f"/api/play/unit-image/{img}.png"), "image/png")
                    except Exception:
                        pass
        # sample encounters to learn monster animations and keep one per map
        spawn = info.get("spawn") or {"e": info.get("width", 40) // 2, "s": info.get("height", 40) // 2}
        # A static bundle has one encounter per map; use a level-1 roll so a
        # fresh character can win it (the live server still scales by level).
        default_enc = fetch(base, f"/api/play/encounter/{map_id}/{spawn['e']}/{spawn['s']}?lv=1")
        if not default_enc:
            w, h = int(info.get("width", 40)), int(info.get("height", 40))
            for e in range(6, w - 6, 8):
                for s in range(6, h - 6, 8):
                    default_enc = fetch(base, f"/api/play/encounter/{map_id}/{e}/{s}?lv=1")
                    if default_enc:
                        break
                if default_enc:
                    break
        if default_enc:
            put(f"/api/play/encounter/{map_id}/default.json", default_enc, "application/json")
            try:
                for en in json.loads(default_enc).get("enemies", []):
                    if en.get("anim"):
                        anim_ids.add(int(en["anim"]))
            except Exception:
                pass
        put(f"/api/play/battle/bg/{map_id}/default.png",
            fetch(base, f"/api/play/battle/bg/{map_id}/{spawn['e']}/{spawn['s']}.png"), "image/png")
        put(f"/api/play/minimap/meta/{map_id}.json", fetch(base, f"/api/play/minimap/meta/{map_id}.json"), "application/json")
        put(f"/api/play/minimap/{map_id}/620.png", fetch(base, f"/api/play/minimap/{map_id}.png?size=620&fit=1"), "image/png")
        put(f"/api/play/minimap/{map_id}/132.png", fetch(base, f"/api/play/minimap/{map_id}.png?size=132&fit=1"), "image/png")
        put(f"/api/play/townspawn/{map_id}", fetch(base, f"/api/play/townspawn/{map_id}"), "application/json")

    # Deterministic dev/test roster used by the forced battle checks.
    test_enc = fetch(base, f"/api/play/test-encounter/{TEST_ENCOUNTER}?lv=1")
    if test_enc:
        put("/api/play/test-encounter/default.json", test_enc, "application/json")
        try:
            for en in json.loads(test_enc).get("enemies", []):
                if en.get("anim"):
                    anim_ids.add(int(en["anim"]))
        except Exception:
            pass

    # animations: player, pet and every monster that can appear in the demo maps
    for anim in sorted(anim_ids):
        for d in range(8):
            for action in ACTIONS:
                raw = fetch(base, f"/api/play/anim/{anim}/{d}/{action}.json")
                if not raw:
                    continue
                put(f"/api/play/anim/{anim}/{d}/{action}.json", raw, "application/json")
                try:
                    for fr in json.loads(raw).get("frames", []):
                        img = fr.get("image")
                        if img is not None:
                            if fr.get("unitStyle") == "soft-focus":
                                # 4x Soft Focus overlay lives in its own static
                                # namespace so original NPC/tile images with a
                                # shared ADRN id are not rewritten accidentally.
                                put(f"/api/play/unit-image/{img}.png", fetch(base, f"/api/play/unit-image/{img}.png"), "image/png")
                            else:
                                put(f"/api/play/image/{img}.png", fetch(base, f"/api/play/image/{img}.png"), "image/png")
                except Exception:
                    pass

    # Player/title avatars request unit-image previews (fallback remains original).
    for preview in PLAYER_PREVIEW_ANIMS:
        put(f"/api/play/unit-image/{preview}.png", fetch(base, f"/api/play/unit-image/{preview}.png"), "image/png")

    # Global test weapon shop (bottom-bar 商店 / B key): 7 types x 20 tiers.
    shop_raw = fetch(base, "/api/play/weapon-shop")
    if shop_raw:
        put("/api/play/weapon-shop.json", shop_raw, "application/json")
        try:
            for it in json.loads(shop_raw).get("items", []):
                if it.get("id") is not None:
                    item_ids.add(int(it["id"]))
        except Exception:
            pass

    # items (metadata + icons)
    ids = sorted(item_ids)
    merged: list[dict] = []
    for i in range(0, len(ids), 30):
        chunk = ids[i:i + 30]
        raw = fetch(base, "/api/play/items?ids=" + ",".join(str(x) for x in chunk))
        if raw:
            try:
                merged.extend(json.loads(raw).get("items", []))
            except Exception:
                pass
    put("/api/play/items/all.json", json.dumps({"items": merged}, ensure_ascii=False).encode(), "application/json")
    for item_id in ids:
        put(f"/api/play/item/{item_id}.png", fetch(base, f"/api/play/item/{item_id}.png"), "image/png")

    # skills for every level the player can reach in the demo
    for lv in range(1, 31):
        raw = fetch(base, f"/api/play/skills?lv={lv}")
        if raw:
            put(f"/api/play/skills/{lv}.json", raw, "application/json")

    put("/api/play/towns", fetch(base, "/api/play/towns"), "application/json")
    # World atlas / wild-pet directory.  Dynamic has all 703 maps; a static
    # bundle only advertises the maps that were actually exported.
    world_raw = fetch(base, "/api/play/world")
    if world_raw:
        try:
            wd = json.loads(world_raw.decode("utf-8"))
            exported = set(order)
            wd["maps"] = [m for m in wd.get("maps", []) if int(m.get("id", -1)) in exported]
            reg = {}
            for m in wd["maps"]:
                r = reg.setdefault(m.get("island", "其他区域"), {"island": m.get("island", "其他区域"), "maps": 0, "npcs": 0, "wild_maps": 0})
                r["maps"] += 1
                r["npcs"] += int(m.get("npc_count", 0))
                if m.get("wild"):
                    r["wild_maps"] += 1
            wd["regions"] = sorted(reg.values(), key=lambda x: (-x["maps"], x["island"]))
            sm = wd.setdefault("summary", {})
            sm["maps"] = len(wd["maps"])
            sm["islands"] = len(reg)
            sm["npcs"] = sum(int(m.get("npc_count", 0)) for m in wd["maps"])
            sm["portals"] = sum(int(m.get("portal_count", 0)) for m in wd["maps"])
            sm["wild_maps"] = sum(1 for m in wd["maps"] if m.get("wild"))
            sm["wild_species"] = len({w.get("id") for m in wd["maps"] for w in m.get("wild", [])})
            sm["original_reachable_maps"] = sum(1 for m in wd["maps"] if m.get("original_reachable"))
            sm["travelable_maps"] = sum(1 for m in wd["maps"] if m.get("travelable") is not False)
            world_raw = json.dumps(wd, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        except Exception:
            pass
    put("/api/play/world", world_raw, "application/json")
    for name in BGM:
        put(f"/api/play/audio/bgm/{name}.wav", fetch(base, f"/api/play/audio/bgm/{name}.wav"), "audio/wav")
    for name in SE:
        put(f"/api/play/audio/se/{name}.wav", fetch(base, f"/api/play/audio/se/{name}.wav"), "audio/wav")

    # UI art and HD sprite overrides are tracked source assets in docs/assets.
    # Copy them into the runtime bundle so the static server needs only this tree.
    for label, src_dir, dest_rel in (
        ("uiart", UI_ART_SRC, "api/play/uiart"),
        ("hd", HD_DIR, "api/play/hd"),
    ):
        copied = 0
        if src_dir.is_dir():
            for src in sorted(src_dir.iterdir()):
                if not src.is_file() or src.suffix.lower() not in (".png", ".json"):
                    continue
                dst = out / dest_rel / src.name
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
                written.add(f"/{dest_rel}/{src.name}")
                saved += 1
                copied += 1
        print(f"copied {label}: {copied} files")

    html = fetch(base, "/play")
    if not html:
        raise SystemExit("无法获取 /play 页面")
    text = html.decode("utf-8")
    text = text.replace("<body>", "<body>\n" + SHIM, 1)
    (out / "play").mkdir(parents=True, exist_ok=True)
    (out / "play" / "index.html").write_text(text, encoding="utf-8")
    (out / "index.html").write_text(
        '<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=play/">'
        '<title>石器时代 2.5 Demo</title><a href="play/">进入 Demo</a>', encoding="utf-8")

    manifest = {
        "format": 1,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "source": base,
        "maps": sorted(order),
        "ui_art_files": len(list((out / "api" / "play" / "uiart").glob("*.png"))) if (out / "api" / "play" / "uiart").is_dir() else 0,
        "hd_files": len(list((out / "api" / "play" / "hd").glob("*"))) if (out / "api" / "play" / "hd").is_dir() else 0,
    }
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    total = sum(p.stat().st_size for p in out.rglob("*") if p.is_file())
    print(f"静态站已导出：{out}（{saved} 个文件，{total/1024/1024:.1f} MB）")
    print("运行：python tools/serve_static.py --root", out, "然后打开 http://127.0.0.1:8790/play/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
