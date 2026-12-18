"""Pick hybrid thresholds on the TUNING sets only, then report the blind sets once.
Usage: python scripts/tune_nli.py scores.json [scores2.json ...]"""
import itertools
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import classify, nli

TUNE = ["headlines_tuning.txt", "headlines_real_tuning.txt"]
BLIND = ["headlines_real_holdout.txt", "headlines_real_blind2.txt"]
TYPES = ["violence", "press", "courts", "elections", "minorities", "context"]


def predict(title, sc, cfg, mode):
    rt = classify.strip_site_suffix(title)
    if classify.NEG.search(rt):
        return "none"
    rule = classify.rule_type(rt) or ("context" if classify.ideology_mentions(rt) else None)
    if mode == "rules":
        return rule or "none"
    if classify.CRIME.search(rt) and not classify.POLITICAL.search(rt) and not rule:
        return "none"
    if not rule and not (classify.CAND.search(rt) and not classify.HAZARD.search(rt)):
        return "none"
    return nli.decide(rule, sc, cfg) or "none"


def metrics(rows, cfg, mode):
    tp = fp = fn = ok = 0
    per = {t: [0, 0, 0] for t in TYPES}
    for r in rows:
        y, p = r["label"], predict(r["title"], r["scores"], cfg, mode)
        ok += y == p
        if p != "none" and y != "none": tp += 1
        elif p != "none": fp += 1
        elif y != "none": fn += 1
        for t in TYPES:
            per[t][0] += p == t and y == t; per[t][1] += p == t and y != t; per[t][2] += p != t and y == t
    P = tp / (tp + fp) if tp + fp else 0; R = tp / (tp + fn) if tp + fn else 0
    f1s = [2 * a / (2 * a + b + c) for a, b, c in per.values() if a + b + c]
    return {"n": len(rows), "acc": ok / len(rows), "P": P, "R": R, "F1": 2 * P * R / (P + R) if P + R else 0, "macroF1": sum(f1s) / len(f1s)}


for path in sys.argv[1:]:
    d = json.load(open(path)); sets = d["sets"]
    tune = [r for f in TUNE for r in sets.get(f, [])]
    grid = [{"confirm": c, "add": a, "retype": rt} for c, a, rt in itertools.product([.2, .3, .4, .5, .6, .7], [.6, .7, .8, .85, .9, .95, .97], [.8, .9, .95, 1.01])]
    # objective: relevance F1 on tuning, ties -> higher precision
    best = max(grid, key=lambda g: (round(metrics(tune, g, "hybrid")["F1"], 3), metrics(tune, g, "hybrid")["P"]))
    print(f"\n=== {d['model']} ({d.get('per_sec')} headlines/s)  chosen on tuning sets: {best}")
    for f in TUNE + BLIND:
        if f in sets:
            for mode in ("rules", "hybrid"):
                m = metrics(sets[f], best, mode)
                print(f"  {f:32} {mode:6} n={m['n']:3} acc={m['acc']:.3f} relevance P={m['P']:.2f} R={m['R']:.2f} F1={m['F1']:.2f} macroF1={m['macroF1']:.2f}")
