"""Score every labelled headline set with an NLI model and save raw scores (for threshold tuning offline).
Usage: python scripts/eval_nli.py <model> <out.json>"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline.nli import Scorer

model, out = sys.argv[1], sys.argv[2]
sets = {}
for f in sorted(os.listdir("tests")):
    if f.startswith("headlines_") and f.endswith(".txt"):
        rows = [l.rstrip("\n").split("|", 1) for l in open(os.path.join("tests", f), encoding="utf-8") if l.strip() and not l.startswith("#")]
        sets[f] = [{"label": a, "title": b} for a, b in rows]
extra = os.environ.get("EXTRA_TITLES")
if extra and os.path.exists(extra):
    sets["blind2_unlabelled"] = [{"label": "?", "title": t} for t in json.load(open(extra))]
t0 = time.time(); s = Scorer(model); load = time.time() - t0
n = 0; t1 = time.time()
for rows in sets.values():
    for r, sc in zip(rows, s.score([r["title"] for r in rows])):
        r["scores"] = sc
    n += len(rows)
secs = time.time() - t1
print(f"{model}: load {load:.0f}s, {n} headlines in {secs:.0f}s ({n / secs:.1f}/s)")
json.dump({"model": model, "per_sec": round(n / secs, 2), "sets": sets}, open(out, "w"))
