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


class BoundaryOverrideTest(unittest.TestCase):
    def test_match_counties_by_name_then_by_point(self):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
        import override_boundaries as ob
        sq = lambda x, y: {"type": "Polygon", "coordinates": [[[x, y], [x + 1, y], [x + 1, y + 1], [x, y + 1], [x, y]]]}  # noqa: E731
        shapes = [{"properties": {"shapeName": "Nairobi"}, "geometry": sq(36, -2)}, {"properties": {"shapeName": "Murang'a"}, "geometry": sq(37, -1)},
                  {"properties": {"shapeName": "Elgeyo-Marakwet"}, "geometry": sq(35, 0)}]
        prov = {"a:KEN.05": {"n": "Nairobi County", "lat": -1.3, "lng": 36.8}, "a:KEN.38": {"n": "Murang'A", "lat": -0.7, "lng": 37.1},
                "a:KEN.14": {"n": "Marakwet District", "lat": 0.5, "lng": 35.5}}
        self.assertEqual(ob.match(prov, shapes), {"a:KEN.05": 0, "a:KEN.38": 1, "a:KEN.14": 2})   # the last one by name part, else by point
        self.assertEqual(ob.norm("Tharaka - Nithi County"), "tharakanithi")
        cd = [{"properties": {"shapeName": "Kasaï"}, "geometry": sq(21, -5)}, {"properties": {"shapeName": "Kasaï-Central"}, "geometry": sq(22, -6)},
              {"properties": {"shapeName": "Kasaï-Oriental"}, "geometry": sq(23, -6)}]
        prov2 = {"a:COD.01": {"n": "Kasai"}, "a:COD.23": {"n": "Kasai-Central"}, "a:COD.04": {"n": "East Kasai"}}
        self.assertEqual(ob.match(prov2, cd), {"a:COD.01": 0, "a:COD.23": 1, "a:COD.04": 2})      # exact names before partial ones

