"""External comparison with Freedom House: statistics only, never an input to scores."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import external as X  # noqa: E402

CSV = """Entity,Code,Year,Political rights score,World region according to OWID
Abkhazia,OWID_ABK,2025,9,
Kosovo,OWID_KOS,2025,25,Europe
Tunisia,TUN,2024,20,Africa
Tunisia,TUN,2025,12,Africa
World,OWID_WRL,2025,20,
Bad,BAD,2025,99,
"""


@mock.patch.object(X, "log", lambda *a: None)                 # keep test messages out of the pipeline's CI log
class ExternalTest(unittest.TestCase):
    def test_parse_latest_year_country_codes_and_range(self):
        self.assertEqual(X.parse_latest(CSV, 40), {"KOS": (2025, 25.0), "TUN": (2025, 12.0)})

    def test_ranks_and_spearman(self):
        self.assertEqual(X.ranks([10, 20, 20, 5]), [2.0, 3.5, 3.5, 1.0])
        x = list(range(30))
        self.assertEqual(X.spearman(x, [v * 2 for v in x])["rho"], 1.0)
        self.assertEqual(X.spearman(x, [-v for v in x])["rho"], -1.0)
        lo, hi = X.spearman(x, [v + (7 if v % 3 else -7) for v in x])["ci95"]
        self.assertTrue(-1 <= lo < hi <= 1)
        self.assertIsNone(X.spearman([1, 2, 3], [1, 2, 3]))                        # too few to say anything

    def test_compare_inverts_freedom_house_and_lists_disagreements_without_their_values(self):
        codes = [f"C{i:02d}" for i in range(20)]
        scores = {c: {"score": 5 * i, "baseline": 5 * i, "adjustment": 0, "name": c} for i, c in enumerate(codes)}
        fh = {c: 100 - 5 * i for i, c in enumerate(codes)}                            # perfectly consistent: more free = less risk
        fh["C00"], fh["C19"] = 0, 100                                                  # two strong disagreements
        r = X.compare(scores, fh)
        self.assertEqual(r["countries_compared"], 20)
        self.assertGreater(r["overall_score"]["rho"], 0.4)                   # the two swapped extremes pull it down from 1
        self.assertEqual({x["iso3"] for x in r["largest_rank_differences"][:2]}, {"C00", "C19"})
        self.assertNotIn("freedom_house_score", r["largest_rank_differences"][0])

    def test_weekly_cadence_and_failure_keeps_previous(self):
        prev = {"computed_ts": 1000, "overall_score": {"rho": 0.9}}
        self.assertIs(X.run({}, 1000 + 86400, prev, "g"), prev)                       # within the week: no download
        with mock.patch.object(X, "fetch_fh", side_effect=OSError("down")):
            self.assertIs(X.run({}, 1000 + 8 * 86400, prev, "g"), prev)
        codes = [f"C{i:02d}" for i in range(12)]
        scores = {c: {"score": i, "baseline": i, "adjustment": i % 3, "name": c} for i, c in enumerate(codes)}
        with mock.patch.object(X, "fetch_fh", return_value=({c: 100 - i for i, c in enumerate(codes)}, 2025)):
            r = X.run(scores, 1000 + 8 * 86400, prev, "2026-12-20")
        self.assertEqual((r["reference_year"], r["overall_score"]["rho"], r["computed_ts"]), (2025, 1.0, 1000 + 8 * 86400))


if __name__ == "__main__":
    unittest.main()
