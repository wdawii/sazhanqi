"""Standalone game runtime backed by the game-content SQLite database.

Every content response (maps, NPCs, skills, animations, items, encounters,
towns, drops and shops) comes from content.db.  The web directory holds only
code and media files registered in the database's runtime_assets manifest.
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import queue
import re
import sys
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from game_content import GameContent  # noqa: E402


class ZipMediaPack:
    """A small pool of ZIP readers for concurrent local asset requests."""

    def __init__(self, path: Path, pool_size: int = 4):
        self.path = path.resolve()
        with zipfile.ZipFile(self.path) as probe:
            self.names = frozenset(probe.namelist())
        self._handles = []
        self._pool = queue.LifoQueue(maxsize=pool_size)
        for _ in range(pool_size):
            handle = zipfile.ZipFile(self.path, "r")
            self._handles.append(handle)
            self._pool.put(handle)

    def read(self, relative: str) -> bytes | None:
        if relative not in self.names:
            return None
        handle = self._pool.get()
        try:
            return handle.read(relative)
        except (KeyError, OSError, EOFError, RuntimeError, zipfile.BadZipFile):
            return None
        finally:
            self._pool.put(handle)

    def close(self) -> None:
        for handle in self._handles:
            try:
                handle.close()
            except OSError:
                pass


class RuntimeApp:
    def __init__(self, web_root: Path, db_path: Path, media_root: Path | None = None,
                 media_pack: Path | None = None):
        self.web_root = web_root.resolve()
        self.db_path = db_path.resolve()
        self.media_root = media_root.resolve() if media_root is not None else None
        self.media_pack = ZipMediaPack(media_pack) if media_pack is not None else None
        self.db = GameContent(self.db_path)

    def close(self) -> None:
        self.db.close()
        if self.media_pack is not None:
            self.media_pack.close()

    def find_asset(self, relative: str) -> Path | None:
        """Resolve a registered asset from the code root or the shared media root."""
        roots = [self.web_root]
        if self.media_root is not None and self.media_root != self.web_root:
            roots.append(self.media_root)
        for root in roots:
            candidate = (root / relative).resolve()
            try:
                candidate.relative_to(root)
            except ValueError:
                continue
            if candidate.is_file():
                return candidate
        return None

    def read_asset(self, relative: str) -> bytes | None:
        """Read a registered asset from a loose root first, then the ZIP pack."""
        path = self.find_asset(relative)
        if path is not None:
            try:
                return path.read_bytes()
            except OSError:
                return None
        if self.media_pack is not None:
            return self.media_pack.read(relative)
        return None

    def contents(self) -> dict:
        summary = self.db.client_summary()
        runtime = self.db.meta("runtime_counts")
        if runtime:
            summary["runtime"] = json.loads(runtime)
        return summary

    def encounter(self, map_id: int, e: int, s: int, held: set[int],
                  player_level: int | None = None):
        return self.db.roll_encounter(map_id, e, s, held, player_level)


APP: RuntimeApp


class Handler(BaseHTTPRequestHandler):
    server_version = "StoneAgeGame/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def _send(self, data: bytes, content_type: str, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    def _json(self, payload, status: int = 200) -> None:
        self._send(json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                   "application/json; charset=utf-8", status)

    def _json_text(self, text: str, status: int = 200) -> None:
        self._send(text.encode("utf-8"), "application/json; charset=utf-8", status)

    def _file_response(self, path: Path) -> None:
        try:
            relative = path.relative_to(APP.web_root).as_posix()
        except ValueError:
            self._not_found()
            return
        # Code and media are allowed only when registered in the database.
        if not APP.db.runtime_asset(relative):
            self._not_found()
            return
        data = APP.read_asset(relative)
        if data is None:
            self._not_found()
            return
        suffix = Path(relative).suffix.lower()
        if suffix == ".bin":
            ctype = "application/octet-stream"
        elif suffix in (".html", ".htm"):
            ctype = "text/html; charset=utf-8"
        elif suffix in (".js", ".mjs"):
            ctype = "text/javascript; charset=utf-8"
        elif suffix == ".css":
            ctype = "text/css; charset=utf-8"
        elif suffix in (".json", ""):
            ctype = "application/json; charset=utf-8"
        else:
            ctype = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
        self._send(data, ctype)

    def _not_found(self) -> None:
        self._json({"error": "not found"}, 404)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = {k: v[0] for k, v in parse_qs(parsed.query).items()}

        if path == "/":
            self.send_response(302)
            self.send_header("Location", "/play/")
            self.end_headers()
            return
        if path == "/play":
            self.send_response(302)
            self.send_header("Location", "/play/")
            self.end_headers()
            return
        if path == "/api/play/content":
            self._json(APP.contents())
            return

        m = re.fullmatch(r"/api/play/encounter/(\d+)/(\d+)/(\d+)", path)
        if m:
            held = set()
            for token in query.get("items", "").split(","):
                if token.strip().isdigit():
                    held.add(int(token))
            level_token = query.get("lv", "")
            player_level = (int(level_token)
                            if level_token.isdigit() and int(level_token) > 0 else None)
            payload = APP.encounter(int(m.group(1)), int(m.group(2)),
                                    int(m.group(3)), held, player_level)
            if payload is None:
                self._json({"error": "no encounter"}, 404)
            else:
                self._json(payload)
            return
        m = re.fullmatch(r"/api/play/test-encounter/([0-9,]+)", path)
        if m:
            payload = APP.db.test_encounter(m.group(1), int(query.get("lv", 1)))
            if payload is None:
                self._json({"error": "no test encounter"}, 404)
            else:
                self._json(payload)
            return

        m = re.fullmatch(r"/api/play/map/(\d+)", path)
        if m:
            data = APP.db.runtime_map(int(m.group(1)))
            if data is None:
                self._not_found()
            else:
                self._json_text(data[0])
            return
        m = re.fullmatch(r"/api/play/map/(\d+)/layers\.bin", path)
        if m:
            data = APP.db.runtime_map(int(m.group(1)))
            if data is None:
                self._not_found()
            else:
                self._send(data[1], "application/octet-stream")
            return
        m = re.fullmatch(r"/api/play/npc/(\d+)/(\d+)/(\d+)", path)
        if m:
            text = APP.db.runtime_npc(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            if text is None:
                self._not_found()
            else:
                self._json_text(text)
            return

        if path in ("/api/play/world", "/api/play/towns"):
            name = path.rsplit("/", 1)[-1]
            text = APP.db.runtime_blob(name)
            if text is None:
                self._not_found()
            else:
                self._json_text(text)
            return
        m = re.fullmatch(r"/api/play/townspawn/(\d+)", path)
        if m:
            text = APP.db.runtime_townspawn(int(m.group(1)))
            if text is None:
                self._not_found()
            else:
                self._json_text(text)
            return

        if path in ("/api/play/weapon-shop", "/api/play/weapon-shop.json"):
            text = APP.db.runtime_blob("weapon-shop")
            if text is None:
                self._not_found()
            else:
                self._json_text(text)
            return
        if path == "/api/play/items":
            ids = [int(v) for v in query.get("ids", "").split(",") if v.strip().isdigit()]
            self._json({"items": APP.db.items(ids[:40])})
            return
        if path in ("/api/play/items/all.json", "/api/play/items/all"):
            self._json({"items": APP.db.all_items()})
            return
        if path == "/api/play/skills":
            lv = max(1, min(30, int(query.get("lv", 1) or 1)))
            text = APP.db.runtime_skill(lv)
            if text is None:
                self._not_found()
            else:
                self._json_text(text)
            return

        m = re.fullmatch(r"/api/play/anim/(\d+)/(\d+)/(\d+)\.json", path)
        if m:
            text = APP.db.runtime_animation(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            if text is None:
                self._not_found()
            else:
                self._json_text(text)
            return

        m = re.fullmatch(r"/api/play/battle/theme/(\d+)/(\d+)/(\d+)", path)
        if m:
            theme = APP.db.battle_theme(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            self._json({"theme": theme})
            return
        m = re.fullmatch(r"/api/play/battle/bg/(\d+)/\d+/\d+\.png", path)
        if m:
            self._file_response(APP.web_root / "api" / "play" / "battle" / "bg"
                                / m.group(1) / "default.png")
            return
        m = re.fullmatch(r"/api/play/minimap/(\d+)\.png", path)
        if m:
            size = "620" if query.get("size") == "620" else "132"
            self._file_response(APP.web_root / "api" / "play" / "minimap"
                                / m.group(1) / (size + ".png"))
            return

        m = re.fullmatch(r"/api/play/graphic/(\d+)", path)
        if m:
            gid = int(m.group(1))
            direction = int(query.get("dir", 0) or 0) % 8
            for d in (direction, 0):
                text = APP.db.runtime_animation(gid, d, 0)
                if text is None:
                    continue
                meta = json.loads(text)
                frames = meta.get("frames") or []
                if frames:
                    frame = frames[0]
                    payload = {k: frame[k] for k in ("image", "ox", "oy", "w", "h")
                               if k in frame}
                    if frame.get("unitStyle"):
                        payload["unitStyle"] = frame["unitStyle"]
                    self._json(payload)
                    return
            text = APP.db.runtime_graphic(gid)
            if text is None:
                self._not_found()
            else:
                self._json_text(text)
            return

        relative = path.lstrip("/")
        if not relative or path.endswith("/"):
            relative = (relative + "index.html") if relative else "index.html"
        target = (APP.web_root / relative).resolve()
        self._file_response(target)


def main() -> int:
    parser = argparse.ArgumentParser(description="Game runtime backed by content.db")
    parser.add_argument("--web", type=Path, default=HERE / "web")
    parser.add_argument("--media-web", type=Path, default=None,
                        help="optional shared media root for assets not present under --web")
    parser.add_argument("--media-pack", type=Path, default=None,
                        help="optional ZIP media pack to read after filesystem roots")
    parser.add_argument("--db", type=Path, default=HERE / "content.db")
    parser.add_argument("--port", type=int, default=8790)
    args = parser.parse_args()
    global APP
    APP = RuntimeApp(args.web, args.db, args.media_web, args.media_pack)
    print(f"game runtime: http://127.0.0.1:{args.port}/play/")
    print(f"web={APP.web_root} db={APP.db_path}")
    if APP.media_root is not None:
        print(f"media={APP.media_root}")
    if APP.media_pack is not None:
        print(f"media_pack={APP.media_pack.path}")
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        APP.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
