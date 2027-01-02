import hashlib
import importlib.util
import json
import sqlite3
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLEAN = ROOT / "clean-game"


class CleanRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.module_spec = importlib.util.spec_from_file_location(
            "clean_runtime_server", CLEAN / "server.py")
        cls.server_module = importlib.util.module_from_spec(cls.module_spec)
        cls.module_spec.loader.exec_module(cls.server_module)
        cls.app = cls.server_module.RuntimeApp(CLEAN / "web", CLEAN / "content.db")
        cls.server_module.APP = cls.app
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), cls.server_module.Handler)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.port}"
        cls.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls.thread.join(timeout=5)
        cls.app.close()

    def get(self, path):
        try:
            r = self.opener.open(self.base + path, timeout=15)
            return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def test_clean_folder_has_only_db_and_registered_runtime_files(self):
        for name in ("web", "content.db", "game_content.py", "server.py", "start.ps1", "start.sh"):
            self.assertTrue((CLEAN / name).exists(), name)
        for name in ("stoneage2.5", "research", "assets-build", ".tools"):
            self.assertFalse((CLEAN / name).exists(), name)
        self.assertEqual((CLEAN / "content.db").read_bytes(),
                         (ROOT / "assets-build" / "game-content.db").read_bytes())
        self.assertEqual((CLEAN / "game_content.py").read_bytes(),
                         (ROOT / "tools" / "assetforge" / "game_content.py").read_bytes())
        con = sqlite3.connect(CLEAN / "content.db")
        try:
            counts = json.loads(con.execute(
                "SELECT value FROM meta WHERE key='runtime_counts'").fetchone()[0])
            registered = {row[0] for row in con.execute("SELECT path FROM runtime_assets")}
        finally:
            con.close()
        self.assertEqual((counts["maps"], counts["npcs"], counts["animations"]),
                         (187, 1701, 22264))
        self.assertNotIn("skills", counts)
        files = {p.relative_to(CLEAN / "web").as_posix()
                 for p in (CLEAN / "web").rglob("*") if p.is_file()}
        self.assertEqual(files, registered)
        # Page code is small but changes with exports; verify its manifest
        # size/hash so an out-of-date runtime_assets row cannot slip through.
        con = sqlite3.connect(CLEAN / "content.db")
        try:
            code_rows = con.execute(
                "SELECT path,size,sha256 FROM runtime_assets WHERE kind='code'").fetchall()
        finally:
            con.close()
        self.assertTrue(code_rows)
        for rel, size, digest in code_rows:
            data = (CLEAN / "web" / rel).read_bytes()
            self.assertEqual(len(data), size, rel)
            self.assertEqual(hashlib.sha256(data).hexdigest(), digest, rel)
        # The database is now the only content store; these static payloads
        # are intentionally gone and cannot be used as a fallback.
        for rel in ("map", "layers", "npc", "anim", "graphic",
                    "townspawn", "items", "test-encounter", "encounter"):
            self.assertFalse((CLEAN / "web" / "api" / "play" / rel).exists(), rel)
        for rel in ("world", "towns", "weapon-shop.json"):
            self.assertFalse((CLEAN / "web" / "api" / "play" / rel).exists(), rel)

    def test_clean_server_serves_content_from_database(self):
        checks = [
            ("/api/play/map/100", 200), ("/api/play/map/100/layers.bin", 200),
            ("/api/play/npc/1004/17/13", 200),
            ("/api/play/anim/100355/6/0.json", 200), ("/api/play/graphic/100355?dir=6", 200),
            ("/api/play/world", 200), ("/api/play/weapon-shop", 200),
            ("/api/play/items?ids=0,2080", 200), ("/api/play/items/all.json", 200),
        ]
        for path, expected in checks:
            status, raw = self.get(path)
            self.assertEqual(status, expected, path)
            self.assertTrue(raw, path)
        status, _ = self.get("/api/play/skills?lv=1")
        self.assertEqual(status, 404)
        # A media path not registered in runtime_assets is not served.
        status, _raw = self.get("/api/play/not-registered.png")
        self.assertEqual(status, 404)

    def test_clean_server_uses_game_db_for_encounters(self):
        status, raw = self.get("/api/play/encounter/100/250/160?lv=1")
        self.assertEqual(status, 200)
        data = json.loads(raw)
        self.assertEqual(data["zone"]["id"], 49)
        known = {row[0] for row in sqlite3.connect(CLEAN / "content.db").execute(
            "SELECT id FROM monsters")}
        self.assertTrue({e["id"] for e in data["enemies"]} <= known)
        self.assertTrue(all(1 <= e["level"] <= 2 for e in data["enemies"]))
        self.assertTrue(all(e["anim"] for e in data["enemies"]))
        status, raw = self.get("/api/play/encounter/100/565/482?lv=1")
        self.assertEqual(status, 200)
        west = json.loads(raw)
        self.assertEqual(west["zone"]["id"], 24)
        self.assertTrue({e["id"] for e in west["enemies"]} <= known)
        self.assertTrue(all(1 <= e["level"] <= 2 for e in west["enemies"]))
        status, raw = self.get("/api/play/content")
        self.assertEqual(status, 200)
        summary = json.loads(raw)
        self.assertEqual(summary["counts"]["monsters"], 140)
        self.assertEqual(summary["counts"]["encounter_zones"], 42)
        self.assertGreater(summary["runtime"]["maps"], 0)
        # The 2.5 Samgir outskirts must roll encounters at the village gate.
        status, raw = self.get("/api/play/encounter/100/706/488?lv=1")
        self.assertEqual(status, 200)
        gate = json.loads(raw)
        self.assertEqual(gate["zone"]["id"], 21)
        self.assertTrue(gate["enemies"])
        self.assertTrue({e["id"] for e in gate["enemies"]} <= known)
        self.assertTrue(all(1 <= e["level"] <= 2 for e in gate["enemies"]))

    def test_clean_page_does_not_bypass_db_with_static_content(self):
        status, raw = self.get("/play/")
        self.assertEqual(status, 200)
        html = raw.decode("utf-8")
        self.assertNotIn("window.__STATIC__ = true", html)
        self.assertNotIn("function rewrite(u)", html)
        self.assertIn("const MONSTER_DROPS", html)
        self.assertNotIn('data-a="skill"', html)
        self.assertNotIn('data-p="skill"', html)
        self.assertNotIn('/api/play/skills', html)
        self.assertIn('data-t="spirit"', html)
        # The embedded drop data is generated from the game-content DB.
        marker = "const MONSTER_DROPS = "
        start = html.index(marker) + len(marker)
        end = html.find(";\r\n", start)
        if end < 0:
            end = html.index(";\n", start)
        drops = json.loads(html[start:end])
        self.assertEqual(drops["monsterCount"], 95)
        self.assertEqual(drops["source"], "game-content.db:monster_drop_categories")
        self.assertNotIn("approved", json.dumps(drops).lower())
        for banned in (101716, 101708, 101727, 101724):
            self.assertFalse((CLEAN / "web" / "api" / "play" / "anim" / str(banned)).exists(), banned)


if __name__ == "__main__":
    unittest.main()
