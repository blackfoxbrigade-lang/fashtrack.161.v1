"""Write web/geo/regions.json: each country's UN M49 region and sub-region.

Source: the UN Statistics Division's M49 standard, as tabulated with ISO 3166 codes in
lukes/ISO-3166-Countries-with-Regional-Codes (CC BY-SA 4.0). Regions are used only to group and filter; they are never
part of a score.

Usage: python scripts/build_regions.py [path-or-url-of-all.csv]
"""
import csv
import io
import json
import os
import sys
import urllib.request

URL = "https://raw.githubusercontent.com/lukes/ISO-3166-Countries-with-Regional-Codes/master/all/all.csv"
OUT = os.path.join(os.path.dirname(__file__), "..", "web", "geo", "regions.json")
# M49 lists neither of these; each is placed with its geographic neighbours and the placement is stated in the file.
EXTRA = {"TWN": ["Asia", "Eastern Asia"], "KOS": ["Europe", "Southern Europe"]}
NOTES = {"TWN": "Not listed separately in M49; placed in Eastern Asia geographically.",
         "KOS": "Not in ISO 3166 or M49 (WWAM uses KOS, as Our World in Data does); placed in Southern Europe geographically."}


def build(text):
    out = {}
    for r in csv.DictReader(io.StringIO(text)):
        code, reg, sub = r["alpha-3"], r["region"], r["sub-region"]
        if len(code) == 3 and reg and sub:
            out[code] = [reg, sub]
    for code, v in EXTRA.items():
        out.setdefault(code, v)
    if len(out) < 240 or len({v[0] for v in out.values()}) != 5:
        raise SystemExit(f"unexpected table: {len(out)} countries, regions {sorted({v[0] for v in out.values()})}")
    return {"source": "UN M49 regions and sub-regions (UN Statistics Division), via lukes/ISO-3166-Countries-with-Regional-Codes",
            "source_url": "https://unstats.un.org/unsd/methodology/m49/", "licence": "CC BY-SA 4.0 (the tabulation)",
            "notes": NOTES, "regions": sorted({v[0] for v in out.values()}), "countries": dict(sorted(out.items()))}


def main(src=URL):
    if src.startswith("http"):
        text = urllib.request.urlopen(urllib.request.Request(src, headers={"User-Agent": "WWAM"}), timeout=60).read().decode("utf-8")
    else:
        text = open(src, encoding="utf-8").read()
    d = build(text)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, separators=(",", ":"))
    print(f"wrote {OUT}: {len(d['countries'])} countries in {len(d['regions'])} regions")


if __name__ == "__main__":
    main(*sys.argv[1:2])
