"""Regression scenarios (directive 18): one continuing development reported in different words, separate incidents
involving the same institution, and a nationality named next to the acting government."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import classify  # noqa: E402
from pipeline.countries import set_leaders  # noqa: E402
from pipeline.store import Store, same_story  # noqa: E402
from tests.test_leaders import PEOPLE  # noqa: E402

T0 = 2_000_000_000


class ClusteringTest(unittest.TestCase):
    def test_continuing_development_in_different_words_is_one_event(self):           # scenario 49
        self.assertTrue(same_story("Trump, Rubio order mass deportations of Somali refugees",
                                   "ICE prepares to arrest thousands of Somali refugees after Marco Rubio determination"))

    def test_separate_incidents_with_the_same_institution_stay_separate(self):         # scenario 30
        self.assertFalse(same_story("Supreme Court strikes down emergency law", "Supreme Court upholds ban on opposition party"))
        self.assertFalse(same_story("Police clash with protesters in Dhaka", "Police fire tear gas at protesters in Chittagong"))

    def test_consolidate_merges_stored_reports_and_keeps_their_ids(self):
        st = Store.__new__(Store)
        mk = lambda i, t, d: {"id": f"e{i}", "ts": T0 + i * 3600, "iso3": ["USA"], "type": "minorities", "sev": 1, "title": t,   # noqa: E731
                              "domains": [d], "url": f"https://{d}/{i}"}
        st.events = [mk(0, "Rubio orders deportation of Somali refugees", "a.example"),
                     mk(1, "Somali refugees face arrest after Rubio determination, ICE says", "b.example"),
                     mk(2, "Court blocks voter roll purge in Georgia", "c.example")]
        st._idx = {}
        self.assertEqual(st.consolidate(), 1)
        self.assertEqual(len(st.events), 2)
        merged = next(e for e in st.events if e.get("merged_ids"))
        self.assertEqual((merged["merged_ids"], sorted(merged["domains"])), (["e1"], ["a.example", "b.example"]))


class AttributionTest(unittest.TestCase):
    def setUp(self):              # office-holders normally come from Wikidata each day (pipeline/leaders.py)
        set_leaders(PEOPLE)

    def tearDown(self):
        set_leaders([])

    def test_nationality_named_with_acting_government(self):                          # scenario 15
        self.assertEqual(classify.resolve_countries("Trump, Rubio order mass deportations of Somali refugees", None), ["USA"])
        self.assertEqual(classify.resolve_countries("Home Office to deport Albanian migrants", None), ["GBR"])

    def test_nationality_alone_is_kept_and_actors_never_add_a_country(self):
        self.assertEqual(classify.resolve_countries("Somali refugees face deportation", None), ["SOM"])
        self.assertEqual(classify.resolve_countries("Kenya police detain journalists, Rubio says concerned", None), ["KEN"])

    def test_retroactive_fix_only_touches_nationality_only_headline_events(self):
        evs = [{"id": "a", "title": "Rubio orders deportation of Somali refugees", "iso3": ["SOM"], "cfrom": "headline"},
               {"id": "b", "title": "Somalia: journalists detained in Mogadishu", "iso3": ["SOM"], "cfrom": "headline"},
               {"id": "c", "title": "Rubio orders deportation of Somali refugees", "iso3": ["SOM"], "cfrom": "article_location"}]
        self.assertEqual(classify.recheck_countries(evs), 1)
        self.assertEqual([e["iso3"] for e in evs], [["USA"], ["SOM"], ["SOM"]])


if __name__ == "__main__":
    unittest.main()
