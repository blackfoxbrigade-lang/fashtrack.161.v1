"""Publication health (directive 3.4): one of five states for each run, from separately measured signals.

  HEALTHY · MINOR DEGRADATION · SIGNIFICANT DEGRADATION · CRITICAL DEGRADATION · INVALID RELEASE

The publish gate (scripts/healthcheck.py) keeps the last good site live on CRITICAL or INVALID. Every other state is
published with its reasons, so a degraded run is visible rather than hidden. Thresholds are initial experimental
values, checked by the controlled simulations in tests/test_health.py; the run history kept in state (last 72 runs)
lets them be recalibrated from real evidence. Optional parts (imagery, the social sample, the network map, the
legislative monitor) never decide the state on their own. A country or region going quiet is reported as a coverage
problem: it never lowers a score (silence is not evidence of safety)."""
import statistics

STATES = ["HEALTHY", "MINOR DEGRADATION", "SIGNIFICANT DEGRADATION", "CRITICAL DEGRADATION", "INVALID RELEASE"]
T = {   # thresholds (share of what is normal); experimental, see module docstring
    "countries": {"minor": .97, "significant": .90, "critical": .50},
    "responsive": {"minor": .85, "significant": .70, "critical": .40},
    "volume": {"minor": .60, "significant": .35, "critical": .10},
}
RESPONSIVE_DAYS = 7          # a feed is "normally responsive" if it answered at least once in this many days
HISTORY_RUNS = 72


def _level(value, t):
    if value is None:
        return 0
    return 3 if value < t["critical"] else 2 if value < t["significant"] else 1 if value < t["minor"] else 0


def assess(*, now, expected_countries, scored_countries, sources, feed_state, feeds_cfg, raw_items, history,
           regions=None, recent_event_regions=None, languages_cfg=None, languages_seen=None, optional=None, live_collection=True):
    """Returns {"state", "level", "reasons", "measures", "notes"}. `sources`: this run's per-source results
    (name, kind, ok, count); `feed_state`: FeedHealth records (last_ok per feed); `history`: earlier runs' measures."""
    reasons, notes, level = [], [], 0
    m = {}

    # 1. baseline countries scored
    m["countries"] = {"expected": expected_countries, "scored": scored_countries,
                      "share": round(scored_countries / expected_countries, 3) if expected_countries else None}
    lv = _level(m["countries"]["share"], T["countries"]) if expected_countries else 3
    if lv:
        reasons.append(f"{scored_countries} of {expected_countries} baseline countries scored")
    level = max(level, lv)

    # 2. feeds: answered now, of those normally responsive (answered within RESPONSIVE_DAYS)
    rss = [s for s in sources if s.get("kind") == "rss"]
    by_name = {s.get("name"): s for s in rss}
    normal = [f["name"] for f in feeds_cfg if (feed_state.get(f["name"]) or {}).get("last_ok", 0) >= now - RESPONSIVE_DAYS * 86400]
    answered = [n for n in normal if (by_name.get(n) or {}).get("ok")]
    share = round(len(answered) / len(normal), 3) if normal else None
    m["feeds"] = {"configured": len(feeds_cfg), "normally_responsive": len(normal), "answered": len(answered), "share": share}
    lv = _level(share, T["responsive"]) if normal else 0
    if lv:
        reasons.append(f"{len(answered)} of {len(normal)} normally responsive feeds answered")
    level = max(level, lv)

    # 3. failures concentrated in one region or one language (a likely blackout or a blocked group of sources)
    groups = {}
    for f in feeds_cfg:
        if f["name"] not in normal:
            continue
        iso = (f.get("geo") or {}).get("iso3")
        reg = (regions or {}).get(iso, [None])[0] if iso else None
        for key in ([f"region:{reg}"] if reg else []) + [f"language:{f.get('lang', 'en')}"]:
            g = groups.setdefault(key, [0, 0])
            g[0] += 1
            g[1] += 1 if (by_name.get(f["name"]) or {}).get("ok") else 0
    dark = sorted(k for k, (n, ok) in groups.items() if n >= 3 and ok == 0)
    m["silent_groups"] = dark
    if dark:
        level = max(level, 2)
        reasons.append("no answer from any feed in " + ", ".join(k.split(":", 1)[1] for k in dark)
                       + " (a coverage problem, possibly a blackout; never read as calm)")

    # 4. collection volume against the median of recent runs
    vols = [h["raw_items"] for h in history[-24:] if h.get("raw_items")]
    # A restored live history still contains normal volumes, but replay never polls feeds.
    exp = statistics.median(vols) if live_collection and len(vols) >= 6 else None
    if not live_collection:
        notes.append("Offline rebuild: live collection volume was not assessed.")
    m["volume"] = {"items": raw_items, "expected": exp, "share": round(raw_items / exp, 3) if exp else None,
                   "calibrating": live_collection and exp is None}
    lv = _level(m["volume"]["share"], T["volume"]) if exp else 0
    if lv:
        reasons.append(f"{raw_items} items collected, against a recent median of {exp:.0f}")
    level = max(level, lv)

    # 5. GDELT and languages
    gd = [s for s in sources if s.get("kind", "").startswith("gdelt") or s.get("name", "").lower().startswith("gdelt")]
    m["gdelt"] = "ok" if any(s.get("ok") for s in gd) else ("failed" if gd else "not used")
    if gd and m["gdelt"] == "failed":
        level = max(level, 1)
        reasons.append("GDELT did not answer")
    if languages_cfg is not None and languages_seen is not None:
        missing = sorted(set(languages_cfg) - set(languages_seen))
        m["languages"] = {"configured": sorted(languages_cfg), "collected": sorted(languages_seen), "missing": missing}
        if missing:
            level = max(level, 1)
            reasons.append("no items this run in: " + ", ".join(missing))

    # 6. regions represented in the last 72 hours of stories
    if regions is not None and recent_event_regions is not None:
        all_regions = sorted({v[0] for v in regions.values() if v})
        miss = sorted(set(all_regions) - set(recent_event_regions))
        m["regions"] = {"represented": sorted(recent_event_regions), "missing": miss}
        if miss:
            lv = 2 if len(miss) >= 2 else 1
            level = max(level, lv)
            reasons.append("no stories in 72 hours from: " + ", ".join(miss))

    # optional subsystems: reported, never decisive
    for k, ok in sorted((optional or {}).items()):
        if not ok:
            notes.append(f"optional part unavailable: {k}")
    return {"state": STATES[level], "level": level, "reasons": reasons, "notes": notes, "measures": m,
            "thresholds": T, "experimental": True}


def history_entry(now, result, raw_items):
    return {"t": int(now), "raw_items": raw_items, "level": result["level"],
            "answered": result["measures"]["feeds"]["answered"], "scored": result["measures"]["countries"]["scored"]}


def collection_window(now, history):
    """UTC hours with recorded attempts, independent of publication success."""
    end = int(now // 3600)
    hours = {int(row["t"] // 3600) for row in history if row["t"] < end * 3600}
    start = max(end - 720, min(hours, default=end))
    observed = sum(start <= hour < end for hour in hours)
    return {"recorded": observed, "missing": end - start - observed, "unknown": 720 - (end - start)}
