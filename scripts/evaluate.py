"""Evaluate the rule classifier on labeled headlines (type|headline per line).
Usage: python scripts/evaluate.py FILE [--errors] [--gate MIN_MACRO_F1]
Labels: violence press courts elections minorities context none."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import classify

LABELS = ["violence", "press", "courts", "elections", "minorities", "context", "none"]


def load(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "|" in line:
                t, h = line.split("|", 1)
                rows.append((t.strip(), h.strip()))
    return rows


def predict(h):
    ev = classify.classify({"title": h, "url": "https://example.com/x", "ts": 0, "source": "example.com"})
    return ev["type"] if ev else "none"


def evaluate(rows):
    pairs = [(t, predict(h), h) for t, h in rows]
    stats = {}
    for lab in LABELS:
        tp = sum(1 for t, p, _ in pairs if t == lab and p == lab)
        fp = sum(1 for t, p, _ in pairs if t != lab and p == lab)
        fn = sum(1 for t, p, _ in pairs if t == lab and p != lab)
        pr = tp / (tp + fp) if tp + fp else 0.0
        rc = tp / (tp + fn) if tp + fn else 0.0
        stats[lab] = (pr, rc, 2 * pr * rc / (pr + rc) if pr + rc else 0.0, tp + fn)
    present = [v for v in stats.values() if v[3]]
    rel = [(t not in ("none", "context"), p not in ("none", "context")) for t, p, _ in pairs]
    tp = sum(1 for a, b in rel if a and b); fp = sum(1 for a, b in rel if not a and b); fn = sum(1 for a, b in rel if a and not b)
    return {"stats": stats, "macro_f1": sum(v[2] for v in present) / len(present),
            "accuracy": sum(1 for t, p, _ in pairs if t == p) / len(pairs),
            "relevance_precision": tp / (tp + fp) if tp + fp else 0.0, "relevance_recall": tp / (tp + fn) if tp + fn else 0.0,
            "errors": [(t, p, h) for t, p, h in pairs if t != p], "n": len(pairs)}


if __name__ == "__main__":
    r = evaluate(load(sys.argv[1]))
    print(f"n={r['n']} accuracy={r['accuracy']:.3f} macro_f1={r['macro_f1']:.3f} "
          f"relevance precision={r['relevance_precision']:.3f} recall={r['relevance_recall']:.3f}")
    for lab, (pr, rc, f1, n) in r["stats"].items():
        print(f"  {lab:11s} P={pr:.2f} R={rc:.2f} F1={f1:.2f} (n={n})")
    if "--errors" in sys.argv:
        for t, p, h in r["errors"]:
            print(f"  expected={t:10s} got={p:10s} {h}")
    if "--gate" in sys.argv:
        need = float(sys.argv[sys.argv.index("--gate") + 1])
        if r["macro_f1"] < need:
            print(f"FAIL: macro F1 {r['macro_f1']:.3f} below gate {need}")
            raise SystemExit(1)
