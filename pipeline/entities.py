"""Group and public-figure profiles.

Safeguards (enforced in code, tested):
  * strict field whitelist: a profile cannot carry addresses, contact details, family, health, or any private field;
  * persons only as office holders, candidates, or public figures, with the public role stated;
  * every profile needs cited http(s) sources, a named reviewer and a review date; every claim needs its own source;
  * text fields are scanned for emails, phone numbers and ID-number patterns and rejected if found;
  * no risk score: profiles show a documented-activity index from linked, published news events (same rubric for all);
  * the pipeline only SUGGESTS organisations (never people) to a review queue; humans add every profile.
"""
import re
from datetime import date

from .classify import IDEO, ORG_TERMS, TYPES
from .countries import NAMES
from .scoring import ev_weight

KINDS = {"group", "party", "agency", "person"}
ROLE_KINDS = {"office_holder", "candidate", "public_figure"}
STATUS = {"active", "disputed", "retired"}
ALLOWED = {"id", "name", "type", "iso3", "aliases", "ideology", "summary", "public_role", "role_kind", "claims", "sources",
           "reviewed_by", "reviewed_on", "status", "response", "review_ref", "links"}
LINK_KEYS = {"to", "type", "since", "until", "source", "note"}
LINK_TYPES = {"funded_by", "affiliated_with", "allied_with", "owned_by", "split_from"}
CLAIM_KEYS = {"date", "text", "category", "source"}
RESPONSE_KEYS = {"text", "source"}
IDEOLOGY_TAGS = set(IDEO) | {"ethnonationalist", "single-party nationalist", "authoritarian conservative", "millenarian", "theocratic", "military", "other"}

PRIVATE_PATTERNS = [
    ("email address", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
    ("phone number", re.compile(r"(?<!\d)(?:\+?\d[\d\s().-]{8,}\d)(?!\d)")),
    ("ID-number pattern", re.compile(r"\b\d{3}[- ]?\d{2}[- ]?\d{4}\b|\b\d{3}[- ]\d{3}[- ]\d{3}\b")),
    ("street address", re.compile(r"\b\d{1,5}\s+[A-Z][\w.]+(?:\s+[A-Z][\w.]+)*\s+(?:Street|St\.|Avenue|Ave\.|Road|Rd\.|Lane|Drive|Dr\.|Boulevard|Blvd\.)\b")),
]


def _is_url(u):
    return isinstance(u, str) and u.startswith(("http://", "https://")) and len(u) < 500


def _is_date(d):
    try:
        date.fromisoformat(d)
        return True
    except (TypeError, ValueError):
        return False


def validate(e):
    """Return a list of error strings (empty = valid)."""
    err = []
    if not isinstance(e, dict):
        return ["not an object"]
    extra = set(e) - ALLOWED
    if extra:
        err.append(f"fields not allowed: {sorted(extra)}")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{2,60}", str(e.get("id", ""))):
        err.append("id must be a lowercase slug")
    if not e.get("name") or len(str(e["name"])) > 120:
        err.append("name required (max 120 chars)")
    if e.get("type") not in KINDS:
        err.append(f"type must be one of {sorted(KINDS)}")
    if e.get("iso3") not in NAMES:
        err.append("iso3 must be a country code the monitor knows")
    if not isinstance(e.get("sources"), list) or not e.get("sources") or not all(_is_url(u) for u in e["sources"]):
        err.append("at least one cited http(s) source is required")
    if not e.get("reviewed_by") or not _is_date(e.get("reviewed_on")):
        err.append("reviewed_by and reviewed_on (YYYY-MM-DD) are required")
    if "review_ref" in e and not _is_url(e["review_ref"]):
        err.append("review_ref must be the URL of the approval")
    if e.get("status", "active") not in STATUS:
        err.append("invalid status")
    if e.get("type") == "person":
        if e.get("role_kind") not in ROLE_KINDS or not str(e.get("public_role", "")).strip():
            err.append("persons need role_kind (office_holder, candidate or public_figure) and a public_role")
    for t in e.get("ideology", []):
        if t not in IDEOLOGY_TAGS:
            err.append(f"unknown ideology tag: {t}")
    if len(str(e.get("summary", ""))) > 500:
        err.append("summary too long (max 500)")
    for i, c in enumerate(e.get("claims", [])):
        if not isinstance(c, dict) or set(c) - CLAIM_KEYS:
            err.append(f"claim {i}: unexpected fields"); continue
        if not (_is_date(c.get("date")) and c.get("text") and _is_url(c.get("source")) and c.get("category") in TYPES + ["context"]):
            err.append(f"claim {i}: needs date, text, category and a source URL")
    for i, ln in enumerate(e.get("links", [])):
        # network map connections: organisations only, each with its own source; a person's profile never gets links
        if e.get("type") == "person":
            err.append("links are allowed on organisation profiles only"); break
        if not isinstance(ln, dict) or set(ln) - LINK_KEYS:
            err.append(f"link {i}: unexpected fields"); continue
        to = str(ln.get("to", ""))
        if not (to in NAMES or re.fullmatch(r"Q\d+", to) or re.fullmatch(r"[a-z0-9][a-z0-9-]{2,60}", to)):
            err.append(f"link {i}: 'to' must be a country code, a Wikidata item (Q123) or another profile id")
        if ln.get("type") not in LINK_TYPES or not _is_url(ln.get("source")):
            err.append(f"link {i}: needs a type ({', '.join(sorted(LINK_TYPES))}) and a source URL")
        for k in ("since", "until"):
            if ln.get(k) and not re.fullmatch(r"\d{4}(-\d{2}(-\d{2})?)?", str(ln[k])):
                err.append(f"link {i}: {k} must be YYYY, YYYY-MM or YYYY-MM-DD")
        if len(str(ln.get("note", ""))) > 300:
            err.append(f"link {i}: note too long (max 300)")
    r = e.get("response")
    if r is not None and (not isinstance(r, dict) or set(r) - RESPONSE_KEYS or not r.get("text") or not _is_url(r.get("source"))):
        err.append("response needs text and a source URL")
    text = " ".join(str(x) for x in [e.get("name", ""), e.get("summary", ""), e.get("public_role", "")] +
                    [c.get("text", "") for c in e.get("claims", []) if isinstance(c, dict)] + [(r or {}).get("text", "") if isinstance(r, dict) else ""])
    for label, rx in PRIVATE_PATTERNS:
        if rx.search(text):
            err.append(f"text appears to contain a private detail ({label})")
    return err


def load_all(raw_list):
    """Split into (valid, rejected[(id,errors)])."""
    ok, bad, seen = [], [], set()
    for e in raw_list if isinstance(raw_list, list) else []:
        errs = validate(e)
        if not errs and e["id"] in seen:
            errs = ["duplicate id"]
        if errs:
            bad.append((e.get("id", "?") if isinstance(e, dict) else "?", errs))
        else:
            seen.add(e["id"]); ok.append(e)
    return ok, bad


def _matcher(e):
    """Names matched case-insensitively when multi-word, case-sensitively for acronyms and single tokens."""
    ci, cs = [], []
    for n in [e["name"]] + list(e.get("aliases", [])):
        n = n.strip()
        if " " in n and len(n) >= 6:
            ci.append(n)
        elif len(n) >= 3 and (n.isupper() or len(n) >= 8):
            cs.append(n)
    parts = []
    if ci:
        parts.append(re.compile(r"(?<![\w])(?:" + "|".join(re.escape(x) for x in sorted(ci, key=len, reverse=True)) + r")(?![\w])", re.I))
    if cs:
        parts.append(re.compile(r"(?<![\w])(?:" + "|".join(re.escape(x) for x in sorted(cs, key=len, reverse=True)) + r")(?![\w])"))
    return parts


def link(entities, events, now, cfg):
    """Attach published news events to profiles (same country only) and compute the documented-activity index."""
    win, hl, K = 90, cfg["half_life_days"], cfg.get("local_k", 8)
    out = []
    for e in entities:
        ms = _matcher(e)
        linked = [ev for ev in events if ev.get("publish", True) and ev["ts"] >= now - win * 86400 and e["iso3"] in ev["iso3"]
                  and any(m.search(ev["title"]) for m in ms)]
        sel = [ev for ev in linked if ev["type"] in TYPES]
        import math
        ws = sorted((ev_weight(ev, now, hl) for ev in sel), reverse=True)
        raw = sum(w / math.sqrt(k) for k, w in enumerate(ws, 1))
        by = {}
        for ev in sel:
            by[ev["type"]] = by.get(ev["type"], 0) + 1
        rec = {k: e[k] for k in ALLOWED if k in e}
        rec.update({
            "country": NAMES[e["iso3"]], "activity": round(100 * (1 - math.exp(-raw / K))), "by_type": by,
            "n_events": len(linked), "n_sources": len({d for ev in linked for d in ev.get("domains", [])}),
            "events": [{"title": ev["title"], "url": ev["url"], "ts": ev["ts"], "type": ev["type"], "source": ev["source"]}
                       for ev in sorted(linked, key=lambda x: -x["ts"])[:15]],
        })
        out.append(rec)
    return out


CAND_RX = re.compile(r"((?:[A-Z][\w'’-]+\s+){1,4}(?:%s))\b" % ORG_TERMS)


def suggest_candidates(events, known_names, now, min_events=3, min_domains=2, days=14):
    """Organisations (never people) that recur in recent headlines, for HUMAN review. Never published."""
    known = {n.lower() for n in known_names}
    seen = {}
    for ev in events:
        if ev["ts"] < now - days * 86400 or ev["type"] not in TYPES:
            continue
        for m in CAND_RX.finditer(ev["title"]):
            name = m.group(1).strip()
            if name.lower() in known or len(name) < 8:
                continue
            d = seen.setdefault((name, ev["iso3"][0]), {"events": {}, "domains": set()})
            d["events"][ev["id"]] = ev["url"]
            d["domains"].update(ev.get("domains", []))
    out = [{"name": n, "iso3": c, "n_events": len(d["events"]), "n_domains": len(d["domains"]), "sample_urls": list(d["events"].values())[:3]}
           for (n, c), d in seen.items() if len(d["events"]) >= min_events and len(d["domains"]) >= min_domains]
    return sorted(out, key=lambda x: -x["n_events"])[:50]


def _slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60]


def draft_profiles(cands, events):
    """Organisation drafts for the owner's one-click approval (data/review_candidates.json). Facts only: the name as
    it appears in headlines, its country, and the headlines that mention it. No ideology tag, summary or claim is
    written automatically; the reviewer adds those if the sources support them. People are never drafted."""
    by_url = {e["url"]: e for e in events}
    out = []
    for c in cands:
        n = c["name"]
        agency = re.search(r"\b(?:Ministry|Agency|Police|Army|Forces|Guard|Commission|Service|Directorate|Bureau|Command)\b", n)
        typ = "party" if re.search(r"\bParty\b", n) else "agency" if agency else "group"
        heads = [{"title": by_url[u]["title"], "url": u, "source": by_url[u].get("source", "")} for u in c["sample_urls"] if u in by_url]
        out.append({**c, "country": NAMES.get(c["iso3"], c["iso3"]), "headlines": heads,
                    "draft": {"id": _slug(n) + "-" + c["iso3"].lower(), "name": n, "type": typ, "iso3": c["iso3"], "aliases": [], "ideology": [],
                              "summary": "", "claims": [], "sources": c["sample_urls"], "status": "active"}})
    return out
