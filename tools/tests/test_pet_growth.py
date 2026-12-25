import statistics
import unittest

from assetforge.families import family_for_anim, pet_growth_for_monster
from assetforge.pet_growth import KEYS, roll_pet_profile, stats_from_growth
from assetforge.webapp import BrowserApp


class PetGrowthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = BrowserApp()

    def test_same_seed_same_individual_and_different_seed_varies(self):
        m = self.app.data.monsters[1]
        fam = family_for_anim(m.anim_id)
        a = roll_pet_profile(fam, m, 12345)
        b = roll_pet_profile(fam, m, 12345)
        c = roll_pet_profile(fam, m, 12346)
        self.assertEqual(a, b)
        self.assertNotEqual(a["growth"], c["growth"])
        self.assertEqual(a["growth"], {"hp": 9.066, "attack": 1.4594, "defence": 1.5981, "agility": 1.3874})
        self.assertEqual(stats_from_growth(a["initial"], a["growth"], 10), {"hp": 111, "attack": 18, "defence": 18, "agility": 15})

    def test_population_mean_matches_database_and_bounds_hold(self):
        m = self.app.data.monsters[1]
        fam = family_for_anim(m.anim_id)
        mean = pet_growth_for_monster(fam, 1)
        samples = [roll_pet_profile(fam, m, seed) for seed in range(1200)]
        for key in KEYS:
            observed = statistics.mean(x["growth"][key] for x in samples)
            self.assertAlmostEqual(observed / mean[key], 1.0, delta=0.025)
        ratio = statistics.mean(sum(x["growth"].values()) / sum(mean[k] for k in KEYS) for x in samples)
        self.assertAlmostEqual(ratio, 1.0, delta=0.02)
        for sample in samples:
            self.assertGreaterEqual(sum(sample["growth"].values()) / sum(mean[k] for k in KEYS), 0.82 - 0.002)
            self.assertLessEqual(sum(sample["growth"].values()) / sum(mean[k] for k in KEYS), 1.18 + 0.002)
            for k in KEYS:
                self.assertGreater(sample["growth"][k], 0)
                self.assertTrue(0.78 < sample["growth"][k] / mean[k] < 1.22)

    def test_wild_species_without_family_still_get_a_profile(self):
        m = self.app.data.monsters[559]  # 多利诺布斯, not in the 28-family DB
        self.assertIsNone(family_for_anim(m.anim_id))
        p = roll_pet_profile(None, m, 12345)
        self.assertEqual(p["growthSource"], "fallback")
        self.assertTrue(all(p["growth"][k] > 0 for k in KEYS))
        self.assertTrue(all(p["initial"][k] >= 0 for k in KEYS))

    def test_encounter_carries_profile_and_uses_its_stats(self):
        data = self.app.play_encounter(100, 600, 450, 8)
        self.assertIsNotNone(data)
        for e in data["enemies"]:
            self.assertTrue(all(k in e for k in ("growth", "initial", "growthSeed", "growthVersion", "growthSource")))
            stats = stats_from_growth(e["initial"], e["growth"], e["level"])
            self.assertEqual(e["max_hp"], max(5, stats["hp"]))
            self.assertEqual(e["attack"], max(1, stats["attack"]))
            self.assertEqual(e["defence"], max(0, stats["defence"]))
            self.assertEqual(e["agility"], max(1, stats["agility"]))
        fixed = self.app.play_test_encounter("1,106", 15)
        self.assertTrue(all("growth" in e for e in fixed["enemies"]))


if __name__ == "__main__":
    unittest.main()
