"""Probe candidate RSS feeds and dump real headlines for evaluation. Diagnostic only.
Usage: python scripts/probe_feeds.py candidates.json out_dir"""
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import sources
from pipeline.util import http_get

cands, out = json.load(open(sys.argv[1])), sys.argv[2]
os.makedirs(out, exist_ok=True)
now = int(time.time())


def probe(f):
    t0 = time.time()
    try:
        items = sources.parse_feed(http_get(f["url"], timeout=25, retries=1))
        fresh = [x for x in items if x["ts"] and x["ts"] >= now - 3 * 86400]
        return {**f, "ok": True, "items": len(items), "fresh3d": len(fresh), "secs": round(time.time() - t0, 1),
                "titles": [x["title"] for x in items[:60]]}
    except Exception as e:
        return {**f, "ok": False, "error": str(e)[:150], "secs": round(time.time() - t0, 1)}


with ThreadPoolExecutor(12) as ex:
    res = list(ex.map(probe, cands))
for r in sorted(res, key=lambda r: (-r["ok"], -r.get("fresh3d", 0))):
    print(f'{"OK " if r["ok"] else "BAD"} {r["name"][:34]:34} items={r.get("items","-"):>3} fresh3d={r.get("fresh3d","-"):>3} {r["secs"]}s {r.get("error","")}')
json.dump(res, open(os.path.join(out, "feeds.json"), "w"), indent=1)
# real GDELT headlines from the last ~3 hours (prefiltered), for labelling
gk, _ = sources.fetch_gdelt_files({"gkg_slices": 12, "gkg_step_minutes": 15}, now)
json.dump([x["title"] for x in gk], open(os.path.join(out, "gdelt_titles.json"), "w"), indent=0)
print("gdelt titles:", len(gk))
# older slices (default 30-33 h ago) give headlines that were not used for tuning: a blind evaluation pool
off = int(os.environ.get("BLIND_OFFSET_HOURS", "30"))
from datetime import UTC, datetime, timedelta

t0 = datetime.now(UTC).replace(second=0, microsecond=0) - timedelta(hours=off)
t0 = t0.replace(minute=t0.minute - t0.minute % 15)
old = []
for k in range(12):
    t = t0 - timedelta(minutes=15 * k)
    try:
        data = http_get(sources.GKG_URL.format(t.strftime("%Y%m%d%H%M%S")), timeout=90, retries=1, binary=True)
        old += sources.parse_gkg(data, now, limit=1500)
    except Exception as e:
        print("old slice failed", t, e)
json.dump([x["title"] for x in old], open(os.path.join(out, "gdelt_blind_titles.json"), "w"), indent=0)
print("blind pool titles:", len(old))
