"""Normalise ring winding in boundary files to the d3 / globe.gl convention: exterior rings clockwise, holes
counter-clockwise (in longitude/latitude). Mixed winding makes the globe fill "everything except" a shape.
Usage: python scripts/orient_boundaries.py web/geo/adm1"""
import json
import os
import sys


def area(r):
    return sum(r[i][0] * r[(i + 1) % len(r)][1] - r[(i + 1) % len(r)][0] * r[i][1] for i in range(len(r))) / 2


def fix_poly(rings):
    out = []
    for k, r in enumerate(rings):
        want_cw = k == 0
        out.append(r[::-1] if (area(r) < 0) != want_cw else r)
    return out


def fix(geom):
    if geom["type"] == "Polygon":
        geom["coordinates"] = fix_poly(geom["coordinates"])
    elif geom["type"] == "MultiPolygon":
        geom["coordinates"] = [fix_poly(p) for p in geom["coordinates"]]
    return geom


if __name__ == "__main__":
    d = sys.argv[1]
    n = 0
    for f in os.listdir(d):
        if f.endswith(".json") and f != "index.json":
            p = os.path.join(d, f)
            fc = json.load(open(p))
            for feat in fc["features"]:
                fix(feat["geometry"]); n += 1
            json.dump(fc, open(p, "w"), separators=(",", ":"))
    print("oriented", n, "shapes")
