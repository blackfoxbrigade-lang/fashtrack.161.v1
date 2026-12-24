import unittest
from unittest.mock import patch

from pipeline.sources import fetch_gdelt_files


class Recovery(unittest.TestCase):
    @patch("pipeline.sources.parse_gkg")
    @patch("pipeline.sources.http_get")
    def test_index_failure_and_corrupt_slice(self, get, parse):
        def fetch(url, **kwargs):
            if url.endswith(".txt"):
                raise TimeoutError
            return url

        get.side_effect = fetch
        parse.side_effect = [ValueError(), [{"url": "https://example.org"}]]
        done = set()
        rows, health = fetch_gdelt_files({"gkg_slices": 2}, 1800, done)
        self.assertEqual(done, {"19700101000000"})
        self.assertEqual(len(rows), 1)
        self.assertEqual(health[0]["failed_slices"], 1)
        self.assertFalse(health[0]["ok"])
        parse.side_effect = None
        parse.return_value = []
        _, health = fetch_gdelt_files({"gkg_slices": 2}, 1800, done)
        self.assertTrue(health[0]["ok"])
        self.assertEqual(health[0]["skipped_already_done"], 1)
        self.assertEqual(len(done), 2)

    @patch("pipeline.sources.parse_gkg")
    @patch("pipeline.sources.http_get")
    def test_stale_index_then_recovery(self, get, parse):
        get.side_effect = lambda url, **kw: "19700101000000.gkg.csv.zip" if url.endswith(".txt") else b""
        done = set()
        _, health = fetch_gdelt_files({"gkg_slices": 1}, 9000, done)
        self.assertTrue(health[0]["index_fallback"])
        self.assertFalse(health[0]["ok"])
        self.assertFalse(done)
        get.side_effect = lambda url, **kw: "19700101021500.gkg.csv.zip" if url.endswith(".txt") else b"data"
        parse.return_value = []
        _, health = fetch_gdelt_files({"gkg_slices": 1}, 9000, done)
        self.assertTrue(health[0]["ok"])
        self.assertEqual(done, {"19700101021500"})
