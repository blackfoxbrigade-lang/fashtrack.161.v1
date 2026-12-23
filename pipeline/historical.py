"""Independent historical editions. Never feed these records into risk scores."""
import csv
import hashlib
import io
import json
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


def digest(rows):
    return hashlib.sha256(json.dumps(rows, separators=(",", ":")).encode()).hexdigest()


def checked(path, key, legacy=False):
    try:
        data = load_json(path, {})
        rows = data["rows"]
        width = 11 if key == "parties" else 5
        if (data["url"] != SOURCES[key] or not isinstance(data["fetched"], int)
                or not isinstance(rows, list) or len(rows) < (5000 if width == 11 else 300)
                or any(not isinstance(row, list) or len(row) != width for row in rows)):
            return {}
        value = digest(rows)
        if data.get("rows_hash", value if legacy else None) != value:
            return {}
        return {**data, "rows_hash": value}
    except (ValueError, KeyError, TypeError, OSError):
        return {}


def changes(previous, current):
    def index(rows):
        return {(r[0], r[7], r[2]) for r in rows}

    before, after = index(previous), index(current)
    if before - after or any(not all(key) for key in after):
        raise ValueError("Party or election identifier missing. Check source revisions.")
    cutoff = max((r[1] for r in previous), default="")
    additions = {r[1] for r in current if (r[0], r[7], r[2]) not in before and r[1] <= cutoff}
    return {"new_keys": len(after - before), "backfill_dates": sorted(additions)}


def publish(state, out, now, generated, live):
    for key, url in SOURCES.items():
        name = f"archive_{key}.json"
        path = os.path.join(state, name)
        backup = os.path.join(state, "backup_" + name)
        spare = checked(backup, key)
        edition = checked(path, key, legacy=not spare)
        failed = False
        if not edition and spare:
            log("Recovered historical archive", key)
            edition = spare
            failed = True
            save_json(path, edition)
        elif edition and not spare:
            save_json(backup, edition)
            save_json(path, edition)
        if live and now - edition.get("fetched", 0) >= 14 * 86400:
            try:
                raw = http_get(url, timeout=35, retries=1, binary=True)
                rows = parse(key, raw)
                if len(rows) < max(len(edition.get("rows", [])), 5000 if key == "parties" else 300):
                    raise ValueError("reduced archive coverage")
                data = {"rows": rows, "url": url, "fetched": int(now), "sha256": hashlib.sha256(raw).hexdigest()}
                if key == "parties":
                    data["changes"] = changes(edition.get("rows", []), rows)
                data["rows_hash"] = digest(rows)
                save_json(backup, edition or data)
                save_json(path, data)
                failed = False
                edition = data
            except Exception as exc:
                failed = True
                log("Historical import failed", key, exc)
        if edition:
            log("Historical edition", key, len(edition["rows"]), "rows")
            save_json(os.path.join(out, name), {**edition, "generated": generated, "retained": failed})
