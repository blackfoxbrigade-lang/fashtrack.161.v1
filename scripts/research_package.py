"""Research package: the whole published release as one ZIP (dist/data/wwam-release.zip), for citation and offline
analysis. Contains every dataset listed in data/release.json (with the manifest itself), the daily score and briefing
archives, the JSON Schemas, and a README with the release id, licence, citation and SHA-256 of every file. Headlines
and links only, as published; nothing is added that the site does not already publish.

Usage: python scripts/research_package.py dist      (called by build_site.py when dist/data/release.json exists)
"""
import hashlib
import json
import os
import sys
import zipfile
from datetime import UTC, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = "wwam-release.zip"


def files_for(dist):
    data = os.path.join(dist, "data")
    with open(os.path.join(data, "release.json"), encoding="utf-8") as f:
        rel = json.load(f)
    out = ["data/release.json"] + sorted(k for k in rel.get("datasets", {}) if os.path.exists(os.path.join(dist, k)))
    for sub in ("archive", os.path.join("archive", "briefings")):
        d = os.path.join(data, sub)
        if os.path.isdir(d):
            out += sorted(f"data/{sub.replace(os.sep, '/')}/{fn}" for fn in os.listdir(d) if fn.endswith(".json"))
    for fn in ("countries.csv", "events.csv", "places.csv", "places.geojson", "archive.json"):
        p = f"data/{fn}"
        if p not in out and os.path.exists(os.path.join(dist, p)):
            out.append(p)
    sch = os.path.join(dist, "schemas")
    if os.path.isdir(sch):
        out += sorted(f"schemas/{fn}" for fn in os.listdir(sch) if fn.endswith(".json"))
    return rel, list(dict.fromkeys(out))


def readme(rel, sums):
    rid, gen = rel.get("release_id", "unknown"), rel.get("generated", "")
    return "\n".join([
        "World Wide Authoritarianism Monitor (WWAM): research package",
        "",
        f"Release: {rid}",
        f"Generated: {gen}",
        f"Methodology: {rel.get('methodology_version', '')} ({rel.get('methodology_fingerprint', '')})",
        f"Packaged: {datetime.now(UTC).isoformat(timespec='seconds')}",
        "",
        "Contents: every dataset of this release as published at https://blackfoxbrigade-lang.github.io/fashtrack.161.v1/",
        "(scores, explanations, events with headlines and links only, places, legislation, languages, briefing, the daily",
        "score and briefing archives), the release manifest (data/release.json) and the JSON Schemas (schemas/).",
        "Field descriptions: docs/API.md in the repository https://github.com/blackfoxbrigade-lang/fashtrack.161.v1",
        "",
        "Licence: data CC BY-SA 4.0 (credit 'World Wide Authoritarianism Monitor'); headlines and links belong to their",
        "publishers; baselines from V-Dem (CC BY-SA 4.0) via Our World in Data. ACLED data is never included.",
        "Scores are prompts for investigation, not verdicts. Read docs/METHODOLOGY.md and docs/KNOWN_LIMITATIONS.md.",
        "",
        f"Cite as: World Wide Authoritarianism Monitor. ({gen[:4]}). WWAM data release {rid} [Data set].",
        "",
        "SHA-256 of each file (the same values as data/release.json for the datasets it lists):",
        *[f"{h}  {p}" for p, h in sums],
        "",
    ])


def build(dist):
    dist = os.path.abspath(dist)
    if not os.path.exists(os.path.join(dist, "data", "release.json")):
        print("research package: no data/release.json, skipped")
        return None
    rel, files = files_for(dist)
    sums = []
    for p in files:
        with open(os.path.join(dist, p), "rb") as f:
            sums.append((p, hashlib.sha256(f.read()).hexdigest()))
    out = os.path.join(dist, "data", NAME)
    tmp = out + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr("wwam/README.txt", readme(rel, sums))
        for p in files:
            z.write(os.path.join(dist, p), "wwam/" + p)
    os.replace(tmp, out)
    print(f"research package: {len(files)} files, {os.path.getsize(out) // 1024} KB -> data/{NAME}")
    return out


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "dist"))
