"""State guard: compare a new state directory with the previous one before it replaces it on the `data` branch.

The archive and history are append-only records of what WWAM published, so a run that would lose part of them is
stopped before its state is saved (the previous state stays on the branch). Checks:
  * every JSON file in the new state parses;
  * no archived day (scores, briefings) and no archived event record disappears;
  * each country's score history keeps its latest date and does not get shorter (beyond its 800-entry cap);
  * the live event store does not collapse (below a quarter of the previous count when that was 100 or more).

Usage: python scripts/check_state.py PREVIOUS_STATE NEW_STATE   (exits 1 and lists the problems if any check fails)
"""
import json
import os
import sys

HISTORY_CAP = 800


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _jsons(root):
    for d, _, files in os.walk(root):
        if os.sep + ".git" in d + os.sep:
            continue
        for fn in files:
            if fn.endswith(".json"):
                yield os.path.relpath(os.path.join(d, fn), root)


def check(prev, new):
    errs = []
    if not os.path.isdir(prev) or not os.path.exists(os.path.join(prev, "history.json")):
        return []                                                     # first run, or no previous state to compare with
    for rel in _jsons(new):
        try:
            _load(os.path.join(new, rel))
        except (OSError, ValueError) as e:
            errs.append(f"{rel}: does not parse ({e})")
    if errs:
        return errs
    for rel in _jsons(prev):
        p = rel.replace(os.sep, "/")
        if not p.startswith("archive/"):
            continue
        n = os.path.join(new, rel)
        if not os.path.exists(n):
            errs.append(f"{p}: archive file missing")
            continue
        try:
            a, b = _load(os.path.join(prev, rel)), _load(n)
        except ValueError:
            continue                                                  # an unreadable previous file cannot be compared
        key = "events" if p.startswith("archive/events/") else "days"
        lost = set(a.get(key) or {}) - set(b.get(key) or {})
        if lost:
            errs.append(f"{p}: {len(lost)} archived {'records' if key == 'events' else 'days'} would be lost (e.g. {sorted(lost)[0]})")
    try:
        ha, hb = _load(os.path.join(prev, "history.json")), _load(os.path.join(new, "history.json"))
        short = [c for c, h in ha.items() if h and (c not in hb or len(hb[c]) < min(len(h), HISTORY_CAP)
                                                    or (hb[c] and hb[c][-1][0] < h[-1][0]))]
        if short:
            errs.append(f"history.json: {len(short)} countries' score history would shrink (e.g. {short[0]})")
    except (OSError, ValueError) as e:
        errs.append(f"history.json: {e}")
    try:
        ea, eb = _load(os.path.join(prev, "events.json")), _load(os.path.join(new, "events.json"))
        na = len(ea.get("events", ea) if isinstance(ea, dict) else ea)
        nb = len(eb.get("events", eb) if isinstance(eb, dict) else eb)
        if na >= 100 and nb < na / 4:
            errs.append(f"events.json: the event store would fall from {na} to {nb}")
    except (OSError, ValueError):
        pass
    return errs


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    errs = check(*argv)
    for e in errs:
        print("state guard:", e)
    print("state guard: ok" if not errs else f"state guard: {len(errs)} problem(s); the previous state is kept")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
