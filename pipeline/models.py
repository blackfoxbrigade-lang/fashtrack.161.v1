"""Experimental event-pressure models for the coverage-bias problem (roadmap R1/R5). NOT used in published scores.

Every model returns the event adjustment in score points (the same unit as the production `adjustment`, 0 to the
indicator cap) plus a state, so they can be compared like for like. None of them combines structural risk and event
pressure into a new score; the production score (model A) stays until a replacement is shown to be better.
Report: docs/COVERAGE_BIAS.md. Simulations: scripts/compare_models.py."""
import math
from collections import defaultdict

from .scoring import IND, W

DEFAULTS = {"K": 5.0, "cap": 25.0, "h_min": 20, "beta": 0.5, "outlet_cap": 3.0, "single_source": 0.75, "hist_min_days": 28, "z_flag": 3.0}


def _sat(raw, p):
    return p["cap"] * (1 - math.exp(-raw / p["K"]))


def _diminishing(ws):
    return sum(w / math.sqrt(k) for k, w in enumerate(sorted(ws, reverse=True), 1))


def _points(raw_by_ind, p):
    return round(sum(W[i] * _sat(raw_by_ind.get(i, 0.0), p) for i in IND), 2)


def _story(e):
    return e.get("story") or e["id"]


def model_a(c, p):
    """Production: per indicator, the k-th heaviest event counts 1/sqrt(k); saturating, capped."""
    by = defaultdict(list)
    for e in c["events"]:
        by[e["type"]].append(e["w"])
    raw = {i: _diminishing(v) for i, v in by.items()}
    return {"points": _points(raw, p), "state": "ok", "raw": raw}


def model_b(c, p, ref):
    """Exposure-adjusted: event weight divided by (headlines / reference)^beta, only ever downwards, so countries with
    little coverage are never pushed up and censored media are never rewarded. Below h_min: insufficient exposure."""
    a = model_a(c, p)
    h = c.get("headlines", 0)
    if h < p["h_min"]:
        return {"points": a["points"], "state": "insufficient_exposure", "factor": 1.0}
    f = max(1.0, h / max(1, ref)) ** p["beta"]
    raw = {i: v / f for i, v in a["raw"].items()}
    return {"points": _points(raw, p), "state": "ok", "factor": round(f, 2)}


def model_c(c, p):
    """Source-balanced: copies of one story (syndication, or reports clustering failed to merge) count once, at their
    heaviest weight. Stories only one outlet reported are grouped by that outlet, whose total contribution per indicator
    is capped; stories reported by several outlets stand on their own. Then diminishing returns, as in production."""
    best, outs = {}, defaultdict(set)
    for e in c["events"]:
        k = (e["type"], _story(e))
        outs[k].add(e.get("outlet_group") or e["outlet"])        # a wire service and its syndicates are one source
        if k not in best or e["w"] > best[k][0]:
            best[k] = (e["w"], e["outlet"])
    by = defaultdict(lambda: defaultdict(list))
    for k, (w, o) in best.items():
        by[k[0]][o if len(outs[k]) == 1 else ("story",) + k].append(w)
    raw = {i: _diminishing([min(p["outlet_cap"], _diminishing(ws)) for ws in groups.values()]) for i, groups in by.items()}
    return {"points": _points(raw, p), "state": "ok", "raw": raw}


def model_d(c, p):
    """Country-specific anomaly: robust z-score of today's raw pressure against the country's own daily history
    (median and MAD). Needs hist_min_days of history; reports deviation, not a level."""
    hist = [x for x in c.get("history", []) if x is not None]
    if len(hist) < p["hist_min_days"]:
        return {"points": None, "state": "insufficient_history", "z": None, "days": len(hist)}
    today = sum(model_a(c, p)["raw"].values())
    med = sorted(hist)[len(hist) // 2]
    mad = sorted(abs(x - med) for x in hist)[len(hist) // 2]
    z = (today - med) / (1.4826 * mad + 0.25)
    return {"points": None, "state": "deterioration" if z >= p["z_flag"] else "improvement" if z <= -p["z_flag"] else "ok", "z": round(z, 2)}


def model_e(c, p, mu, ref):
    """Empirical-Bayes partial pooling of the event rate per headline toward the cross-country rate mu, with prior
    strength `ref` headlines. Returns the estimate at reference exposure and an approximate 90% interval; wide intervals
    are labelled insufficient evidence. The estimate is a model output, never an observed event count."""
    h = c.get("headlines", 0)
    raw = sum(model_a(c, p)["raw"].values())
    n = len({_story(e) for e in c["events"]})
    rate = (raw + ref * mu) / (h + ref)
    est = rate * ref
    sd = math.sqrt(max(n, 0.5)) / max(1.0, n) * est if n else est
    lo, hi = max(0.0, est - 1.645 * sd), est + 1.645 * sd
    pts = lambda r: round(p["cap"] * (1 - math.exp(-r / p["K"])) * sum(W.values()), 2)
    return {"points": pts(est), "low": pts(lo), "high": pts(hi), "state": "insufficient_evidence" if h < p["h_min"] or (pts(hi) - pts(lo)) > 10 else "ok"}


def model_f(c, p, ref):
    """Hybrid: source-balanced events (C), single-outlet stories down-weighted, exposure scaling (B), and the anomaly
    flag (D) when enough history exists."""
    ev = []
    stories = defaultdict(set)
    for e in c["events"]:
        stories[_story(e)].add(e["outlet_group"] if e.get("outlet_group") else e["outlet"])
    for e in c["events"]:
        ev.append({**e, "w": e["w"] * (1.0 if len(stories[_story(e)]) > 1 else p["single_source"])})
    cc = model_c({**c, "events": ev}, p)
    h = c.get("headlines", 0)
    f = max(1.0, h / max(1, ref)) ** p["beta"] if h >= p["h_min"] else 1.0
    raw = {i: v / f for i, v in cc["raw"].items()}
    d = model_d(c, p)
    return {"points": _points(raw, p), "state": d["state"] if d["state"] != "insufficient_history" else ("insufficient_exposure" if h < p["h_min"] else "ok"),
            "z": d.get("z"), "factor": round(f, 2)}


def run_all(countries, params=None):
    """countries: {iso3: {"events": [{id, type, w, outlet, story?, outlet_group?}], "headlines": n, "history": [...]}}"""
    p = {**DEFAULTS, **(params or {})}
    hs = sorted(c.get("headlines", 0) for c in countries.values() if c.get("headlines", 0) >= p["h_min"])
    ref = hs[len(hs) // 2] if hs else 100
    rates = sorted(sum(model_a(c, p)["raw"].values()) / c["headlines"] for c in countries.values() if c.get("headlines", 0) >= p["h_min"])
    mu = rates[len(rates) // 2] if rates else 0.0
    out = {}
    for k, c in countries.items():
        out[k] = {"A": model_a(c, p), "B": model_b(c, p, ref), "C": model_c(c, p), "D": model_d(c, p), "E": model_e(c, p, mu, ref), "F": model_f(c, p, ref)}
        out[k]["A"].pop("raw", None)
        out[k]["C"].pop("raw", None)
    return {"reference_headlines": ref, "pooled_rate": round(mu, 4), "countries": out}


def from_state(events, coverage_countries, now, window_days, half_life, ev_weight, history=None):
    """Build model inputs from pipeline state (used for data/experimental.json)."""
    cut = now - window_days * 86400
    cs = defaultdict(lambda: {"events": [], "headlines": 0, "history": []})
    for e in events:
        if e["type"] not in IND or e["ts"] < cut:
            continue
        w = ev_weight(e, now, half_life) / len(e["iso3"])
        for c in e["iso3"]:
            for d in (e.get("domains") or ["?"])[:1]:
                cs[c]["events"].append({"id": e["id"], "type": e["type"], "w": w, "outlet": d, "story": e.get("cluster") or e["id"]})
    for c, v in (coverage_countries or {}).items():
        cs[c]["headlines"] = v.get("headlines", 0)
    for c, h in (history or {}).items():
        cs[c]["history"] = h
    return dict(cs)
