"""Per-country place lists for the map (every gazetteer province and city), so any place can be opened and
labelled even before it has reports. Usage: python scripts/export_places.py geo/gazetteer.json web/geo/places"""
import json
import os
import sys

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
by = {}
for p in json.load(open(src))["places"]:
    by.setdefault(p["c"], []).append([p["id"], "c" if p["k"] == "city" else "p", p["n"], p["lat"], p["lng"], p.get("p", 0), p.get("a") or ""])
for f in os.listdir(out):
    if f.endswith(".json") and f != "_index.json":
        os.remove(os.path.join(out, f))
for c, rows in by.items():
    rows.sort(key=lambda r: -r[5])
    json.dump({"cols": ["id", "kind", "name", "lat", "lng", "pop", "parent"], "rows": rows}, open(os.path.join(out, c + ".json"), "w"), separators=(",", ":"))
# small global index for search: every province and every city of 100,000+
idx = [[r[0], r[1], r[2], c, r[5]] for c, rows in by.items() for r in rows if r[1] == "p" or r[5] >= 100000]
idx.sort(key=lambda r: -r[4])
json.dump({"cols": ["id", "kind", "name", "iso3", "pop"], "rows": idx}, open(os.path.join(out, "_index.json"), "w"), separators=(",", ":"))
print(len(by), "countries,", sum(len(v) for v in by.values()), "places")
