"""Cross-check claims in the current-state documentation against the code and configuration (runs in CI).

Checks: package version = latest CHANGELOG entry; RSS feed counts quoted in current-state docs = config; every
collection language in config is listed in docs/LANGUAGES.md and in the news filter help; the scoring methodology
version is documented; the language-gate parameters quoted in docs/LANGUAGES.md match config. Historical documents
(audits, dated validation reports, the changelog) are not checked because they describe a past state on purpose.

    python scripts/check_docs.py        # exit 1 with a list of mismatches
"""
import json
import os
import re
import sys
import tomllib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
CURRENT = ["README.md", "docs/ARCHITECTURE.md", "docs/DATA_SOURCES.md", "docs/LANGUAGES.md", "docs/API.md", "docs/RUNBOOK.md", "docs/METHODOLOGY.md"]


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


def main():
    errs = []
    cfg = json.loads(read("config/config.json"))
    version = tomllib.loads(read("pyproject.toml"))["project"]["version"]
    top = re.search(r"^## (\d+\.\d+\.\d+)", read("CHANGELOG.md"), re.M)
    if not top or top.group(1) != version:
        errs.append(f"pyproject.toml version {version} != latest CHANGELOG entry {top and top.group(1)}")
    n_rss = len(cfg["rss"])
    for p in CURRENT:
        if not os.path.exists(os.path.join(ROOT, p)):
            continue
        for m in re.finditer(r"(\d+) (?:RSS|news) feeds", read(p)):
            if int(m.group(1)) != n_rss:
                errs.append(f"{p}: says {m.group(1)} RSS feeds, config has {n_rss}")
    langs = sorted({f.get("lang", "en") for f in cfg["rss"]} - {"en"})
    names = {"fr": "French", "es": "Spanish", "pt": "Portuguese", "de": "German", "ar": "Arabic", "ru": "Russian", "tr": "Turkish", "fa": "Persian", "zh": "Chinese"}
    doc = read("docs/LANGUAGES.md")
    for code in langs:
        if names.get(code, code) not in doc:
            errs.append(f"docs/LANGUAGES.md does not mention {names.get(code, code)} ({code}), which config collects")
    app = read("web/app.js")
    m = re.search(r"lang: \(([^)]*)\)", app)
    listed = set(re.findall(r"\b[a-z]{2}\b", m.group(1))) if m else set()
    for code in langs + ["en"]:
        if code not in listed:
            errs.append(f"web/app.js news filter help does not list lang:{code}")
    from pipeline import languages, scoring
    if f"* **{scoring.METHODOLOGY_VERSION}**" not in read("docs/METHODOLOGY.md"):
        errs.append(f"docs/METHODOLOGY.md does not document methodology version {scoring.METHODOLOGY_VERSION}")
    gate = {**languages.DEFAULTS, **cfg.get("languages", {})}
    for key, text in (("min_events", "{} kept stories"), ("sustain_days", "{} consecutive days"), ("suspend_days", "{} consecutive days")):
        if text.format(gate[key]) not in doc:
            errs.append(f"docs/LANGUAGES.md does not state {key} = {gate[key]} (expected the phrase '{text.format(gate[key])}')")
    for key in ("activate", "suspend"):
        if f"{round(gate[key] * 100)} %" not in doc:
            errs.append(f"docs/LANGUAGES.md does not state the {key} threshold {round(gate[key] * 100)} %")
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    from project_facts import readme_errors
    errs += readme_errors()
    for e in errs:
        print("MISMATCH:", e)
    print("docs consistent" if not errs else f"{len(errs)} mismatches")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
