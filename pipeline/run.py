"""Orchestrator: collect -> classify -> place-tag -> merge -> score -> link profiles -> write public data.
Usage: python -m pipeline.run --state state --out dist/data [--fixture items.json] [--no-network]"""
import argparse
import hashlib
import os
import random
import shutil
import time
from collections import Counter
from datetime import UTC, datetime, timedelta

from . import (
    annual,
    archive,
    briefing,
    classify,
    coverage,
    documents,
    entities,
    evidence,
    exports,
    external,
    geo,
    historical,
    indicators,
    languages,
    leaders,
    legislation,
    models,
    network,
    nli,
    release,
    scoring,
    sensitivity,
    sources,
)
from . import baseline as bl
from . import health as health_mod

try:
    import tomllib as _toml
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "pyproject.toml"), "rb") as _f:
        APP_VERSION = _toml.load(_f)["project"]["version"]
except Exception:                      # noqa: BLE001
    APP_VERSION = "unknown"
from .countries import NAMES, find_countries, set_leaders
from .store import Store
from .util import HttpCache, load_json, log, save_json


def recent_public_events(events, now):
    """Select newest first after consolidation, independently of storage order."""
    eligible = (e for e in events if e.get("publish", True) is True
                and e["type"] not in ("drop", "unreviewed", "candidate")
                and now - 14 * 86400 <= e["ts"] <= now)
    return sorted(eligible, key=lambda e: (-e["ts"], e["id"]))[:600]


def place_records(events, gaz, now, cfg):
    ids = {p for e in events if e.get("publish", True) for p in e.get("places", [])}
    out = []
    for pid in ids:
        pl = gaz.by_id.get(pid)
        if not pl:
            continue
        lp = scoring.local_pressure(events, now, cfg, pid)
        if lp["events"] < cfg.get("local_min_events", 2) or lp["sources"] < cfg.get("local_min_sources", 2):
            continue
        top = sorted([e for e in lp["sel"] if e.get("publish", True)], key=lambda e: (-e["sev"], -e["ts"]))[:3]
        parent = gaz.by_id.get(pl.get("a")) if pl.get("a") else None
        out.append({"id": pid, "name": pl["n"], "kind": pl["k"], "iso3": pl["c"], "country": NAMES.get(pl["c"], pl["c"]),
                    "lat": pl["lat"], "lng": pl["lng"], "parent": parent["id"] if parent else None, "parent_name": parent["n"] if parent else None,
                    "pressure": lp["pressure"], "events": lp["events"], "sources": lp["sources"], "by_type": lp["by_type"],
                    "watch": [{"title": e["title"], "url": e["url"]} for e in top]})
    return sorted(out, key=lambda p: -p["pressure"])


def run(args):
    t0 = time.time()
    now = int(t0)
    today = datetime.fromtimestamp(now, UTC).date()
    cfg = load_json(args.config, {})
    if os.environ.get("WWAM_LLM") == "1":
        cfg.setdefault("llm", {})["enabled"] = True
    st = Store(args.state)
    gaz = geo.load([args.gazetteer, os.path.join(args.state, "gazetteer.json"), args.seed_gazetteer])
    net = not (args.no_network or args.fixture)
    raw, health, social = [], [], None

    if args.fixture:
        raw = load_json(args.fixture, [])
    t_col = time.time()
    if net:
        # all sources run concurrently: the Bluesky sample (fixed duration) overlaps the feed and GDELT downloads
        from concurrent.futures import ThreadPoolExecutor
        cache = HttpCache(os.path.join(args.state, "http_cache.json"))
        fh = sources.FeedHealth(load_json(os.path.join(args.state, "feed_health.json"), {}))
        gk_done = set(load_json(os.path.join(args.state, "gkg_done.json"), []))
        jobs = {"rss": lambda: sources.fetch_rss(cfg.get("rss", []), now, cfg.get("max_item_age_days", 3), cache=cache, health_state=fh)}
        if cfg.get("gdelt", {}).get("files", True):
            jobs["gkg"] = lambda: sources.fetch_gdelt_files(cfg.get("gdelt", {}), now, gk_done)
        if cfg.get("gdelt", {}).get("enabled"):
            jobs["gdelt_api"] = lambda: sources.fetch_gdelt(cfg["gdelt"], now)
        em, pw = os.environ.get("ACLED_EMAIL"), os.environ.get("ACLED_PASSWORD")
        if cfg.get("acled", {}).get("enabled") and em and pw:
            jobs["acled"] = lambda: sources.fetch_acled(cfg["acled"], now, em, pw)
        if cfg.get("social", {}).get("enabled"):
            jobs["social"] = lambda: sources.fetch_bluesky(cfg["social"]["seconds"], cfg["social"]["topics"], find_countries)
        with ThreadPoolExecutor(len(jobs)) as ex:
            futs = {k: ex.submit(f) for k, f in jobs.items()}
            for k, fu in futs.items():
                try:
                    res, h = fu.result()
                except Exception as e:       # one broken source never stops the run
                    log("source crashed:", k, e)
                    health.append({"name": k, "kind": k, "ok": False, "count": 0, "error": str(e)[:120]})
                    continue
                if k == "social":
                    social = res
                else:
                    raw += res
                health += h
        cache.save()
        save_json(os.path.join(args.state, "feed_health.json"), fh.d)
        save_json(os.path.join(args.state, "gkg_done.json"), sorted(gk_done)[-200:])
        log(f"collected {len(raw)} items from {len(jobs)} source groups in {time.time() - t_col:.0f}s "
            f"({sum(1 for x in health if x.get('not_modified'))} feeds unchanged, {sum(1 for x in health if x.get('quarantined'))} quarantined)")
    # the same article often arrives from several feeds: keep the first copy of each canonical URL
    seen_urls, uniq = set(), []
    for it in raw:
        u = it.get("url", "")
        if u in seen_urls:
            continue
        seen_urls.add(u)
        uniq.append(it)
    raw = uniq

    age = (now - st.baseline.get("fetched", 0)) / 86400 if st.baseline else 1e9
    if net and age > cfg.get("baseline_refresh_days", 14):
        b = bl.fetch_baseline()
        if b["data"]:
            b["fetched"] = now
            st.baseline = b
    base = (st.baseline or {}).get("data", {})
    # current office-holders (Wikidata, daily): names in headlines identify the acting government; the list follows
    # leadership changes by itself, and the last good list is kept if a refresh fails
    lead_path = os.path.join(args.state, "leaders.json")
    lead = leaders.refresh(load_json(lead_path, None), cfg.get("offices", []), now, fetch=net)
    save_json(lead_path, lead)
    log("office-holders:", lead.get("status"), "|", set_leaders(lead.get("people") or []), "matchable")

    llm_on = bool(cfg.get("llm", {}).get("enabled") and os.environ.get("ANTHROPIC_API_KEY") and net)
    nli_cfg = cfg.get("nli", {})
    scorer = nli.load_scorer(nli_cfg) if net or nli_cfg.get("offline_ok") else None
    if nli_cfg.get("enabled") and net and scorer is None:
        # enabled but failed to load: report it as a failed source so a silent fallback to rules is visible
        health.append({"name": "Local AI pass (zero-shot model)", "kind": "nli", "ok": False, "count": 0, "error": nli.LAST_ERROR[0] or "unavailable"})
    new_events, judged, fresh_items = [], [], []
    t_cls = time.time()
    for it in raw:
        iid = it.get("id") or hashlib.sha1(it["url"].encode()).hexdigest()[:16]
        it["id"] = iid
        if not st.is_new(iid, it["ts"], now):
            continue
        fresh_items.append(it)
        ev = classify.classify(it, allow_weak=llm_on, gaz=gaz, candidates=scorer is not None)
        if ev:
            new_events.append(ev)
        judged.append((it, ev))
    log(f"classified {len(raw)} raw items in {time.time() - t_cls:.0f}s")
    # coverage denominators: every newly collected headline, counted once, before relevance is decided
    cov_path = os.path.join(args.state, "coverage.json")
    cov_buckets = coverage.prune(coverage.count(load_json(cov_path, {}), fresh_items, gaz, now), now)
    save_json(cov_path, cov_buckets)
    llm_n = classify.llm_refine(new_events, cfg.get("llm", {}), st.review) if net else 0
    nli_n = nli_kept = 0
    nli_stats = {}
    if scorer:
        add_only = nli_cfg.get("confirm", 0) <= 0 and nli_cfg.get("retype", 1.01) > 1
        todo = [e for e in new_events if e["type"] not in ("drop", "unreviewed") and not e.get("llm") and e["origin"] != "acled"
                and not e.get("lang") and (e["type"] == "candidate" or not add_only)]      # add-only: rule hits never need the model
        # candidates the last run had no time for come first in the queue (at most 36 hours old)
        bl_path = os.path.join(args.state, "nli_backlog.json")
        backlog = [e for e in load_json(bl_path, []) if e["ts"] >= now - 36 * 3600]
        todo = backlog + todo
        new_events.extend(backlog)
        cap = nli_cfg.get("max_per_run", 500)
        cache_path = os.path.join(args.state, "nli_cache.json")
        cache = {k: v for k, v in load_json(cache_path, {}).items() if v.get("t", 0) >= now - 14 * 86400}
        judged_nli, nli_stats = nli.run_pass(scorer, todo[:max(cap, len(backlog))] if len(todo) > cap else todo, nli_cfg, cache, now)
        left = nli_stats.pop("left") + (todo[max(cap, len(backlog)):] if len(todo) > cap else [])
        for e in left:
            e["type"] = "drop"                                         # not judged this run: carried over, not kept yet
        save_json(bl_path, [{**e, "type": "candidate"} for e in left][-1500:])
        if len(cache) > 30000:
            cache = dict(sorted(cache.items(), key=lambda kv: kv[1]["t"])[-30000:])
        save_json(cache_path, cache)
        for e, sc in judged_nli:
            verdict = nli.decide(e.get("rule"), sc, nli_cfg)
            e["nli"] = round(max(sc.values()), 3)
            e["type"] = verdict or "drop"
            nli_kept += bool(verdict)
        nli_n = len(judged_nli)
        nli_stats.update({"accepted": nli_kept, "carried_over": len(left), "from_backlog": len(backlog), "version": getattr(scorer, "version", None)})
        log(f"nli: {nli_stats}")
        # non-English candidates: a separate multilingual model, its own time budget and threshold
        foreign = [e for e in new_events if e.get("lang") and e["type"] == "candidate"]
        # stories kept before the language filters existed: drop those the filters now exclude, judge the rest again
        for e in st.events:
            probe = {"title": e["title"], "url": e["url"], "ts": e["ts"], "source": e["source"], "lang": e.get("lang"),
                     **({"geo": e["geo"]} if e.get("geo") else {})}
            if e.get("lang") and e["type"] not in ("drop", "candidate") and not e.get("filtered_v3") and not classify.classify_foreign(probe, gaz, True):
                e["type"], e["filtered_v3"] = "drop", True
        foreign += [e for e in st.events if e.get("lang") and e["type"] not in ("drop", "candidate") and not e.get("filtered_v3")][:100]
        if foreign and nli_cfg.get("multilingual_model"):
            ml = nli.load_scorer({**nli_cfg, "model": nli_cfg["multilingual_model"], "veto": nli_cfg.get("ml_veto", False),
                                  "backend": nli_cfg.get("ml_backend", "torch")})      # ONNX measured for the English model only
            if ml:
                cap_ml = nli_cfg.get("ml_max_per_run", 250)
                judged_ml, ml_stats = nli.run_pass(ml, foreign[:cap_ml], {"time_budget_s": nli_cfg.get("ml_time_budget_s", 150)}, cache, now)
                ml_kept = 0
                for e, sc_ in judged_ml:
                    verdict = nli.decide(None, sc_, {**nli_cfg, "add": nli_cfg.get("ml_add", 0.97)})
                    e["filtered_v3"] = True
                    e["nli"] = round(max(v for k, v in sc_.items() if k != "none"), 3)
                    e["type"] = verdict or "drop"
                    ml_kept += bool(verdict)
                ml_stats.pop("left", None)
                nli_stats["multilingual"] = {**ml_stats, "accepted": ml_kept, "skipped": max(0, len(foreign) - cap_ml), "version": getattr(ml, "version", None)}
                log(f"nli multilingual: {nli_stats['multilingual']}")
                save_json(cache_path, cache)
    for e in new_events:
        if e["type"] == "candidate":
            e["type"] = "drop"
    # Audit sample: a random slice of everything judged this run (kept AND rejected), so labels measure
    # both precision and recall, for automated quality monitoring; headlines and links only.
    rp = os.path.join(args.state, "review_pool.json")
    pool = load_json(rp, [])
    rng = random.Random(now)
    for it, ev in rng.sample(judged, min(len(judged), cfg.get("review_sample_per_run", 60))):
        v = ev["type"] if ev and ev["type"] not in ("drop", "candidate", "unreviewed") else "none"
        pool.append({"id": it["id"], "title": it["title"], "url": it["url"], "source": it.get("source", ""), "ts": it["ts"],
                     "verdict": v, "lang": it.get("lang", "en"), "origin": it.get("origin", "")})
    pool = [x for x in pool if x["ts"] >= now - 14 * 86400][-cfg.get("review_pool_max", 800):]
    save_json(rp, pool)
    added = 0
    for e in new_events:
        if e["type"] in ("drop", "unreviewed"):
            continue
        e["places"] = gaz.find(e["title"], e["iso3"])
        g = e.pop("geo", None)
        if not e["places"] and g and e["iso3"] == [g.get("iso3")]:
            # local outlet: the story is about its home state/province/city unless the headline says otherwise
            e["places"] = gaz.resolve_feed_geo(g)
            e["place_from"] = "outlet" if e["places"] else None
        if not e["places"] and e.get("loc") and len(e["iso3"]) == 1:
            # GDELT's full-text location (usually the dateline) when the headline names no place
            e["places"] = gaz.nearest(e["loc"][0], e["loc"][1], e["iso3"][0], e["loc"][2])
            e["place_from"] = "article" if e["places"] else None
        e.pop("loc", None)
        added += bool(st.add(e))
    st.prune(now, cfg.get("retention_days", 90))
    rc_changed, rc_dropped = classify.recheck(st.events)
    rc_moved = classify.recheck_countries(st.events)      # nationality named, acting government identified: re-placed
    rc_merged = st.consolidate()                          # reports of one development folded together (CLUSTER_V)
    if rc_moved or rc_merged:
        log(f"recheck: {rc_moved} events re-attributed to the acting government, {rc_merged} duplicate reports merged")
    if rc_changed or rc_dropped:
        log("recheck: retyped", rc_changed, "dropped", rc_dropped, "stored events under current rules")

    # descriptive tags and recovery signals, recomputed from each stored headline every run (never scored)
    for e in st.events:
        e["tags"], e["recovery"] = indicators.tag(classify.strip_site_suffix(e["title"]))
        e["inst"] = indicators.institutions(classify.strip_site_suffix(e["title"]))
    # non-English stories enter scores only for languages that pass the automated evidence gate (pipeline/languages.py)
    lang_cfg = cfg.get("languages", {})
    lang_gate = languages.gate(st.events, now, lang_cfg)
    lang_path = os.path.join(args.state, "languages_state.json")
    lang_state = languages.step(load_json(lang_path, None), lang_gate, now, lang_cfg)
    save_json(lang_path, lang_state)
    sc = {**cfg["scoring"], "languages_enabled": languages.enabled(lang_state, lang_cfg)}
    # events merged before 1.2 may count syndicated copies as independent outlets; their provenance cannot be rebuilt
    # (other outlets' headlines were not kept), so they are flagged until they leave the window, and a lower-bound
    # series that counts each of them as one outlet is published in experimental.json
    legacy, legacy_ids = {}, set()
    for e in st.events:
        if e["type"] in scoring.IND and evidence.legacy_count(e) and e["ts"] >= now - cfg["scoring"]["window_days"] * 86400:
            legacy_ids.add(e["id"])
            for c in e["iso3"]:
                legacy[c] = legacy.get(c, 0) + 1
    scores = scoring.compute(st.events, base, now, sc)
    extra = indicators.country_summary(st.events, now, sc["window_days"])
    for c, s in scores.items():
        s["indicators_extra"] = extra.get(c, {}).get("tags", {})
        s["recovery"] = extra.get(c, {}).get("recovery", {"implemented": 0, "announced": 0})
        if extra.get(c, {}).get("institutions"):
            s["institutions"] = extra[c]["institutions"]           # institution watch, 30 days (experimental, descriptive)
    fp = scoring.fingerprint(sc, (st.baseline or {}).get("year"))
    for h in st.history.values():
        for rec in h:
            if len(rec) == 2:
                rec.append("legacy")       # observations from before fingerprints existed: never compared with newer ones
    langs = "+".join(sc["languages_enabled"])
    scores_en = scores if langs == "en" else scoring.compute(st.events, base, now, {**sc, "languages_enabled": ["en"]})
    scoring.update_history(st.history, scores, today, fp, langs, scores_en)
    gen = datetime.fromtimestamp(now, UTC).isoformat(timespec="seconds")
    here = os.path.dirname(os.path.abspath(__file__))
    regions = load_json(os.path.join(here, "..", "web", "geo", "regions.json"), {})     # UN M49; grouping only, never scored
    versions = {
        "methodology_version": scoring.METHODOLOGY_VERSION, "methodology_fingerprint": fp,
        "classifier_version": release.short_hash(*(release.read_bytes(os.path.join(here, f)) for f in ("classify.py", "nli.py")),
                                                 nli_cfg, getattr(scorer, "model", None)),
        "source_config_version": release.short_hash(cfg.get("rss", []), cfg.get("gdelt", {}), cfg.get("acled", {})),
        "baseline": {"source": "V-Dem via Our World in Data", "year": (st.baseline or {}).get("year")},
        "structural_baseline_version": f"vdem-owid-{(st.baseline or {}).get('year')}",
        "language_eligibility_version": langs,
        "geography_version": release.short_hash(release.read_bytes(os.path.join(here, "geo.py")), len(gaz)),
    }
    arch_dir = os.path.join(args.state, "archive")
    prev_snap = archive.previous(arch_dir, today)
    for c, s in scores.items():
        s["name"] = NAMES.get(c, c)
        s.update(scoring.trend(st.history.get(c, []), today))
        s["history_days"] = s["history"]["days"]
        s["delta"] = s["changes"]["84d"]          # 12-week change; None until 84 days of comparable history exist
        s["explain"]["calculated"] = gen
        if legacy.get(c):
            s["explain"]["limits"].append(f"{legacy[c]} multi-outlet events were recorded before syndicated copies were told apart "
                                          "(methodology 1.2); their outlet counts may be inflated until they leave the 30-day window.")
        s["explain"]["dimensions"] = scoring.dimensions(s, (st.baseline or {}).get("year"), [e for e in st.events if c in e["iso3"]], now, sc["window_days"])
        s["explain"]["reasons"] = archive.reasons({**s, "iso3": c}, None, prev_snap, versions)

    places = place_records([e for e in st.events if e["type"] != "drop"], gaz, now, sc)
    ent_ok, ent_bad = entities.load_all(load_json(args.entities, []))
    ent_out = entities.link(ent_ok, st.events, now, sc)
    cands = entities.suggest_candidates(st.events, [e["name"] for e in ent_ok] + [a for e in ent_ok for a in e.get("aliases", [])], now)
    st.review = [r for r in st.review if r.get("origin") == "llm"][-200:] + [{**c, "origin": "rules"} for c in cands]

    fups = evidence.followups(st.events)
    corr_by_event = {}
    for c in load_json(args.corrections, []):
        if c.get("event"):
            corr_by_event.setdefault(c["event"], []).append(c)
    earlier = {}
    for eid, lst in fups.items():
        for f in lst:
            earlier.setdefault(f["id"], []).append(eid)
    pub = recent_public_events(st.events, now)
    events_out = [{"id": e["id"], "ts": e["ts"], "iso3": e["iso3"], "places": e.get("places", []), "type": e["type"], "sev": e["sev"],
                   "title": e["title"], "url": e["url"], "source": e["source"], "n_src": len(e["domains"]),
                   "n_articles": e.get("articles", 1), "n_syndicated": len(e.get("syndicated", [])), "ideo": e.get("ideo", []),
                   "country_from": e.get("cfrom"), "place_from": e.get("place_from") or ("headline" if e.get("places") else None),
                   "tags": e.get("tags", []), "recovery": e.get("recovery"), **({"inst": e["inst"]} if e.get("inst") else {}),
                   **({"lang": e["lang"]} if e.get("lang") else {}),
                   "place_names": [gaz.by_id[p].get("n") or gaz.by_id[p].get("name") or p for p in e.get("places", []) if p in gaz.by_id][:6],
                   **({"followups": fups[e["id"]], "n_followups": len(fups[e["id"]])} if e["id"] in fups else {}),
                   **({"follows": earlier[e["id"]][:5]} if e["id"] in earlier else {}),
                   **evidence.fields(e, now, sc, legacy_ids),
                   "lifecycle": evidence.lifecycle(e, fups.get(e["id"], []), corr_by_event.get(e["id"], []))[0]} for e in pub]

    out = args.out
    historical.publish(args.state, out, now, gen, net)
    annual.publish(args.state, out, now, gen, net)
    for indicator in annual.EXTRA:
        annual.publish(args.state, out, now, gen, net, indicator)
    # the app loads countries.json on every visit; the full score breakdown (indicators, recency, limits, reasons) is
    # in explain.json, loaded when someone opens a country's Explain tab, compares, or opens an event page
    save_json(os.path.join(out, "countries.json"), {"generated": gen, "explain": "data/explain.json", "countries": {
        c: {**{k: v for k, v in s.items() if k != "explain"},
            "explain": {"methodology_version": s["explain"].get("methodology_version"),
                        "dimensions": {k: v for k, v in (s["explain"].get("dimensions") or {}).items() if k != "counts"}}}
        for c, s in scores.items()}})
    save_json(os.path.join(out, "explain.json"), {"generated": gen, "countries": {c: s["explain"] for c, s in scores.items()}})
    save_json(os.path.join(out, "places.json"), {"generated": gen, "places": places})
    # the app loads this list on every visit, so it carries only what lists and filters need (empty fields omitted);
    # each event's full evidence record (outlets, copies, scoring contribution, geography basis) is in the monthly
    # archive shard data/archive/events/YYYY-MM/<first character of id>.json, written below in the same run
    save_json(os.path.join(out, "events.json"), {"generated": gen, "detail": "data/archive/events/YYYY-MM/<first character of id>.json",
                                                 "events": [evidence.lean(e) for e in events_out]})
    save_json(os.path.join(out, "entities.json"), {"generated": gen, "entities": ent_out})
    # social: keep a rolling 30-day history of aggregate rates (per 1,000 posts) so one noisy sample isn't the story
    sh_path = os.path.join(args.state, "social_history.json")
    sh = load_json(sh_path, [])
    if social and social.get("posts_seen"):
        n = social["posts_seen"]
        sh.append({"ts": now, "posts": n, "rates": {k: round(1000 * social["topics"].get(k, 0) / n, 2) for k in cfg["social"]["topics"]}})
    sh = [x for x in sh if x["ts"] >= now - 30 * 86400]
    save_json(sh_path, sh)
    if sh:
        topics = sorted(set(cfg.get("social", {}).get("topics", {})) | {k for x in sh for k in x["rates"]})
        save_json(os.path.join(out, "social.json"), {"generated": gen, "samples": len(sh), "posts_total": sum(x["posts"] for x in sh),
                                                    "latest": social, "series": {k: [[x["ts"], x["rates"].get(k, 0)] for x in sh] for k in topics}})

    # daily activity: classified events per day and type, last 30 days
    days = [(today - timedelta(days=i)).isoformat() for i in range(29, -1, -1)]
    act = {d: {} for d in days}
    for e in st.events:
        if e["type"] in ("drop", "unreviewed"):
            continue
        d = datetime.fromtimestamp(e["ts"], UTC).date().isoformat()
        if d in act:
            act[d][e["type"]] = act[d].get(e["type"], 0) + 1
    save_json(os.path.join(out, "activity.json"), {"generated": gen, "days": days,
                                                  "by_type": {t: [act[d].get(t, 0) for d in days] for t in sorted({t for v in act.values() for t in v})}})
    save_json(os.path.join(out, "review_sample.json"), {"generated": gen, "note": "Random sample of recently judged headlines "
              "(kept and rejected), for automated quality audits", "items": load_json(os.path.join(args.state, "review_pool.json"), [])})
    exports.write_csv(os.path.join(out, "countries.csv"), exports.countries_rows(scores, gen, regions),
                      ["iso3", "country", "score", "baseline", "event_adjustment"] + scoring.IND + ["events_30d", "sources_30d", "confidence"]
                      + exports.DIMENSIONS + ["generated", "region", "subregion"])       # new columns go last so positions stay stable
    exports.write_csv(os.path.join(out, "events.csv"), exports.events_rows(events_out),
                      ["id", "date_utc", "iso3", "places", "type", "severity", "source", "n_sources", "evidence", "counts_in_score", "title", "url"])
    save_json(os.path.join(out, "places.geojson"), exports.places_geojson(places, gen))
    exports.write_csv(os.path.join(out, "places.csv"), exports.places_rows(places),
                      ["id", "name", "kind", "iso3", "lat", "lng", "local_pressure", "events_30d", "sources_30d"])
    with open(os.path.join(os.path.dirname(out.rstrip("/")) or ".", "feed.xml"), "w", encoding="utf-8") as f:
        f.write(exports.atom_feed(events_out, now, os.environ.get("SITE_URL", "")))
    # one Atom feed per country (30 days), for journalists and researchers following a single country
    fdir = os.path.join(os.path.dirname(out.rstrip("/")) or ".", "feeds")
    os.makedirs(fdir, exist_ok=True)
    by_c = {}
    for e in events_out:
        for c in e["iso3"]:
            by_c.setdefault(c, []).append(e)
    for c, evs in by_c.items():
        with open(os.path.join(fdir, f"{c}.xml"), "w", encoding="utf-8") as f:
            f.write(exports.atom_feed(evs, now, os.environ.get("SITE_URL", ""), title=f"WWAM: {NAMES.get(c, c)}",
                                      path=f"feeds/{c}.xml", days=30, feed_id=f"feed:{c}"))
    save_json(os.path.join(out, "meta.json"), {
        "generated": gen, "version": 2, "seconds": round(time.time() - t0, 1),
        "counts": {"raw_items": len(raw), "new_events": added, "events_in_state": len(st.events), "countries_scored": len(scores),
                   "places_scored": len(places), "entities": len(ent_out), "published_events": len(events_out),
                   "llm_refined": llm_n, "nli_judged": nli_n, "nli_kept": nli_kept, "nli": nli_stats,
                   # automated quality signals (no human labels): how countries were found, and how much is syndicated
                   "country_from": dict(Counter(e.get("cfrom") or "unknown" for e in pub)),
                   "place_from": dict(Counter(e.get("place_from") or ("headline" if e.get("places") else "none") for e in pub)),
                   "syndicated_share": round(sum(len(e.get("syndicated", [])) for e in pub) / max(1, sum(e.get("articles", 1) for e in pub)), 3),
                   "headlines_resolved_share": coverage.summarise(cov_buckets, [], now, sc["window_days"])["global"]["resolved_share"],
                   "nli_model": getattr(scorer, "model", None)},
        "baseline": {"year": (st.baseline or {}).get("year"), "countries": len(base), "indicators": (st.baseline or {}).get("ok", {})},
        "gazetteer": len(gaz), "entities_rejected": [{"id": i, "errors": e} for i, e in ent_bad],
        "sources": health})
    cov = coverage.summarise(cov_buckets, st.events, now, sc["window_days"], health)
    save_json(os.path.join(out, "coverage.json"), {"generated": gen, "note": "Aggregate counts of headlines WWAM collected per country, "
              "counted before relevance is decided. Coverage confidence describes how much reporting reaches WWAM, not risk.", **cov})
    # experimental coverage-bias models, side by side with production (model A); never used in published scores
    ph_path = os.path.join(args.state, "pressure_history.json")
    ph = load_json(ph_path, {})
    from .store import story_keys
    story_keys([e for e in st.events if e["type"] in scoring.IND])
    exp_in = models.from_state(st.events, cov["countries"], now, sc["window_days"], sc["half_life_days"], scoring.ev_weight,
                               {c: [x[1] for x in v if x[0] < today.isoformat()] for c, v in ph.items()})
    exp = models.run_all(exp_in, {"K": sc["pressure_k"], "cap": sc["adjust_max_points"]})
    for c in exp["countries"]:
        raw_today = sum(models.model_a(exp_in[c], {**models.DEFAULTS, "K": sc["pressure_k"], "cap": sc["adjust_max_points"]})["raw"].values())
        h = [x for x in ph.get(c, []) if x[0] != today.isoformat()] + [[today.isoformat(), round(raw_today, 3)]]
        ph[c] = h[-120:]
    save_json(ph_path, ph)
    legacy_lb = {}
    if legacy_ids:
        lb = scoring.compute([{**e, "domains": e["domains"][:1]} if e["id"] in legacy_ids else e for e in st.events], base, now, sc)
        legacy_lb = {c: {"events_flagged": legacy[c], "published_adjustment": scores[c]["adjustment"], "lower_bound_adjustment": lb[c]["adjustment"]}
                     for c in legacy if c in scores and c in lb}
    save_json(os.path.join(out, "experimental.json"), {"generated": gen, "experimental": True,
              "legacy_outlet_counts": {"note": "Events merged before methodology 1.2 may count syndicated copies as independent outlets. "
                                               "Lower bound: the same score with each such event counted as one outlet. Published scores are "
                                               "not rewritten; the flag disappears as these events leave the 30-day window.",
                                       "countries": legacy_lb},
              "note": "Experimental event-pressure models (docs/COVERAGE_BIAS.md). Not used in any published score. Points are comparable "
                      "to the production event adjustment. Model E is kept for transparency only: it fills in pressure for countries "
                      "with no reports and was rejected.",
              "reference_headlines": exp["reference_headlines"], "pooled_rate": exp["pooled_rate"],
              "countries": {c: {k: {kk: vv for kk, vv in v.items() if kk in ("points", "state", "z", "factor", "low", "high")} for k, v in m.items()}
                            for c, m in exp["countries"].items()}})
    # network map: documented connections (blocs, registered foreign agents, approved profile links); weekly; never scored
    net_path = os.path.join(args.state, "network.json")
    fara_map = load_json(os.path.join(os.path.dirname(args.config), "fara_countries.json"), {}).get("countries", {})
    fara_ok = load_json(os.path.join(os.path.dirname(args.config), "fara_organisations.json"), {}).get("approved", [])
    net_state = network.build(net, load_json(net_path, None), fara_map, ent_ok, now, fara_ok)
    save_json(os.path.join(out, "network.json"), network.publish(net_state, scores, ent_ok, gen))   # adds the cached 3D layout to state
    save_json(net_path, net_state)
    # external comparison with Freedom House (weekly; statistics only, never an input; pipeline/external.py)
    ext_path = os.path.join(args.state, "external.json")
    ext = external.run(scores, now, load_json(ext_path, None), gen) if net else load_json(ext_path, None)
    if ext:
        save_json(ext_path, ext)
        save_json(os.path.join(out, "validation_external.json"), {k: v for k, v in ext.items() if k != "computed_ts"})
    # source registry with live health (last success, consecutive failures, items this run)
    reg = load_json(os.path.join(os.path.dirname(args.config), "source_registry.json"), {"sources": []})
    hm = {h["name"]: h for h in health}
    fhd = load_json(os.path.join(args.state, "feed_health.json"), {})
    save_json(os.path.join(out, "sources.json"), {"generated": gen, "sources": [{**r, "live": {
        "ok": hm.get(r["name"], {}).get("ok"), "items_this_run": hm.get(r["name"], {}).get("count"),
        "last_success": datetime.fromtimestamp(fhd[r["name"]]["last_ok"], UTC).isoformat(timespec="minutes") if fhd.get(r["name"], {}).get("last_ok") else None,
        "consecutive_failures": fhd.get(r["name"], {}).get("fails", 0)}} for r in reg["sources"]]})
    # legislative monitor (descriptive; never scored): refreshed every few hours, last good copy kept in state
    lg_cfg = cfg.get("legislation", {})
    lg_path = os.path.join(args.state, "legislation.json")
    lg = load_json(lg_path, None)
    new_juris = bool(lg) and {j["id"] for j in lg.get("jurisdictions", [])} != set(lg_cfg.get("jurisdictions", ["CA-federal"]))
    retry = {j["id"] for j in (lg or {}).get("jurisdictions", []) if legislation.transient(j)}
    if lg_cfg.get("enabled") and net and (not lg or new_juris or now - lg.get("fetched", 0) >= lg_cfg.get("every_hours", 6) * 3600):
        lg = {**legislation.collect(lg_cfg, lg, None), "fetched": now}      # 1 MB every 6 h; no conditional cache needed
        save_json(lg_path, lg)
    elif lg_cfg.get("enabled") and net and retry and now - lg.get("retried", 0) >= 3600:
        lg = {**legislation.collect(lg_cfg, lg, None, only=retry), "fetched": lg.get("fetched", now), "retried": now}   # timeouts: retry hourly
        save_json(lg_path, lg)
    if lg:
        state = lambda j: "" if j.get("ok", True) else " (stale: " + j.get("error", "")[:40] + ")"  # noqa: E731
        log("legislation: " + ", ".join(f"{j['id']} {j['bills']}{state(j)}" for j in lg["jurisdictions"]))
    if lg:
        internal = ("events_raw", "detail_fetched", "detail", "source_id", "hidden", "status_key", "latest_list", "meeting_id")
        muni = legislation._refilter([b for b in lg.get("bills", []) if b["jurisdiction"] in legislation.ESCRIBE])   # current rules, every run
        lg["bills"] = [b for b in lg.get("bills", []) if b["jurisdiction"] not in legislation.ESCRIBE] + muni
        for j in lg.get("jurisdictions", []):
            if j["id"] in legislation.ESCRIBE:
                j["bills"] = sum(1 for b in muni if b["jurisdiction"] == j["id"] and not b.get("hidden"))
        pub_bills = [{k: v for k, v in b.items() if k not in internal} for b in lg.get("bills", []) if not b.get("hidden")]
        save_json(os.path.join(out, "legislation.json"), {"generated": gen, **{k: v for k, v in lg.items() if k not in ("fetched", "bills")},
                                                          "bills": pub_bills,
                                                          "fetched": datetime.fromtimestamp(lg.get("fetched", now), UTC).isoformat(timespec="minutes")})
    # primary-source document library (pipeline/documents.py): bills and official-source reports, stage history, link health
    doc_path = os.path.join(args.state, "documents_registry.json")
    records = load_json(os.path.join(os.path.dirname(args.config), "institutional_records.json"), [])
    docs_pub, doc_reg = documents.build(pub_bills if lg else [], (lg or {}).get("jurisdictions", []),
                                        st.events, load_json(doc_path, {}), now, documents.check_link if net else None,
                                        generated=gen, records=records)
    save_json(os.path.join(out, "documents.json"), docs_pub)
    save_json(doc_path, doc_reg)
    # profile drafts for one-click approval by the repository owner (organisations only; nothing is published unapproved)
    save_json(os.path.join(out, "review_candidates.json"), {"generated": gen, "note": "Organisations that recur in recent headlines. "
              "Drafts only: a profile is published only after the repository owner approves it (docs/EDITORIAL_POLICY.md).",
              "candidates": entities.draft_profiles(cands, st.events)})
    save_json(os.path.join(out, "languages.json"), {"generated": gen, "scored": sc["languages_enabled"], "gate": lang_gate,
              "states": lang_state["languages"], "transitions": lang_state["transitions"][-50:],
              "eligibility_version": release.short_hash(sc["languages_enabled"]),
              "rule": "Event-level corroboration by an independent story in another language (same country, 3 days, a shared place, number "
                      "or name; one-to-one), minus the rate expected by accident; activation and suspension with hysteresis (docs/LANGUAGES.md).",
              "note": "Non-English stories are classified by a multilingual model and shown with their language; until their language passes the gate "
                      "they do not change any score."})
    # public corrections log (config/corrections.json, maintained by hand through pull requests)
    corr = load_json(args.corrections, [])
    save_json(os.path.join(out, "corrections.json"), {"generated": gen, "corrections": sorted(corr, key=lambda x: x.get("date", ""), reverse=True)})
    # publication health (pipeline/health.py): five states from separately measured signals; the gate blocks only
    # CRITICAL and INVALID. A quiet region or language is reported as a coverage problem, never as calm.
    hist_path = os.path.join(args.state, "run_history.json")
    run_hist = load_json(hist_path, [])
    reg_c = regions.get("countries", {})
    recent_regions = {reg_c[i][0] for e in st.events if e.get("ts", 0) >= now - 72 * 3600 for i in e.get("iso3", []) if reg_c.get(i)}
    hl = health_mod.assess(
        now=now, expected_countries=len(base) if base or net else len(scores), scored_countries=len(scores), sources=health,
        feed_state=load_json(os.path.join(args.state, "feed_health.json"), {}), feeds_cfg=cfg.get("rss", []) if net else [],
        live_collection=net, raw_items=len(raw), history=run_hist,
        regions=reg_c if net else None, recent_event_regions=recent_regions if net else None,
        languages_cfg={f.get("lang", "en") for f in cfg.get("rss", [])} if net else None,
        languages_seen={it.get("lang", "en") for it in raw} if net else None,
        optional={"social sample": social is not None or not cfg.get("social", {}).get("enabled"),
                  "network map": not any(str(v).startswith("failed") for v in (net_state.get("status") or {}).values())})
    # feeds whose headlines are in a different language from their configuration (routed by the detected language)
    hl["language_mismatches"] = [{"feed": h["name"], **h["language_mismatch"]} for h in health if h.get("language_mismatch")]
    window_path = os.path.join(args.state, "collection_hours.json")
    prior = load_json(window_path, [])
    hours = sorted({int(r["t"] // 3600) for r in run_hist} | set(prior))
    hl["collection_window"] = health_mod.collection_window(now, [{"t": h * 3600} for h in hours])
    if net:
        save_json(window_path, sorted(set(hours) | {int(now // 3600)})[-721:])
    save_json(os.path.join(out, "health.json"), {"generated": gen, **hl, "history": run_hist[-72:]})
    # score sensitivity explorer inputs (pipeline/sensitivity.py): the exact scoring inputs, recomputed in the browser
    save_json(os.path.join(out, "sensitivity.json"), sensitivity.build(st.events, base, now, sc, scores, gen))
    # authoritative facts about this release (directive 3.6): what the documents and the About page quote
    lst = load_json(os.path.join(args.state, "languages_state.json"), {})
    aix = archive.index(os.path.join(args.state, "archive"))
    save_json(os.path.join(out, "leaders.json"), {
        "generated": gen, "source": "Wikidata (CC0)", "status": lead.get("status"),
        "note": "Current heads of state and government, and the offices configured for attribution. Used only to tell which "
                "government a headline is about; no one is scored. Refreshed daily; a former holder stops matching.",
        "people": [{k: p.get(k) for k in ("iso3", "office", "name", "qid", "since")} for p in lead.get("people") or []]})
    save_json(os.path.join(out, "about.json"), {
        "generated": gen, "application_version": APP_VERSION, "commit": os.environ.get("GITHUB_SHA", "")[:40],
        **versions, "configured_sources": {"rss": len(cfg.get("rss", [])), "gdelt": bool(cfg.get("gdelt", {}).get("files"))},
        "sources_answering": hl["measures"]["feeds"]["answered"], "sources_normally_responsive": hl["measures"]["feeds"]["normally_responsive"],
        "collection_languages": sorted({f.get("lang", "en") for f in cfg.get("rss", [])}),
        "scoring_languages": ["en"] + sorted(k for k, v in (lst.get("languages") or lst).items()
                                             if isinstance(v, dict) and v.get("state") in ("active", "eligible")),
        "countries_scored": len(scores), "baseline_countries": len(base), "places_scored": len(places),
        "legislatures_monitored": len([j for j in cfg.get("legislation", {}).get("jurisdictions", [])
                                       if j not in legislation.ESCRIBE and legislation.active(j)])
        if cfg.get("legislation", {}).get("enabled") else 0,
        "municipal_coverage": "pilot: Region of Waterloo and City of Kitchener council and committee agendas (eSCRIBE), descriptive only",
        "office_holders": {"count": len(lead.get("people") or []), "status": lead.get("status"), "source": "Wikidata (CC0)",
                           "fetched": datetime.fromtimestamp(lead["fetched"], UTC).isoformat(timespec="seconds") if lead.get("fetched") else None},
        "network": {"blocs": len(net_state.get("blocs", {}).get("nodes", [])), "firms": len(net_state.get("fara", {}).get("nodes", [])),
                    "firms_held_for_review": (net_state.get("fara_audit") or {}).get("held_registrations", 0)},
        "observation_period": {"first_day": aix["first"], "last_day": aix["last"], "archived_days": aix["observed_days"],
                               "live_collection_since": "2026-12-18"},
        "publication_health": hl["state"]})
    if net:
        save_json(hist_path, (run_hist + [health_mod.history_entry(now, hl, len(raw))])[-health_mod.HISTORY_RUNS:])
    log("publication health:", hl["state"], "; ".join(hl["reasons"]))
    window = {"events_from": datetime.fromtimestamp(now - sc["window_days"] * 86400, UTC).isoformat(timespec="seconds"),
              "events_to": gen, "published_stories_days": 14, "retention_days": cfg.get("retention_days", 90)}
    rel = release.build(out, gen, versions, window)
    # daily archive: today's published snapshot (replaced by later runs the same day), then the public index
    archive.save(arch_dir, archive.snapshot(today, gen, rel["release_id"], versions, scores, places))
    idx = archive.index(arch_dir)
    os.makedirs(os.path.join(out, "archive"), exist_ok=True)
    for mo in idx["months"]:
        shutil.copyfile(os.path.join(arch_dir, mo["month"] + ".json"), os.path.join(out, "archive", mo["month"] + ".json"))
    save_json(os.path.join(out, "archive.json"), {"generated": gen, **idx,
              "note": "Daily snapshots of what WWAM published. Nothing is back-filled or recalculated; days without a snapshot are gaps."})
    # each country's events of the last 30 days, loaded when its Events tab opens (events.json holds only the latest
    # 600 across all countries, about two days at the current volume)
    cdir = os.path.join(out, "events", "countries")
    shutil.rmtree(cdir, ignore_errors=True)
    os.makedirs(cdir, exist_ok=True)
    by_c = {}
    public_reports = [e for e in st.events if e.get("publish", True)
                      and e["type"] not in ("drop", "unreviewed", "candidate") and e["ts"] >= now - 30 * 86400]
    links = {}
    languages.match([e for e in public_reports if e.get("domains")], now, lang_cfg, links=links)
    for e in public_reports:
        rec = evidence.lean({**e, "n_src": len(e.get("domains") or [1]), "evidence": evidence.status(e)})
        if e["id"] in links:
            rec["parallel_id"] = links[e["id"]]
        for c in e["iso3"]:
            by_c.setdefault(c, []).append(rec)
    for c, lst in by_c.items():
        lst.sort(key=lambda r: -r["ts"])
        save_json(os.path.join(cdir, f"{c}.json"), {"generated": gen, "iso3": c, "days": 30, "events": lst[:400]})
    # permanent event records (headline, link and evidence metadata only) and the daily briefing, both by month
    ev_months = evidence.archive_events(os.path.join(arch_dir, "events"), events_out, gen, versions)
    brief = briefing.build(today, gen, rel["release_id"], scores, events_out, prev_snap, versions, now,
                           load_json(os.path.join(out, "legislation.json"), {}), corr, health, cov, st.history,
                           regions=regions)
    # the weekly and monthly summaries count every stored event, not only the 600 newest in events.json
    stored = [{**e, "n_src": len(e.get("domains") or [1]), "evidence": evidence.status(e)} for e in st.events
              if e.get("publish", True) and e["type"] not in ("drop", "unreviewed", "candidate")]
    brief["week"] = briefing.weekly(scores, stored, now)
    brief["month"] = briefing.monthly(today, scores, stored, archive.first_of_month(arch_dir, today), versions.get("methodology_fingerprint"))
    briefing.save(os.path.join(arch_dir, "briefings"), brief)
    save_json(os.path.join(out, "briefing.json"), brief)
    for rel_path in [f"events/{x}" for x in ev_months] + [f"briefings/{mo}.json" for mo in briefing.months(os.path.join(arch_dir, "briefings"))]:
        os.makedirs(os.path.dirname(os.path.join(out, "archive", rel_path)), exist_ok=True)
        shutil.copyfile(os.path.join(arch_dir, rel_path), os.path.join(out, "archive", rel_path))
    os.makedirs(fdir, exist_ok=True)
    with open(os.path.join(fdir, "briefing.xml"), "w", encoding="utf-8") as f:
        f.write(briefing.atom(os.path.join(arch_dir, "briefings"), os.environ.get("SITE_URL", "")))
    rel = release.build(out, gen, versions, window)
    log(f"release {rel['release_id']}: {len(rel['datasets'])} datasets, {rel['validation']['status']}, archive {idx['observed_days']} days")
    st.save()
    log(f"done: {len(raw)} raw, {added} new events, {len(scores)} countries, {len(places)} places, {len(ent_out)} profiles")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", default="state")
    ap.add_argument("--out", default="dist/data")
    ap.add_argument("--config", default="config/config.json")
    ap.add_argument("--entities", default="config/entities.json")
    ap.add_argument("--corrections", default="config/corrections.json")
    ap.add_argument("--seed-gazetteer", default="config/gazetteer_seed.json")
    ap.add_argument("--gazetteer", default="geo/gazetteer.json", help="built by the build-geo workflow")
    ap.add_argument("--fixture")
    ap.add_argument("--no-network", action="store_true")
    return run(ap.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
