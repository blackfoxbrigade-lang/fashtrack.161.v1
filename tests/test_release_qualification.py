"""Release qualification (directive 3.5): a release only for the commit that is deployed, tested and live-checked."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
from qualify_release import channel, qualify  # noqa: E402

CL = "# Changelog\n\n## 1.15.1 — 21 Dec 2026\n\n* fixes\n\n## 1.15.0 — 21 Dec 2026\n\n* map\n"
B = {"commit": "a" * 40, "version": "1.15.1"}


def q(**kw):
    a = dict(version="1.15.1", commit="a" * 40, build=B, ci_ok=True, health_state="HEALTHY", tags=["v1.15.0"], changelog=CL)
    a.update(kw)
    return qualify(**a)


class QualificationTest(unittest.TestCase):
    def test_qualified_release(self):
        self.assertEqual(q(), (True, "stable", []))

    def test_failed_deployment_blocks_the_release(self):
        ok, _, why = q(build={"commit": "b" * 40, "version": "1.15.1"})
        self.assertFalse(ok)
        self.assertIn("deployment", why[0])
        self.assertFalse(q(build=None)[0])

    def test_ci_health_notes_versions(self):
        self.assertFalse(q(ci_ok=False)[0])
        self.assertFalse(q(health_state="CRITICAL DEGRADATION")[0])
        self.assertFalse(q(health_state=None)[0])
        self.assertTrue(q(health_state="SIGNIFICANT DEGRADATION")[0])
        self.assertFalse(q(build={"commit": "a" * 40, "version": "1.15.0"})[0])          # live site reports another version
        self.assertFalse(q(changelog="# Changelog\n\n## Unreleased\n\n* x\n")[0])

    def test_idempotent_and_never_downgrades(self):
        self.assertEqual(q(tags=["v1.15.0", "v1.15.1"])[0:2], (False, "stable"))
        ok, _, why = q(tags=["v1.16.0"])
        self.assertFalse(ok)
        self.assertIn("newer", why[0])
        self.assertTrue(q(tags=[])[0])                                                   # the very first release

    def test_channels(self):
        self.assertEqual([channel(v) for v in ["2.0.0", "2.0.0-rc.1", "2.0.0-beta.2", "2.0.0-alpha.1", "2.0.0-dev.3", "2.0"]],
                         ["stable", "release candidate", "beta", "experimental", "development", None])
        cl = CL + "\n## 2.0.0-rc.1 — 1 Feb 2027\n\n* rc\n"
        self.assertEqual(q(version="2.0.0-rc.1", build={"commit": "a" * 40, "version": "2.0.0-rc.1"}, changelog=cl)[:2], (True, "release candidate"))
        self.assertFalse(q(version="2.0.0-dev.1", build={"commit": "a" * 40, "version": "2.0.0-dev.1"}, changelog=cl + "\n## 2.0.0-dev.1\n\n* d\n")[0])


if __name__ == "__main__":
    unittest.main()
