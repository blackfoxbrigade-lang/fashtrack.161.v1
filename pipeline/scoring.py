"""Transparent scoring. Score(country, indicator) = min(100, baseline + max_points * pressure),
where pressure = 1 - exp(-weighted_recent_events / K). Events add at most `adjust_max_points` to an indicator."""
import math
from datetime import date, datetime, timedelta, timezone

IND = ["violence", "press", "courts", "elections", "minorities"]
W = {"violence": .25, "press": .20, "courts": .20, "elections": .20, "minorities": .15}
PRIOR = {"violence": 25.0, "press": 40.0, "courts": 40.0, "elections": 40.0, "minorities": 40.0}


def ev_weight(e, now, half_life):
    age = max(0.0, (now - e["ts"]) / 86400)
    n_src = e.get("n_override") or len(e.get("domains") or [1])
    return e["sev"] * min(1.0, 0.5 + 0.25 * n_src) * 0.5 ** (age / half_life)


def compute(events, baseline, now, cfg):
    """Return {iso3: score dict}. Neutral volume-bias control: within each (country, indicator) the k-th most
    weighty event counts 1/sqrt(k), so heavily covered countries gain diminishing returns without any
    country being singled out."""
    win, hl, K, cap = cfg["window_days"], cfg["half_life_days"], cfg["pressure_k"], cfg["adjust_max_points"]
    min_ev, min_src = cfg.get("min_events_no_baseline", 3), cfg.get("min_sources_no_baseline", 2)
    ws, cnt, srcs, watch = {}, {}, {}, {}
    for e in events:
        if e["type"] not in IND or e["ts"] < now - win * 86400:
            continue
        w = ev_weight(e, now, hl) / len(e["iso3"])
        for c in e["iso3"]:
            ws.setdefault(c, {}).setdefault(e["type"], []).append(w)
            cnt[c] = cnt.get(c, 0) + 1
            srcs.setdefault(c, set()).update(e.get("domains") or [])
            if e.get("publish", True) and e["url"].startswith("http"):
                watch.setdefault(c, []).append((ev_weight(e, now, hl), e))
    out = {}
    for c in set(ws) | set(baseline):
        b = baseline.get(c) or {}
        n_src = len(srcs.get(c, ()))
        if not b and not ((cnt.get(c, 0) >= min_ev and n_src >= min_src) or n_src >= 3):
            continue          # too little evidence to publish a score for a place with no expert baseline
        comps, base_comps = {}, {}
        for i in IND:
            base = b.get(i, PRIOR[i])
            lst = sorted(ws.get(c, {}).get(i, []), reverse=True)
            raw = sum(w / math.sqrt(k) for k, w in enumerate(lst, 1))
            p = 1 - math.exp(-raw / K)
            base_comps[i] = base
            comps[i] = min(100.0, base + cap * p)
        score = sum(W[i] * comps[i] for i in IND)
        base_score = sum(W[i] * base_comps[i] for i in IND)
        top = sorted(watch.get(c, []), key=lambda x: -x[0])[:3]
        out[c] = {
            "score": round(score), "components": {i: round(comps[i]) for i in IND},
            "baseline": round(base_score), "adjustment": round(score - base_score, 1),
            "events30": cnt.get(c, 0), "sources30": n_src,
            "confidence": "high" if b and n_src >= 5 else "medium" if b else "low",
            "has_baseline": bool(b),
            "watch": [{"title": e["title"], "url": e["url"]} for _, e in top],
        }
    return out


def local_pressure(events, now, cfg, place_id):
    """Sub-national 'local pressure' 0..100 from events tagged to a place. No expert baseline exists below country level,
    so this is event pressure only and is always shown next to the country's own score."""
    win, hl, K = cfg["window_days"], cfg["half_life_days"], cfg.get("local_k", 8)
    sel = [e for e in events if place_id in e.get("places", []) and e["type"] in IND and e["ts"] >= now - win * 86400]
    ws = sorted((ev_weight(e, now, hl) for e in sel), reverse=True)
    raw = sum(w / math.sqrt(k) for k, w in enumerate(ws, 1))
    srcs = set(d for e in sel for d in e.get("domains", []))
    by_type = {}
    for e in sel:
        by_type[e["type"]] = by_type.get(e["type"], 0) + 1
    return {"pressure": round(100 * (1 - math.exp(-raw / K))), "events": len(sel), "sources": len(srcs), "by_type": by_type,
            "sel": sel}


def update_history(history, scores, today):
    d = today.isoformat()
    for c, s in scores.items():
        h = history.setdefault(c, [])
        if h and h[-1][0] == d:
            h[-1][1] = s["score"]
        else:
            h.append([d, s["score"]])
        del h[:-400]


def trend(h, today, points=12):
    """Weekly samples, oldest to newest. Flat until enough history has accumulated."""
    if not h:
        return [], 0
    out = []
    for k in range(points):
        target = (today - timedelta(days=7 * (points - 1 - k))).isoformat()
        val = h[0][1]
        for dstr, v in h:
            if dstr <= target:
                val = v
        out.append(val)
    span = (today - date.fromisoformat(h[0][0])).days
    return out, span
