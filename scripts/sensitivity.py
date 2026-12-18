"""Prints how far recent events can move a country's overall score. Use it when changing scoring constants.
Usage: python scripts/sensitivity.py"""
import json
import os
import sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, root)
from pipeline import scoring

CFG = json.load(open(os.path.join(root, "config", "config.json")))["scoring"]
NOW = 1_800_000_000


def make(n, sev, per_type, domains):
    ev = []
    for t in scoring.IND[:per_type]:
        for i in range(n):
            ev.append({"id": f"{t}{i}", "ts": NOW - 3 * 86400, "iso3": ["XXX"], "type": t, "sev": sev, "title": f"{t}{i}",
                       "url": "https://x.example/a", "domains": [f"d{j}.com" for j in range(domains)], "publish": True})
    return ev


print("Overall-score change from recent events (points). Rows: scenario. Columns: V-Dem-derived baseline risk.")
print(f"{'scenario':46s} {'base 20':>8s} {'base 50':>8s} {'base 80':>8s}")
for name, args in [("quiet: 2 events, 1 indicator, sev 1", (2, 1, 1, 1)),
                   ("typical: 6 events/indicator, 2 indicators, sev 2", (6, 2, 2, 2)),
                   ("busy: 12 events/indicator, 3 indicators, sev 2", (12, 2, 3, 3)),
                   ("crisis: 25 events/indicator, 5 indicators, sev 3", (25, 3, 5, 4))]:
    row = []
    for b in (20, 50, 80):
        base = {"XXX": {i: b for i in scoring.IND}}
        s = scoring.compute(make(*args), base, NOW, CFG)["XXX"]
        row.append(f"{s['adjustment']:+.1f}")
    print(f"{name:46s} {row[0]:>8s} {row[1]:>8s} {row[2]:>8s}")
print(f"\nHard ceiling: events add at most {CFG['adjust_max_points']} points per indicator (and never past 100).")
