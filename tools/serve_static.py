"""Serve the checked-in portable demo with no original game data required.

    python tools/serve_static.py                 # defaults to game-runtime/web
    # → http://127.0.0.1:8790/play/

Only URL mapping and file serving: no game data processing happens here.
"""
from __future__ import annotations

import argparse
import http.server
import re
import socketserver
from pathlib import Path
from urllib.parse import parse_qs, urlparse

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ROOT = PROJECT_ROOT / "game-runtime" / "web"


class Handler(http.server.SimpleHTTPRequestHandler):
    root: Path

    def translate_path(self, path: str) -> str:
        parsed = urlparse(path)
        mapped = self._rewrite(parsed.path, parse_qs(parsed.query))
        return str(self.root / mapped.lstrip("/"))

    @staticmethod
    def _rewrite(path: str, query: dict) -> str:
        if path in ("/", ""):
            return "/index.html"
        if path == "/play" or path == "/play/":
            return "/play/index.html"
        m = re.fullmatch(r"/api/play/map/(\d+)", path)
        if m:
            return f"/api/play/map/{m.group(1)}.json"
        m = re.fullmatch(r"/api/play/map/(\d+)/layers\.bin", path)
        if m:
            return f"/api/play/layers/{m.group(1)}.bin"
        m = re.fullmatch(r"/api/play/battle/bg/(\d+)/\d+/\d+\.png", path)
        if m:
            return f"/api/play/battle/bg/{m.group(1)}/default.png"
        m = re.fullmatch(r"/api/play/encounter/(\d+)/\d+/\d+", path)
        if m:
            return f"/api/play/encounter/{m.group(1)}/default.json"
        m = re.fullmatch(r"/api/play/test-encounter/[0-9,]+", path)
        if m:
            return "/api/play/test-encounter/default.json"
        if path == "/api/play/items":
            return "/api/play/items/all.json"
        if path == "/api/play/weapon-shop":
            return "/api/play/weapon-shop.json"
        if path == "/api/play/skills":
            try:
                lv = int(query.get("lv", ["1"])[0])
            except ValueError:
                lv = 1
            lv = max(1, min(30, lv))
            return f"/api/play/skills/{lv}.json"
        m = re.fullmatch(r"/api/play/minimap/(\d+)\.png", path)
        if m:
            size = query.get("size", ["192"])[0]
            return f"/api/play/minimap/{m.group(1)}/{'620' if size == '620' else '132'}.png"
        return path

    def log_message(self, fmt: str, *args) -> None:  # quiet
        pass


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(DEFAULT_ROOT))
    parser.add_argument("--port", type=int, default=8790)
    args = parser.parse_args()
    root = Path(args.root).resolve()
    if not (root / "play" / "index.html").exists():
        raise SystemExit(f"{root} 不是静态导出目录（缺少 play/index.html）")
    Handler.root = root
    with socketserver.ThreadingTCPServer(("127.0.0.1", args.port), Handler) as httpd:
        print(f"静态 Demo: http://127.0.0.1:{args.port}/play/  (root={root})")
        httpd.serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
