"""Print one version's section of CHANGELOG.md (used by the release workflow). Exits 1 if the section is missing.
Usage: python scripts/release_notes.py 1.12.0"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def notes(version, text):
    m = re.search(r"^## " + re.escape(version) + r"\b[^\n]*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    return m.group(1).strip() if m else None


if __name__ == "__main__":
    with open(os.path.join(ROOT, "CHANGELOG.md"), encoding="utf-8") as f:
        out = notes(sys.argv[1], f.read())
    if not out:
        sys.exit(f"no CHANGELOG.md section for {sys.argv[1]}")
    print(out)
