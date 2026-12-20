"""Legislative monitor: bills that touch civil liberties, tracked by stage. Descriptive only, never scored.

Pilot jurisdiction: Canada (federal), from LEGISinfo's machine-readable feed (Parliament of Canada). Each jurisdiction
is an adapter that returns the same record shape, so other legislatures (with different stages) can be added without
assuming a Westminster process. A category means a bill's title touches that subject; it is not a judgement that the
bill is authoritarian, and a proposed bill is never treated as law in force."""
import json
import re

from .util import NotModified, http_get, log

CATEGORIES = {
    "emergency_powers": ("Emergency powers", r"emergenc\w*|martial|war measures"),
    "surveillance_privacy": ("Surveillance and privacy", r"privacy|surveillance|lawful access|interception|personal information|data protection|biometric|cyber ?security"),
    "assembly_protest": ("Protest and assembly", r"protest\w*|assembl\w*|demonstrat\w*|blockade\w*|critical infrastructure|picket\w*"),
    "elections": ("Elections and democratic process", r"elections?\b|electoral|electors?\b|referend\w*|voting|ballots?\b|political financing|third.party advertising"),
    "courts_justice": ("Courts and judicial independence", r"judges? act|judicial|supreme court|federal courts?|charter of rights|notwithstanding|constitution"),
    "policing_security": ("Policing, national security and borders", r"police|rcmp|csis|security intelligence|national security|border|foreign interference|terroris\w*|peace officers?"),
    "information": ("Access to information and media", r"access to information|freedom of information|broadcast\w*|online news|online harms|media|journalis\w*|telecommunications"),
    "labour": ("Labour rights", r"labou?r code|strike\w*|lock.?out|collective bargaining|back.to.work|unions?|employment equity"),
    "minority_rights": ("Equality and minority rights", r"human rights|discrimin\w*|hate|indian act|indigenous|first nations|inuit|métis|metis|official languages|gender|equality|accessib\w*|anti.racism"),
    "immigration_citizenship": ("Immigration and citizenship", r"citizenship|immigra\w*|refugee\w*|asylum|deport\w*"),
    "expedited_procedure": ("Debate limited by time allocation or closure (procedural record)", r"(?!x)x"),
    "oversight": ("Government oversight and ethics", r"ethics|conflict of interest|lobby\w*|auditor|ombuds\w*|parliamentary officers?|whistleblow\w*|accountability|transparency"),
}
_RX = {k: re.compile(r"\b(?:" + rx + r")", re.I) for k, (_, rx) in CATEGORIES.items()}


def categories(title):
    return [k for k, rx in _RX.items() if rx.search(title or "")]


def _stage_ca(b):
    """WWAM stage for a LEGISinfo bill, from the official status (kept alongside as `status`)."""
    s = (b.get("StatusNameEn") or "").lower()
    if b.get("ReceivedRoyalAssent") or "royal assent" in s:
        return "enacted"            # Royal Assent; coming into force can be later and is not tracked yet
    if "defeated" in s:
        return "defeated"
    if "not proceeded" in s or b.get("IsDroppedFromSenateOrderPaper"):
        return "not_proceeded"
    if "outside the order of precedence" in s:
        return "introduced"
    if "committee" in s or "report stage" in s:
        return "committee"
    if "third reading" in s:
        return "third_reading"
    if "second reading" in s:
        return "second_reading"
    return "introduced"


def _date(v):
    return v[:10] if v and not v.startswith("0001") else None


def canada_federal(cfg, cache=None):
    url = cfg.get("url", "https://www.parl.ca/legisinfo/en/bills/json")
    raw = http_get(url, headers={"Accept": "application/json"}, timeout=60, retries=2, cache=cache)
    bills = json.loads(raw)
    out = []
    for b in bills:
        if b.get("IsProForma"):
            continue
        title = (b.get("ShortTitleEn") or "").strip() or (b.get("LongTitleEn") or "").strip()
        cats = categories((b.get("LongTitleEn") or "") + " " + (b.get("ShortTitleEn") or ""))
        if not cats:
            continue
        sess = f"{b.get('ParliamentNumber')}-{b.get('SessionNumber')}"
        dates = {"introduced": _date(b.get("PassedHouseFirstReadingDateTime") if b.get("IsHouseBill") else b.get("PassedSenateFirstReadingDateTime")),
                 "passed_house": _date(b.get("PassedHouseThirdReadingDateTime")), "passed_senate": _date(b.get("PassedSenateThirdReadingDateTime")),
                 "royal_assent": _date(b.get("ReceivedRoyalAssentDateTime"))}
        stage_dates = [v for k, v in b.items() if k.startswith(("Passed", "Received")) and k.endswith("DateTime") and _date(v)]
        out.append({"jurisdiction": "CA-federal", "id": f"CA-{sess}-{b['NumberCode']}", "number": b["NumberCode"], "session": sess,
                    "title": title, "long_title": (b.get("LongTitleEn") or "").strip(), "type": b.get("BillDocumentTypeNameEn"),
                    "status": b.get("StatusNameEn"), "stage": _stage_ca(b), "categories": cats, "dates": dates,
                    "latest": max(_date(v) for v in stage_dates) if stage_dates else dates["introduced"],
                    "sponsor": (b.get("SponsorPersonName") or "").strip() or None, "sponsor_role": b.get("SponsorAffiliationTitleEn"),
                    "url": f"https://www.parl.ca/legisinfo/en/bill/{sess}/{b['NumberCode']}"})
    out.sort(key=lambda x: x["latest"] or "", reverse=True)
    return out


_MONTHS = {m: i for i, m in enumerate(("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
                                         "november", "december"), 1)}
PROCEDURE = {"Time allocated": "time allocation", "Moved closure": "closure", "Closure": "closure",
             "Discharge the Order of referral to Committee": "committee referral discharged"}


def _strip(h):
    import html
    return html.unescape(re.sub(r"<[^>]+>", "", h or "")).strip()


def _date_long(v):
    m = re.match(r"([A-Za-z]+) (\d{1,2}), (\d{4})", (v or "").strip())
    return f"{m.group(3)}-{_MONTHS[m.group(1).lower()]:02d}-{int(m.group(2)):02d}" if m and m.group(1).lower() in _MONTHS else None


def _stage_on(events):
    """WWAM stage for an Ontario bill from the Assembly's own status table (Ontario has no Senate; Royal Assent
    usually follows third reading closely, and coming into force is set separately and not tracked here)."""
    if any(e["event"].startswith("Royal Assent") for e in events):
        return "enacted"
    if any(e["outcome"].lower() in ("lost", "defeated", "negatived") for e in events):
        return "defeated"
    if any(e["stage"] == "Third Reading" and e["outcome"].lower().startswith("carried") for e in events):
        return "passed"
    last = events[-1] if events else {"stage": "", "event": ""}
    if last["event"].startswith("Ordered for Third Reading") or last["stage"] == "Third Reading":
        return "third_reading"
    if last["event"].startswith(("Ordered referred to", "Reported", "Consideration of a Bill", "Report adopted")) or last["committee"] not in ("", "-"):
        return "committee"
    if last["stage"] == "Second Reading":
        return "second_reading"
    return "introduced"


def ontario(cfg, cache=None):
    """Legislative Assembly of Ontario: the "current bills" page (every bill of the session with the Assembly's
    status table). Excerpts are used under the Assembly's permission for fair, non-commercial use with credit."""
    url = cfg.get("url", "https://www.ola.org/en/legislative-business/bills/current")
    raw = http_get(url, timeout=60, retries=2, cache=cache)
    page = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw
    out = []
    for row in page.split('<div class="views-row">')[1:]:
        m = re.search(r'<h2[^>]*><a href="(/en/legislative-business/bills/parliament-(\d+)/session-(\d+)/bill-([\w-]+))"[^>]*>(.*?)</a>', row, re.S)
        if not m:
            continue
        head = _strip(m.group(5))
        hm = re.match(r"Bill (\w+),\s*(.+)", head)
        number, title = (hm.group(1), hm.group(2)) if hm else (m.group(4), head)
        cats = categories(title)
        evs = []
        for a, b, c, d, e in re.findall(r"<tr><td>(.*?)</td><td>(.*?)</td><td>(.*?)</td><td>(.*?)</td><td>(.*?)</td>", row, re.S):
            link = re.search(r"href=['\"](/en/legislative-business/votes-search/[^'\"]+)['\"]", c + d)
            evs.append({"date": _date_long(_strip(a)), "stage": _strip(b), "event": _strip(c), "outcome": _strip(d).replace("-", "") or "",
                        "committee": _strip(e), **({"record": "https://www.ola.org" + link.group(1)} if link else {})})
        evs = [x for x in evs if x["date"]][::-1]          # the Assembly lists newest first; keep same-day order chronological
        evs.sort(key=lambda x: x["date"])
        if any(x["event"] in ("Time allocated", "Moved closure", "Closure") for x in evs):
            cats = cats + ["expedited_procedure"]           # from the official procedural record, whatever the title says
        if not cats:
            continue
        sponsors = [_strip(x) for x in re.findall(r'field--name-field-full-name-by-last-name[^>]*>(.*?)</div>', row, re.S)]
        sess = f"{m.group(2)}-{m.group(3)}"
        first = next((x["date"] for x in evs if x["stage"] == "First Reading"), evs[0]["date"] if evs else None)
        third = next((x["date"] for x in evs if x["stage"] == "Third Reading" and x["outcome"].lower().startswith("carried")), None)
        assent = next((x["date"] for x in evs if x["event"].startswith("Royal Assent")), None)
        proc = sorted({PROCEDURE[x["event"]] for x in evs if x["event"] in PROCEDURE})
        last = evs[-1] if evs else None
        out.append({"jurisdiction": "CA-ON", "id": f"CA-ON-{sess}-{number}", "number": f"Bill {number}", "session": sess, "title": title,
                    "long_title": title, "type": None, "status": f"{last['stage']}: {last['event']}" + (f" ({last['outcome']})" if last and last["outcome"] else "") if last else None,
                    "stage": _stage_on(evs), "categories": cats,
                    "dates": {"introduced": first, "passed_house": third, "passed_senate": None, "royal_assent": assent},
                    "latest": last["date"] if last else first, "sponsor": "; ".join(sponsors) or None, "sponsor_role": "Member of Provincial Parliament",
                    "procedure": proc, "events": evs[-10:], "url": "https://www.ola.org" + m.group(1)})
    if not out and 'views-row' not in page:
        raise ValueError("Ontario bills page had no bill list (layout changed?)")
    out.sort(key=lambda x: x["latest"] or "", reverse=True)
    return out


ADAPTERS = {"CA-federal": ("Canada (federal Parliament)", "LEGISinfo, Parliament of Canada", canada_federal, "https://www.parl.ca/legisinfo/"),
            "CA-ON": ("Ontario (Legislative Assembly)", "Legislative Assembly of Ontario", ontario, "https://www.ola.org/en/legislative-business/bills/current")}


def collect(cfg, previous, cache=None):
    """Fetch every configured jurisdiction; a failing source keeps its previous records (marked stale)."""
    juris, bills = [], []
    prev_by = {}
    for b in (previous or {}).get("bills", []):
        prev_by.setdefault(b["jurisdiction"], []).append(b)
    for jid in cfg.get("jurisdictions", ["CA-federal"]):
        name, source, fn, src_url = ADAPTERS[jid]
        try:
            recs = fn(cfg.get(jid, {}), cache)
            juris.append({"id": jid, "name": name, "source": source, "source_url": src_url, "ok": True, "bills": len(recs)})
        except NotModified:
            recs = prev_by.get(jid, [])
            juris.append({"id": jid, "name": name, "source": source, "source_url": src_url, "ok": True, "bills": len(recs), "unchanged": True})
        except Exception as e:
            log("legislation", jid, "failed:", e)
            recs = prev_by.get(jid, [])
            juris.append({"id": jid, "name": name, "source": source, "source_url": src_url, "ok": False, "error": str(e)[:120], "bills": len(recs), "stale": True})
        bills += recs
    return {"jurisdictions": juris, "bills": bills,
            "categories": {k: v[0] for k, v in CATEGORIES.items()},
            "stages": {"introduced": "Introduced", "second_reading": "Second reading", "committee": "In committee or report stage",
                       "third_reading": "Third reading", "passed": "Passed third reading, awaiting Royal Assent",
                       "enacted": "Royal Assent (enacted; may not yet be in force)",
                       "defeated": "Defeated", "not_proceeded": "Not proceeded with"},
            "note": "Descriptive tracking of bills whose titles touch civil liberties. Never scored. A category is a subject, "
                    "not a judgement; proposed bills are not law."}
