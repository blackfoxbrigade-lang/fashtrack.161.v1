import json
import unittest
from pathlib import Path
from urllib.parse import urlsplit

CONFIG = Path(__file__).resolve().parents[1] / "config"


class ResearchRelease(unittest.TestCase):
    def test_language_redundancy(self):
        feeds = json.loads((CONFIG / "config.json").read_text(encoding="utf-8"))["rss"]
        for lang in {f.get("lang", "en") for f in feeds}:
            hosts = {urlsplit(f["url"]).hostname for f in feeds if f.get("lang", "en") == lang}
            self.assertGreaterEqual(len(hosts), 2, lang)

    def test_census_editions(self):
        records = json.loads((CONFIG / "institutional_records.json").read_text(encoding="utf-8"))
        editions = set()
        for row in records:
            if row["category"] != "Press detention":
                continue
            year = row["censusYear"]
            key = (row["jurisdiction"], year, row["reportYear"])
            self.assertNotIn(key, editions)
            editions.add(key)
            self.assertEqual(row["date"], f"{year}-12-01")
            self.assertGreaterEqual(row["reportYear"], year)
            self.assertIs(type(row["detained"]), int)
            self.assertGreaterEqual(row["detained"], 0)
            self.assertTrue(row["url"].startswith("https://cpj.org/"))
        self.assertGreaterEqual(len(editions), 139)

    def test_annual_census_reconciliation(self):
        records = json.loads((CONFIG / "institutional_records.json").read_text(encoding="utf-8"))
        # CPJ grouped Israel and the Occupied Palestinian Territories in these editions.
        for year, total, combined, expected in [(2014, 221, 4, 31), (2015, 199, 1, 27), (2016, 259, 7, 31)]:
            rows = [r for r in records if r.get("censusYear") == year and r["reportYear"] == year]
            self.assertEqual(len(rows), expected)
            self.assertEqual(sum(r["detained"] for r in rows) + combined, total)
            self.assertFalse({"ISR", "PSE"} & {r["jurisdiction"] for r in rows})
