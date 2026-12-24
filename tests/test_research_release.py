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
        self.assertGreaterEqual(len(editions), 50)
