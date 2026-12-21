"""Publish gate. Exits non-zero (so the deploy is skipped and the last good site stays live) if the new build looks broken.
Usage: python scripts/healthcheck.py dist/data [--max-age-hours 24]
The run's own health assessment (data/health.json, pipeline/health.py) decides on degradation: CRITICAL DEGRADATION
and INVALID RELEASE block publication. --min-countries and --min-sources-ok apply only to builds without health.json."""
import argparse
import json
import os
import sys
from datetime import UTC, datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import release  # noqa: E402

REQUIRED = ["countries.json", "places.json", "events.json", "entities.json", "meta.json", "countries.csv", "events.csv"]


def check(d, min_countries=80, max_age_hours=24, min_sources_ok=3):
    errs = []
    for f in REQUIRED:
        if not os.path.exists(os.path.join(d, f)):
            errs.append(f"missing {f}")
    if errs:
        return errs
    try:
        meta = json.load(open(os.path.join(d, "meta.json"), encoding="utf-8"))
        countries = json.load(open(os.path.join(d, "countries.json"), encoding="utf-8"))["countries"]
        json.load(open(os.path.join(d, "events.json"), encoding="utf-8"))
        json.load(open(os.path.join(d, "places.json"), encoding="utf-8"))
        json.load(open(os.path.join(d, "entities.json"), encoding="utf-8"))
    except Exception as e:
        return [f"unreadable output: {e}"]
    # adaptive publication health (pipeline/health.py): CRITICAL keeps the last good site; lesser states publish with reasons
    hp = os.path.join(d, "health.json")
    if os.path.exists(hp):
        try:
            h = json.load(open(hp, encoding="utf-8"))
        except Exception as e:
            return [f"health.json unreadable: {e}"]
        if h.get("state") not in ("HEALTHY", "MINOR DEGRADATION", "SIGNIFICANT DEGRADATION"):
            errs.append(f"publication health {h.get('state')}: " + "; ".join(h.get("reasons", []))[:300])
    elif len(countries) < min_countries:
        errs.append(f"only {len(countries)} countries scored (need {min_countries}); baseline fetch probably failed")
    age = (datetime.now(UTC) - datetime.fromisoformat(meta["generated"])).total_seconds() / 3600
    if age > max_age_hours:
        errs.append(f"data is {age:.0f} h old")
    srcs = meta.get("sources", [])
    if not os.path.exists(hp) and srcs and sum(1 for s in srcs if s.get("ok")) < min_sources_ok:
        errs.append(f"only {sum(1 for s in srcs if s.get('ok'))} sources answered (need {min_sources_ok})")
    bad = [s for s in countries.values() if not (0 <= s["score"] <= 100)]
    if bad:
        errs.append("scores outside 0..100")
    errs += release.verify(d)
    if meta.get("entities_rejected"):
        errs.append(f"{len(meta['entities_rejected'])} profile(s) failed validation: " + ", ".join(x["id"] for x in meta["entities_rejected"]))
    return errs


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--min-countries", type=int, default=80)
    ap.add_argument("--max-age-hours", type=float, default=24)
    ap.add_argument("--min-sources-ok", type=int, default=3)
    a = ap.parse_args()
    e = check(a.dir, a.min_countries, a.max_age_hours, a.min_sources_ok)
    for x in e:
        print("HEALTHCHECK FAIL:", x)
    if not e:
        print("healthcheck ok")
    raise SystemExit(1 if e else 0)
