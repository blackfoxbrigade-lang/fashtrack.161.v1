import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pipeline import annual

HEADER = b"Entity,Code,Year,World region,Electoral Democracy Index\n"


class AnnualTest(unittest.TestCase):
    def test_missing_and_aggregate(self):
        blob = HEADER + b"A,CAN,2000,,0\nA,CAN,2002,,1\nWorld,OWID_WRL,2002,,0.3\n"
        self.assertEqual(annual.parse(blob, 2026)["countries"], {"CAN": {"2000": 0, "2002": 1}})

    def test_turnout_units(self):
        header = b"Entity,Code,Year,Voter turnout of registered voters\n"
        for key in annual.TURNOUT:
            data = annual.parse(header + b"A,CAN,2000,0\nA,CAN,2002,101.5", 2026, key)
            self.assertEqual(data["countries"]["CAN"], {"2000": 0, "2002": 101.5})
            for invalid in (b"-1", b"nan", b"inf"):
                with self.assertRaises(ValueError):
                    annual.parse(header + b"A,CAN,2000," + invalid, 2026, key)

    def test_invalid(self):
        for blob in (b"broken", HEADER + b"A,CAN,2023,,nan", HEADER + b"A,CAN,2022,,0\nA,CAN,2022,,1"):
            with self.assertRaises(ValueError):
                annual.parse(blob, 2026)

    def test_replay_does_not_fetch_and_failed_refresh_keeps_edition(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(annual, "http_get", side_effect=OSError("unavailable")) as get:
            annual.save_json(str(Path(tmp) / annual.FILE), {"fetched": 1, "countries": {"CAN": {"2022": .7}}})
            for live in (False, True):
                annual.publish(tmp, Path(tmp) / "out", 1800000000, "test", live)
                self.assertEqual(annual.load_json(Path(tmp) / "out" / annual.FILE, {})["fetched"], 1)
            get.assert_called_once()

    def test_series_identity_and_separate_urls(self):
        for key, (slug, labels) in annual.EXTRA.items():
            if key == "regime":
                continue
            data = HEADER.replace(b"Electoral Democracy", labels[0].encode()) + b"A,CAN,2001,,0.5"
            edition = annual.parse(data, 2026, key)
            self.assertEqual(edition["countries"]["CAN"]["2001"], 0.5)
            self.assertIn(annual.SLUGS[slug], edition["url"])
            with self.assertRaises(ValueError):
                annual.parse(HEADER, 2026, key)

    def test_revision_counts_zero_and_new_countries(self):
        previous = {"countries": {"CAN": {"2000": 0, "2001": .5}}, "sha256": "prior"}
        new = {"countries": {"CAN": {"2000": 0, "2001": .6, "2002": 0}, "DEU": {"2001": .7}}}
        self.assertEqual(annual.revision(previous, new), {"previous_sha256": "prior", "added": 2, "changed": 1})

    def test_regime_codes_and_labels(self):
        head = b"Entity,Code,Year,Political regime\n"
        data = annual.parse(head + b"A,CAN,2000,0\nA,CAN,2002,Liberal democracy", 2026, "regime")
        self.assertEqual(data["countries"]["CAN"], {"2000": 0, "2002": 3})
        for value in (b"-1", b"4", b"0.5", b"nan"):
            with self.assertRaises(ValueError):
                annual.parse(head + b"A,CAN,2001," + value, 2026, "regime")

    def test_political_liberties(self):
        raw = b"Entity,Code,Year,Political civil liberties index,Lower bound\nA,CAN,2000,0.61,0.51"
        self.assertEqual(annual.parse(raw, 2026, "liberties")["countries"]["CAN"], {"2000": .61})
        with self.assertRaises(ValueError):
            annual.parse(raw.replace(b"0.61", b"61"), 2026, "liberties")
