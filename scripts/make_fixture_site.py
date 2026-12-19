"""Build a throwaway site directory from invented test headlines, for tests/e2e/run.js.
Usage: python scripts/make_fixture_site.py <site_dir>
The headlines and the 'Example Defence League' profile are fictional test data and are never published."""
import json
import os
import shutil
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pipeline import run  # noqa: E402

HEADLINES = [("Police detain journalists in Lahore, Pakistan over protest coverage", 3),
             ("Court dissolves opposition party in Lahore, Pakistan, say lawyers", 1),
             ("Journalists arrested in Turkey over protest coverage", 3),
             ("Opposition leaders detained ahead of vote in Turkey", 2),
             ("Election postponed in Zimbabwe amid opposition arrests", 2),
             ("Journalists beaten at rally in Nairobi, Kenya", 2),
             ("Constitutional court ruling curbs opposition in Hungary, critics say", 2),
             ("Electoral commission bars candidates in Hungary", 2)]
ENTITY = [{"id": "example-defence-league", "name": "Example Defence League", "type": "group", "iso3": "HUN", "ideology": [],
           "summary": "Fictional organisation used only to test the layout.", "sources": ["https://example.org/a"],
           "reviewed_by": "Test Reviewer", "reviewed_on": "2026-12-01"}]


def main(site):
    now = int(time.time())
    # each outlet words the story differently (identical headlines would be syndicated copies, not corroboration)
    vary = ["{t}", "Report: {t}, eyewitnesses describe the scene", "Update on {t} as rights groups react"]
    items = [{"title": vary[i % 3].format(t=t), "url": f"https://news{i}.example/{k}-{i}", "ts": now - 3600 * (k + 1) * (i + 1) // 2, "source": f"news{i}.example"}
             for k, (t, n) in enumerate(HEADLINES) for i in range(n)]
    shutil.rmtree(site, ignore_errors=True)
    shutil.copytree(os.path.join(ROOT, "web"), site)
    with tempfile.TemporaryDirectory() as d:
        json.dump(items, open(os.path.join(d, "items.json"), "w"))
        json.dump(ENTITY, open(os.path.join(d, "entities.json"), "w"))
        return run.main(["--fixture", os.path.join(d, "items.json"), "--entities", os.path.join(d, "entities.json"),
                         "--out", os.path.join(site, "data"), "--state", os.path.join(d, "state"),
                         "--config", os.path.join(ROOT, "config", "config.json"),
                         "--seed-gazetteer", os.path.join(ROOT, "config", "gazetteer_seed.json")])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
