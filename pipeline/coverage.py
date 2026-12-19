"""Coverage measurement: how much reporting WWAM actually sees for each country (aggregate counts only).

Counted for every newly collected headline, before relevance classification, so the denominators include everything
that could have produced an event. Event location (from the headline, else the outlet's home, else GDELT's article
location) is kept separate from outlet location. Missing reports are never read as evidence of safety: low coverage
produces a low coverage-confidence label, never a lower risk score."""
import math
from collections import Counter
from datetime import UTC, datetime, timedelta

from . import classify
from .util import domain

TOP_DOMAINS = 40          # per country per day; the rest are pooled as "_other" to bound state size


def locate(item, gaz):
    """(countries, how) for a raw item: where the reported event is, as far as the headline and metadata say."""
    rt = classify.strip_site_suffix(item.get("title", ""))
    codes = classify.resolve_countries(rt, gaz)
    if codes:
        return codes[:3], "headline"
    g = (item.get("geo") or {}).get("iso3")
    if g:
        return [g], "outlet"
    if gaz and item.get("loc"):
        c = gaz.country_at(item["loc"][0], item["loc"][1])
        if c:
            return [c], "article_location"
    return [], "unresolved"


def count(buckets, items, gaz, now):
    """Add newly collected items to today's bucket: per country headline counts, how the country was found,
    outlets, and whether the outlet is based in that country."""
    day = datetime.fromtimestamp(now, UTC).date().isoformat()
    b = buckets.setdefault(day, {"_all": {"items": 0, "resolved": 0, "by_origin": {}}, "c": {}})
    for it in items:
        b["_all"]["items"] += 1
        b["_all"]["by_origin"][it.get("origin") or "rss"] = b["_all"]["by_origin"].get(it.get("origin") or "rss", 0) + 1
        codes, how = locate(it, gaz)
        # automated geography check: where the headline puts a story vs where GDELT's full-text geocoder does
        if how == "headline" and gaz and it.get("loc"):
            p, _ = gaz.nearest_city(it["loc"][0], it["loc"][1], 60)
            if p:
                gchk = b["_all"].setdefault("geo", {"both": 0, "agree": 0, "prov_both": 0, "prov_agree": 0, "pairs": {}})
                gchk["both"] += 1
                if p["c"] in codes:
                    gchk["agree"] += 1
                    provs = [x for x in gaz.find(classify.strip_site_suffix(it.get("title", "")), [p["c"]]) if x.startswith("a:")]
                    if provs and p.get("a"):
                        gchk["prov_both"] += 1
                        gchk["prov_agree"] += p["a"] in provs
                else:
                    k = f"{codes[0]}>{p['c']}"
                    gchk["pairs"][k] = gchk["pairs"].get(k, 0) + 1
        if not codes:
            continue
        b["_all"]["resolved"] += 1
        dom = domain(it.get("url", "")) or it.get("source", "?")
        home = (it.get("geo") or {}).get("iso3")
        for c in codes:
            r = b["c"].setdefault(c, {"h": 0, "named": 0, "domestic": 0, "dom": {}})
            r["h"] += 1
            r["named"] += how == "headline"
            r["domestic"] += home == c
            r["dom"][dom] = r["dom"].get(dom, 0) + 1
    for r in b["c"].values():
        if len(r["dom"]) > TOP_DOMAINS:
            keep = dict(Counter(r["dom"]).most_common(TOP_DOMAINS))
            keep["_other"] = keep.get("_other", 0) + sum(v for k, v in r["dom"].items() if k not in keep)
            r["dom"] = keep
    return buckets


def prune(buckets, now, days=35):
    cut = (datetime.fromtimestamp(now, UTC).date() - timedelta(days=days)).isoformat()
    return {d: v for d, v in buckets.items() if d >= cut}


def summarise(buckets, events, now, window_days=30, source_health=None):
    """Per-country coverage over the window, plus global figures, for data/coverage.json."""
    today = datetime.fromtimestamp(now, UTC).date()
    days = sorted(d for d in buckets if d > (today - timedelta(days=window_days)).isoformat())
    agg, tot = {}, {"items": 0, "resolved": 0, "by_origin": Counter()}
    geo = {"both": 0, "agree": 0, "prov_both": 0, "prov_agree": 0, "pairs": Counter()}
    for d in days:
        b = buckets[d]
        for k in ("both", "agree", "prov_both", "prov_agree"):
            geo[k] += b["_all"].get("geo", {}).get(k, 0)
        geo["pairs"].update(b["_all"].get("geo", {}).get("pairs", {}))
        tot["items"] += b["_all"]["items"]
        tot["resolved"] += b["_all"]["resolved"]
        tot["by_origin"].update(b["_all"].get("by_origin", {}))
        for c, r in b["c"].items():
            a = agg.setdefault(c, {"h": 0, "named": 0, "domestic": 0, "dom": Counter()})
            a["h"] += r["h"]
            a["named"] += r["named"]
            a["domestic"] += r["domestic"]
            a["dom"].update(r["dom"])
    cut = now - window_days * 86400
    rel, ev_dom, multi = Counter(), {}, Counter()
    for e in events:
        if e["ts"] < cut or e["type"] in ("drop", "unreviewed", "candidate"):
            continue
        for c in e["iso3"]:
            rel[c] += 1
            ev_dom.setdefault(c, set()).update(e.get("domains") or [])
            multi[c] += len(e.get("domains") or []) > 1
    out = {}
    for c in sorted(set(agg) | set(rel)):
        a = agg.get(c, {"h": 0, "named": 0, "domestic": 0, "dom": Counter()})
        h, doms = a["h"], {k: v for k, v in a["dom"].items() if k != "_other"}
        outlets = len(doms) + (1 if a["dom"].get("_other") else 0)
        top = max(doms.values()) if doms else 0
        hhi = sum((v / h) ** 2 for v in a["dom"].values()) if h else 0
        conf = "none" if not h else "high" if outlets >= 10 and h >= 100 else "medium" if outlets >= 3 and h >= 15 else "low"
        notes = []
        if h and top / h >= .5 and h >= 5:
            notes.append(f"Most headlines ({round(100 * top / h)}%) come from a single outlet.")
        if h and a["domestic"] / h < .1:
            notes.append("Almost all coverage comes from outlets based outside the country.")
        if conf in ("low", "none"):
            notes.append("Little reporting reaches WWAM's sources for this country.")
        out[c] = {"headlines": h, "named_in_headline": a["named"], "domestic_outlet_share": round(a["domestic"] / h, 3) if h else 0,
                  "outlets": outlets, "top_outlet_share": round(top / h, 3) if h else 0, "outlet_hhi": round(hhi, 3),
                  "relevant": rel[c], "relevant_outlets": len(ev_dom.get(c, ())), "multi_outlet_events": multi[c],
                  "relevant_rate_per_100": round(100 * rel[c] / h, 2) if h else None,
                  "confidence": conf, "note": " ".join(notes)}
    hs = sorted(v["headlines"] for v in out.values() if v["headlines"])
    share = {c: v["headlines"] / tot["resolved"] for c, v in out.items()} if tot["resolved"] else {}
    top10 = sorted(share.items(), key=lambda x: -x[1])[:10]
    src = source_health or []
    return {"window_days": window_days, "observed_days": len(days), "first_day": days[0] if days else None,
            "global": {"headlines": tot["items"], "resolved": tot["resolved"],
                       "resolved_share": round(tot["resolved"] / tot["items"], 3) if tot["items"] else 0,
                       "by_origin": dict(tot["by_origin"]), "countries_with_coverage": len(hs),
                       "median_headlines_per_country": hs[len(hs) // 2] if hs else 0,
                       "top10_share": round(sum(s for _, s in top10), 3), "top10": [[c, round(s, 3)] for c, s in top10],
                       "concentration_gini": round(gini(hs), 3),
                       "geo_agreement": {"note": "Headlines whose country WWAM resolved from the headline, compared with the location "
                                                 "GDELT's full-text geocoder found in the article. Agreement, not ground truth.",
                                         "compared": geo["both"], "country_agree": round(geo["agree"] / geo["both"], 3) if geo["both"] else None,
                                         "province_compared": geo["prov_both"],
                                         "province_agree": round(geo["prov_agree"] / geo["prov_both"], 3) if geo["prov_both"] else None,
                                         "top_disagreements": [[k, v] for k, v in geo["pairs"].most_common(10)]},
                       "sources": {"configured": len(src), "ok": sum(1 for s in src if s.get("ok")), "failed": sum(1 for s in src if not s.get("ok")),
                                   "paused": sum(1 for s in src if s.get("quarantined"))}},
            "countries": out}


def gini(xs):
    xs = sorted(xs)
    n = len(xs)
    if not n or not sum(xs):
        return 0.0
    cum = sum((i + 1) * x for i, x in enumerate(xs))
    return (2 * cum) / (n * sum(xs)) - (n + 1) / n


def log_ratio(a, b):
    return math.log((a + 1) / (b + 1))
