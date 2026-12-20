"""The static security checker catches what it is meant to catch."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
try:
    import check_security as S  # noqa: E402
except ImportError:                      # pyyaml missing: the CI security step installs it
    S = None

GOOD = ('<meta http-equiv="Content-Security-Policy" content="default-src \'self\'; script-src \'self\'; object-src \'none\'; '
        'base-uri \'self\'; form-action \'none\'">')


@unittest.skipIf(S is None, "pyyaml not installed")
class SecurityCheckTest(unittest.TestCase):
    def test_csp(self):
        self.assertEqual(S.check_csp(GOOD), [])
        self.assertTrue(S.check_csp(GOOD.replace("script-src 'self'", "script-src 'self' 'unsafe-inline'")))
        self.assertTrue(S.check_csp(GOOD.replace("object-src 'none'; ", "")))
        self.assertTrue(S.check_csp("<html></html>"))

    def test_html(self):
        self.assertEqual(S.check_html('<script src="app.js"></script><button type="button">x</button>'), [])
        self.assertTrue(S.check_html("<script>alert(1)</script>"))
        self.assertTrue(S.check_html('<img src="x" onerror="alert(1)">'))

    def test_js(self):
        ok = 'el.innerHTML = `<a href="${safe(u)}" target="_blank" rel="noopener noreferrer">x</a><a href="${placeHref(p)}">y</a>`;'
        self.assertEqual(S.check_js("a.js", ok), [])
        for bad in ('eval(x)', 'new Function("a")', 'setTimeout("go()", 5)', 'document.write(x)',
                    'h = `<button onclick="go()">x</button>`', 'h = `<a href="${u}">x</a>`', 'h = `<a href="${safe(u)}" target="_blank">x</a>`'):
            self.assertTrue(S.check_js("a.js", bad), bad)

    def test_repository_passes(self):
        self.assertEqual(S.main(), 0)


if __name__ == "__main__":
    unittest.main()
