"""Trend windows, release manifest and daily archive (v1.1 reliability repairs)."""
import json
import os
import sys
import tempfile
import unittest
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import archive, release, scoring

TODAY = date(2026, 12, 19)


def _w(p, obj, raw=None):
    with open(p, "w") as f:
        f.write(raw if raw is not None else json.dumps(obj))


def hist(days, score=50, fp="f1", step=1, start_offset=0, today=TODAY):
    """Daily observations for the last `days` days (oldest first), one every `step` days."""
    return [[(today - timedelta(days=d)).isoformat(), score, fp] for d in range(days + start_offset, start_offset - 1, -step)]


class TrendTest(unittest.TestCase):
    def test_first_day_has_no_changes_and_no_invented_history(self):
        t = scoring.trend([[TODAY.isoformat(), 60, "f1"]], TODAY)
        self.assertEqual(len(t["trend"]), 13)
        self.assertEqual(t["trend"][:12], [None] * 12)            # never filled with the first score
        self.assertEqual(t["trend"][12], 60)
        self.assertTrue(all(v is None for v in t["changes"].values()))
        self.assertEqual(t["history"]["days"], 0)
        self.assertEqual(t["change_unavailable"]["7d"], "insufficient_history")

    def test_seven_days(self):
        h = hist(7)
        h[-1][1] = 55
        t = scoring.trend(h, TODAY)
        self.assertEqual(t["changes"]["7d"], 5)
        self.assertIsNone(t["changes"]["30d"])

    def test_fourteen_days_is_not_twelve_weeks(self):
        t = scoring.trend(hist(14), TODAY)
        self.assertIsNotNone(t["changes"]["7d"])
        self.assertIsNone(t["changes"]["84d"])                    # the old code showed "12 weeks" after 14 days
        self.assertEqual(sum(v is not None for v in t["trend"]), 3)  # weekly samples at -14, -7, 0 only

    def test_thirty_days(self):
        t = scoring.trend(hist(30), TODAY)
        self.assertEqual(t["changes"]["30d"], 0)
        self.assertIsNone(t["changes"]["84d"])

    def test_77_days_is_not_enough_for_12_weeks(self):
        t = scoring.trend(hist(77), TODAY)
        self.assertIsNone(t["changes"]["84d"])
        self.assertIsNone(t["trend"][0])

    def test_84_days_gives_a_12_week_change_over_13_samples(self):
        h = hist(84)
        h[-1][1] = 58
        t = scoring.trend(h, TODAY)
        self.assertEqual(t["changes"]["84d"], 8)
        self.assertEqual(len(t["trend"]), 13)
        self.assertTrue(all(v is not None for v in t["trend"]))
        self.assertEqual(t["trend_dates"], [(TODAY - timedelta(days=84)).isoformat(), TODAY.isoformat()])

    def test_gaps_are_missing_not_flat(self):
        h = [r for r in hist(84) if not (20 <= (TODAY - date.fromisoformat(r[0])).days <= 40)]
        t = scoring.trend(h, TODAY)
        self.assertIn(None, t["trend"])                            # weeks inside the gap are None
        self.assertIsNotNone(t["changes"]["84d"])

    def test_tolerates_a_missed_day_at_the_window_edge(self):
        h = [r for r in hist(31) if r[0] != (TODAY - timedelta(days=30)).isoformat()]
        self.assertIsNotNone(scoring.trend(h, TODAY)["changes"]["30d"])   # day 31 stands in (within 3 days)

    def test_methodology_change_is_not_a_political_change(self):
        h = hist(30, fp="old")
        h[-1] = [TODAY.isoformat(), 70, "new"]
        t = scoring.trend(h, TODAY)
        self.assertIsNone(t["changes"]["7d"])
        self.assertEqual(t["change_unavailable"]["7d"], "methodology_changed")

    def test_leap_year(self):
        today = date(2028, 3, 1)
        h = hist(7, today=today)
        self.assertIn("2028-02-29", [r[0] for r in h])
        self.assertEqual(scoring.trend(h, today)["changes"]["7d"], 0)

    def test_unsorted_and_missing_dates(self):
        h = hist(10)[::-1]
        self.assertEqual(scoring.trend(h, TODAY)["changes"]["7d"], 0)
        self.assertIsNone(scoring.trend([], TODAY)["history"]["first"])

    def test_history_keeps_fingerprint_and_one_entry_per_day(self):
        h = {}
        scoring.update_history(h, {"AAA": {"score": 40}}, TODAY, "fp1")
        scoring.update_history(h, {"AAA": {"score": 42}}, TODAY, "fp1")
        self.assertEqual(h["AAA"], [[TODAY.isoformat(), 42, "fp1", "en", 42]])

    def test_language_change_compares_on_common_coverage(self):
        d = lambda n: (TODAY - timedelta(days=n)).isoformat()  # noqa: E731
        h = [[d(7), 50, "fp"], [d(0), 55, "fp", "en+fr", 51]]          # French started being scored in between
        t = scoring.trend(h, TODAY)
        self.assertEqual((t["changes"]["7d"], t["change_basis"]["7d"]), (1, "english_only"))
        self.assertEqual(scoring.fingerprint({"k": 1, "languages_enabled": ["en", "fr"]}, 2024), scoring.fingerprint({"k": 1, "languages_enabled": ["en"]}, 2024))
        h2 = [[d(7), 50, "fp"], [d(0), 55, "fp2", "en", 55]]           # core methodology changed: no comparison at all
        self.assertEqual(scoring.trend(h2, TODAY)["change_unavailable"]["7d"], "methodology_changed")

    def test_fingerprint_changes_with_parameters_and_baseline(self):
        a = scoring.fingerprint({"pressure_k": 5}, 2024)
        self.assertNotEqual(a, scoring.fingerprint({"pressure_k": 6}, 2024))
        self.assertNotEqual(a, scoring.fingerprint({"pressure_k": 5}, 2025))


class ReleaseTest(unittest.TestCase):
    def _out(self, d, gen="2026-12-19T10:00:00+00:00", skip=()):
        for n in release.REQUIRED + ["entities.json"]:
            if n not in skip:
                _w(os.path.join(d, n), {"generated": gen, "x": n})

    def test_valid_release_verifies(self):
        with tempfile.TemporaryDirectory() as d:
            self._out(d)
            m = release.build(d, "2026-12-19T10:00:00+00:00", {k: "1.1" for k in release.VERSION_KEYS}, {})
            self.assertEqual(m["validation"]["status"], "valid")
            self.assertTrue(m["release_id"].startswith("20261219T100000Z-"))
            self.assertTrue(m["datasets"]["data/countries.json"]["required"])
            self.assertFalse(m["datasets"]["data/entities.json"]["required"])
            self.assertEqual(release.verify(d), [])

    def test_missing_required_dataset_is_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            self._out(d, skip=("events.json",))
            m = release.build(d, "2026-12-19T10:00:00+00:00", {}, {})
            self.assertEqual(m["validation"]["status"], "invalid")
            self.assertTrue(release.verify(d))

    def test_mixed_generations_are_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            self._out(d)
            _w(os.path.join(d, "places.json"), {"generated": "2026-12-18T10:00:00+00:00"})
            self.assertEqual(release.build(d, "2026-12-19T10:00:00+00:00", {}, {})["validation"]["status"], "invalid")

    def test_file_changed_after_release_fails_verification(self):
        with tempfile.TemporaryDirectory() as d:
            self._out(d)
            release.build(d, "2026-12-19T10:00:00+00:00", {}, {})
            _w(os.path.join(d, "countries.json"), {"generated": "2026-12-19T10:00:00+00:00", "tampered": 1})
            self.assertTrue(any("checksum" in e for e in release.verify(d)))

    def test_malformed_json_is_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            self._out(d)
            _w(os.path.join(d, "meta.json"), None, "{broken")
            self.assertEqual(release.build(d, "2026-12-19T10:00:00+00:00", {}, {})["validation"]["status"], "invalid")

    def test_optional_files_do_not_change_the_release_id(self):
        with tempfile.TemporaryDirectory() as d:
            self._out(d)
            a = release.build(d, "2026-12-19T10:00:00+00:00", {}, {})["release_id"]
            _w(os.path.join(d, "archive.json"), {"generated": "2026-12-19T10:00:00+00:00"})
            self.assertEqual(a, release.build(d, "2026-12-19T10:00:00+00:00", {}, {})["release_id"])


class ArchiveTest(unittest.TestCase):
    def _scores(self, score=50, adj=5.0, ev=3):
        return {"AAA": {"score": score, "baseline": 45, "adjustment": adj, "components": {i: 40 for i in scoring.IND}, "events30": ev, "sources30": 2}}

    def test_snapshot_round_trip_and_previous_day(self):
        v = {"methodology_fingerprint": "f1", "baseline": {"year": 2024}}
        with tempfile.TemporaryDirectory() as d:
            archive.save(d, archive.snapshot(TODAY - timedelta(days=1), "g1", "r1", v, self._scores(), []))
            archive.save(d, archive.snapshot(TODAY, "g2", "r2", v, self._scores(55, 10.0, 6), []))
            archive.save(d, archive.snapshot(TODAY, "g3", "r3", v, self._scores(56, 11.0, 7), []))   # replaces today's
            prev = archive.previous(d, TODAY)
            self.assertEqual(prev["release_id"], "r1")
            idx = archive.index(d)
            self.assertEqual(idx["observed_days"], 2)
            self.assertEqual(idx["first"], (TODAY - timedelta(days=1)).isoformat())

    def test_month_boundary(self):
        v = {}
        with tempfile.TemporaryDirectory() as d:
            archive.save(d, archive.snapshot(date(2026, 11, 30), "g", "r0", v, self._scores(), []))
            self.assertEqual(archive.previous(d, date(2026, 12, 1))["release_id"], "r0")

    def test_reasons(self):
        v = {"methodology_fingerprint": "f1", "baseline": {"year": 2024}}
        prev = archive.snapshot(TODAY - timedelta(days=1), "g", "r", v, self._scores(50, 5.0, 3), [])
        cur = {**self._scores(55, 10.0, 6)["AAA"], "iso3": "AAA"}
        self.assertIn("rose", archive.reasons(cur, None, prev, v)[0])
        cur = {**self._scores(48, 3.0, 2)["AAA"], "iso3": "AAA"}
        self.assertIn("older events left", archive.reasons(cur, None, prev, v)[0])
        cur = {**self._scores(50, 5.0, 3)["AAA"], "iso3": "AAA"}
        self.assertIn("Unchanged", archive.reasons(cur, None, prev, v)[0])
        r = archive.reasons(cur, None, prev, {"methodology_fingerprint": "f2", "baseline": {"year": 2025}})
        self.assertTrue(any("methodology" in x for x in r) and any("baseline updated" in x.lower() for x in r))
        self.assertIn("First day", archive.reasons(cur, None, None, v)[0])


if __name__ == "__main__":
    unittest.main()


class ReleaseNotesTest(unittest.TestCase):
    def test_section_for_one_version(self):
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
        import release_notes
        text = "# Changelog\n\n## 1.2.0 — 1 Jan\n\n* new\n* more\n\n## 1.1.0 — 1 Dec\n\n* old\n"
        self.assertEqual(release_notes.notes("1.2.0", text), "* new\n* more")
        self.assertEqual(release_notes.notes("1.1.0", text), "* old")
        self.assertIsNone(release_notes.notes("1.3.0", text))
        self.assertIsNone(release_notes.notes("1.2", text.replace("1.2.0", "1.20.0")))


class ResearchPackageTest(unittest.TestCase):
    def test_zip_has_manifest_datasets_archives_and_checksummed_readme(self):
        import hashlib
        import zipfile
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
        import research_package
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, "data", "archive", "briefings"))
            os.makedirs(os.path.join(d, "schemas"))
            files = {"data/countries.json": b'{"countries": {}}', "data/archive/2026-12.json": b"{}", "data/archive/briefings/2026-12.json": b"{}",
                     "data/countries.csv": b"iso3\n", "schemas/countries.schema.json": b"{}", "data/secret.txt": b"not listed"}
            for p, b in files.items():
                with open(os.path.join(d, p), "wb") as f:
                    f.write(b)
            with open(os.path.join(d, "data", "release.json"), "w") as f:
                json.dump({"release_id": "r1", "generated": "2026-12-20T00:00:00+00:00", "methodology_version": "1.3",
                           "datasets": {"data/countries.json": {}, "data/missing.json": {}}}, f)
            out = research_package.build(d)
            z = zipfile.ZipFile(out)
            names = set(z.namelist())
            self.assertTrue({"wwam/README.txt", "wwam/data/release.json", "wwam/data/countries.json", "wwam/data/archive/2026-12.json",
                             "wwam/data/archive/briefings/2026-12.json", "wwam/data/countries.csv", "wwam/schemas/countries.schema.json"} <= names)
            self.assertNotIn("wwam/data/secret.txt", names)
            readme = z.read("wwam/README.txt").decode()
            self.assertIn("Release: r1", readme)
            self.assertIn(hashlib.sha256(files["data/countries.json"]).hexdigest() + "  data/countries.json", readme)
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(research_package.build(d))                       # nothing to package without a release
