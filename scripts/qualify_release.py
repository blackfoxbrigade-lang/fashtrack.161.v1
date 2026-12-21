"""Release qualification (directive 3.5). Decides whether the version now live may be published as a GitHub release.

A release is published only when all of these hold for one commit:
  1. that commit is the one deployed (the live site's build.json names it)            -> deployment succeeded
  2. CI passed on it (unit, integration, browser, accessibility and data-validation tests)
  3. the live check passed after that deployment (this script runs from the live-check workflow's success)
  4. the version in pyproject.toml at that commit equals the version the live site reports
  5. CHANGELOG.md has a section for that version (the release notes)
  6. the live data's publication health is not CRITICAL or INVALID
  7. a previous release exists to roll back to (or this is the first)
  8. the tag does not exist yet (repeated runs change nothing)
Channels come from the version: 2.0.0-dev.N development (never published), -alpha.N experimental, -beta.N beta,
-rc.N release candidate (all published as pre-releases), and plain X.Y.Z stable. Deprecated and withdrawn versions
are listed in config/release_status.json and labelled on their release pages.
Usage: python scripts/qualify_release.py --version V --build build.json --health health.json --ci-ok 1 --tags "v1.0.0 ..." """
import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from release_notes import notes  # noqa: E402

VERSION = re.compile(r"^(\d+)\.(\d+)\.(\d+)(?:-(dev|alpha|beta|rc)\.(\d+))?$")
CHANNEL = {None: "stable", "rc": "release candidate", "beta": "beta", "alpha": "experimental", "dev": "development"}


def channel(version):
    m = VERSION.match(version or "")
    return CHANNEL[m.group(4)] if m else None


def qualify(version, commit, build, ci_ok, health_state, tags, changelog):
    """(publish?, channel, reasons). Reasons explain every refusal; an existing tag is a quiet no-op."""
    reasons = []
    ch = channel(version)
    if ch is None:
        return False, None, [f"version {version!r} is not X.Y.Z or X.Y.Z-(dev|alpha|beta|rc).N"]
    if f"v{version}" in tags:
        return False, ch, [f"v{version} already released (nothing to do)"]
    if ch == "development":
        reasons.append("development versions are never published as releases")
    if not build or build.get("commit") != commit:
        reasons.append(f"the live site runs {str((build or {}).get('commit'))[:12]}, not the candidate {commit[:12]} (deployment missing or failed)")
    if (build or {}).get("version") != version:
        reasons.append(f"the live site reports version {(build or {}).get('version')!r}, the candidate is {version!r}")
    if not ci_ok:
        reasons.append("CI has not passed on the candidate commit")
    if health_state not in ("HEALTHY", "MINOR DEGRADATION", "SIGNIFICANT DEGRADATION"):
        reasons.append(f"live publication health is {health_state!r}")
    if not notes(version, changelog):
        reasons.append(f"CHANGELOG.md has no section for {version}")
    older = [t for t in tags if VERSION.match(t.lstrip("v"))]
    if older and not any(_key(t.lstrip("v")) < _key(version) for t in older):
        reasons.append(f"{version} is not newer than every released version (never reuse or downgrade)")
    return not reasons, ch, reasons


def _key(v):
    m = VERSION.match(v)
    pre = {"dev": 0, "alpha": 1, "beta": 2, "rc": 3, None: 4}[m.group(4)]
    return (int(m.group(1)), int(m.group(2)), int(m.group(3)), pre, int(m.group(5) or 0))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True)
    ap.add_argument("--commit", required=True)
    ap.add_argument("--build", required=True)
    ap.add_argument("--health", required=True)
    ap.add_argument("--ci-ok", required=True)
    ap.add_argument("--tags", default="")
    a = ap.parse_args()
    load = lambda p: json.load(open(p)) if os.path.exists(p) and os.path.getsize(p) else None   # noqa: E731
    build, health = load(a.build), load(a.health) or {}
    with open(os.path.join(ROOT, "CHANGELOG.md"), encoding="utf-8") as f:
        ok, ch, why = qualify(a.version, a.commit, build, a.ci_ok == "1", health.get("state"), a.tags.split(), f.read())
    print(json.dumps({"publish": ok, "channel": ch, "reasons": why}))
    for r in why:
        print("QUALIFICATION:", r, file=sys.stderr)
    sys.exit(0 if ok else 3)
