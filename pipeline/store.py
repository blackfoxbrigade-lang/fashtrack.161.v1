"""State persistence, de-duplication and near-duplicate clustering."""
import os
import re

from .util import load_json, save_json

STOP = set(["the", "and", "for", "with", "from", "that", "this", "after", "over", "into", "amid", "says", "say", "new", "have", "has", "was", "were", "are", "will", "would", "about"])


def tokens(title):
    return {t for t in re.findall(r"[a-z0-9]{3,}", title.lower()) if t not in STOP}


def jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


class Store:
    def __init__(self, d):
        self.d = d
        self.events = load_json(os.path.join(d, "events.json"), [])
        self.seen = load_json(os.path.join(d, "seen.json"), {})
        self.history = load_json(os.path.join(d, "history.json"), {})
        self.baseline = load_json(os.path.join(d, "baseline.json"), {})
        self.review = load_json(os.path.join(d, "review_queue.json"), [])
        self._idx = {}
        for e in self.events:
            self._idx.setdefault((e["iso3"][0], e["type"]), []).append(e)

    def is_new(self, item_id, ts, now):
        if item_id in self.seen:
            return False
        self.seen[item_id] = now
        return True

    def add(self, ev):
        """Add event, merging near-duplicates (same country+type within 3 days, similar headline)."""
        tk = tokens(ev["title"])
        for old in self._idx.get((ev["iso3"][0], ev["type"]), []):
            if abs(old["ts"] - ev["ts"]) < 3 * 86400 and jaccard(tk, tokens(old["title"])) >= 0.5:
                for dmn in ev["domains"]:
                    if dmn not in old["domains"]:
                        old["domains"].append(dmn)
                old["sev"] = max(old["sev"], ev["sev"])
                for pl in ev.get("places", []):
                    if pl not in old.setdefault("places", []):
                        old["places"].append(pl)
                return False
        self.events.append(ev)
        self._idx.setdefault((ev["iso3"][0], ev["type"]), []).append(ev)
        return True

    def prune(self, now, days, max_events=20000):
        keep = now - days * 86400
        self.events = [e for e in self.events if e["ts"] >= keep]
        self.events.sort(key=lambda e: e["ts"], reverse=True)
        self.events = self.events[:max_events]
        self.seen = {k: v for k, v in self.seen.items() if v >= now - 14 * 86400}
        self.review = self.review[-500:]

    def save(self):
        save_json(os.path.join(self.d, "events.json"), self.events)
        save_json(os.path.join(self.d, "seen.json"), self.seen)
        save_json(os.path.join(self.d, "history.json"), self.history)
        save_json(os.path.join(self.d, "baseline.json"), self.baseline)
        save_json(os.path.join(self.d, "review_queue.json"), self.review)
