"""Build per-country state/province boundary files for the zoomed-in map.

Source: Natural Earth 10m admin-1 states and provinces (public domain), dissolved by GeoNames admin-1 code so
each shape matches one gazetteer province ("a:ISO3.CODE"), simplified with mapshaper, one file per country.
Where Natural Earth and GeoNames divide a country at different levels (e.g. Spain, Italy, the UK), shapes whose
code is not a gazetteer province are merged into the gazetteer province that most of the cities inside them belong
to (or the nearest city's province), so every shape on the map is a province the pipeline knows.
Usage: python scripts/build_boundaries.py ne_admin1.geojson web/geo/adm1 [gazetteer.json [admin1CodesASCII.txt]]
Needs: mapshaper (npm i -g mapshaper), pycountry, shapely. Output is committed; rebuild when boundaries change."""
import json
import os
import subprocess
import sys
import tempfile

import pycountry

SPECIAL = {"XK": "XKX"}
src, out = sys.argv[1], sys.argv[2]
gaz = json.load(open(sys.argv[3]))["places"] if len(sys.argv) > 3 else []
ADMIN1 = {}     # every GeoNames admin-1 unit, whether or not it has a large city: id -> name
if len(sys.argv) > 4:
    for line in open(sys.argv[4], encoding="utf-8"):
        f = line.rstrip("\n").split("\t")
        if len(f) >= 2 and "." in f[0]:
            a2, code = f[0].split(".", 1)
            c3 = SPECIAL.get(a2) or (pycountry.countries.get(alpha_2=a2).alpha_3 if pycountry.countries.get(alpha_2=a2) else None)
            if c3:
                ADMIN1[f"a:{c3}.{code}"] = f[1]
os.makedirs(out, exist_ok=True)


def iso3(a2):
    if a2 in SPECIAL:
        return SPECIAL[a2]
    c = pycountry.countries.get(alpha_2=a2)
    return c.alpha_3 if c else None


with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(["mapshaper", src, "-filter", "gn_a1_code != null && gn_a1_code != ''",
                    "-dissolve2", "gn_a1_code", "copy-fields=name,type_en", "-simplify", "6%", "keep-shapes", "planar",
                    "-filter-slivers", "-o", os.path.join(tmp, "all.json"), "format=geojson", "precision=0.001"], check=True)
    feats = json.load(open(os.path.join(tmp, "all.json")))["features"]

by = {}
for f in feats:
    p = f["properties"]
    a2, _, code = p["gn_a1_code"].partition(".")
    c3 = iso3(a2)
    if not c3 or not code:
        continue
    if not f.get("geometry"):
        continue          # shape vanished in simplification (tiny islands)
    by.setdefault(c3, []).append({"type": "Feature", "id": f"a:{c3}.{code}",
                                  "properties": {"n": p.get("name") or code, "t": p.get("type_en") or ""},
                                  "geometry": f["geometry"]})
# ---- reconcile with the gazetteer's provinces
if gaz:
    from shapely.geometry import Point, mapping, shape
    from shapely.ops import unary_union
    from shapely.strtree import STRtree
    gprov = {p["id"]: p for p in gaz if p["k"] == "province"}
    for pid, nm in ADMIN1.items():
        gprov.setdefault(pid, {"id": pid, "n": nm})
    cities = {}
    for p in gaz:
        if p["k"] == "city" and p.get("a"):
            cities.setdefault(p["c"], []).append(p)
    remapped = 0
    for c3, fs in list(by.items()):
        if not cities.get(c3):
            continue
        bad = [f for f in fs if f["id"] not in gprov]
        if not bad:
            continue
        pts = cities[c3]
        geoms = [shape(f["geometry"]).buffer(0) for f in bad]
        tree = STRtree([Point(p["lng"], p["lat"]) for p in pts])
        groups = {}
        for _f, gm in zip(bad, geoms):
            inside = [pts[i] for i in tree.query(gm, predicate="contains")] if not gm.is_empty else []
            if inside:
                votes = {}
                for p in inside:
                    votes[p["a"]] = votes.get(p["a"], 0) + p["p"]
                pid = max(votes, key=votes.get)
            else:
                c = gm.representative_point() if not gm.is_empty else None
                pid = min(pts, key=lambda p: (p["lng"] - c.x) ** 2 + (p["lat"] - c.y) ** 2)["a"] if c else None
            if pid:
                groups.setdefault(pid, []).append(gm)
        keep = [f for f in fs if f["id"] in gprov]
        have = {f["id"]: f for f in keep}
        for pid, gms in groups.items():
            merged = unary_union(gms + ([shape(have[pid]["geometry"])] if pid in have else [])).simplify(0.01, preserve_topology=True)
            feat = {"type": "Feature", "id": pid, "properties": {"n": ADMIN1.get(pid) or gprov[pid]["n"], "t": "Region"},
                    "geometry": json.loads(json.dumps(mapping(merged)), parse_float=lambda x: round(float(x), 3))}
            have[pid] = feat
        by[c3] = list(have.values())
        remapped += 1
    print("reconciled", remapped, "countries with the gazetteer")

for fs in by.values():
    for f in fs:
        if f["id"] in ADMIN1:
            f["properties"]["n"] = ADMIN1[f["id"]]
for f in os.listdir(out):
    if f.endswith(".json"):
        os.remove(os.path.join(out, f))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from orient_boundaries import fix as _orient  # d3/globe.gl winding: exteriors clockwise

for fs in by.values():
    for f in fs:
        _orient(f["geometry"])
for c3, fs in by.items():
    json.dump({"type": "FeatureCollection", "features": fs}, open(os.path.join(out, c3 + ".json"), "w"), separators=(",", ":"))
json.dump({"source": "Natural Earth 10m admin-1 (public domain), dissolved by GeoNames admin-1 code",
           "countries": {c: len(v) for c, v in sorted(by.items())}}, open(os.path.join(out, "index.json"), "w"))
print(len(by), "countries,", sum(len(v) for v in by.values()), "provinces")
