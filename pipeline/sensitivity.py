"""Score sensitivity explorer data (directive 4.6).

Publishes, for every event in the scoring window, exactly the inputs the production formula uses (countries,
indicator, severity, independent outlets, recency, language, recovery) plus the attributes the explorer can filter on
(syndicated-only, classification basis, official source). The browser recomputes scores under documented alternative
conditions with a JavaScript port of `pipeline.scoring.compute`; with no option set it must reproduce the published
scores exactly, and the page says whether it does. Experimental recalculations never change any published score."""
from . import evidence, scoring

BASIS = {"rules": 0, "model": 1, "multilingual model": 2}


def build(events, baseline, now, sc, official, generated):
    win = sc["window_days"]
    doms, dix, rows = [], {}, []
    for e in events:
        if e["type"] not in scoring.IND or e["ts"] < now - win * 86400:
            continue
        ds = []
        for d in e.get("domains") or []:
            if d not in dix:
                dix[d] = len(doms)
                doms.append(d)
            ds.append(dix[d])
        basis = "multilingual model" if e.get("lang") else "model" if e.get("nli") is not None else "rules"
        rows.append([e["iso3"], scoring.IND.index(e["type"]), e["sev"], e.get("n_override") or 0, ds, int(e["ts"]),
                     e.get("lang") or "", int(bool(e.get("recovery"))), int(evidence.status(e) == "syndicated_only"),
                     BASIS[basis], int(evidence._official(e.get("url"))), int(e.get("publish", True) and str(e.get("url", "")).startswith("http"))])
    return {"generated": generated, "now": int(now), "methodology_version": scoring.METHODOLOGY_VERSION,
            "params": {k: sc[k] for k in ("window_days", "half_life_days", "pressure_k", "adjust_max_points") if k in sc}
            | {"min_events_no_baseline": sc.get("min_events_no_baseline", 3), "min_sources_no_baseline": sc.get("min_sources_no_baseline", 2),
               "languages_enabled": sc.get("languages_enabled", ["en"])},
            "indicators": scoring.IND, "weights": scoring.W, "prior": scoring.PRIOR,
            "baselines": {c: {i: b.get(i) for i in scoring.IND if b.get(i) is not None} for c, b in baseline.items()},
            "official": {c: s["score"] for c, s in official.items()},
            "fields": ["iso3", "indicator", "severity", "n_override", "domains", "ts", "lang", "recovery", "syndicated_only",
                       "basis (0 rules, 1 model, 2 multilingual model)", "official_source", "published"],
            "domains": doms, "events": rows}


def recompute(S, window=None, exclude_syndicated=False, rules_only=False, corroborated_only=False, official_only=False, english_only=False):
    """Reference implementation of the explorer's recalculation (the browser port is checked against it in tests)."""
    import math
    P = S["params"]
    now, win, hl, K, cap = S["now"], window or P["window_days"], P["half_life_days"], P["pressure_k"], P["adjust_max_points"]
    langs = ["en"] if english_only else P["languages_enabled"]
    ws, cnt, srcs = {}, {}, {}
    for iso3, ind, sev, n_ov, ds, ts, lang, rec, syn, basis, off, _pub in S["events"]:
        if ts < now - win * 86400 or rec or (lang and lang not in langs):
            continue
        n_src = n_ov or len(ds) or 1
        if (exclude_syndicated and syn) or (rules_only and basis) or (corroborated_only and n_src < 2) or (official_only and not off):
            continue
        w = sev * min(1.0, 0.5 + 0.25 * n_src) * 0.5 ** (max(0.0, (now - ts) / 86400) / hl) / len(iso3)
        for c in iso3:
            ws.setdefault(c, {}).setdefault(S["indicators"][ind], []).append(w)
            cnt[c] = cnt.get(c, 0) + 1
            srcs.setdefault(c, set()).update(ds)
    out = {}
    for c in set(ws) | set(S["baselines"]):
        b = S["baselines"].get(c) or {}
        n_src = len(srcs.get(c, ()))
        if not b and not ((cnt.get(c, 0) >= P["min_events_no_baseline"] and n_src >= P["min_sources_no_baseline"]) or n_src >= 3):
            continue
        tot = 0.0
        for i in S["indicators"]:
            base = b.get(i, S["prior"][i])
            lst = sorted(ws.get(c, {}).get(i, []), reverse=True)
            raw = sum(w / math.sqrt(k) for k, w in enumerate(lst, 1))
            tot += S["weights"][i] * min(100.0, base + cap * (1 - math.exp(-raw / K)))
        out[c] = round(tot)
    return out
