"""Slow-moving baseline from V-Dem expert-coded indices (open data, CC BY-SA), via Our World in Data CSVs.
Index 0..1 (1 = most democratic) is converted to risk 0..100 = 100 * (1 - index)."""
import csv
import io

from .util import http_get, log

OWID = "https://ourworldindata.org/grapher/{}.csv?v=1&csvType=full&useColumnShortNames=false"
# violence uses the V-Dem physical integrity index (freedom from political killings and torture).
# Proxy mapping from V-Dem indices to monitor indicators (documented in the README).
SLUGS = {
    "violence": "physical-integrity-rights-index-vdem",
    "elections": "electoral-democracy-index",
    "press": "freedom-of-expression-index",
    "courts": "liberal-political-institutions-index",
    "minorities": "liberal-democracy-index",
}


def parse_csv(text):
    """Return {iso3: (year, value)} using the latest year per country.
    The value column is found by header name, so extra columns OWID adds (e.g. 'World region') are ignored."""
    best, col = {}, None
    for row in csv.reader(io.StringIO(text)):
        if col is None:
            if len(row) >= 4 and row[0] == "Entity" and row[2] == "Year":
                col = next((i for i in range(3, len(row)) if "region" not in row[i].lower() and "annotation" not in row[i].lower()), 3)
            continue
        if len(row) <= col:
            continue
        code = row[1]
        if code == "OWID_KOS":
            code = "KOS"
        if len(code) != 3 or not code.isalpha():
            continue
        try:
            yr, val = int(row[2]), float(row[col])
        except ValueError:
            continue
        if not 0 <= val <= 1:
            continue
        if code not in best or yr > best[code][0]:
            best[code] = (yr, val)
    return best


def fetch_baseline():
    out, year, ok = {}, 0, {}
    for ind, slug in SLUGS.items():
        try:
            part = parse_csv(http_get(OWID.format(slug), timeout=60, retries=1))
            for code, (yr, val) in part.items():
                out.setdefault(code, {})[ind] = round(100 * (1 - val), 1)
                year = max(year, yr)
            ok[ind] = len(part)
            log("baseline", ind, slug, len(part), "countries")
        except Exception as e:
            log("baseline failed:", slug, e)
            ok[ind] = 0
    return {"data": out, "year": year, "fetched": 0, "ok": ok}
