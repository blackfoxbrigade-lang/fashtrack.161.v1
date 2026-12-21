import json
import os
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import archive, briefing, evidence, scoring  # noqa: E402

NOW = 1797724800  # 2026-12-19T00:00:00Z
SC = {"window_days": 30, "half_life_days": 10, "languages_enabled": ["en"]}


def ev(i, **k):
    return {"id": f"e{i}", "ts": NOW - 3600 * i, "iso3": ["TUN"], "type": "press", "sev": 2, "title": f"Headline {i}", "url": f"https://x.example/{i}",
            "source": "x.example", "domains": ["x.example"], **k}


class EvidenceTest(unittest.TestCase):
    def test_status_describes_reporting(self):
        self.assertEqual(evidence.status(ev(1)), "single_report")
        self.assertEqual(evidence.status(ev(1, syndicated=["copy.example"])), "syndicated_only")      # copies are not corroboration
        self.assertEqual(evidence.status(ev(1, domains=["a.example", "b.example"])), "corroborated")

    def test_scoring_contribution_and_reasons(self):
        f = evidence.fields(ev(1, domains=["a.example", "b.example"]), NOW, SC)
        self.assertTrue(f["scoring"]["counts"])
        self.assertAlmostEqual(f["scoring"]["weight"], round(scoring.ev_weight(ev(1, domains=["a", "b"]), NOW, 10), 3))
        self.assertEqual(f["scoring"]["corroboration_factor"], 1.0)
        for e, why in ((ev(2, type="context"), "context"), (ev(3, recovery="implemented"), "recovery"), (ev(4, lang="fr"), "language"),
                       (ev(5, ts=NOW - 40 * 86400), "window")):
            g = evidence.fields(e, NOW, SC)
            self.assertFalse(g["scoring"]["counts"])
            self.assertEqual(g["scoring"]["weight"], 0)
            self.assertIn(why, g["scoring"]["reason"])
        self.assertTrue(evidence.fields(ev(6), NOW, SC, {"e6"})["legacy_outlet_count"])
        self.assertEqual(evidence.fields(ev(7, lang="fr"), NOW, SC)["basis"], "multilingual model")

    def test_legacy_outlet_counts(self):
        self.assertTrue(evidence.legacy_count(ev(1, domains=["a", "b"])))                                   # merged before 1.2
        self.assertTrue(evidence.legacy_count(ev(1, domains=list("abcdefghijk"), titles_n=["x"], articles=3)))  # partly before 1.2
        self.assertFalse(evidence.legacy_count(ev(1, domains=["a", "b"], syndicated=["c"], titles_n=["x"], articles=3)))
        self.assertFalse(evidence.legacy_count(ev(1)))

    def test_followups_need_names_and_a_development(self):
        base = [ev(100, title="Police detain journalist Mourad Zeghidi in Tunis", ts=NOW - 10 * 86400),
                ev(101, title="Protests over cost of living in Sfax", ts=NOW - 9 * 86400)]
        later = [ev(102, title="Tunisian court releases journalist Mourad Zeghidi after nine days", ts=NOW - 86400),      # reversal, 2 names
                 ev(103, title="Court releases unnamed protesters", ts=NOW - 86400),                                       # no shared names
                 ev(104, title="Mourad Zeghidi detained again", ts=NOW - 2 * 86400),                                        # names, no development cue
                 ev(105, title="Interior ministry denies Mourad Zeghidi was mistreated", ts=NOW - 3 * 86400),             # dispute
                 ev(106, title="Mourad Zeghidi released, lawyer says", ts=NOW - 10 * 86400 + 3600)]                        # same story within 12 h
        fu = evidence.followups(base + later + [ev(200 + i, title=f"ordinary words: journalist court releases mourad zeghidi? no, {i}") for i in range(0)])
        self.assertEqual([(x["id"], x["kind"]) for x in fu["e100"]], [("e105", "dispute"), ("e102", "reversal")])
        self.assertNotIn("e101", fu)
        self.assertTrue(all("_a" not in e for e in base + later))
        self.assertEqual(evidence.followup_kind("Media Freedom under attack"), None)                                     # 'Freed' only as a word
        self.assertEqual(evidence.followup_kind("Activist freed after two years"), "reversal")
        lean = evidence.lean({**ev(1), "n_src": 1, "evidence": "single_report", "recovery": None, "tags": [], "scoring": {"counts": True}})
        self.assertNotIn("scoring", lean)
        self.assertNotIn("recovery", lean)
        self.assertNotIn("tags", lean)

    def test_event_archive_upserts_and_keeps_no_article_text(self):
        with tempfile.TemporaryDirectory() as d:
            e = {**ev(1), "n_src": 1, "evidence": "single_report", "summary": "article text must not be archived"}
            months = evidence.archive_events(d, [e], "2026-12-19T00:00:00+00:00", {"methodology_version": "1.3"})
            self.assertEqual(months, ["2026-12/e.json"])
            evidence.archive_events(d, [{**e, "n_src": 3, "evidence": "corroborated"}], "2026-12-19T01:00:00+00:00", {"methodology_version": "1.3"})
            with open(os.path.join(d, "2026-12", "e.json"), encoding="utf-8") as f:
                rec = json.load(f)["events"]["e1"]
            self.assertEqual((rec["n_src"], rec["evidence"], rec["last_published"]), (3, "corroborated", "2026-12-19T01:00:00+00:00"))
            self.assertNotIn("summary", rec)


class LifecycleTest(unittest.TestCase):
    def test_lifecycle_precedence_and_no_automatic_resolution(self):
        from pipeline import evidence as E
        one = {"id": "a", "domains": ["x.example"], "url": "https://x.example/a"}
        two = {"id": "b", "domains": ["x.example", "y.example"], "url": "https://x.example/b"}
        gov = {"id": "c", "domains": ["parl.example"], "url": "https://www.parl.ca/legisinfo/bill"}
        self.assertEqual(E.lifecycle(one)[0], "unconfirmed")
        self.assertEqual(E.lifecycle(two)[0], "corroborated")
        self.assertEqual(E.lifecycle(gov)[0], "primary_source_supported")
        self.assertEqual(E.lifecycle(two, [{"kind": "reversal"}])[0], "possibly_reversed")      # reported, never resolved
        self.assertEqual(E.lifecycle(two, [{"kind": "reversal"}, {"kind": "dispute"}])[0], "disputed")
        self.assertEqual(E.lifecycle(two, [{"kind": "dispute"}], [{"event": "b", "action": "retracted", "date": "2026-12-21"}])[0], "retracted")
        self.assertIn("machine classified", E.lifecycle(one)[1])


class BriefingTest(unittest.TestCase):
    def setUp(self):
        self.scores = {"TUN": {"score": 64, "adjustment": 6.0, "has_baseline": True, "explain": {"reasons": ["Two new corroborated reports."]}},
                       "PRK": {"score": 90, "adjustment": 0, "has_baseline": True}}
        cols = archive.COLS
        row = lambda score, adj: [score if c == "score" else adj if c == "adjustment" else 0 for c in cols]  # noqa: E731
        self.prev = {"date": "2026-12-18", "methodology_fingerprint": "fp", "countries": {"TUN": row(60, 2.0), "PRK": row(90, 0)}}
        self.events = [{**ev(1), "n_src": 1, "evidence": "single_report"}, {**ev(2, domains=["a", "b"]), "n_src": 2, "evidence": "corroborated"},
                       {**ev(3, recovery="implemented"), "n_src": 1, "evidence": "single_report"}, {**ev(40), "n_src": 1, "evidence": "single_report"}]

    def build(self, fp="fp"):
        return briefing.build(date(2026, 12, 19), "2026-12-19T00:00:00+00:00", "rel1", self.scores, self.events, self.prev,
                              {"methodology_fingerprint": fp, "methodology_version": "1.3"}, NOW,
                              {"bills": [{"id": "b1", "number": "C-1", "title": "Act", "latest": "2026-12-18", "url": "https://parl.example/c1"},
                                         {"id": "b2", "number": "C-2", "title": "Old act", "latest": "2026-11-01", "url": "https://parl.example/c2"}]},
                              [{"date": "2026-12-17", "summary": "Fixed a place"}], [{"ok": True}, {"ok": False}],
                              {"countries": {"PRK": {"confidence": "none"}}}, {"TUN": [["2026-12-18", 60], ["2026-12-19", 64]]})

    def test_deterministic_content(self):
        b = self.build()
        self.assertEqual([x["id"] for x in b["developments"]], ["e2", "e1"])        # corroborated first; recovery and old stories excluded
        self.assertEqual([x["id"] for x in b["recovery"]], ["e3"])
        self.assertEqual(b["score_changes"][0]["iso3"], "TUN")
        self.assertEqual((b["score_changes"][0]["change"], b["score_changes"][0]["reasons"]), (4, ["Two new corroborated reports."]))
        self.assertEqual([x["id"] for x in b["legislation"]], ["b1"])
        self.assertEqual(b["reporting_gaps"][0]["iso3"], "PRK")
        self.assertTrue(b["summary"][0].startswith("2 new developments"))
        self.assertEqual(b, self.build())                                            # same inputs, same briefing

    def test_weekly_summary(self):
        sc = {"TUN": {"score": 64, "changes": {"7d": 3}, "history_days": 9}, "PRK": {"score": 90, "changes": {"7d": None}, "history_days": 9}}
        w = briefing.weekly(sc, self.events + [{**ev(200), "n_src": 1, "evidence": "single_report"}], NOW)
        self.assertEqual((w["developments"], w["corroborated"], w["recovery"]), (3, 1, 1))     # e1, e2, e40 (e200 is 8 days old)
        self.assertEqual(w["top_developments"][0]["id"], "e2")
        self.assertEqual(w["score_changes_7d"], [{"iso3": "TUN", "name": "Tunisia", "change": 3}])
        self.assertIsNone(w["score_note"])
        self.assertIsNotNone(briefing.weekly({"TUN": {"score": 1, "changes": {}, "history_days": 2}}, [], NOW)["score_note"])

    def test_regions(self):
        regions = {"regions": ["Africa", "Asia"], "countries": {"TUN": ["Africa", "Northern Africa"], "PRK": ["Asia", "Eastern Asia"]}}
        b = briefing.build(date(2026, 12, 19), "g", "r", self.scores, self.events, self.prev, {"methodology_fingerprint": "fp"}, NOW,
                           {}, [], [], {}, {}, regions=regions)
        af, asia = b["regions"]
        self.assertEqual((af["region"], af["developments"], af["corroborated"], af["recovery"], af["moved"]), ("Africa", 2, 1, 1, 1))
        self.assertEqual(af["largest_moves"], [{"iso3": "TUN", "name": "Tunisia", "change": 4}])
        self.assertEqual([x["id"] for x in af["top_developments"]], ["e2", "e1"])
        self.assertEqual((asia["developments"], asia["moved"], asia["countries_scored"]), (0, 0, 1))
        self.assertEqual(self.build()["regions"], [])                                # no regions file: section left empty

    def test_monthly_counts_all_stored_events_and_compares_like_with_like(self):
        today = date.fromtimestamp(NOW)
        first = {"date": today.replace(day=1).isoformat(), "methodology_fingerprint": "fp", "columns": archive.COLS,
                 "countries": {"TUN": [55 if c == "score" else 0 for c in archive.COLS]}}
        old = {**ev(24 * 400), "evidence": "single_report"}                       # far older than this month
        m = briefing.monthly(today, self.scores, self.events + [old], first, "fp")
        self.assertEqual((m["developments"], m["corroborated"], m["recovery"], m["countries"]), (3, 1, 1, 1))
        self.assertEqual(m["score_changes"], [{"iso3": "TUN", "name": "Tunisia", "change": 9}])
        self.assertIn("methodology changed", briefing.monthly(today, self.scores, self.events, first, "other")["score_note"])
        self.assertEqual(briefing.monthly(today, self.scores, self.events, None, "fp")["score_changes"], [])

    def test_regions_file(self):
        with open(os.path.join(os.path.dirname(__file__), "..", "web", "geo", "regions.json"), encoding="utf-8") as f:
            d = json.load(f)
        self.assertEqual(d["regions"], ["Africa", "Americas", "Asia", "Europe", "Oceania"])
        self.assertEqual(d["countries"]["CAN"], ["Americas", "Northern America"])
        self.assertEqual(d["countries"]["KOS"][0], "Europe")
        self.assertTrue(all(len(v) == 2 and v[0] in d["regions"] for v in d["countries"].values()))

    def test_no_comparison_across_methodology_change(self):
        b = self.build(fp="other")
        self.assertEqual(b["score_changes"], [])
        self.assertIn("methodology", b["comparison_note"])

    def test_archive_and_atom(self):
        with tempfile.TemporaryDirectory() as d:
            b = self.build()
            b["developments"][0]["title"] = "Court jails <editor> & reporter"
            briefing.save(d, b)
            briefing.save(d, b)                                                       # same day replaces
            self.assertEqual(briefing.months(d), ["2026-12"])
            xml = briefing.atom(d, "https://example.org/wwam/")
            root = ET.fromstring(xml)
            ns = {"a": "http://www.w3.org/2005/Atom"}
            self.assertEqual(len(root.findall("a:entry", ns)), 1)
            self.assertIn("&lt;editor&gt;", root.find("a:entry/a:content", ns).text)


if __name__ == "__main__":
    unittest.main()
