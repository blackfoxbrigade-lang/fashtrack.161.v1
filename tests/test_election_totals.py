import json
import unittest
from pathlib import Path


class ElectionTotals(unittest.TestCase):
    def test_allocated(self):
        path = Path(__file__).resolve().parents[1] / "config" / "institutional_records.json"
        rows = json.loads(path.read_text(encoding="utf-8"))
        for election, size in [("CAN-2025-04-28", 343), ("DEU-2025-02-23", 630), ("NZL-2023-10", 122), ("AUS-2025-05", 150)]:
            entries = [r for r in rows if r.get("election") == election]
            self.assertEqual(len({r["party"] for r in entries}), len(entries))
            self.assertEqual(sum(r["seats"] for r in entries), size)
            self.assertTrue(all(r["allocated"] == size for r in entries))
