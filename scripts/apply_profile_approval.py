"""Apply a profile approval issue to config/entities.json (run by .github/workflows/approve-profile.yml).

Usage: ISSUE_BODY=... ISSUE_USER=... ISSUE_URL=... python scripts/apply_profile_approval.py
The workflow runs this only for issues opened by the repository owner with the `profile-approval` label. The issue
body is untrusted text: only the first fenced ```json block is read, parsed as data and validated against the strict
profile schema. People cannot be approved this way (they need a pull request with their public role).
Exit codes: 0 added, 2 invalid (message printed for the issue comment)."""
import json
import os
import re
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pipeline import entities  # noqa: E402


def main():
    body, user, url = os.environ.get("ISSUE_BODY", ""), os.environ.get("ISSUE_USER", ""), os.environ.get("ISSUE_URL", "")
    m = re.search(r"```json\s*(\{.*?\})\s*```", body, re.S)
    if not m:
        print("No ```json block with the profile was found in the issue.")
        return 2
    try:
        e = json.loads(m.group(1))
    except ValueError as x:
        print(f"The profile JSON could not be read: {x}")
        return 2
    if not isinstance(e, dict):
        print("The profile must be a JSON object.")
        return 2
    if e.get("type") == "person":
        print("People cannot be approved from an issue. Open a pull request with role_kind and public_role (docs/ENTITY_SCHEMA.md).")
        return 2
    if not re.fullmatch(r"[A-Za-z0-9-]{1,39}", user or ""):
        print("Approver unknown.")
        return 2
    e.update({"reviewed_by": user, "reviewed_on": date.today().isoformat(), "review_ref": url})
    errs = entities.validate(e)
    if errs:
        print("The profile did not pass validation:\n- " + "\n- ".join(errs))
        return 2
    path = os.path.join(ROOT, "config", "entities.json")
    with open(path, encoding="utf-8") as f:
        cur = json.load(f)
    if any(x.get("id") == e["id"] for x in cur):
        print(f"A profile with id {e['id']} already exists; edit config/entities.json to change it.")
        return 2
    cur.append(e)
    with open(path, "w", encoding="utf-8") as f:
        f.write(json.dumps(cur, indent=2, ensure_ascii=False) + "\n")
    print(f"Added profile {e['id']} ({e['name']}), reviewed by {user} on {e['reviewed_on']}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
