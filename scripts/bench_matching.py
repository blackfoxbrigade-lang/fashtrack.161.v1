"""Benchmark the cross-language corroboration matching (directive 4.1): the production greedy one-to-one matching
against an exact maximum-weight bipartite matching (scipy's linear_sum_assignment), on stored events.

Reports, per language and overall: stories kept, matched by each method, agreement, and how often the methods pick a
different partner. Also checks order independence by matching shuffled copies. Optional dependency: scipy.

    python scripts/bench_matching.py state/events.json [--now EPOCH]
"""
import json
import random
import sys
import time

sys.path.insert(0, __file__.rsplit("/scripts/", 1)[0])
from pipeline import languages as L  # noqa: E402

DAY = 86400


def candidates(events, now, cfg):
    win = cfg.get("window_days", 30) * DAY
    kept = [e for e in events if e["type"] not in ("drop", "unreviewed", "candidate") and e["ts"] >= now - win - 4 * DAY]
    by_c = {}
    for e in kept:
        for c in e["iso3"]:
            by_c.setdefault(c, []).append(e)
    edges = {}
    for f in kept:
        if not f.get("lang") or f["ts"] < now - win:
            continue
        fa, fd = L.anchors(f, initial=False), set(f.get("domains") or []) | set(f.get("syndicated") or [])
        for c in f["iso3"]:
            for o in by_c.get(c, ()):
                if o is f or (o.get("lang") or "en") == f["lang"] or abs(o["ts"] - f["ts"]) > 3 * DAY:
                    continue
                if fd & (set(o.get("domains") or []) | set(o.get("syndicated") or [])):
                    continue
                s = L._anchor_score(fa, L.anchors(o))
                if s >= 2:
                    edges[(f["id"], o["id"])] = max(s, edges.get((f["id"], o["id"]), 0))
    return edges


def greedy(edges):
    best = {}
    for (f, o), s in edges.items():
        if f not in best or s > best[f][0] or (s == best[f][0] and o < best[f][1]):
            best[f] = (s, o)
    used, out = set(), {}
    for f, (_s, o) in sorted(best.items(), key=lambda kv: (-kv[1][0], kv[0], kv[1][1])):
        if o not in used:
            used.add(o)
            out[f] = o
    return out


def optimal(edges):
    import numpy as np
    from scipy.optimize import linear_sum_assignment
    fs, os_ = sorted({f for f, _ in edges}), sorted({o for _, o in edges})
    if not fs:
        return {}
    fi, oi = {f: i for i, f in enumerate(fs)}, {o: i for i, o in enumerate(os_)}
    w = np.zeros((len(fs), len(os_)))
    for (f, o), s in edges.items():
        w[fi[f], oi[o]] = s + 1000          # maximise matches first, then total anchor score
    r, c = linear_sum_assignment(w, maximize=True)
    return {fs[i]: os_[j] for i, j in zip(r, c) if w[i, j] > 0}


def main(path, now=None):
    ev = json.load(open(path))
    now = now or max(e["ts"] for e in ev)
    t = time.time()
    edges = candidates(ev, now, {})
    g, o = greedy(edges), optimal(edges)
    langs = {e["id"]: e.get("lang") for e in ev}
    per = {}
    for f in set(g) | set(o) | {f for f, _ in edges}:
        r = per.setdefault(langs.get(f) or "?", {"candidates": 0, "greedy": 0, "optimal": 0, "same_partner": 0})
        r["candidates"] += 1
        r["greedy"] += f in g
        r["optimal"] += f in o
        r["same_partner"] += f in g and g.get(f) == o.get(f)
    shuffled = []
    for seed in range(5):
        ev2 = ev[:]
        random.Random(seed).shuffle(ev2)
        shuffled.append(greedy(candidates(ev2, now, {})) == g)
    print(json.dumps({"stories_with_candidates": len({f for f, _ in edges}), "candidate_pairs": len(edges),
                      "matched_greedy": len(g), "matched_optimal": len(o), "per_language": per,
                      "order_independent": all(shuffled), "seconds": round(time.time() - t, 2)}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[sys.argv.index("--now") + 1]) if "--now" in sys.argv else None)
