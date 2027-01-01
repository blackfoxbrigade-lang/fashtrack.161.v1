import unittest

from pipeline.run import recent_public_events


class EventExportTest(unittest.TestCase):
    def test_oldest_first_input_does_not_hide_new_reports(self):
        now = 2_000_000
        rows = [dict(id=str(i), ts=now-900+i, type="press") for i in range(901)]
        expected = list(reversed(rows[-600:]))
        for sequence in (rows, rows[::-1], rows[::2]+rows[1::2]):
            self.assertEqual(recent_public_events(sequence, now), expected)
        self.assertEqual(rows[0]["id"], "0")

    def test_visibility_and_window_are_applied_before_limit(self):
        now = 2_000_000
        edge = dict(id="edge", type="courts", ts=now-14*86400)
        bad = [dict(edge, ts=edge["ts"]-1), dict(edge, ts=now+1),
               dict(edge, ts=now, publish=False)]
        bad += [dict(edge, type=kind, ts=now) for kind in ("drop", "unreviewed", "candidate")]
        self.assertEqual(recent_public_events(bad*110 + [edge], now), [edge])

    def test_tie_at_cap_is_reproducible(self):
        rows = [dict(id=str(i), ts=100, type="press") for i in range(601)]
        self.assertEqual(recent_public_events(rows, 100), recent_public_events(rows[::-1], 100))
