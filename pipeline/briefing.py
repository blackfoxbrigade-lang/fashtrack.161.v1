"""Deterministic daily briefing built only from structured records (no generated prose, no model).

Every sentence is a count or a list item taken from published data: new developments (headline links), score
changes against the previous day's archived snapshot with the archive's plain-language reasons, recovery stories,
legislative steps, corrections, reporting gaps and source health. One briefing per day (later runs the same day
replace it), kept by month in state/archive/briefings/ and published at data/archive/briefings/ and feeds/briefing.xml."""
import json
import os
from datetime import UTC, date, datetime, timedelta
from xml.sax.saxutils import escape

from .archive import COLS
from .countries import NAMES
from .scoring import IND

DAY = 86400
LABEL = {"violence": "political violence", "press": "press freedom", "courts": "judicial independence", "elections": "elections",
         "minorities": "minority rights"}


def _ev(e):
    return {k: e[k] for k in ("id", "title", "url", "source", "iso3", "type", "evidence", "n_src", "ts") if k in e}


def regional(regions, scores, dev, rec, changes):
    """Per-region counts (UN M49 regions; grouping only, never scored): the last 24 hours' developments, score
    movements of 2 points or more, and the top three developments. An event naming countries in two regions counts
    in both."""
    reg = (regions or {}).get("countries") or {}
    if not reg:
        return []
    out = []
    for name in (regions.get("regions") or sorted({v[0] for v in reg.values()})):
        mine = {c for c, v in reg.items() if v[0] == name}
        d = [e for e in dev if mine & set(e["iso3"])]
        mv = [x for x in changes if x["iso3"] in mine]
        out.append({"region": name, "countries_scored": sum(1 for c in scores if c in mine),
                    "developments": len(d), "corroborated": sum(1 for e in d if e.get("evidence") == "corroborated"),
                    "countries_with_developments": len({c for e in d for c in e["iso3"] if c in mine}),
                    "recovery": sum(1 for e in rec if mine & set(e["iso3"])),
                    "moved": len(mv), "largest_moves": [{k: x[k] for k in ("iso3", "name", "change")} for x in mv[:3]],
                    "top_developments": [_ev(e) for e in d[:3]]})
    return out


def build(today, generated, release_id, scores, events, prev_snap, versions, now, legislation, corrections, health, cov, history, regions=None):
    recent = [e for e in events if e["ts"] >= now - DAY]
    dev = [e for e in recent if e["type"] in IND and not e.get("recovery")]
    dev.sort(key=lambda e: (e.get("evidence") != "corroborated", -e["sev"], -e.get("n_src", 1), -e["ts"]))
    rec = [e for e in recent if e.get("recovery")]
    changes, note = [], None
    if prev_snap and prev_snap.get("methodology_fingerprint") == versions.get("methodology_fingerprint"):
        i_s, i_a = COLS.index("score"), COLS.index("adjustment")
        for c, s in scores.items():
            old = (prev_snap.get("countries") or {}).get(c)
            if old and abs(s["score"] - old[i_s]) >= 2:
                changes.append({"iso3": c, "name": NAMES.get(c, c), "from": old[i_s], "to": s["score"], "change": s["score"] - old[i_s],
                                "adjustment_change": round(s["adjustment"] - old[i_a], 1), "reasons": (s.get("explain") or {}).get("reasons", [])[:3]})
        changes.sort(key=lambda x: -abs(x["change"]))
    elif prev_snap:
        note = "The methodology or baseline changed since the previous snapshot, so day-to-day score changes are not compared."
    else:
        note = "No earlier archived snapshot to compare with yet."
    y = (today - timedelta(days=1)).isoformat()
    bills = [{k: b.get(k) for k in ("id", "number", "title", "stage", "status", "latest", "url", "categories", "jurisdiction")}
             for b in (legislation.get("bills") or []) if (b.get("latest") or "") >= y]
    week = (today - timedelta(days=7)).isoformat()
    corr = [c for c in corrections if (c.get("date") or "") >= week]
    covc = (cov or {}).get("countries", {})
    gaps = sorted(([c, s["score"]] for c, s in scores.items() if s.get("has_baseline") and s["score"] >= 60
                   and (covc.get(c, {}).get("confidence") or "none") in ("none", "low")), key=lambda x: -x[1])[:8]
    src = {"total": len(health), "delivered": sum(1 for h in health if h.get("ok") and not h.get("not_modified")),
           "unchanged": sum(1 for h in health if h.get("not_modified")), "failed": sum(1 for h in health if not h.get("ok") and not h.get("quarantined")),
           "paused": sum(1 for h in health if h.get("quarantined"))}
    days = max((len(h) for h in history.values()), default=0)
    first = min((h[0][0] for h in history.values() if h), default=None)
    n_c = len({c for e in dev for c in e["iso3"]})
    corro = sum(1 for e in dev if e.get("evidence") == "corroborated")
    summary = [f"{len(dev)} new {'development' if len(dev) == 1 else 'developments'} on the five indicators in the last 24 hours"
               + (f" across {n_c} {'country' if n_c == 1 else 'countries'}; {corro} reported by two or more independent outlets." if dev else "."),
               (f"{len(changes)} {'country' if len(changes) == 1 else 'countries'} moved by 2 points or more since the previous day." if changes else
                note or "No country moved by 2 points or more since the previous day."),
               f"{len(rec)} democratic recovery {'story' if len(rec) == 1 else 'stories'} (shown separately; never offset against deterioration).",
               f"{len(bills)} legislative {'step' if len(bills) == 1 else 'steps'} recorded since yesterday in monitored legislatures "
               "(descriptive, not scored).",
               f"Sources: {src['delivered']} delivered new items, {src['unchanged']} unchanged, {src['failed']} failed, {src['paused']} paused."]
    if gaps:
        summary.append(f"{len(gaps)} high-risk {'country has' if len(gaps) == 1 else 'countries have'} little reporting reaching WWAM; "
                       "few reports there are not evidence of calm.")
    return {"date": today.isoformat(), "generated": generated, "release_id": release_id, "methodology_version": versions.get("methodology_version"),
            "observation": {"first_day": first, "longest_history_days": days},
            "summary": summary, "developments": [_ev(e) for e in dev[:12]], "score_changes": changes[:10], "comparison_note": note,
            "regions": regional(regions, scores, dev, rec, changes),
            "recovery": [_ev(e) for e in rec[:6]], "legislation": bills[:10], "corrections": corr[:10],
            "reporting_gaps": [{"iso3": c, "name": NAMES.get(c, c), "score": s, "coverage": covc.get(c, {}).get("confidence") or "none"} for c, s in gaps],
            "sources": src,
            "note": "Generated automatically from structured records; no sentence is written by a model. Headlines link to their publishers."}


def weekly(scores, events, now, n_days=7):
    """Seven-day summary from the published events (all events first reported in the window, not only the briefing's
    top items) and the comparable 7-day score changes. Deterministic counts and lists only."""
    wk = [e for e in events if e["ts"] >= now - n_days * DAY]
    ind = [e for e in wk if e["type"] in IND and not e.get("recovery")]
    by_i, by_c = {}, {}
    for e in ind:
        by_i[e["type"]] = by_i.get(e["type"], 0) + 1
        for c in e["iso3"]:
            by_c[c] = by_c.get(c, 0) + 1
    top = sorted(ind, key=lambda e: (e.get("evidence") != "corroborated", -e["sev"] * e.get("n_src", 1), -e["ts"]))[:10]
    movers = sorted(([c, s["changes"]["7d"]] for c, s in scores.items() if (s.get("changes") or {}).get("7d") not in (None, 0)), key=lambda x: -abs(x[1]))[:10]
    days_hist = max((s.get("history_days") or 0) for s in scores.values()) if scores else 0
    return {"days": n_days, "developments": len(ind), "corroborated": sum(1 for e in ind if e.get("evidence") == "corroborated"),
            "recovery": sum(1 for e in wk if e.get("recovery")), "countries": len(by_c),
            "by_indicator": {LABEL[k]: v for k, v in sorted(by_i.items(), key=lambda x: -x[1])},
            "most_reported_countries": [{"iso3": c, "name": NAMES.get(c, c), "developments": n} for c, n in sorted(by_c.items(), key=lambda x: -x[1])[:10]],
            "top_developments": [_ev(e) for e in top],
            "score_changes_7d": [{"iso3": c, "name": NAMES.get(c, c), "change": v} for c, v in movers],
            "score_note": None if days_hist >= 7 else "Seven-day score changes appear once seven days of comparable daily observations exist.",
            "caution": "More reports can mean more coverage rather than more events; see each country's reporting coverage."}


def monthly(today, scores, events, first_snap, fingerprint, top=8):
    """Month to date, from the stored events (all of them, not only the briefings' top items) and the month's first
    archived snapshot. Deterministic counts only; score changes are given only when the methodology is the same."""
    start = datetime(today.year, today.month, 1, tzinfo=UTC).timestamp()
    ind = [e for e in events if e["ts"] >= start and e["type"] in IND and not e.get("recovery") and e.get("publish", True)]
    rec = [e for e in events if e["ts"] >= start and e.get("recovery") and e.get("publish", True)]
    by_c, by_i = {}, {}
    for e in ind:
        by_i[e["type"]] = by_i.get(e["type"], 0) + 1
        for c in e["iso3"]:
            by_c[c] = by_c.get(c, 0) + 1
    out = {"month": today.isoformat()[:7], "through": today.isoformat(), "developments": len(ind),
           "corroborated": sum(1 for e in ind if e.get("evidence") == "corroborated" or len(e.get("domains") or []) > 1),
           "recovery": len(rec), "countries": len(by_c), "by_indicator": {LABEL[k]: v for k, v in sorted(by_i.items(), key=lambda x: -x[1])},
           "most_reported_countries": [{"iso3": c, "name": NAMES.get(c, c), "developments": n}
                                       for c, n in sorted(by_c.items(), key=lambda x: (-x[1], x[0]))[:top]],
           "score_changes": [], "since": None, "score_note": None}
    if not first_snap:
        out["score_note"] = "Score changes this month appear once an earlier day of the month is archived."
    elif first_snap.get("methodology_fingerprint") != fingerprint:
        out["score_note"] = f"The methodology changed since {first_snap['date']}, so scores this month are not compared."
    else:
        i_s = (first_snap.get("columns") or COLS).index("score")
        ch = [(c, s["score"] - first_snap["countries"][c][i_s]) for c, s in scores.items() if c in (first_snap.get("countries") or {})]
        out["since"] = first_snap["date"]
        moved = sorted((x for x in ch if x[1]), key=lambda x: (-abs(x[1]), x[0]))[:top]
        out["score_changes"] = [{"iso3": c, "name": NAMES.get(c, c), "change": d} for c, d in moved]
    return out


def save(d, brief):
    os.makedirs(d, exist_ok=True)
    mo = brief["date"][:7]
    p = os.path.join(d, mo + ".json")
    try:
        with open(p, encoding="utf-8") as f:
            m = json.load(f)
    except (OSError, ValueError):
        m = {"month": mo, "days": {}}
    m["days"][brief["date"]] = brief
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, p)


def months(d):
    return sorted(fn[:7] for fn in os.listdir(d) if fn.endswith(".json") and len(fn) == 12) if os.path.isdir(d) else []


def atom(d, site_url, n=14):
    days = []
    for mo in reversed(months(d)):
        with open(os.path.join(d, mo + ".json"), encoding="utf-8") as f:
            days += sorted(json.load(f)["days"].values(), key=lambda b: b["date"], reverse=True)
        if len(days) >= n:
            break
    days = days[:n]
    base = site_url.rstrip("/") + "/" if site_url else ""
    upd = days[0]["generated"] if days else datetime.now(UTC).isoformat(timespec="seconds")
    out = ['<?xml version="1.0" encoding="utf-8"?>', '<feed xmlns="http://www.w3.org/2005/Atom">',
           "<title>WWAM daily briefing</title>", f'<link href="{escape(base)}#/briefing"/>', f'<link rel="self" href="{escape(base)}feeds/briefing.xml"/>',
           "<id>wwam:briefing</id>", f"<updated>{escape(upd)}</updated>", "<author><name>World Wide Authoritarianism Monitor</name></author>"]
    for b in days:
        nice = date.fromisoformat(b["date"]).strftime("%-d %B %Y")
        html = "<p>" + "</p><p>".join(escape(s) for s in b["summary"]) + "</p><ul>" + "".join(
            f'<li><a href="{escape(e["url"])}">{escape(e["title"])}</a> ({escape(e["source"])})</li>' for e in b["developments"]) + "</ul>"
        out += ["<entry>", f"<title>WWAM daily briefing, {escape(nice)}</title>", f'<link href="{escape(base)}#/briefing/{b["date"]}"/>',
                f"<id>wwam:briefing:{b['date']}</id>", f"<updated>{escape(b['generated'])}</updated>",
                f'<content type="html">{escape(html)}</content>', "</entry>"]
    out.append("</feed>")
    return "\n".join(out) + "\n"
