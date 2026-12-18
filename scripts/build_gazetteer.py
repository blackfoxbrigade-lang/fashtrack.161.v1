"""Downloads GeoNames (CC BY 4.0, https://www.geonames.org) and writes the full province/city gazetteer.
Usage: python scripts/build_gazetteer.py --out state/gazetteer.json [--min-pop 100000]
Needs network access; run in CI (see the workflow). If it fails the pipeline falls back to config/gazetteer_seed.json."""
import argparse
import io
import json
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import geo
from pipeline.countries import ISO3
from pipeline.util import http_get, log

BASE = "https://download.geonames.org/export/dump/"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="state/gazetteer.json")
    ap.add_argument("--min-pop", type=int, default=100000)
    a = ap.parse_args()
    try:
        z = zipfile.ZipFile(io.BytesIO(http_get(BASE + "cities15000.zip", binary=True, timeout=120)))
        cities = z.read("cities15000.txt").decode("utf-8")
        country = http_get(BASE + "countryInfo.txt", timeout=60)
        admin1 = http_get(BASE + "admin1CodesASCII.txt", timeout=60)
    except Exception as e:
        log("gazetteer download failed:", e)
        return 1
    places = geo.build_from_geonames(cities, country, admin1, a.min_pop, ISO3)
    if len(places) < 500:
        log("suspiciously small gazetteer:", len(places), "- not writing")
        return 1
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump({"v": 1, "source": "GeoNames (CC BY 4.0)", "places": places}, f, ensure_ascii=False, separators=(",", ":"))
    log("gazetteer written:", len(places), "places")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
