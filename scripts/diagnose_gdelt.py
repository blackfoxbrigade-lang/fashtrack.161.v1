"""Download one recent GDELT GKG slice and report how the classifier handles it (diagnostic only)."""
import collections
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import classify, geo, sources
from pipeline.countries import find_countries
from pipeline.util import http_get

now = int(time.time())
last = http_get(sources.GKG_LAST)
url = next(l.split()[-1] for l in last.splitlines() if l.endswith(".gkg.csv.zip"))
data = http_get(url, binary=True, timeout=90)
rows = list(sources._gkg_rows(data))
web = [r for r in rows if r[2] == "1"]
titled = sum(1 for r in web if sources.TITLE_RE.search(r[26]))
items = sources.parse_gkg(data, now, limit=100000)
gaz = geo.load(["state/gazetteer.json", "config/gazetteer_seed.json"])
why = collections.Counter(); kept = []; rej = collections.defaultdict(list)
for it in items:
    t = it["title"]
    if classify.NEG.search(t): why["negative filter"] += 1; rej["neg"].append(t); continue
    codes = find_countries(t) or gaz.infer(t)
    if not codes: why["no country in title"] += 1; rej["nocountry"].append(t); continue
    if len(codes) > 3: why["too many countries"] += 1; continue
    ev = classify.classify(it, allow_weak=True, gaz=gaz)
    if not ev: why["no rule matched"] += 1; rej["norule"].append(t); continue
    why["kept:" + ev["type"]] += 1; kept.append((ev["type"], ev["iso3"], t))
print(f"rows={len(rows)} web={len(web)} with_title={titled} prefiltered={len(items)}")
for k, v in why.most_common(): print(f"  {k}: {v}")
print("\n-- sample kept"); [print("  ", x) for x in kept[:25]]
for k in ("nocountry", "norule", "neg"):
    print(f"\n-- sample rejected ({k})"); [print("   ", t) for t in rej[k][:25]]
