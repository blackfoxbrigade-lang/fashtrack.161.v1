import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import check_state  # noqa: E402


def write(root, rel, obj):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(obj if isinstance(obj, str) else json.dumps(obj))


class StateGuardTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.prev, self.new = os.path.join(self.d, "prev"), os.path.join(self.d, "new")
        write(self.prev, "history.json", {"TUN": [["2026-12-18", 60], ["2026-12-19", 61]], "PRK": [["2026-12-19", 90]]})
        write(self.prev, "events.json", [{"id": f"e{i}"} for i in range(200)])
        write(self.prev, "archive/2026-12.json", {"month": "2026-12", "days": {"2026-12-18": {}, "2026-12-19": {}}})
        write(self.prev, "archive/briefings/2026-12.json", {"month": "2026-12", "days": {"2026-12-19": {}}})
        write(self.prev, "archive/events/2026-12/e.json", {"events": {"e1": {}, "e2": {}}})
        shutil.copytree(self.prev, self.new)

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_normal_growth_passes(self):
        write(self.new, "history.json", {"TUN": [["2026-12-18", 60], ["2026-12-19", 61], ["2026-12-20", 62]], "PRK": [["2026-12-20", 90]],
                                         "CAN": [["2026-12-20", 20]]})
        write(self.new, "archive/2026-12.json", {"month": "2026-12", "days": {"2026-12-18": {}, "2026-12-19": {}, "2026-12-20": {}}})
        write(self.new, "events.json", [{"id": f"e{i}"} for i in range(150)])        # pruning by age is normal
        self.assertEqual(check_state.check(self.prev, self.new), [])

    def test_first_run_has_nothing_to_compare(self):
        self.assertEqual(check_state.check(os.path.join(self.d, "missing"), self.new), [])

    def test_lost_archive_day_history_and_events_are_caught(self):
        write(self.new, "archive/2026-12.json", {"month": "2026-12", "days": {"2026-12-19": {}}})
        write(self.new, "archive/events/2026-12/e.json", {"events": {"e2": {}}})
        os.remove(os.path.join(self.new, "archive/briefings/2026-12.json"))
        write(self.new, "history.json", {"TUN": [["2026-12-19", 61]]})
        write(self.new, "events.json", [{"id": "e1"}])
        errs = " | ".join(check_state.check(self.prev, self.new))
        for part in ("archive/2026-12.json: 1 archived days", "archive/events/2026-12/e.json: 1 archived records", "briefings/2026-12.json: archive file missing",
                     "history.json: 2 countries", "from 200 to 1"):
            self.assertIn(part, errs)

    def test_unparseable_file_stops_the_save(self):
        write(self.new, "seen.json", '{"truncated": ')
        self.assertIn("seen.json: does not parse", check_state.check(self.prev, self.new)[0])
        with contextlib.redirect_stdout(io.StringIO()):                     # keep the CI log free of a fake guard failure
            self.assertEqual(check_state.main([self.prev, self.new]), 1)


if __name__ == "__main__":
    unittest.main()

