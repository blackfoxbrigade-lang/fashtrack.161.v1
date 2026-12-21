"""Score sensitivity explorer (directive 4.6): the published inputs reproduce the official scores, and the browser's
JavaScript recalculation agrees with the Python reference under every option."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pipeline import scoring, sensitivity  # noqa: E402

NOW = 2_000_000_000
CFG = {"window_days": 30, "half_life_days": 10, "pressure_k": 5, "adjust_max_points": 25, "languages_enabled": ["en", "fr"]}


def ev(i, iso, t, doms, age_days, **kw):
    return {"id": f"e{i}", "iso3": iso, "type": t, "sev": 1 + i % 3, "domains": doms, "ts": NOW - int(age_days * 86400),
            "title": f"t{i}", "url": f"https://x{i}.example/a", **kw}


EVENTS = [ev(0, ["AAA"], "press", ["a.example", "b.example"], 1), ev(1, ["AAA"], "courts", ["a.example"], 3, nli=0.99),
          ev(2, ["AAA", "BBB"], "violence", ["c.example"], 12, syndicated=["d.example"]), ev(3, ["BBB"], "elections", ["e.example"], 20, lang="fr"),
          ev(4, ["BBB"], "press", ["f.example", "g.example", "h.example"], 2, url="https://www.parl.ca/x"), ev(5, ["CCC"], "minorities", ["i.example"], 5),
          ev(6, ["CCC"], "minorities", ["j.example"], 6), ev(7, ["CCC"], "press", ["k.example"], 7), ev(8, ["AAA"], "press", ["a.example"], 40),
          ev(9, ["AAA"], "press", ["l.example"], 4, recovery="implemented")]
BASE = {"AAA": {"violence": 30, "press": 55, "courts": 50, "elections": 40, "minorities": 45}, "BBB": {"violence": 20, "press": 35}}
OPTS = [({}, {}), ({"exclude_syndicated": True}, {"syn": True}), ({"rules_only": True}, {"rules": True}), ({"corroborated_only": True}, {"corr": True}),
        ({"official_only": True}, {"off": True}), ({"english_only": True}, {"en": True}), ({"window": 7}, {"window": 7})]


class SensitivityTest(unittest.TestCase):
    def setUp(self):
        self.off = scoring.compute(EVENTS, BASE, NOW, CFG)
        self.S = sensitivity.build(EVENTS, BASE, NOW, CFG, self.off, "g")

    def test_default_reproduces_official_scores(self):
        self.assertEqual(sensitivity.recompute(self.S), {c: s["score"] for c, s in self.off.items()})

    def test_options_only_remove_reports(self):
        base = sensitivity.recompute(self.S)
        for py, _ in OPTS[1:]:
            alt = sensitivity.recompute(self.S, **py)
            for c, v in alt.items():
                self.assertLessEqual(v, base[c], (py, c))

    @unittest.skipUnless(shutil.which("node"), "node not installed")
    def test_browser_port_matches_reference(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "s.json"), "w") as f:
                json.dump({"S": self.S, "opts": [js for _, js in OPTS]}, f)
            js = ("const fs=require('fs');const src=fs.readFileSync(process.argv[1],'utf8');const f=new Function(src+';return sensRecompute;')();"
                  "const d=JSON.parse(fs.readFileSync(process.argv[2]));console.log(JSON.stringify(d.opts.map(o=>f(d.S,o))));")
            out = subprocess.run(["node", "-e", js, os.path.join(ROOT, "web", "modules", "research.js"), os.path.join(d, "s.json")],
                                 capture_output=True, text=True, check=True).stdout
        for (py, _), got in zip(OPTS, json.loads(out)):
            self.assertEqual(got, {k: v for k, v in sensitivity.recompute(self.S, **py).items()}, py)


if __name__ == "__main__":
    unittest.main()
