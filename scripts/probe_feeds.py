"""Probe candidate RSS feeds and dump real headlines for evaluation. Diagnostic only.
Usage: python scripts/probe_feeds.py candidates.json out_dir"""
import json, os, sys, time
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
