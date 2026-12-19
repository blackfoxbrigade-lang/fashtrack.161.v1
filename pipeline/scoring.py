"""Transparent scoring. Score(country, indicator) = min(100, baseline + max_points * pressure),
where pressure = 1 - exp(-weighted_recent_events / K). Events add at most `adjust_max_points` to an indicator."""
import hashlib
import json
import math
from datetime import date, timedelta

# Bump when the scoring formula itself changes. Together with the scoring parameters and the baseline year it forms
# the methodology fingerprint stored with every daily observation, so a methodology change is never reported as a
# change in political conditions.
METHODOLOGY_VERSION = "1.3"     # 1.2: syndication is not corroboration; 1.3: recovery news is not deterioration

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
    ws, cnt, srcs, watch, multi = {}, {}, {}, {}, {}
    for e in events:
        langs = cfg.get("languages_enabled", ["en"])
        if e["type"] not in IND or e["ts"] < now - win * 86400 or e.get("recovery") or (e.get("lang") and e["lang"] not in langs):
            continue        # recovery news (prisoners freed, bans struck down) is counted separately, never as deterioration
        w = ev_weight(e, now, hl) / len(e["iso3"])
        for c in e["iso3"]:
            ws.setdefault(c, {}).setdefault(e["type"], []).append(w)
            cnt[c] = cnt.get(c, 0) + 1
            srcs.setdefault(c, set()).update(e.get("domains") or [])
            multi[c] = multi.get(c, 0) + (len(e.get("domains") or []) > 1)
            if e.get("publish", True) and e["url"].startswith("http"):
                watch.setdefault(c, []).append((ev_weight(e, now, hl), e))
    out = {}
    for c in set(ws) | set(baseline):
        b = baseline.get(c) or {}
        n_src = len(srcs.get(c, ()))
        if not b and not ((cnt.get(c, 0) >= min_ev and n_src >= min_src) or n_src >= 3):
            continue          # too little evidence to publish a score for a place with no expert baseline
        comps, base_comps, ind = {}, {}, {}
        for i in IND:
            base = b.get(i, PRIOR[i])
            lst = sorted(ws.get(c, {}).get(i, []), reverse=True)
            raw = sum(w / math.sqrt(k) for k, w in enumerate(lst, 1))
            p = 1 - math.exp(-raw / K)
            base_comps[i] = base
            comps[i] = min(100.0, base + cap * p)
            ind[i] = {"baseline": round(base), "events": len(lst), "weighted_events": round(raw, 2), "event_points": round(comps[i] - base, 1),
                      "score": round(comps[i]), "weight": W[i]}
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
            "explain": {
                "baseline_source": "V-Dem indices via Our World in Data" if b else "neutral prior (no expert baseline)",
                "indicators": ind,
                "corroboration": {"multi_outlet_events": multi.get(c, 0), "single_outlet_events": cnt.get(c, 0) - multi.get(c, 0)},
                "recency": {"window_days": win, "half_life_days": hl, "max_event_points_per_indicator": cap},
                "methodology_version": METHODOLOGY_VERSION,
                "limits": ([] if b else ["No expert baseline: the score starts from a neutral prior and rests on recent reports only."])
                + (["Fewer than 5 outlets reported on this country in 30 days, so the event adjustment rests on thin coverage."] if 0 < n_src < 5 else [])
                + (["No qualifying reports in 30 days. That is not evidence that nothing happened."] if not cnt.get(c) else []),
            },
        }
    return out


def local_pressure(events, now, cfg, place_id):
    """Sub-national 'local pressure' 0..100 from events tagged to a place. No expert baseline exists below country level,
    so this is event pressure only and is always shown next to the country's own score."""
    win, hl, K = cfg["window_days"], cfg["half_life_days"], cfg.get("local_k", 8)
    sel = [e for e in events if place_id in e.get("places", []) and e["type"] in IND and e["ts"] >= now - win * 86400 and not e.get("recovery")
           and not (e.get("lang") and e["lang"] not in cfg.get("languages_enabled", ["en"]))]
    ws = sorted((ev_weight(e, now, hl) for e in sel), reverse=True)
    raw = sum(w / math.sqrt(k) for k, w in enumerate(ws, 1))
    srcs = set(d for e in sel for d in e.get("domains", []))
    by_type = {}
    for e in sel:
        by_type[e["type"]] = by_type.get(e["type"], 0) + 1
    return {"pressure": round(100 * (1 - math.exp(-raw / K))), "events": len(sel), "sources": len(srcs), "by_type": by_type,
            "sel": sel}


def fingerprint(scoring_cfg, baseline_year):
    """Core methodology fingerprint: scoring rules, parameters and baseline year. Which languages are scored is
    versioned separately (language_eligibility_version), so a language starting or stopping does not break trends:
    the hash is taken as if only English were scored, which keeps fingerprints from before 1.2.2 valid."""
    core = {**scoring_cfg, "languages_enabled": ["en"]} if "languages_enabled" in scoring_cfg else scoring_cfg
    blob = json.dumps({"v": METHODOLOGY_VERSION, "scoring": core, "baseline_year": baseline_year}, sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()[:8]


def update_history(history, scores, today, fp=None, langs="en", en_scores=None):
    """One observation per country per day: [date, score, core fingerprint, scored languages, English-only score].
    The English-only score lets a change be measured on common language coverage when the scored languages differ
    between the two dates. Keeps about two years."""
    d = today.isoformat()
    for c, s in scores.items():
        h = history.setdefault(c, [])
        rec = [d, s["score"], fp, langs, (en_scores or {}).get(c, s)["score"]] if fp else [d, s["score"]]
        if h and h[-1][0] == d:
            h[-1] = rec
        else:
            h.append(rec)
        del h[:-800]


WINDOWS = {"7d": 7, "30d": 30, "84d": 84, "365d": 365}
TOLERANCE_DAYS = 3      # an observation up to 3 days before a target date stands in for it; older gaps stay missing


def observation_at(h, target):
    """Latest observation on or before `target` (ISO date), at most TOLERANCE_DAYS old; None if there is none."""
    best = None
    for rec in h:
        if rec[0] <= target:
            best = rec
        else:
            break
    if best and (date.fromisoformat(target) - date.fromisoformat(best[0])).days <= TOLERANCE_DAYS:
        return best
    return None


def _langs(rec):
    return rec[3] if len(rec) > 3 else "en"          # before 1.2.2 only English was ever scored


def _en(rec):
    return rec[4] if len(rec) > 4 else rec[1]


def trend(h, today, weeks=12):
    """Honest trend summary from daily observations.

    trend: weekly samples from today minus `weeks` weeks to today, both ends included (13 points for 12 weeks).
    A sample is None when there is no observation on that date or in the 3 days before it: dates before the
    monitor started are never filled in. changes: score change over 7, 30, 84 and 365 days, or None when the
    history does not reach back that far or the methodology changed in between (see change_unavailable)."""
    h = sorted(h, key=lambda r: r[0])
    start = today - timedelta(days=7 * weeks)
    dates = [(start + timedelta(days=7 * k)).isoformat() for k in range(weeks + 1)]
    vals = []
    for d in dates:
        r = observation_at(h, d)
        vals.append(r[1] if r else None)
    cur = observation_at(h, today.isoformat())
    changes, why, basis = {}, {}, {}
    for k, n in WINDOWS.items():
        old = observation_at(h, (today - timedelta(days=n)).isoformat())
        if not cur or not old:
            changes[k], why[k] = None, "insufficient_history"
        elif (old[2] if len(old) > 2 else None) != (cur[2] if len(cur) > 2 else None):
            changes[k], why[k] = None, "methodology_changed"
        elif _langs(old) != _langs(cur):
            changes[k], basis[k] = _en(cur) - _en(old), "english_only"     # scored languages differ: compare on common coverage
        else:
            changes[k] = cur[1] - old[1]
    first = h[0][0] if h else None
    return {"trend": vals, "trend_dates": [dates[0], dates[-1]], "changes": changes, "change_unavailable": why, "change_basis": basis,
            "history": {"first": first, "last": h[-1][0] if h else None, "observations": len(h),
                        "days": (today - date.fromisoformat(first)).days if first else 0}}


def dimensions(s, baseline_year, events, now, window_days=30):
    """Separately measured evidence dimensions for a country score: descriptive categories with their counts, never a
    single blended confidence percentage."""
    cut = now - window_days * 86400
    ev = [e for e in events if e["type"] in IND and e["ts"] >= cut and not e.get("recovery")]
    n = len(ev)
    multi = sum(1 for e in ev if len(e.get("domains") or []) > 1)
    named = sum(1 for e in ev if e.get("cfrom") in ("headline", "headline_place"))
    known = sum(1 for e in ev if e.get("cfrom"))
    model = sum(1 for e in ev if e.get("nli") is not None or e.get("lang"))
    first, alld = {}, set()
    for e in ev:
        alld.update(e.get("domains") or [])
        for d in (e.get("domains") or [])[:1]:
            first[d] = first.get(d, 0) + 1
    top = max(first.values()) / n if n else 0          # share of events first reported by the single busiest outlet
    days = (s.get("history") or {}).get("days", 0)
    return {
        "baseline_quality": f"expert baseline (V-Dem {baseline_year})" if s.get("has_baseline") else "none: neutral prior",
        "reporting_coverage": "none" if not n else "thin" if n < 5 else "moderate" if n < 20 else "substantial",
        "source_diversity": "none" if not n else "concentrated" if top >= .5 else "limited" if len(alld) < 5 else "diverse",
        "classification_basis": "none" if not n else "rules" if not model else "mostly model" if model / n > .5 else "mostly rules",
        "geographic_basis": "none" if not n else "not recorded (older events)" if known < n / 2 else
                            "named in headlines" if named / known >= .7 else "partly inferred" if named / known >= .3 else "mostly inferred",
        "historical_completeness": "under 7 days" if days < 7 else "under 30 days" if days < 30 else "under 12 weeks" if days < 84 else "12 weeks or more",
        "corroboration": "none" if not n else "mostly single-outlet" if multi / n < .3 else "mixed" if multi / n < .6 else "mostly corroborated",
        "counts": {"events": n, "multi_outlet": multi, "outlets": len(alld), "top_outlet_share": round(top, 2), "named_in_headline": named,
                   "location_basis_recorded": known, "model_classified": model, "history_days": days},
    }
