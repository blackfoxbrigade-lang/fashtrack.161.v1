"""Evidence metadata for each published event, and the permanent monthly event archive (headlines and links only).

Evidence status is deterministic and describes reporting, not truth:
  corroborated      reported by two or more independent outlets (syndicated copies excluded)
  syndicated_only   one original report reproduced by other outlets (copies are not corroboration)
  single_report     one outlet; unconfirmed
Every event is machine classified; `basis` says whether rules, the English model or the multilingual model decided.
`scoring` says whether the event counts toward its country's score, its weight and why not when it does not.
Disputes, corrections and retractions are not detected automatically yet: they enter through the corrections log."""
import json
import os

from . import scoring

STATUS_TEXT = {"corroborated": "Independently corroborated", "syndicated_only": "One report, reproduced by other outlets",
               "single_report": "Single report (unconfirmed)"}


def status(e):
    n = len(e.get("domains") or [1])
    if n >= 2:
        return "corroborated"
    return "syndicated_only" if e.get("syndicated") else "single_report"


def legacy_count(e):
    """True when some of the event's outlets were merged before 1.2, when syndicated copies were not told apart. After
    1.2 every merge records one more article and at most one more outlet, so more outlets than articles (or several
    outlets and no article count at all) means part of the merging happened earlier."""
    n_dom = len(e.get("domains") or [])
    return n_dom > 1 and ("titles_n" not in e or n_dom + len(e.get("syndicated") or []) > e.get("articles", 1))


def fields(e, now, sc, legacy_ids=()):
    w_days, hl = sc["window_days"], sc["half_life_days"]
    if e["type"] not in scoring.IND:
        counts, why = False, "context story: not one of the five scored indicators"
    elif e.get("recovery"):
        counts, why = False, "recovery story: shown separately, never subtracted from or added to deterioration"
    elif e.get("lang") and e["lang"] not in sc.get("languages_enabled", ["en"]):
        counts, why = False, f"language '{e['lang']}' has not qualified for scoring yet"
    elif e["ts"] < now - w_days * 86400:
        counts, why = False, f"older than the {w_days}-day window"
    else:
        counts, why = True, None
    n = e.get("n_override") or len(e.get("domains") or [1])
    age = max(0.0, (now - e["ts"]) / 86400)
    out = {"evidence": status(e), "basis": "multilingual model" if e.get("lang") else "model" if e.get("nli") is not None else "rules",
           "domains": list(e.get("domains") or [])[:12], "syndicated_domains": list(e.get("syndicated") or [])[:12],
           "updated": e.get("updated", e["ts"]),
           "scoring": {"counts": counts, **({"reason": why} if why else {}), "severity": e["sev"],
                       "corroboration_factor": round(min(1.0, 0.5 + 0.25 * n), 2), "recency_factor": round(0.5 ** (age / hl), 3),
                       "weight": round(scoring.ev_weight(e, now, hl), 3) if counts else 0}}
    if e["id"] in legacy_ids:
        out["legacy_outlet_count"] = True
    return out


# Event lifecycle (directive 6.1). Derived every run from recorded facts; never resolved automatically. Precedence:
# a correction-log entry, then reported developments (possible, for readers to check), then the reporting itself.
LIFECYCLE_TEXT = {
    "retracted": "Retracted (corrections log)", "corrected": "Corrected (corrections log)", "superseded": "Superseded (corrections log)",
    "disputed": "Disputed: a later report denies or disputes it (unverified)", "possibly_reversed": "A later report describes a reversal (unverified)",
    "primary_source_supported": "Supported by an official source", "corroborated": "Independently corroborated",
    "unconfirmed": "Unconfirmed: one original report",
}
_OFFICIAL = None


def _official(url):
    import re
    global _OFFICIAL
    if _OFFICIAL is None:
        # government domains (gov, gov.uk, gouv.fr, gob.mx, govt.nz, go.jp, gc.ca, canada.ca), parliaments, courts and
        # intergovernmental bodies, recognised by the end of the host name
        _OFFICIAL = re.compile(r"^https?://(?:[\w-]+\.)*(?:(?:gov|gouv|gob|govt|go)\.[a-z]{2}|gov|mil|gc\.ca|canada\.ca|parl\.[a-z.]+|"
                               r"parliament\.[a-z.]+|legislature\.[a-z.]+|assembly\.[a-z.]+|courts?\.[a-z.]+|un\.org|ohchr\.org|europa\.eu|"
                               r"coe\.int|osce\.org)(?:[/:]|$)", re.I)
    return bool(_OFFICIAL.match(url or ""))


def lifecycle(e, followups=(), corrections=()):
    """(state, signals). `corrections`: corrections-log entries for this event ({"event": id, "action": ...});
    `followups`: later reports linked by evidence.followups (kind: reversal, dispute, confirmation, correction)."""
    signals = ["machine classified"]
    for c in corrections:
        act = (c.get("action") or "").lower()
        if act in ("retracted", "corrected", "superseded"):
            return act, signals + [f"corrections log, {c.get('date', '')}".strip(", ")]
    kinds = {f.get("kind") for f in followups}
    st = status(e)
    if _official(e.get("url")):
        signals.append("official source")
    if "dispute" in kinds:
        return "disputed", signals + ["later report disputes it"]
    if "reversal" in kinds:
        return "possibly_reversed", signals + ["later report describes a reversal"]
    if _official(e.get("url")):
        return "primary_source_supported", signals
    return ("corroborated" if st == "corroborated" else "unconfirmed"), signals


LEAN_FIELDS = ("id", "ts", "iso3", "places", "type", "sev", "title", "url", "source", "n_src", "evidence", "lifecycle", "ideo", "tags", "inst",
               "recovery", "lang",
               "n_followups")


def lean(e):
    """The fields the app's lists and filters use; empty values are left out (a missing field means none)."""
    return {k: e[k] for k in LEAN_FIELDS if k in e and e[k] not in (None, [], "")}


ARCH_FIELDS = ("id", "ts", "updated", "iso3", "places", "place_names", "type", "sev", "title", "url", "source", "n_src", "n_syndicated", "n_articles",
               "evidence", "basis", "scoring", "legacy_outlet_count", "country_from", "place_from", "tags", "inst", "ideo", "recovery", "lang", "domains",
               "syndicated_domains", "followups", "follows")


def shard(eid):
    c = (eid or "_")[0].lower()
    return c if c.isalnum() else "_"


def archive_events(d, events_out, generated, versions):
    """Upsert today's published events into state/archive/events/YYYY-MM/<first character of id>.json (month of first
    report; about 120 events a day make a month 2 MB, so each month is split in up to 36 shards and the event page loads
    one small file). Records are updated while an event is still published and then kept as last published, with the
    methodology version that last described them. Returns the relative paths of all shard files."""
    from datetime import UTC, datetime
    by_f = {}
    for e in events_out:
        mo = datetime.fromtimestamp(e["ts"], UTC).strftime("%Y-%m")
        by_f.setdefault((mo, shard(e["id"])), []).append(e)
    for (mo, sh), evs in by_f.items():
        os.makedirs(os.path.join(d, mo), exist_ok=True)
        p = os.path.join(d, mo, sh + ".json")
        try:
            with open(p, encoding="utf-8") as f:
                m = json.load(f)
        except (OSError, ValueError):
            m = {"month": mo, "shard": sh, "note": "Last published record of every event first reported this month whose id starts with "
                                                   f"'{sh}': headline, link and evidence metadata only (no article text).", "events": {}}
        for e in evs:
            rec = {k: e[k] for k in ARCH_FIELDS if k in e and e[k] not in (None, [], "")}
            rec["last_published"], rec["methodology_version"] = generated, versions.get("methodology_version")
            m["events"][e["id"]] = rec
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(m, f, ensure_ascii=False, separators=(",", ":"))
        os.replace(tmp, p)
    out = []
    for mo in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if os.path.isdir(os.path.join(d, mo)):
            out += [f"{mo}/{fn}" for fn in sorted(os.listdir(os.path.join(d, mo))) if fn.endswith(".json")]
    return out


# ---- possible follow-up reports (directive 4.4): linked for readers, never used to resolve or rescore anything ----
import re as _re  # noqa: E402

FOLLOWUP = {
    "reversal": r"releas\w*|freed|acquit\w*|overturn\w*|struck down|strikes down|quash\w*|revers\w*|withdr[ae]w\w*|drops? charges|"
                r"charges dropped|"
                r"lift\w* (?:the )?(?:ban|curfew|state of emergency|emergency|restrictions?)|reinstat\w*|restor\w*|pardon\w*|"
                r"back(?:s|ed)? down|u-turn|scrap\w*",
    "confirmation": r"convict\w*|sentenc\w*|upheld|uphold\w*|found guilty|charged|indict\w*|confirm\w*|ruled|verdict",
    "dispute": r"den(?:y|ies|ied)|disput\w*|rejects? (?:claims?|reports?|allegations?)|refut\w*|false|misleading",
    "correction": r"retract\w*|correction|corrected|clarif\w*",
}
_FU = {k: _re.compile(r"\b(?:" + v + r")\b", _re.I) for k, v in FOLLOWUP.items()}


def followup_kind(title):
    for k, rx in _FU.items():
        if rx.search(title or ""):
            return k
    return None


def followups(events, max_days=60, min_gap_hours=12, limit=5):
    """Later reports that share concrete anchors with an earlier event (same country; at least two shared proper names;
    ordinary words, numbers, places and names frequent in that country's coverage do not count) and whose headline
    signals a development: reversal, confirmation, dispute or correction. Returns {event id: [later reports]}.
    These are candidates for readers to check, never a resolution: nothing is rescored or marked resolved."""
    from .languages import _stem, anchors
    ev = [e for e in events if e.get("type") not in ("drop", "unreviewed", "candidate")]
    # Title Case headlines capitalise ordinary words; a word that also appears in lower case anywhere in the corpus is
    # an ordinary word, not a name (proper names such as Okorocha or Comey almost never do)
    ordinary = {_stem(w) for e in ev for w in _re.findall(r"(?<![\w'’])[a-zà-ÿ][\w-]{3,}", e.get("title", ""))}
    by_c, freq = {}, {}
    for e in ev:
        a = anchors(e)
        a["names"] = a["names"] - ordinary
        e["_a"] = a
        for c in e["iso3"]:
            by_c.setdefault(c, []).append(e)
            for n in a["names"]:
                freq[(c, n)] = freq.get((c, n), 0) + 1
    out = {}
    for c, lst in by_c.items():
        lst.sort(key=lambda e: e["ts"])
        common = {n for (cc, n), k in freq.items() if cc == c and k > max(8, 0.05 * len(lst))}
        for i, e in enumerate(lst):
            ea = e["_a"]
            names_e = ea["names"] - common
            for f in lst[i + 1:]:
                dt = f["ts"] - e["ts"]
                if dt < min_gap_hours * 3600:
                    continue
                if dt > max_days * 86400:
                    break
                if e.get("cluster") and e.get("cluster") == f.get("cluster"):
                    continue
                kind = followup_kind(f["title"])
                if not kind or followup_kind(e["title"]) == kind == "confirmation":
                    continue
                fa = f["_a"]
                strong = len(names_e & (fa["names"] - common))          # places can come from an outlet's home city, so names only
                if strong >= 2:
                    lst_out = out.setdefault(e["id"], [])
                    if len(lst_out) < limit and all(x["id"] != f["id"] for x in lst_out):
                        lst_out.append({"id": f["id"], "ts": f["ts"], "title": f["title"], "url": f["url"], "source": f["source"], "kind": kind})
    for e in ev:
        e.pop("_a", None)
    return out
