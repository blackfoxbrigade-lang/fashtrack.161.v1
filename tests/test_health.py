"""Publication health states (directive 3.4): controlled simulations of the main failure patterns."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import health as H  # noqa: E402

NOW = 2_000_000_000
REG = {"AAA": ["Africa", "x"], "BBB": ["Europe", "y"], "CCC": ["Asia", "z"], "DDD": ["Americas", "w"], "EEE": ["Oceania", "v"]}
FEEDS = [{"name": f"f{i}", "url": "u", "geo": {"iso3": ["AAA", "BBB", "CCC", "DDD", "EEE"][i % 5]}, **({"lang": "fr"} if i % 10 == 0 else {})}
         for i in range(100)]
STATE = {f["name"]: {"last_ok": NOW - 3600} for f in FEEDS}
HIST = [{"raw_items": 3000} for _ in range(24)]


def run(fail=(), raw=3000, scored=177, regions_seen=("Africa", "Europe", "Asia", "Americas", "Oceania"), optional=None, langs=("en", "fr"), gdelt=True):
    src = [{"name": f["name"], "kind": "rss", "ok": f["name"] not in fail} for f in FEEDS] + [{"name": "GDELT GKG", "kind": "gkg", "ok": gdelt}]
    return H.assess(now=NOW, expected_countries=177, scored_countries=scored, sources=src, feed_state=STATE, feeds_cfg=FEEDS,
                    raw_items=raw, history=HIST, regions=REG, recent_event_regions=set(regions_seen),
                    languages_cfg={"en", "fr"}, languages_seen=set(langs), optional=optional)


class HealthTest(unittest.TestCase):
    def test_restore_with_live_history(self):
        inputs = dict(now=NOW, expected_countries=177, scored_countries=177, sources=[],
                      feed_state={}, feeds_cfg=[], raw_items=0, history=HIST)
        restored = H.assess(**inputs, live_collection=False)
        self.assertEqual(restored["state"], "HEALTHY")
        self.assertIsNone(restored["measures"]["volume"]["expected"])
        self.assertTrue(any("Offline rebuild" in n for n in restored["notes"]))
        self.assertEqual(H.assess(**inputs)["state"], "CRITICAL DEGRADATION")
        inputs["scored_countries"] = 5
        self.assertEqual(H.assess(**inputs, live_collection=False)["state"], "CRITICAL DEGRADATION")

    def test_normal_run_is_healthy(self):
        self.assertEqual(run()["state"], "HEALTHY")

    def test_a_few_failures_stay_healthy_more_degrade(self):
        self.assertEqual(run(fail={"f1", "f2", "f3"})["state"], "HEALTHY")
        self.assertEqual(run(fail={f"f{i}" for i in range(1, 21)})["state"], "MINOR DEGRADATION")        # 80% answered
        self.assertEqual(run(fail={f"f{i}" for i in range(1, 41)})["state"], "SIGNIFICANT DEGRADATION")  # 60% answered
        self.assertEqual(run(fail={f"f{i}" for i in range(1, 71)})["state"], "CRITICAL DEGRADATION")     # 30% answered

    def test_regional_blackout_is_a_visible_coverage_problem(self):
        r = run(fail={f["name"] for f in FEEDS if f["geo"]["iso3"] == "AAA"})
        self.assertEqual(r["state"], "SIGNIFICANT DEGRADATION")
        self.assertIn("region:Africa", r["measures"]["silent_groups"])
        self.assertTrue(any("never read as calm" in x for x in r["reasons"]))

    def test_countries_and_volume(self):
        self.assertEqual(run(scored=170)["state"], "MINOR DEGRADATION")
        self.assertEqual(run(scored=150)["state"], "SIGNIFICANT DEGRADATION")
        self.assertEqual(run(scored=60)["state"], "CRITICAL DEGRADATION")
        self.assertEqual(run(raw=1500)["state"], "MINOR DEGRADATION")
        self.assertEqual(run(raw=200)["state"], "CRITICAL DEGRADATION")

    def test_volume_needs_history_before_it_counts(self):
        r = H.assess(now=NOW, expected_countries=177, scored_countries=177, sources=[], feed_state={}, feeds_cfg=[], raw_items=5, history=[])
        self.assertTrue(r["measures"]["volume"]["calibrating"])
        self.assertEqual(r["state"], "HEALTHY")

    def test_optional_parts_never_decide(self):
        r = run(optional={"social sample": False, "network map": False})
        self.assertEqual(r["state"], "HEALTHY")
        self.assertEqual(len(r["notes"]), 2)

    def test_gdelt_languages_and_regions(self):
        self.assertEqual(run(gdelt=False)["state"], "MINOR DEGRADATION")
        self.assertEqual(run(langs=("en",))["state"], "MINOR DEGRADATION")
        self.assertEqual(run(regions_seen=("Africa", "Europe", "Asia", "Americas"))["state"], "MINOR DEGRADATION")
        self.assertEqual(run(regions_seen=("Africa", "Europe", "Asia"))["state"], "SIGNIFICANT DEGRADATION")


if __name__ == "__main__":
    unittest.main()
