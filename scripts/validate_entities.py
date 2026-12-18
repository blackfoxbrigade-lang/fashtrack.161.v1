"""Validate config/entities.json (run on every pull request that touches profiles)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import entities

path = sys.argv[1] if len(sys.argv) > 1 else "config/entities.json"
ok, bad = entities.load_all(json.load(open(path, encoding="utf-8")))
for i, errs in bad:
    print(f"INVALID {i}:")
    for e in errs:
        print("  -", e)
print(f"{len(ok)} valid, {len(bad)} invalid")
raise SystemExit(1 if bad else 0)
