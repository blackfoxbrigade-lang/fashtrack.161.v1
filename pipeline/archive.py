"""Compact daily archive of published results (design: docs/HISTORICAL_ARCHIVE.md).

One file per month in state/archive/YYYY-MM.json, holding the last snapshot computed each day (normally the one published): country scores with
indicator contributions, local pressure, coverage counts, and the versions they were produced with. Snapshots are
records of what WWAM published; they are never recalculated or back-filled. Corrections are logged separately and a
corrected value would be stored beside the original, never over it."""
import json
import os
from datetime import timedelta

from .scoring import IND

COLS = ["score", "baseline", "adjustment"] + IND + ["events30", "sources30"]


def snapshot(day, generated, release_id, versions, scores, places, coverage=None):
    return {"date": day.isoformat(), "generated": generated, "release_id": release_id, "kind": "computed",
            "methodology_version": versions.get("methodology_version"), "methodology_fingerprint": versions.get("methodology_fingerprint"),
            "classifier_version": versions.get("classifier_version"), "source_config_version": versions.get("source_config_version"),
            "baseline_year": (versions.get("baseline") or {}).get("year"),
            "columns": COLS,
            "countries": {c: [s["score"], s["baseline"], s["adjustment"]] + [s["components"][i] for i in IND] + [s["events30"], s["sources30"]]
                          for c, s in sorted(scores.items())},
            "places": {p["id"]: [p["pressure"], p["events"], p["sources"]] for p in places},
            "coverage": coverage or {}}


def _path(d, month):
    return os.path.join(d, f"{month}.json")


def _load(d, month):
    try:
        with open(_path(d, month), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"month": month, "days": {}}


def save(d, snap):
    """Store today's snapshot (replacing an earlier one from the same day) and return the month file's path."""
    os.makedirs(d, exist_ok=True)
    month = snap["date"][:7]
    m = _load(d, month)
    m["days"][snap["date"]] = snap
    tmp = _path(d, month) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, _path(d, month))
    return _path(d, month)


def previous(d, today, max_back=45):
    """Most recent snapshot from before `today`, or None."""
    for k in range(1, max_back + 1):
        day = today - timedelta(days=k)
        s = _load(d, day.isoformat()[:7])["days"].get(day.isoformat())
        if s:
            return s
    return None


def first_of_month(d, today):
    """The earliest snapshot of today's month from before today, or None."""
    days = _load(d, today.isoformat()[:7])["days"]
    early = sorted(k for k in days if k < today.isoformat())
    return days[early[0]] if early else None


def index(d):
    """Summary of available months for the public archive listing."""
    months = []
    if os.path.isdir(d):
        for fn in sorted(os.listdir(d)):
            if fn.endswith(".json") and len(fn) == 12:
                m = _load(d, fn[:7])
                months.append({"month": fn[:7], "days": sorted(m["days"]), "bytes": os.path.getsize(os.path.join(d, fn)),
                               "url": f"data/archive/{fn}"})
    days = [x for m in months for x in m["days"]]
    return {"months": months, "first": days[0] if days else None, "last": days[-1] if days else None, "observed_days": len(days)}


def reasons(cur, prev, prev_snap, versions):
    """Plain-language reasons for a country's change since the previous day's published snapshot."""
    if not prev_snap:
        return ["First day in the archive: no earlier published score to compare with."]
    row = prev_snap["countries"].get(cur["iso3"])
    if row is None:
        return ["Not scored on the previous day: published for the first time today."]
    old = dict(zip(prev_snap.get("columns", COLS), row))
    out = []
    if prev_snap.get("methodology_fingerprint") != versions.get("methodology_fingerprint"):
        out.append(f"The methodology or baseline changed since {prev_snap['date']}, so the difference is not a change in conditions.")
    if prev_snap.get("baseline_year") != (versions.get("baseline") or {}).get("year") and prev_snap.get("baseline_year"):
        out.append(f"Expert baseline updated from {prev_snap['baseline_year']} to {(versions.get('baseline') or {}).get('year')} data.")
    elif round(old["baseline"]) != round(cur["baseline"]):
        out.append(f"Baseline moved from {round(old['baseline'])} to {round(cur['baseline'])}.")
    d_adj = round(cur["adjustment"] - old["adjustment"], 1)
    d_ev = cur["events30"] - old["events30"]
    if d_adj > 0:
        out.append(f"Event adjustment rose by {d_adj} points" + (f" with {d_ev} more event{'s' if d_ev != 1 else ''} in the 30-day window." if d_ev > 0 else
                                                                  " as newly corroborated or more severe reports outweighed ageing ones."))
    elif d_adj < 0:
        out.append(f"Event adjustment fell by {-d_adj} points" + (" as older events left the 30-day window or lost weight with age." if d_ev <= 0 else
                                                                   " although more events were recorded: older, heavier events are ageing out."))
    if not out:
        out.append(f"Unchanged since {prev_snap['date']}.")
    return out
