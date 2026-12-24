"""Versioned release manifest (data/release.json), written last in each run.

The front end loads the manifest with the data files and checks every file's SHA-256 against it, so files from two
different runs are never shown together. Specification: docs/RELEASE_MANIFEST.md."""
import hashlib
import json
import os
from datetime import UTC, datetime

SCHEMA_VERSION = "2.0"
VERSION_KEYS = ["methodology_version", "methodology_fingerprint", "classifier_version", "source_config_version",
                "geography_version", "structural_baseline_version", "language_eligibility_version"]
REQUIRED = ["countries.json", "events.json", "places.json", "meta.json"]
OPTIONAL = ["archive_liberties.json", "archive_registered.json", "archive_votingage.json",
            "archive_parties.json", "archive_coups.json",
            "archive_regime.json",
            "archive_judicial.json", "archive_legislative.json", "archive_rulelaw.json", "archive_civic.json",
            "archive_annual.json", "archive_expression.json", "archive_liberal.json", "archive_integrity.json",
            "archive_institutions.json", "archive_participation.json", "archive_deliberation.json",
            "archive_equality.json", "archive_association.json", "archive_fairness.json",
            "entities.json", "activity.json", "social.json", "corrections.json", "coverage.json", "archive.json", "experimental.json",
            "sources.json", "legislation.json", "review_candidates.json", "review_sample.json", "languages.json", "briefing.json", "explain.json",
            "validation_external.json", "network.json", "health.json", "about.json", "sensitivity.json", "documents.json", "leaders.json"]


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
    errors += [f"missing version identifier {k}" for k in VERSION_KEYS if not versions.get(k)]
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


SCHEMA_VERSIONS = {"2.0"}                     # manifest schemas this code can read
KNOWN = {"data/" + n for n in REQUIRED + OPTIONAL}


def _no_dupes(pairs):
    keys = [k for k, _ in pairs]
    dup = sorted({k for k in keys if keys.count(k) > 1})
    if dup:
        raise ValueError("duplicate keys: " + ", ".join(dup))
    return dict(pairs)


def verify_manifest(m, out_dir=None):
    """Every reason a manifest cannot be trusted, strictly: an empty or partial manifest is invalid, never "no errors".
    With out_dir, also checks each listed file's size and SHA-256 and that the release ID matches the required files."""
    import re
    if not isinstance(m, dict) or not m:
        return ["manifest is empty or not an object"]
    errs = []
    if m.get("schema_version") not in SCHEMA_VERSIONS:
        errs.append(f"unknown schema_version {m.get('schema_version')!r}")
    rid = m.get("release_id")
    if not isinstance(rid, str) or not re.fullmatch(r"\d{8}T\d{6}Z-[0-9a-f]{8}", rid):
        errs.append(f"invalid release_id {rid!r}")
    gen = m.get("generated")
    try:
        g = datetime.fromisoformat(gen)
        if g.tzinfo is None:
            raise ValueError("no time zone")
        if isinstance(rid, str) and rid[:16] != g.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ"):
            errs.append("release_id does not match the generation time")
    except Exception:
        errs.append(f"invalid generated timestamp {gen!r}")
    for k in VERSION_KEYS:
        if not isinstance(m.get(k), str) or not m.get(k):
            errs.append(f"missing {k}")
    v = m.get("validation")
    if not isinstance(v, dict) or v.get("status") != "valid" or v.get("errors"):
        errs.append(f"validation status is not valid: {v!r}"[:200])
    ds = m.get("datasets")
    if not isinstance(ds, dict) or not ds:
        return errs + ["no datasets listed"]
    for name in REQUIRED:
        d = ds.get("data/" + name)
        if not isinstance(d, dict):
            errs.append(f"required dataset data/{name} not listed")
        elif d.get("required") is not True:
            errs.append(f"data/{name} not marked required")
    gens = set()
    for path, d in ds.items():
        if path not in KNOWN:
            errs.append(f"unknown or invalid dataset path {path!r}")
            continue
        if not isinstance(d, dict):
            errs.append(f"{path}: description is not an object")
            continue
        if not isinstance(d.get("bytes"), int) or isinstance(d.get("bytes"), bool) or d["bytes"] < 0:
            errs.append(f"{path}: invalid size {d.get('bytes')!r}")
        if not isinstance(d.get("sha256"), str) or not re.fullmatch(r"[0-9a-f]{64}", d["sha256"]):
            errs.append(f"{path}: missing or invalid checksum")
        if d.get("generation"):
            gens.add(d["generation"])
    if gens and gens != {gen}:
        errs.append(f"datasets from other runs: {sorted(gens - {gen})[:3]}")
    if out_dir is not None:
        if os.path.exists(os.path.join(out_dir, "release.json.tmp")):
            errs.append("an interrupted release left release.json.tmp behind")
        for path, d in ds.items():
            if path not in KNOWN or not isinstance(d, dict):
                continue
            fp = os.path.join(out_dir, os.path.basename(path))
            if not os.path.exists(fp):
                errs.append(f"{path} listed but missing")
                continue
            b = read_bytes(fp)
            if len(b) != d.get("bytes"):
                errs.append(f"{path} is {len(b)} bytes, manifest says {d.get('bytes')}")
            if hashlib.sha256(b).hexdigest() != d.get("sha256"):
                errs.append(f"{path} does not match its checksum")
        req = [d.get("sha256", "") for p_, d in ds.items() if isinstance(d, dict) and d.get("required")]
        if isinstance(rid, str) and len(rid) > 17 and rid[17:] != short_hash(*req):
            errs.append("release_id does not match the required datasets")
    return errs


def verify(out_dir):
    """Errors if release.json is missing, invalid or does not match the files beside it (used by the publish gate)."""
    p = os.path.join(out_dir, "release.json")
    if not os.path.exists(p):
        return ["missing release.json"]
    try:
        with open(p, encoding="utf-8") as f:
            m = json.load(f, object_pairs_hook=_no_dupes)
    except Exception as e:
        return [f"release.json unreadable: {e}"]
    return verify_manifest(m, out_dir)
