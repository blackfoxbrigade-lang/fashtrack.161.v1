"""Primary-source document library (directive 6.3): permanent ids, stage history, official reports only, link health."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import documents as D  # noqa: E402

DAY = 86400
T0 = 2_000_000_000
BILL = {"jurisdiction": "GB-UK", "id": "UK-1", "title": "Public Order Bill", "stage": "committee", "status": "Committee stage (Commons)",
        "categories": ["assembly_protest"], "latest": "2026-12-20", "url": "https://bills.parliament.uk/bills/1"}
EVS = [{"id": "a", "ts": T0, "type": "courts", "iso3": ["CAN"], "title": "Court ruling", "url": "https://www.canada.ca/en/news/x"},
       {"id": "b", "ts": T0, "type": "press", "iso3": ["CAN"], "title": "News story", "url": "https://news.example/x"}]


class DocumentsTest(unittest.TestCase):
    def test_ids_history_and_official_reports_only(self):
        pub, reg = D.build([BILL], [{"id": "GB-UK", "name": "United Kingdom (Parliament)"}], EVS, {}, T0)
        self.assertEqual(sorted(d["id"] for d in pub["documents"]), ["bill:GB-UK:UK-1", "report:a"])     # the news story is not a document
        bill = next(d for d in pub["documents"] if d["type"] == "bill")
        self.assertEqual((bill["publisher"], bill["availability"]), ("United Kingdom (Parliament)", "not yet checked"))
        pub, reg = D.build([{**BILL, "stage": "third_reading"}], [], EVS, reg, T0 + 3 * DAY)
        self.assertEqual([h[1] for h in reg["bill:GB-UK:UK-1"]["history"]], ["committee", "third_reading"])  # a timeline of stages
        pub, reg = D.build([{**BILL, "stage": "third_reading"}], [], EVS, reg, T0 + 4 * DAY)
        self.assertEqual(len(reg["bill:GB-UK:UK-1"]["history"]), 2)                                       # no change, no entry

    def test_link_checks_oldest_first_and_availability(self):
        seen = []
        chk = lambda u: (seen.append(u), 404 if "canada" in u else 200)[1]   # noqa: E731
        pub, reg = D.build([BILL], [], EVS, {}, T0, check=chk, max_checks=1)
        self.assertEqual(len(seen), 1)
        pub, reg = D.build([BILL], [], EVS, reg, T0 + DAY, check=chk, max_checks=1)
        self.assertEqual(len(set(seen)), 2)                                    # the other document is checked next
        av = {d["id"]: d["availability"] for d in pub["documents"]}
        self.assertEqual(av["report:a"], "unavailable (404)")
        self.assertEqual(av["bill:GB-UK:UK-1"], "available")

    def test_documents_that_disappear_are_forgotten_after_90_days(self):
        _, reg = D.build([BILL], [], [], {}, T0)
        _, reg = D.build([], [], [], reg, T0 + 30 * DAY)
        self.assertIn("bill:GB-UK:UK-1", reg)
        _, reg = D.build([], [], [], reg, T0 + 91 * DAY)
        self.assertNotIn("bill:GB-UK:UK-1", reg)


class ArchiveTest(unittest.TestCase):
    def test_discover_public_election_reports(self):
        reports = [dict(EVS[0], id="public", url="https://www.elections.ca/report"),
                   dict(EVS[0], id="hidden", url="https://www.elections.ca/other", publish=False)]
        pub, _ = D.build([], [], reports, {}, T0)
        self.assertEqual([d["id"] for d in pub["documents"]], ["report:public"])
        self.assertFalse(D.election_source("https://www.elections.ca.example.org/report"))

    def test_archive_links_checked_once(self):
        import json
        from pathlib import Path

        data = json.loads((Path(__file__).resolve().parents[1] / "config/institutional_records.json").read_text(encoding="utf-8"))
        self.assertEqual(len(data), len({r["id"] for r in data}))
        self.assertTrue(all(r["url"].startswith("https://") for r in data))
        seen = []
        D.build([], [], [], {}, T0, check=lambda url: seen.append(url) or 200, records=data)
        self.assertEqual(len(seen), min(40, len({r["url"] for r in data})))
        seen.clear()
        pub, _ = D.build([], [], [], {}, T0, check=lambda url: seen.append(url) or 200, records=data, max_checks=len(data))
        self.assertEqual(len(seen), len({r["url"] for r in data}))
        self.assertEqual(len(data), pub["count"])
        self.assertTrue(all(d["availability"] == "available" for d in pub["documents"]))


if __name__ == "__main__":
    unittest.main()
