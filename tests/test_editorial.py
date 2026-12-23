import tempfile
import unittest
from pathlib import Path

from scripts.editorial import initialize, issue, run


class QueueTest(unittest.TestCase):
    def test_separation(self):
        with tempfile.TemporaryDirectory() as folder:
            with initialize(Path(folder) / "queue") as db:
                author, reviewer, editor = (issue(db, name) for name in ("author", "reviewer", "editor"))
                payload = '{"format":"wwam-protected-1","iv":"AAAAAAAAAAAAAAAA","data":"AAAAAAAAAAAAAAAAAAAAAAAA"}'
                packet = run(db, author, "submit", payload=payload)
                for token in ("invalid", author, reviewer):
                    with self.assertRaises(PermissionError):
                        run(db, token, "accept", packet)
                with self.assertRaises(ValueError):
                    run(db, editor, "accept", packet)
                self.assertEqual(run(db, reviewer, "read", packet), payload)
                run(db, reviewer, "recommend", packet)
                run(db, editor, "accept", packet)
                self.assertEqual(run(db, editor, "queue"), [(packet, "accept")])
                with self.assertRaises(ValueError):
                    run(db, editor, "accept", packet)
            db.close()
