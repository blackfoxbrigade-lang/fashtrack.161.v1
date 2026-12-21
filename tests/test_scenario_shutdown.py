"""Regression scenario 4 (directive 18): an internet shutdown. Shutdown reports are classified as press-freedom
events; when the country's own sources then go silent the run reports a visible coverage problem; and the score never
falls below its baseline for lack of news (silence is never evidence of safety)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import classify, health, scoring  # noqa: E402

DAY = 86400
NOW = 2_000_000_000
CFG = {"window_days": 30, "half_life_days": 10, "pressure_k": 5, "adjust_max_points": 25, "languages_enabled": ["en"]}
BASE = {"AAA": {"violence": 40, "press": 50, "courts": 45, "elections": 40, "minorities": 35}}


class ShutdownScenarioTest(unittest.TestCase):
    def test_shutdown_headlines_are_press_events(self):
        for t in ("Authorities cut internet access nationwide ahead of the vote", "Internet shutdown enters third day as protests spread",
                  "Mobile data cut off in the capital after opposition rally"):
            self.assertEqual(classify.rule_type(t), "press", t)
        self.assertIsNone(classify.rule_type("Government cuts internet subsidy for schools"))

    def test_silence_after_the_shutdown_is_a_coverage_problem_not_calm(self):
        evs = [{"id": f"e{i}", "iso3": ["AAA"], "type": "press", "sev": 3, "domains": [f"d{i}.example"], "ts": NOW - 2 * DAY,
                "title": "Internet shutdown", "url": "https://x.example"} for i in range(3)]
        during = scoring.compute(evs, BASE, NOW, CFG)["AAA"]["score"]
        later = scoring.compute(evs, BASE, NOW + 60 * DAY, CFG)["AAA"]["score"]          # no reports at all for two months
        floor = scoring.compute([], BASE, NOW, CFG)["AAA"]["score"]
        self.assertGreater(during, floor)
        self.assertGreaterEqual(later, floor)                                            # never below the baseline
        feeds = [{"name": f"f{i}", "geo": {"iso3": "AAA"}} for i in range(4)] + [{"name": f"g{i}", "geo": {"iso3": "BBB"}} for i in range(20)]
        r = health.assess(now=NOW, expected_countries=2, scored_countries=2,
                          sources=[{"name": f["name"], "kind": "rss", "ok": f["geo"]["iso3"] != "AAA"} for f in feeds],
                          feed_state={f["name"]: {"last_ok": NOW - 3600} for f in feeds}, feeds_cfg=feeds, raw_items=100, history=[],
                          regions={"AAA": ["Africa", "x"], "BBB": ["Europe", "y"]}, recent_event_regions={"Africa", "Europe"})
        self.assertIn("region:Africa", r["measures"]["silent_groups"])
        self.assertTrue(any("never read as calm" in x for x in r["reasons"]))


if __name__ == "__main__":
    unittest.main()
