import unittest

from pipeline.health import collection_window


class CollectionTest(unittest.TestCase):
    def test_incomplete_window(self):
        result = collection_window(1000 * 3600, [{"t": h * 3600} for h in (997, 997, 999, 1000)])
        self.assertEqual(result, {"recorded": 2, "missing": 1, "unknown": 717})

    def test_full_window(self):
        result = collection_window(1000 * 3600, [{"t": h * 3600} for h in range(1001)])
        self.assertEqual(result, {"recorded": 720, "missing": 0, "unknown": 0})
