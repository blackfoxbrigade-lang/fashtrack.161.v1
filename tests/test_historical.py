import os
import tempfile
import unittest

from pipeline import historical


class HistoricalTests(unittest.TestCase):
    def test_party_zeroes_are_not_missing(self):
        raw = (b"country_name_short,election_date,party_id,party_name,party_name_short,party_name_english,"
               b"election_type,election_id,vote_share,seats,seats_total\nCAN,2020-01-01,7,Demo,D,Demo,parliament,12,0,0,10")
        self.assertEqual(historical.parse("parties", raw)[0][-3:], ["0", "0", "10"])

    def test_unknown_country_and_missing_day(self):
        raw = b"country,year,month,day,coup\nUnknown,1999,4,.,1\nCanada,2000,5,1,2"
        rows = historical.parse("coups", raw)
        self.assertEqual(rows[0][:2], ["", "1999-04"])
        self.assertEqual(rows[1][:2], ["CAN", "2000-05-01"])

    def test_recover_changed_rows(self):
        with tempfile.TemporaryDirectory() as state, tempfile.TemporaryDirectory() as out:
            path = os.path.join(state, "archive_coups.json")
            data = {"rows": [["CAN", "2000", "Canada", i, "1"] for i in range(300)],
                    "url": historical.SOURCES["coups"], "fetched": 1}
            historical.save_json(path, data)
            historical.publish(state, out, 2, "now", False)
            damaged = historical.load_json(path, {})
            damaged["rows"][0][1] = "2001"
            historical.save_json(path, damaged)
            historical.publish(state, out, 3, "later", False)
            result = historical.load_json(os.path.join(out, "archive_coups.json"), {})
            self.assertEqual(result["rows"], data["rows"])
            self.assertTrue(result["retained"])

    def test_backfill_and_same_size_replacement(self):
        before = [["CAN", "2001-01-01", "a", "", "", "", "", "1"]]
        older = [["CAN", "1998-01-01", "b", "", "", "", "", "2"]]
        self.assertEqual(historical.changes(before, before + older)["backfill_dates"], ["1998-01-01"])
        with self.assertRaises(ValueError):
            historical.changes(before, older)
