import json
import sqlite3
import unittest

from assetforge import config
from assetforge.game_content import GameContent


def _embedded(name: str) -> dict:
    from assetforge.playpage import PLAY_HTML
    marker = f"const {name} = "
    start = PLAY_HTML.index(marker) + len(marker)
    end = PLAY_HTML.index(";\n", start)
    return json.loads(PLAY_HTML[start:end])


class GameContentDatabaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = GameContent(config.GAME_CONTENT_DB)
        cls.conn = sqlite3.connect(config.GAME_CONTENT_DB)
        cls.conn.row_factory = sqlite3.Row

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.conn.close()

    def test_database_tables_and_counts_are_the_current_game_content(self):
        self.assertEqual(self.db.meta("format"), "game-content-v1")
        counts = self.db.client_summary()["counts"]
        expected = {
            "families": 28, "monsters": 140, "player_appearances": 48,
            "player_poses": 240, "equipment_types": 15, "equipment_items": 652,
            "items": 1186, "material_categories": 14, "material_items": 154,
            "equipment_recipes": 11, "recipe_outputs": 110, "shop_npcs": 216,
            "monster_drop_categories": 349, "encounter_zones": 42,
            "encounter_zone_groups": 54, "encounter_groups": 48,
            "encounter_group_members": 197,
        }
        for table, number in expected.items():
            self.assertEqual(counts[table], number, table)
        tables = {r["name"] for r in self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertIn("equipment_recipes", tables)
        self.assertNotIn("cooking_recipes", tables)
        self.assertNotIn("recipes", tables)

    def test_foreign_references_stay_inside_the_game_tables(self):
        checks = {
            "monsters": "SELECT COUNT(*) FROM monsters m LEFT JOIN families f ON f.id=m.family_id WHERE f.id IS NULL",
            "equipment_items": "SELECT COUNT(*) FROM equipment_items e LEFT JOIN items i ON i.id=e.item_id WHERE i.id IS NULL",
            "material_items": "SELECT COUNT(*) FROM material_items m LEFT JOIN material_categories c ON c.key=m.category_key WHERE c.key IS NULL",
            "recipe_outputs": "SELECT COUNT(*) FROM recipe_outputs r LEFT JOIN items i ON i.id=r.item_id WHERE i.id IS NULL",
            "shop_items": "SELECT COUNT(*) FROM shop_inventory s LEFT JOIN items i ON i.id=s.item_id WHERE i.id IS NULL",
            "drop_categories": "SELECT COUNT(*) FROM monster_drop_categories d LEFT JOIN monsters m ON m.id=d.monster_id LEFT JOIN material_categories c ON c.key=d.category_key WHERE m.id IS NULL OR c.key IS NULL",
            "encounter_members": "SELECT COUNT(*) FROM encounter_group_members g LEFT JOIN monsters m ON m.id=g.monster_id WHERE m.id IS NULL",
            "encounter_groups": "SELECT COUNT(*) FROM encounter_zone_groups z LEFT JOIN encounter_groups g ON g.id=z.group_id WHERE g.id IS NULL",
        }
        for label, sql in checks.items():
            self.assertEqual(self.conn.execute(sql).fetchone()[0], 0, label)

    def test_player_database_contains_the_48_current_looks_and_five_poses_each(self):
        looks = self.conn.execute("SELECT * FROM player_appearances ORDER BY id").fetchall()
        self.assertEqual(len(looks), 48)
        self.assertEqual(sum(1 for x in looks if x["gender"] == "male"), 24)
        self.assertEqual(sum(1 for x in looks if x["gender"] == "female"), 24)
        for look in looks:
            poses = self.conn.execute(
                "SELECT pose,offset,anim_id FROM player_poses WHERE appearance_id=? ORDER BY offset",
                (look["id"],)).fetchall()
            self.assertEqual([p["pose"] for p in poses], ["fist", "axe", "club", "spear", "bow"])
            self.assertEqual([p["anim_id"] for p in poses],
                             [look["id"] + n for n in range(5)])

    def test_weapon_and_equipment_kinds_are_recorded(self):
        types = {tuple(r) for r in self.conn.execute(
            "SELECT type_code,slot,name FROM equipment_types")}
        self.assertIn((1, "arm", "斧"), types)
        self.assertIn((4, "arm", "弓"), types)
        self.assertIn((17, "arm", "回旋镖"), types)
        self.assertIn((18, "arm", "投掷斧"), types)
        self.assertIn((6, "head", "头盔"), types)
        self.assertIn((7, "body", "铠甲"), types)
        self.assertEqual(len(types), 15)
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM equipment_items e LEFT JOIN equipment_types t "
            "ON t.type_code=e.type_code AND t.slot=e.slot AND t.name=e.type_name "
            "WHERE t.type_code IS NULL").fetchone()[0], 0)

    def test_page_embedded_drops_materials_recipes_and_families_come_from_db(self):
        drops = _embedded("MONSTER_DROPS")
        materials = _embedded("MATERIAL_CATALOG")
        recipes = _embedded("CRAFT_RECIPES")
        families = _embedded("FAMILY_LIB")
        game_ids = self.db.game_monster_ids()
        self.assertEqual(drops["monsterCount"], 95)
        self.assertTrue({int(k) for k in drops["monsters"]} <= game_ids)
        material_names = {c["name"] for c in materials["categories"]}
        self.assertEqual(len(material_names), 14)
        self.assertEqual(sum(len(c["levels"]) for c in materials["categories"]), 154)
        for names in drops["monsters"].values():
            self.assertTrue(set(names) <= material_names)
        self.assertEqual(len(recipes["recipes"]), 11)
        self.assertTrue(all(r["key"] in {
            "claw", "axe", "club", "spear", "bow", "boomerang", "throwaxe",
            "helm", "hat", "armor", "clothes"} for r in recipes["recipes"]))
        self.assertEqual(len(families["byId"]), 28)
        self.assertEqual(len(families["byAnim"]), len(self.db.game_monster_anim_ids()))
        self.assertTrue(all(int(v) in game_ids for v in families["petIdByNameAnim"].values()))
        self.assertTrue(all(str(v) in families["byId"] for v in families["byAnim"].values()))

    def test_summary_counts_match_visible_game_data(self):
        summary = self.db.client_summary()
        self.assertEqual(summary["format"], "game-content-v1")
        self.assertEqual(len(summary["encounters"]), 42)
        # The original 8.0 imports that triggered the bug are absent.
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM monsters WHERE id IN (119,122,126,128)").fetchone()[0], 0)

    def test_runtime_content_is_stored_in_the_database(self):
        counts = json.loads(self.db.meta("runtime_counts"))
        self.assertEqual(
            (counts["maps"], counts["npcs"], counts["animations"],
             counts["graphics"], counts["townspawns"], counts["blobs"]),
            (187, 1701, 22264, 158, 187, 4),
        )
        self.assertNotIn("skills", counts)
        self.assertGreater(counts["assets"], 60000)
        map_payload, layers, theme = self.db.runtime_map(100)
        self.assertEqual(json.loads(map_payload)["id"], 100)
        self.assertTrue(layers)
        self.assertTrue(theme)
        self.assertIn('"name"', self.db.runtime_npc(1004, 17, 13))
        self.assertEqual(self.conn.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='runtime_skills'").fetchone()[0], 0)
        self.assertIn("frames", self.db.runtime_animation(100355, 6, 0))
        self.assertTrue(self.db.runtime_blob("world"))
        self.assertTrue(self.db.runtime_blob("weapon-shop"))
        self.assertTrue(self.db.runtime_blob("tile_themes"))
        self.assertEqual(self.db.battle_theme(100, 415, 414), "grass")
        self.assertEqual(self.db.battle_theme(100, 448, 248), "sand")
        self.assertEqual(self.db.battle_theme(999999, 0, 0), "grass")

    def test_every_monster_has_all_facing_battle_actions(self):
        missing = self.conn.execute(
            "SELECT m.id,m.name,m.anim_id,"
            " COUNT(DISTINCT CASE WHEN a.action IN (0,3,4) "
            " THEN a.direction || ':' || a.action END) AS cells"
            " FROM monsters m LEFT JOIN runtime_animations a ON a.anim_id=m.anim_id"
            " GROUP BY m.id HAVING cells <> 24"
        ).fetchall()
        self.assertEqual(
            [(r["id"], r["name"], r["anim_id"], r["cells"]) for r in missing], [])


if __name__ == "__main__":
    unittest.main()
