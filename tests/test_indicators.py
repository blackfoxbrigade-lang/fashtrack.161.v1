"""Descriptive indicator tags and recovery signals (never scored)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import indicators, scoring

NOW = 1_800_000_000


class IndicatorTest(unittest.TestCase):
    def test_tags(self):
        self.assertIn("emergency_powers", indicators.tag("Myanmar junta extends state of emergency")[0])
        self.assertIn("surveillance", indicators.tag("Uganda blocks access to Facebook ahead of vote")[0])
        self.assertIn("assembly", indicators.tag("Hungary bans Pride march")[0])
        self.assertIn("judicial_independence", indicators.tag("Tunisia judges dismissed by presidential decree")[0])
        self.assertEqual(indicators.tag("Football club wins the cup")[0], [])

    def test_recovery_is_split_from_announcements(self):
        self.assertEqual(indicators.tag("Belarus frees 52 political prisoners")[1], "implemented")
        self.assertEqual(indicators.tag("Court strikes down foreign agents law in Georgia")[1], "implemented")
        self.assertEqual(indicators.tag("Government announces plan to release jailed journalists")[1], "announced")
        self.assertIsNone(indicators.tag("Police release suspect in robbery case")[1])

    def test_recovery_news_never_raises_a_score(self):
        cfg = {"window_days": 30, "half_life_days": 10, "pressure_k": 5, "adjust_max_points": 25}
        ev = {"id": "a", "ts": NOW - 3600, "iso3": ["BLR"], "type": "courts", "sev": 2, "domains": ["x.com", "y.com"], "title": "Belarus frees 52 political prisoners",
              "url": "https://x.com/a", "recovery": "implemented"}
        s = scoring.compute([ev], {"BLR": {i: 80 for i in scoring.IND}}, NOW, cfg)["BLR"]
        self.assertEqual(s["adjustment"], 0)
        summ = indicators.country_summary([ev], NOW)
        self.assertEqual(summ["BLR"]["recovery"]["implemented"], 1)


if __name__ == "__main__":
    unittest.main()


class LanguageTest(unittest.TestCase):
    def test_foreign_headlines_need_country_and_vocabulary(self):
        from pipeline import classify
        ev = classify.classify({"title": "Tunisie : un journaliste condamné à deux ans de prison", "url": "https://x.example/1", "ts": NOW, "source": "x", "lang": "fr"}, candidates=True)
        self.assertEqual((ev["type"], ev["iso3"], ev["lang"]), ("candidate", ["TUN"], "fr"))
        self.assertIsNone(classify.classify({"title": "Le PSG remporte le match", "url": "https://x.example/2", "ts": NOW, "source": "x", "lang": "fr"}, candidates=True))
        self.assertIsNone(classify.classify({"title": "Tunisie : journaliste condamné", "url": "https://x.example/3", "ts": NOW, "source": "x", "lang": "fr"}, candidates=False))

    def test_gate_and_scoring_exclusion(self):
        from pipeline import languages
        eng = [{"id": f"e{i}", "ts": NOW - i * 3600, "iso3": ["TUN"], "type": "press"} for i in range(3)]
        fr = [{"id": f"f{i}", "ts": NOW - i * 3600, "iso3": ["TUN"], "type": "press", "lang": "fr"} for i in range(50)]
        g = languages.gate(eng + fr, NOW, {"min_events": 40, "min_corroborated": 0.5})
        self.assertTrue(g["fr"]["enabled"])
        self.assertEqual(languages.enabled(g, {"score": "auto"}), ["en", "fr"])
        g2 = languages.gate(fr, NOW, {"min_events": 40, "min_corroborated": 0.5})
        self.assertFalse(g2["fr"]["enabled"])
        cfg = {"window_days": 30, "half_life_days": 10, "pressure_k": 5, "adjust_max_points": 25, "languages_enabled": ["en"]}
        ev = {**fr[0], "sev": 2, "domains": ["a.fr"], "title": "x", "url": "https://a.fr/x"}
        self.assertEqual(scoring.compute([ev], {"TUN": {i: 60 for i in scoring.IND}}, NOW, cfg)["TUN"]["adjustment"], 0)
        self.assertGreater(scoring.compute([ev], {"TUN": {i: 60 for i in scoring.IND}}, NOW, {**cfg, "languages_enabled": ["en", "fr"]})["TUN"]["adjustment"], 0)
