import unittest

from scripts.audit_cadence import audit


class CadenceTest(unittest.TestCase):
    def test_gaps_duplicates_partial_and_future(self):
        result = audit([{"t": t} for t in [10801, 3601, 3601, 3602, 14402, 18001]], 14403, 4)
        self.assertEqual(result["observed_hours"], 2)
        self.assertEqual(result["unknown_before_history_hours"], 1)
        self.assertEqual(result["missing_hours_utc"], ["1970-01-01T02:00:00+00:00"])
        self.assertEqual(result["age_seconds"], 1)
        self.assertEqual(result["longest_between_runs_seconds"], 7199)

    def test_empty(self):
        result = audit([], 86400)
        self.assertEqual(result["unknown_before_history_hours"], 24)
        self.assertIsNone(result["age_seconds"])
        with self.assertRaises(ValueError):
            audit([], 86400, 0)
