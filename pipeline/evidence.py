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


ARCH_FIELDS = ("id", "ts", "updated", "iso3", "places", "place_names", "type", "sev", "title", "url", "source", "n_src", "n_syndicated", "n_articles",
               "evidence", "basis", "country_from", "place_from", "tags", "recovery", "lang", "domains", "syndicated_domains")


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
