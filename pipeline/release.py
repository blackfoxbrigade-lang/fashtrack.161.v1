"""Versioned release manifest (data/release.json), written last in each run.

The front end loads the manifest with the data files and checks every file's SHA-256 against it, so files from two
different runs are never shown together. Specification: docs/RELEASE_MANIFEST.md."""
import hashlib
import json
import os
from datetime import UTC, datetime

SCHEMA_VERSION = "2.0"
REQUIRED = ["countries.json", "events.json", "places.json", "meta.json"]
OPTIONAL = ["entities.json", "activity.json", "social.json", "corrections.json", "coverage.json", "archive.json", "experimental.json",
            "sources.json", "legislation.json", "review_candidates.json", "languages.json", "briefing.json", "explain.json",
            "validation_external.json", "network.json"]


def short_hash(*parts):
    h = hashlib.sha256()
    for p in parts:
        h.update(p if isinstance(p, bytes) else json.dumps(p, sort_keys=True, default=str).encode())
    return h.hexdigest()[:8]


def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def build(out_dir, generated, versions, window):
    """Hash every dataset in out_dir, validate the set, write release.json and return the manifest."""
    datasets, errors, gens = {}, [], set()
    for name in REQUIRED + OPTIONAL:
        p = os.path.join(out_dir, name)
        if not os.path.exists(p):
            if name in REQUIRED:
                errors.append(f"missing required dataset {name}")
            continue
        with open(p, "rb") as f:
            b = f.read()
        try:
            gen = json.loads(b).get("generated")
        except Exception as e:
            errors.append(f"{name} is not valid JSON: {e}")
            continue
        if gen:
            gens.add(gen)
        datasets["data/" + name] = {"bytes": len(b), "sha256": hashlib.sha256(b).hexdigest(), "required": name in REQUIRED,
                                    "generation": gen}
    if len(gens) > 1:
        errors.append(f"datasets come from {len(gens)} different runs: {sorted(gens)}")
    stamp = datetime.fromisoformat(generated).astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
    # the ID covers the required datasets only, so optional extras (such as the archive index) never change it
    m = {"release_id": stamp + "-" + short_hash(*[d["sha256"] for d in datasets.values() if d["required"]]),
         "generated": generated, "schema_version": SCHEMA_VERSION, **versions,
         "collection_window": window, "datasets": datasets,
         "validation": {"status": "valid" if not errors else "invalid", "errors": errors}}
    tmp = os.path.join(out_dir, "release.json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, os.path.join(out_dir, "release.json"))
    return m


def verify(out_dir):
    """Errors if release.json is missing, invalid or does not match the files beside it (used by the publish gate)."""
    p = os.path.join(out_dir, "release.json")
    if not os.path.exists(p):
        return ["missing release.json"]
    try:
        with open(p, encoding="utf-8") as f:
            m = json.load(f)
    except Exception as e:
        return [f"release.json unreadable: {e}"]
    errs = list(m.get("validation", {}).get("errors", []))
    for path, d in m.get("datasets", {}).items():
        fp = os.path.join(out_dir, os.path.basename(path))
        if not os.path.exists(fp):
            errs.append(f"{path} listed but missing")
            continue
        with open(fp, "rb") as f:
            if hashlib.sha256(f.read()).hexdigest() != d["sha256"]:
                errs.append(f"{path} does not match its checksum")
    return errs
