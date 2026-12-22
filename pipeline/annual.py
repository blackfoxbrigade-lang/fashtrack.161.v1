"""Annual V-Dem electoral democracy series, separate from observed WWAM scores."""
import csv
import hashlib
import io
import os
from datetime import UTC, datetime

from .baseline import OWID, SLUGS
from .util import http_get, load_json, log, save_json

SLUG = SLUGS["elections"]
URL = OWID.format(SLUG)
FILE = "archive_annual.json"


def parse(raw, year):
    reader = csv.reader(io.StringIO(raw.decode("utf-8-sig")))
    header = next(reader, [])
    cols = [i for i, field in enumerate(header) if i >= 3 and "electoral democracy" in field.lower()]
    if header[:3] != ["Entity", "Code", "Year"] or len(cols) != 1:
        raise ValueError("unexpected electoral democracy columns")
    col = cols[0]
    countries = {}
    for row in reader:
        if len(row) <= col or not row[col]:
            continue
        code = "KOS" if row[1] == "OWID_KOS" else row[1]
        if len(code) != 3 or not code.isascii() or not code.isalpha() or not code.isupper():
            continue
        y, v = int(row[2]), float(row[col])
        if not 0 <= v <= 1 or not 1 <= y <= year:
            raise ValueError("invalid year or electoral democracy index")
        series = countries.setdefault(code, {})
        if str(y) in series and series[str(y)] != v:
            raise ValueError("conflicting country-year observations")
        series[str(y)] = v
    return {"countries": countries, "column": header[col], "sha256": hashlib.sha256(raw).hexdigest(),
            "source": "V-Dem via Our World in Data", "url": URL}


def publish(state, out, now, generated, live):
    cache = os.path.join(state, FILE)
    old = load_json(cache, {})
    result = old
    if live and now - old.get("fetched", 0) >= 14 * 86400:
        try:
            data = parse(http_get(URL, timeout=20, retries=0, binary=True), datetime.fromtimestamp(now, UTC).year)
            rows = data["countries"]
            if len(rows) < 150 or max(map(len, rows.values())) < 75:
                raise ValueError("insufficient historical coverage")
            if any(set(values) - rows.get(code, {}).keys() for code, values in old.get("countries", {}).items()):
                raise ValueError("source revision removes historical years; review required")
            data["fetched"] = int(now)
            save_json(cache, data)
            result = data
        except Exception as exc:  # optional history cannot interrupt collection
            log("Annual history unavailable, retaining previous edition:", exc)
    if result:
        save_json(os.path.join(out, FILE), {**result, "generated": generated})
