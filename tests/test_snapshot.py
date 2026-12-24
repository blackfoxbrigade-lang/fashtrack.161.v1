import json
import tempfile
import unittest
from pathlib import Path

from scripts import research_snapshot as snap


class SnapshotTest(unittest.TestCase):
    def test_roundtrip(self):
        files = dict.fromkeys(snap.FILES + snap.EXTRA, b"[]")
        files["release.json"] = json.dumps({
            "validation": {"status": "valid"},
            "datasets": {"data/" + k: {"sha256": snap.digest(v)} for k, v in files.items()}
        }).encode()
        with tempfile.TemporaryDirectory() as root:
            dest = Path(root) / "verified"
            receipt = snap.capture(dest, files.__getitem__)
            snap.verify(dest, receipt)
            (dest / snap.EXTRA[0]).unlink()
            with self.assertRaises(FileNotFoundError):
                snap.verify(dest, receipt)
            snap.verify(dest, receipt, legacy=True)
            (dest / snap.FILES[0]).write_bytes(b"{}")
            with self.assertRaises(ValueError):
                snap.verify(dest, receipt, legacy=True)
            files[snap.FILES[1]] = b"{}"
            with self.assertRaises(ValueError):
                snap.capture(Path(root) / "bad", files.__getitem__)
            self.assertFalse((Path(root) / "bad").exists())
