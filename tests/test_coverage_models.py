"""Coverage measurement, experimental models, story keys and AI-pass scheduling."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import coverage, models, nli
from pipeline.store import is_copy, norm_title, story_keys

NOW = 1_800_000_000


class Gaz:
    def infer(self, text):
        return []

    def country_at(self, lat, lng):
        return "FRA"


class CoverageTest(unittest.TestCase):
    def test_counts_location_and_outlet_separately(self):
        items = [{"title": "Journalists detained in Turkey", "url": "https://a.example/1", "source": "a"},
                 {"title": "Council meeting tonight", "url": "https://local.example/2", "source": "l", "geo": {"iso3": "CAN"}},
                 {"title": "Something happened", "url": "https://g.example/3", "source": "g", "loc": [48.8, 2.3, ""]},
                 {"title": "Weather is fine", "url": "https://x.example/4", "source": "x"}]
        b = coverage.count({}, items, Gaz(), NOW)
        day = next(iter(b))
        self.assertEqual(b[day]["_all"]["items"], 4)
        self.assertEqual(b[day]["_all"]["resolved"], 3)
        self.assertEqual(b[day]["c"]["TUR"]["named"], 1)
        self.assertEqual(b[day]["c"]["CAN"]["domestic"], 1)      # outlet based in the country it reports on
        self.assertEqual(b[day]["c"]["FRA"]["h"], 1)              # from GDELT's article location

    def test_summary_flags_single_outlet_and_never_scores_risk(self):
        items = [{"title": f"State media: President opens factory in Turkmenistan {i}", "url": f"https://tdh.example/{i}", "source": "tdh"} for i in range(30)]
        s = coverage.summarise(coverage.count({}, items, None, NOW), [], NOW)
        c = s["countries"]["TKM"]
        self.assertEqual(c["top_outlet_share"], 1.0)
        self.assertEqual(c["relevant"], 0)
        self.assertIn("single outlet", c["note"])
        self.assertNotIn("score", c)                              # coverage confidence, never a risk value
        self.assertEqual(s["observed_days"], 1)

    def test_prune_keeps_recent_days(self):
        b = {"2020-01-01": {}, "2026-12-01": {}}
        self.assertEqual(list(coverage.prune(b, NOW)), [])


class ModelTest(unittest.TestCase):
    def ev(self, story, outlet, w=1.5, group=None, typ="press"):
        return {"id": f"{story}{outlet}", "story": story, "type": typ, "w": w, "outlet": outlet, **({"outlet_group": group} if group else {})}

    def test_source_balanced_counts_copies_once(self):
        one = {"headlines": 100, "events": [self.ev("s", "o0")]}
        many = {"headlines": 100, "events": [self.ev("s", f"o{i}", group="AP") for i in range(50)]}
        r = models.run_all({"A1": one, "A2": many})["countries"]
        self.assertEqual(r["A1"]["C"]["points"], r["A2"]["C"]["points"])
        self.assertGreater(r["A2"]["A"]["points"], r["A1"]["A"]["points"])   # production does inflate

    def test_exposure_model_never_raises_points(self):
        cs = {f"C{i}": {"headlines": 10 * (i + 1), "events": [self.ev(f"s{i}", "o")]} for i in range(10)}
        r = models.run_all(cs)["countries"]
        for k in cs:
            self.assertLessEqual(r[k]["B"]["points"], r[k]["A"]["points"])

    def test_pooled_model_is_flagged_for_silent_countries(self):
        cs = {f"C{i}": {"headlines": 300, "events": [self.ev(f"s{i}{j}", f"o{j}") for j in range(i)]} for i in range(8)}
        cs["SILENT"] = {"headlines": 5, "events": []}
        r = models.run_all(cs)["countries"]["SILENT"]
        self.assertEqual(r["A"]["points"], 0)
        self.assertEqual(r["E"]["state"], "insufficient_evidence")

    def test_anomaly_needs_history(self):
        r = models.run_all({"X": {"headlines": 100, "events": [self.ev("s", "o")], "history": [1.0] * 5}})["countries"]["X"]
        self.assertEqual(r["D"]["state"], "insufficient_history")
        r = models.run_all({"X": {"headlines": 100, "events": [self.ev(f"s{i}", f"o{i}", w=3) for i in range(20)], "history": [1.0] * 30}})["countries"]["X"]
        self.assertEqual(r["D"]["state"], "deterioration")


class StoryTest(unittest.TestCase):
    def test_copy_detection_ignores_publisher_suffix(self):
        self.assertTrue(is_copy(norm_title("Police detain 12 journalists in Istanbul - Reuters"), norm_title("Police detain 12 journalists in Istanbul | Daily Sabah")))
        self.assertFalse(is_copy(norm_title("Police detain 12 journalists in Istanbul"), norm_title("Turkish police detain reporters at Istanbul protest")))

    def test_story_keys_group_unmerged_reports_but_not_distant_ones(self):
        evs = [{"id": "a", "iso3": ["TUR"], "ts": NOW, "title": "Istanbul police detain journalists at protest"},
               {"id": "b", "iso3": ["TUR"], "ts": NOW + 3600, "title": "Journalists detained by Istanbul police during protest march"},
               {"id": "c", "iso3": ["TUR"], "ts": NOW + 10 * 86400, "title": "Istanbul police detain journalists at protest"},
               {"id": "d", "iso3": ["FRA"], "ts": NOW, "title": "Istanbul police detain journalists at protest"}]
        story_keys(evs)
        self.assertEqual(evs[1]["cluster"], "a")
        self.assertEqual(evs[2]["cluster"], "c")                   # ten days later: a separate incident
        self.assertEqual(evs[3]["cluster"], "d")                   # different country


class AIPassTest(unittest.TestCase):
    def test_veto_drops_ordinary_crime(self):
        self.assertIsNone(nli.decide(None, {"press": 0.99, "none": 0.995}, {"add": 0.97}))
        self.assertEqual(nli.decide(None, {"press": 0.99, "none": 0.2}, {"add": 0.97}), "press")

    def test_fair_order_interleaves_countries_and_outlets(self):
        evs = [{"iso3": ["USA"], "domains": ["us1"], "ts": NOW - i} for i in range(10)] + [{"iso3": ["NGA"], "domains": ["ng1"], "ts": NOW - 100}]
        order = nli.fair_order(evs)
        self.assertEqual(order[1]["iso3"], ["NGA"])                # Nigeria is reached second, not eleventh

    def test_cache_key_uses_text_and_model_not_url(self):
        self.assertEqual(nli.cache_key("Hello  World", "m1"), nli.cache_key("hello world", "m1"))
        self.assertNotEqual(nli.cache_key("hello world", "m1"), nli.cache_key("hello world", "m2"))

    def test_run_pass_uses_cache_and_reports_leftovers(self):
        class S:
            version = "v"
            calls = 0

            def score(self, titles, budget_s=None):
                S.calls += len(titles[:2])
                return [{"press": 0.995} for _ in titles[:2]]        # pretend only two fit in the budget
        evs = [{"title": f"Headline {i}", "iso3": ["X"], "domains": [f"d{i}"], "ts": NOW - i} for i in range(4)]
        cache = {}
        judged, st = nli.run_pass(S(), evs, {}, cache, NOW)
        self.assertEqual((st["evaluated"], len(st["left"]), st["cache_hits"]), (2, 2, 0))
        judged, st = nli.run_pass(S(), evs, {}, cache, NOW)
        self.assertEqual(st["cache_hits"], 2)
        self.assertEqual(len(judged), 4)


if __name__ == "__main__":
    unittest.main()
