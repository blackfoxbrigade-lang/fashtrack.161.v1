"""Replace a country's out-of-date admin-1 shapes with current ones from geoBoundaries (gbOpen), matched to the
gazetteer's provinces by name. First use: Kenya, where Natural Earth still has the 8 provinces abolished in 2013
while GeoNames (and the pipeline) use the 47 counties.

Usage: python scripts/override_boundaries.py web/geo/adm1 geo/gazetteer.json KEN [ISO3 ...]
Needs network (run by the boundary-overrides workflow), mapshaper and shapely. A country is replaced only when the
licence is open and at least 90 % of the gazetteer's provinces are matched; otherwise its file is left as it was."""
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from orient_boundaries import fix as orient  # noqa: E402

UA = {"User-Agent": "WWAM/1.1 (+https://github.com/blackfoxbrigade-lang/fashtrack.161.v1)"}
OPEN = re.compile(r"CC BY|CC0|ODbL|Open Data Commons|Public Domain|Creative Commons Attribution|OGL|Open Government", re.I)


def norm(s):
    s = "".join(c for c in unicodedata.normalize("NFKD", s or "") if not unicodedata.combining(c)).lower()
    s = re.sub(r"\b(county|district|province|region|state)\b", " ", s)
    return re.sub(r"[^a-z]", "", s)


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read()


DIRS = {"east": "oriental", "west": "occidental", "north": "nord", "south": "sud", "upper": "haut", "lower": "bas"}


def variants(name):
    """The name, and the name with English compass words in French order (East Kasai -> Kasai Oriental)."""
    n = norm(name)
    words = re.findall(r"[a-z]+", "".join(c for c in unicodedata.normalize("NFKD", name or "") if not unicodedata.combining(c)).lower())
    fr = [DIRS[w] for w in words if w in DIRS]
    rest = [w for w in words if w not in DIRS and w not in ("county", "district", "province", "region", "state")]
    return {n, "".join(rest + fr), "".join(fr + rest)} - {""}


def match(gaz_prov, shapes):
    """gazetteer id -> shape index: exact names first (with English/French compass variants), then partial names,
    then the shape that contains the province's gazetteer point. Each shape is used once."""
    names = {i: norm(s["properties"].get("shapeName")) for i, s in enumerate(shapes)}
    out, used = {}, set()
    for pid, p in gaz_prov.items():                                     # pass 1: exact
        i = next((i for i, n in names.items() if n in variants(p["n"]) and i not in used), None)
        if i is not None:
            out[pid] = i
            used.add(i)
    for pid, p in gaz_prov.items():                                     # pass 2: partial
        if pid in out:
            continue
        v = variants(p["n"])
        i = next((i for i, n in names.items() if i not in used and n and any(n in x or x in n for x in v)), None)
        if i is None and p.get("lat") is not None:                      # pass 3: containment
            from shapely.geometry import Point, shape
            pt = Point(p["lng"], p["lat"])
            i = next((j for j, s in enumerate(shapes) if j not in used and shape(s["geometry"]).contains(pt)), None)
        if i is not None:
            out[pid] = i
            used.add(i)
    return out


def main(out_dir, gaz_path, countries):
    gaz = json.load(open(gaz_path, encoding="utf-8"))["places"]
    ok = True
    for c3 in countries:
        meta = json.loads(get(f"https://www.geoboundaries.org/api/current/gbOpen/{c3}/ADM1/"))
        lic = meta.get("boundaryLicense", "")
        if not OPEN.search(lic):
            print(f"{c3}: licence '{lic}' is not clearly open; skipped")
            ok = False
            continue
        with tempfile.TemporaryDirectory() as tmp:
            raw = os.path.join(tmp, "raw.geojson")
            open(raw, "wb").write(get(meta["simplifiedGeometryGeoJSON"]))
            simp = os.path.join(tmp, "s.json")
            subprocess.run(["mapshaper", raw, "-simplify", "6%", "keep-shapes", "planar", "-o", simp, "format=geojson", "precision=0.001"], check=True)
            shapes = [f for f in json.load(open(simp))["features"] if f.get("geometry")]
        prov = {p["id"]: p for p in gaz if p.get("c") == c3 and p.get("k") != "city"}
        m = match(prov, shapes)
        if len(m) < 0.9 * len(prov):
            print(f"{c3}: only {len(m)} of {len(prov)} provinces matched; file left unchanged")
            ok = False
            continue
        feats = [{"type": "Feature", "id": pid, "properties": {"n": prov[pid]["n"], "t": meta.get("boundaryType", "ADM1"),
                                                              "src": f"geoBoundaries {meta.get('boundaryYearRepresented', '')} ({lic})"},
                  "geometry": shapes[i]["geometry"]} for pid, i in sorted(m.items())]
        for f in feats:
            orient(f["geometry"])
        doc = ({"type": "FeatureCollection", "features": feats, "source": "geoBoundaries gbOpen ADM1 (" + lic + "), " +
                      meta.get("boundarySource", ""), "updated": meta.get("buildDate", "")})
        with open(os.path.join(out_dir, f"{c3}.json"), "w", encoding="utf-8") as f:
            json.dump(doc, f, separators=(",", ":"))
        ip = os.path.join(out_dir, "index.json")
        idx = json.load(open(ip, encoding="utf-8"))
        idx.setdefault("countries", {})[c3] = len(feats)
        idx.setdefault("overrides", {})[c3] = f"geoBoundaries gbOpen ADM1, {meta.get('boundaryYearRepresented', '')}, {lic}"
        json.dump(idx, open(ip, "w", encoding="utf-8"), separators=(",", ":"))
        print(f"{c3}: {len(feats)} shapes written ({len(prov)} gazetteer provinces; source year {meta.get('boundaryYearRepresented')})")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2], sys.argv[3:]))
