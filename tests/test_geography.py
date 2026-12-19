"""Geographic disambiguation regression cases.

These are developer-written test headlines covering known ambiguities, not a random sample of real headlines, so
passing them shows the rules behave as intended on these patterns, not real-world geographic accuracy."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pipeline import classify, geo  # noqa: E402

CASES = [  # headline, expected first country ([] = should abstain), expected place id prefix or None
    ("Protesters detained in Tbilisi, Georgia over foreign agents law", ["GEO"], None),
    ("Georgia governor signs voting restrictions bill in Atlanta", ["USA"], "a:USA.GA"),
    ("Georgia's ruling party bans opposition rallies", ["GEO"], None),
    ("Washington state judge blocks deportation order", ["USA"], None),
    ("Police in Washington DC arrest protesters near White House", ["USA"], "a:USA.DC"),
    ("London, Ontario council votes to ban encampments", ["CAN"], "a:CAN.08"),
    ("London police arrest Palestine Action supporters", ["GBR"], None),
    ("Cambridge, Ontario library drag event cancelled after threats", ["CAN"], "a:CAN.08"),
    ("Cambridge University protest camp cleared by police", [], None),
    ("Waterloo, Belgium mayor criticised over protest ban", ["BEL"], None),
    ("Victoria, B.C. protesters arrested at legislature", ["CAN"], "a:CAN.02"),
    ("Victoria police in Melbourne arrest climate activists", ["AUS"], None),
    ("Congo arrests opposition leader in Kinshasa", ["COD"], None),
    ("Congo-Brazzaville jails journalist", ["COG"], None),
    ("Texas governor signs bill banning protests", ["USA"], "a:USA.TX"),
    ("Ontario premier invokes notwithstanding clause", ["CAN"], "a:CAN.08"),
    ("Punjab police arrest journalists", [], None),                 # India and Pakistan both have a Punjab
    ("Kerala government bans rally", ["IND"], None),
    ("Sindh police detain activists", ["PAK"], None),
    ("Rivers State election tribunal sacks governor", ["NGA"], None),
    ("Bavaria bans far-right march", ["DEU"], None),
    ("EU parliament passes resolution on Hungary in Brussels", ["HUN"], None),
]


@unittest.skipUnless(os.path.exists(os.path.join(ROOT, "geo", "gazetteer.json")), "full gazetteer not built")
class GeographyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gaz = geo.load([os.path.join(ROOT, "geo", "gazetteer.json")])

    def test_cases(self):
        bad = []
        for title, exp, place in CASES:
            rt = classify.strip_site_suffix(title)
            got = classify.resolve_countries(rt, self.gaz)
            ok = got[:len(exp)] == exp if exp else not got
            if ok and place:
                ok = any(p.startswith(place) for p in self.gaz.find(rt, got))
            if not ok:
                bad.append((title, got))
        self.assertEqual(bad, [])

    def test_city_points_are_not_boundaries(self):
        p = self.gaz.by_id[self.gaz.find("London, Ontario council", ["CAN"])[0]]
        self.assertEqual(p["k"], "city")
        self.assertIn("lat", p)
        self.assertNotIn("geometry", p)


if __name__ == "__main__":
    unittest.main()
