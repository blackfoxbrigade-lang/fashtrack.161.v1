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
