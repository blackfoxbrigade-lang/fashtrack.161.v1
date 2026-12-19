"""State persistence, de-duplication and near-duplicate clustering."""
import os
import re

from .util import load_json, save_json

STOP = set(["the", "and", "for", "with", "from", "that", "this", "after", "over", "into", "amid", "says", "say", "new", "have", "has", "was", "were", "are", "will", "would", "about"])


def tokens(title):
    return {t for t in re.findall(r"[a-z0-9]{3,}", title.lower()) if t not in STOP}


def jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


def norm_title(title):
    """Headline reduced for copy detection: lower case, publisher suffix and punctuation removed."""
    t = re.split(r"\s[-|–—]\s(?=[^-|–—]{2,60}$)", title.strip())[0]
    return " ".join(re.findall(r"[a-z0-9]+", t.lower()))


def trigrams(t):
    t = f"  {t} "
    return {t[i:i + 3] for i in range(len(t) - 2)}


def is_copy(a, b):
    """Same headline text (a wire or syndicated copy), allowing tiny edits."""
    return a == b or jaccard(trigrams(a), trigrams(b)) >= 0.85


def story_keys(events, days=3, threshold=0.35):
    """Group events that report the same incident even when they were not merged (different type, wording or day):
    same first country, within `days`, token Jaccard >= threshold. Sets e["cluster"] to the earliest event's id.
    Used by the experimental source-balanced model; production clustering (Store.add) is stricter."""
    by = {}
    for e in sorted(events, key=lambda x: x["ts"]):
        by.setdefault(e["iso3"][0], []).append(e)
    for evs in by.values():
        heads = []                     # (ts, tokens, cluster id)
        for e in evs:
            tk = tokens(e["title"])
            cid = None
            for ts, t2, c in reversed(heads):
                if e["ts"] - ts > days * 86400:
                    break
                if jaccard(tk, t2) >= threshold:
                    cid = c
                    break
            e["cluster"] = cid or e["id"]
            heads.append((e["ts"], tk, e["cluster"]))
    return events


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
                # a copy of a headline already in the cluster is syndication, not independent corroboration
                nt = norm_title(ev["title"])
                seen_t = old.setdefault("titles_n", [norm_title(old["title"])])
                copy = any(is_copy(nt, t) for t in seen_t)
                old["articles"] = old.get("articles", 1) + 1
                old["updated"] = max(old.get("updated", old["ts"]), ev["ts"])
                for dmn in ev["domains"]:
                    if dmn not in old["domains"] and dmn not in old.get("syndicated", []):
                        (old.setdefault("syndicated", []) if copy else old["domains"]).append(dmn)
                if not copy and len(seen_t) < 6:
                    seen_t.append(nt)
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
