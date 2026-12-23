"""Independent historical editions. Never feed these records into risk scores."""
import csv
import hashlib
import io
import os
from datetime import date

from .countries import NAMES
from .util import http_get, load_json, log, save_json

SOURCES = {
    "parties": "https://www.parlgov.org/data/parlgov-development_csv-utf-8/view_election.csv",
    "coups": "https://jonathanmpowell.com/wp-content/uploads/2026/08/pt_20260829.csv",
}


def parse(key, raw):
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252")
    reader = csv.DictReader(io.StringIO(text), delimiter="\t" if "\t" in text.splitlines()[0] else ",")
    reader.fieldnames = [s.strip().lower() for s in reader.fieldnames]
    log(key, "source columns", reader.fieldnames)
    names = {v.casefold(): k for k, v in NAMES.items()}
    names.update({"burma": "MMR", "turkey": "TUR", "ivory coast": "CIV", "zaire": "COD", "upper volta": "BFA"})
    rows = []
    for i, r in enumerate(reader, 1):
        if key == "parties":
            code = r["country_name_short"]
            when = date.fromisoformat(r["election_date"]).isoformat()
            share = r["vote_share"]
            if share and not 0 <= float(share) <= 100:
                raise ValueError("invalid vote share")
            rows.append([code, when, r["party_id"], r["party_name"], r["party_name_short"], r["party_name_english"],
                         r["election_type"], r["election_id"], share, r["seats"], r["seats_total"]])
        else:
            country = r["country"].strip()
            if not country:
                raise ValueError("missing country")
            year = int(r["year"])
            month, day = (int(r[k]) if r[k].isdigit() else 0 for k in ("month", "day"))
            when = str(year)
            if 1 <= month <= 12:
                when += f"-{month:02}"
                if 1 <= day <= 31:
                    when = date(year, month, day).isoformat()
            rows.append([names.get(country.casefold(), ""), when, country, i, r.get("coup", "")])
    if key == "coups" and len(rows) > 300 and sum(bool(row[0]) for row in rows) < len(rows) * .7:
        raise ValueError("insufficient country matches")
    return rows


def publish(state, out, now, generated, live):
    for key, url in SOURCES.items():
        name = f"archive_{key}.json"
        path = os.path.join(state, name)
        edition = load_json(path, {})
        failed = False
        if live and now - edition.get("fetched", 0) >= 14 * 86400:
            try:
                raw = http_get(url, timeout=35, retries=1, binary=True)
                rows = parse(key, raw)
                if len(rows) < max(len(edition.get("rows", [])), 5000 if key == "parties" else 300):
                    raise ValueError("reduced archive coverage")
                data = {"rows": rows, "url": url, "fetched": int(now), "sha256": hashlib.sha256(raw).hexdigest()}
                save_json(path, data)
                edition = data
            except Exception as exc:
                failed = True
                log("Historical import failed", key, exc)
        if edition:
            log("Historical edition", key, len(edition["rows"]), "rows")
            save_json(os.path.join(out, name), {**edition, "generated": generated, "retained": failed})
