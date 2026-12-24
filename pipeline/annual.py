"""Annual V-Dem indicator series, separate from observed WWAM scores."""
import csv
import hashlib
import io
import math
import os
from datetime import UTC, datetime

from .baseline import OWID
from .baseline import SLUGS as BASE_SLUGS
from .util import http_get, load_json, log, save_json

# Keep research-only series out of baseline scoring.
SLUGS = {
    **BASE_SLUGS,
    "liberties": "political-civil-liberties-index",
    "registered": "voter-turnout-of-registered-voters",
    "votingage": "voter-turnout-of-voting-age-population",
    "regime": "political-regime",
    "judicial": "judicial-constraints-on-the-executive-index",
    "legislative": "legislative-constraints-on-the-executive-index",
    "rulelaw": "rule-of-law-index",
    "civic": "civil-society-participation-index",
    "participation": "participatory-democracy-index",
    "deliberation": "deliberative-democracy-index-vdem",
    "equality": "egalitarian-democracy-index-vdem",
    "association": "freedom-of-association-index",
    "fairness": "free-and-fair-elections-index",
}
SLUG = SLUGS["elections"]
URL = OWID.format(SLUG)
FILE = "archive_annual.json"


TURNOUT = {"registered", "votingage"}
EXTRA = {
    "liberties": ("liberties", ("political civil liberties", "political liberties", "v2x_clpol")),
    "registered": ("registered", ("turnout", "v2eltrnout")),
    "votingage": ("votingage", ("turnout", "v2elvaptrn")),
    "regime": ("regime", ("regime", "democracy")),
    "judicial": ("judicial", ("judicial checks", "judicial constraints")),
    "legislative": ("legislative", ("legislative checks", "legislative constraints")),
    "rulelaw": ("rulelaw", ("rule of law",)),
    "civic": ("civic", ("civil society participation",)),
    "participation": ("participation", ("participatory democracy",)),
    "deliberation": ("deliberation", ("deliberative democracy",)),
    "equality": ("equality", ("egalitarian democracy",)),
    "association": ("association", ("freedom of association",)),
    "fairness": ("fairness", ("free and fair election", "clean election")),
    "expression": ("press", ("expression",)),
    "liberal": ("minorities", ("liberal democracy",)),
    "integrity": ("violence", ("physical integrity", "physical violence")),
    "institutions": ("courts", ("liberal component", "liberal political", "liberal institutions")),
}


def parse(raw, year, key=None):
    slug, labels = EXTRA[key] if key else ("elections", ("electoral democracy",))
    categories = ("closed autocracy", "electoral autocracy", "electoral democracy", "liberal democracy")
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig")))
    header = next(reader, [])
    cols = [i for i, field in enumerate(header) if i >= 3
            and not any(k in field.lower() for k in ("annotation", "region", "bound"))
            and any(label in field.lower() for label in labels)]
    if header[:3] != ["Entity", "Code", "Year"] or len(cols) != 1:
        raise ValueError(f"unexpected {slug} columns {header[:8]}")
    col = cols[0]
    countries = {}
    for row in reader:
        if len(row) <= col or not row[col]:
            continue
        code = "KOS" if row[1] == "OWID_KOS" else row[1]
        if len(code) != 3 or not code.isascii() or not code.isalpha() or not code.isupper():
            continue
        y = int(row[2])
        raw_value = row[col].strip().lower()
        if key == "regime":
            v = categories.index(raw_value) if raw_value in categories else float(raw_value)
            if v not in range(4):
                raise ValueError("unknown regime category")
            v = int(v)
        else:
            v = float(raw_value)
        if key in TURNOUT:
            # Keep reported percentages over 100 visible for review.
            if not math.isfinite(v) or v < 0:
                raise ValueError("invalid turnout")
        if (key not in TURNOUT and key != "regime" and not 0 <= v <= 1) or not 1 <= y <= year:
            raise ValueError("invalid year or index")
        series = countries.setdefault(code, {})
        if str(y) in series and series[str(y)] != v:
            raise ValueError("conflicting country-year observations")
        series[str(y)] = v
    return {"countries": countries, "column": header[col], "sha256": hashlib.sha256(raw).hexdigest(),
            "source": "V-Dem via Our World in Data", "url": OWID.format(SLUGS[slug])}


def revision(previous, current):
    before = previous.get("countries", {})
    added = changed = 0
    for code, series in current["countries"].items():
        old = before.get(code, {})
        for year, value in series.items():
            if year not in old:
                added += 1
            elif old[year] != value:
                changed += 1
    return {"previous_sha256": previous.get("sha256"), "added": added, "changed": changed}


def publish(state, out, now, generated, live, key=None):
    filename = f"archive_{key}.json" if key else FILE
    url = OWID.format(SLUGS[EXTRA[key][0]]) if key else URL
    cache = os.path.join(state, filename)
    old = load_json(cache, {})
    result = old
    retained = False
    if live and now - old.get("fetched", 0) >= 14 * 86400:
        try:
            data = parse(http_get(url, timeout=20, retries=0, binary=True), datetime.fromtimestamp(now, UTC).year, key)
            rows = data["countries"]
            if key == "regime" and {v for series in rows.values() for v in series.values()} != set(range(4)):
                raise ValueError("incomplete regime classification")
            if key in TURNOUT:
                values = [v for series in rows.values() for v in series.values()]
                if len(values) < 1000 or sum(1 < v <= 100 for v in values) < len(values) * .8:
                    raise ValueError("unexpected turnout units or coverage")
            if len(rows) < 150 or max(map(len, rows.values())) < (20 if key in TURNOUT else 75):
                raise ValueError("insufficient historical coverage")
            if any(set(values) - rows.get(code, {}).keys() for code, values in old.get("countries", {}).items()):
                raise ValueError("source revision removes historical years; review required")
            data["revision"] = revision(old, data)
            data["fetched"] = int(now)
            save_json(cache, data)
            result = data
        except Exception as exc:  # optional history cannot interrupt collection
            retained = True
            log("Annual history unavailable, retaining previous edition:", filename, exc)
    if result:
        log("Annual edition", filename, len(result["countries"]), "countries",
            sum(len(series) for series in result["countries"].values()), "observations")
        save_json(os.path.join(out, filename), {**result, "generated": generated, "refresh_failed": retained})
