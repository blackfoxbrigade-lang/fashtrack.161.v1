"""External comparison: how WWAM's country scores rank against Freedom House's Freedom in the World scores.

A validity check, never an input: nothing here changes any score. Freedom House's political rights (0-40) and civil
liberties (0-60) scores are read from Our World in Data's copies once a week, used in memory for the comparison, and
not stored or republished; only the comparison statistics are published (rank correlations with approximate 95%
intervals, the number of countries compared, and the countries where the two rank most differently, without Freedom
House's values). The WWAM structural baseline comes from V-Dem, so agreement mostly reflects V-Dem and Freedom House
agreeing; the event adjustment is compared separately.

RSF's World Press Freedom Index is not compared: the copy on Our World in Data ends in 2021, before RSF changed its
method in 2022, and RSF's own files were not checked for reuse terms."""
import csv
import io
import math

from .util import http_get, log

OWID = "https://ourworldindata.org/grapher/{}.csv?v=1&csvType=full&useColumnShortNames=false"
FH = {"political_rights": ("political-rights-score-fh", 40), "civil_liberties": ("civil-liberties-score-fh", 60)}
EVERY_DAYS = 7


def parse_latest(text, hi):
    """{iso3: (year, value)} using each country's latest year; values outside 0..hi and non-country codes are ignored."""
    best, col = {}, None
    for row in csv.reader(io.StringIO(text)):
        if col is None:
            if len(row) >= 4 and row[0] == "Entity" and row[2] == "Year":
                col = next((i for i in range(3, len(row)) if "region" not in row[i].lower() and "annotation" not in row[i].lower()), 3)
            continue
        if len(row) <= col:
            continue
        code = "KOS" if row[1] == "OWID_KOS" else row[1]
        if len(code) != 3 or not code.isalpha():
            continue
        try:
            yr, val = int(row[2]), float(row[col])
        except ValueError:
            continue
        if 0 <= val <= hi and (code not in best or yr > best[code][0]):
            best[code] = (yr, val)
    return best


def ranks(vals):
    """Average ranks (1 = smallest), ties sharing the mean rank."""
    order = sorted(range(len(vals)), key=lambda i: vals[i])
    r = [0.0] * len(vals)
    i = 0
    while i < len(order):
        k = i
        while k + 1 < len(order) and vals[order[k + 1]] == vals[order[i]]:
            k += 1
        for m in range(i, k + 1):
            r[order[m]] = (i + k) / 2 + 1
        i = k + 1
    return r


def spearman(x, y):
    """Spearman's rank correlation with an approximate 95% interval (Fisher z, SE 1.06 / sqrt(n - 3))."""
    n = len(x)
    if n < 10:
        return None
    rx, ry = ranks(x), ranks(y)
    mx, my = sum(rx) / n, sum(ry) / n
    sxy = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    sxx, syy = sum((a - mx) ** 2 for a in rx), sum((b - my) ** 2 for b in ry)
    if not sxx or not syy:
        return None
    rho = sxy / math.sqrt(sxx * syy)
    z, se = math.atanh(max(-0.999999, min(0.999999, rho))), 1.06 / math.sqrt(n - 3)
    return {"rho": round(rho, 3), "ci95": [round(math.tanh(z - 1.96 * se), 3), round(math.tanh(z + 1.96 * se), 3)], "n": n}


def compare(scores, fh, names=None, top=10):
    """Rank agreement between WWAM (risk, higher = worse) and Freedom House (100 - total score, so higher = less free)."""
    both = sorted(c for c in scores if c in fh and scores[c].get("has_baseline", True))
    if len(both) < 10:
        return None
    unfree = [100 - fh[c] for c in both]
    out = {"countries_compared": len(both),
           "overall_score": spearman([scores[c]["score"] for c in both], unfree),
           "structural_baseline": spearman([scores[c]["baseline"] for c in both], unfree),
           "event_adjustment": spearman([scores[c]["adjustment"] for c in both], unfree)}
    n = len(both)
    rw, rf = ranks([scores[c]["score"] for c in both]), ranks(unfree)
    gaps = sorted(((rw[i] - rf[i]) / n * 100, c) for i, c in enumerate(both))
    pick = sorted(gaps, key=lambda g: -abs(g[0]))[:top]
    out["largest_rank_differences"] = [
        {"iso3": c, "name": (names or {}).get(c, scores[c].get("name", c)), "wwam_score": scores[c]["score"], "percentile_gap": round(g, 1),
         "direction": "WWAM ranks it as higher risk than Freedom House does" if g > 0 else "WWAM ranks it as lower risk than Freedom House does"}
        for g, c in pick]
    return out


def fetch_fh():
    """Freedom House totals (political rights + civil liberties, 0-100) by country for the latest common year."""
    parts = {k: parse_latest(http_get(OWID.format(slug), timeout=60, retries=1), hi) for k, (slug, hi) in FH.items()}
    pr, cl = parts["political_rights"], parts["civil_liberties"]
    out, years = {}, set()
    for c in pr.keys() & cl.keys():
        if pr[c][0] == cl[c][0]:
            out[c] = pr[c][1] + cl[c][1]
            years.add(pr[c][0])
    return out, max(years) if years else None


def run(scores, now, previous, generated):
    """Recompute at most once every EVERY_DAYS; otherwise keep the previous result. Returns the published record."""
    if previous and now - previous.get("computed_ts", 0) < EVERY_DAYS * 86400:
        return previous
    try:
        fh, year = fetch_fh()
    except Exception as e:
        log("external comparison: Freedom House data unavailable:", e)
        return previous
    res = compare(scores, fh)
    if not res:
        log("external comparison: too few countries in common")
        return previous
    log("external comparison: rho overall", res["overall_score"]["rho"], "baseline", res["structural_baseline"]["rho"], "n", res["countries_compared"])
    return {"computed": generated, "computed_ts": now, "reference": f"Freedom House, Freedom in the World (scores for {year}), via Our World in Data",
            "reference_url": "https://freedomhouse.org/report/freedom-world", "reference_year": year, **res,
            "note": "A validity check, never an input. Rank correlation (Spearman) between WWAM's risk scores and Freedom House's "
                    "political rights plus civil liberties scores (inverted so that higher means less free). WWAM's baseline comes "
                    "from V-Dem, so agreement mostly shows V-Dem and Freedom House agreeing; the event adjustment measures recent "
                    "actions and is not expected to track yearly expert scores closely. Freedom House's values are not republished."}
