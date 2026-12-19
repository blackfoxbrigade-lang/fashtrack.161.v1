"""Legislative monitor adapter: categories, stage mapping, failure keeps the previous copy."""
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import legislation as L

BILL = {"NumberCode": "C-22", "IsProForma": False, "ShortTitleEn": "Lawful Access Act, 2026", "LongTitleEn": "An Act respecting lawful access",
        "StatusNameEn": "At consideration in committee in the House of Commons", "ParliamentNumber": 45, "SessionNumber": 1, "IsHouseBill": True,
        "PassedHouseFirstReadingDateTime": "2026-10-01T10:00:00-04:00", "PassedHouseSecondReadingDateTime": "2026-11-01T10:00:00-04:00",
        "ReceivedRoyalAssentDateTime": "0001-01-01T00:00:00", "BillDocumentTypeNameEn": "House Government Bill", "SponsorPersonName": " "}


class LegislationTest(unittest.TestCase):
    def test_categories_are_subjects_not_false_matches(self):
        self.assertIn("surveillance_privacy", L.categories("Lawful Access Act"))
        self.assertNotIn("elections", L.categories("An Act to amend the Electricity and Gas Inspection Act"))
        self.assertIn("elections", L.categories("An Act to amend the Canada Elections Act"))
        self.assertEqual(L.categories("An Act relating to railways"), [])

    def test_stage_mapping(self):
        self.assertEqual(L._stage_ca({"StatusNameEn": "Royal assent received"}), "enacted")
        self.assertEqual(L._stage_ca({"StatusNameEn": "At report stage in the House of Commons"}), "committee")
        self.assertEqual(L._stage_ca({"StatusNameEn": "Bill defeated"}), "defeated")
        self.assertEqual(L._stage_ca({"StatusNameEn": "At second reading in the Senate"}), "second_reading")

    def test_collect_and_fallback(self):
        with mock.patch.object(L, "http_get", lambda *a, **k: json.dumps([BILL, {**BILL, "NumberCode": "S-1", "IsProForma": True}]).encode()):
            r = L.collect({"jurisdictions": ["CA-federal"]}, None)
        self.assertEqual([b["number"] for b in r["bills"]], ["C-22"])
        b = r["bills"][0]
        self.assertEqual((b["stage"], b["dates"]["royal_assent"], b["sponsor"]), ("committee", None, None))
        self.assertTrue(b["url"].endswith("/45-1/C-22"))

        def boom(*a, **k):
            raise OSError("down")
        with mock.patch.object(L, "http_get", boom):
            r2 = L.collect({"jurisdictions": ["CA-federal"]}, r)
        self.assertFalse(r2["jurisdictions"][0]["ok"])
        self.assertEqual(len(r2["bills"]), 1)              # previous copy kept, marked stale


if __name__ == "__main__":
    unittest.main()
