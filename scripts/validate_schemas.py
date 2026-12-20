"""Validate a built site's public datasets against web/schemas/*.schema.json (runs in CI on the fixture site).

    python scripts/validate_schemas.py site/      # needs the `jsonschema` package (requirements-dev.txt)
"""
import json
import os
import sys

from jsonschema import Draft202012Validator, FormatChecker

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAIRS = {"events": "data/events.json", "countries": "data/countries.json", "places": "data/places.json", "release": "data/release.json",
         "briefing": "data/briefing.json", "explain": "data/explain.json", "legislation": "data/legislation.json", "languages": "data/languages.json",
         "validation_external": "data/validation_external.json"}


def main(site):
    bad = 0
    for name, rel in PAIRS.items():
        path = os.path.join(site, rel)
        if not os.path.exists(path):
            print(f"skip {rel} (not in this build)")
            continue
        with open(os.path.join(ROOT, "web", "schemas", f"{name}.schema.json"), encoding="utf-8") as f:
            schema = json.load(f)
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        errs = sorted(Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(data), key=lambda e: list(e.path))
        for e in errs[:10]:
            print(f"INVALID {rel} at {'/'.join(map(str, e.path)) or '(root)'}: {e.message[:200]}")
        bad += len(errs)
        print(f"{'ok' if not errs else 'FAIL'} {rel} ({len(errs)} errors)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "site"))
