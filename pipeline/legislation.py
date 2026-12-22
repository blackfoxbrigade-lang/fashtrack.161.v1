"""Legislative monitor: bills that touch civil liberties, tracked by stage. Descriptive only, never scored.

Pilot jurisdiction: Canada (federal), from LEGISinfo's machine-readable feed (Parliament of Canada). Each jurisdiction
is an adapter that returns the same record shape, so other legislatures (with different stages) can be added without
assuming a Westminster process. A category means a bill's title touches that subject; it is not a judgement that the
bill is authoritarian, and a proposed bill is never treated as law in force."""
import json
import re

from .util import NotModified, http_get, log

CATEGORIES = {
    "emergency_powers": ("Emergency powers", r"emergenc\w*\b(?!\s+(?:department|care|room|health|medical|ambulance|\"?911))|martial|war measures"),
    "surveillance_privacy": ("Surveillance and privacy", r"privacy|surveillance|lawful access|interception|investigatory powers|personal information|data protection|biometric|cyber ?security"),
    "assembly_protest": ("Protest and assembly", r"protest\w*|public order|(?<!national )(?<!legislative )(?<!general )(?<!house of )assembl\w*|demonstrat\w*|blockade\w*|critical infrastructure|picket\w*"),
    "elections": ("Elections and democratic process", r"elections?\b|electoral|electors?\b|referend\w*|voting|ballots?\b|political financing|third.party advertising"),
    "courts_justice": ("Courts and judicial independence", r"judges? act|judicial|supreme court|federal courts?|charter of rights|notwithstanding|constitution"),
    "policing_security": ("Policing, national security and borders", r"police|policing|rcmp|csis|security intelligence|national security|(?<!cross-)border|foreign interference|terroris\w*|peace officers?"),
    "information": ("Access to information and media", r"access to information|freedom of information|broadcast\w*|online news|online harms|media|journalis\w*|telecommunications"),
    "labour": ("Labour rights", r"labou?r code|strike\w*|lock.?out|collective bargaining|back.to.work|unions?|employment equity"),
    "minority_rights": ("Equality and minority rights", r"human rights|discrimin\w*|hate|indian act|indigenous|first nations|inuit|métis|metis|official languages|gender|equality|accessib\w*\b(?!\s+(?:child|health|housing|transit|care))|disabilit\w*|2slgbt\w*|lgbt\w*|sexual orientation|anti.racism"),
    "immigration_citizenship": ("Immigration and citizenship", r"citizenship|immigra\w*|refugee\w*|asylum|deport\w*"),
    "expedited_procedure": ("Debate limited by time allocation or closure (procedural record)", r"(?!x)x"),
    "fast_passage": ("All stages to Royal Assent within 3 days (official dates)", r"(?!x)x"),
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
        sess = f"{b.get('ParliamentNumber')}-{b.get('SessionNumber')}"
        dates = {"introduced": _date(b.get("PassedHouseFirstReadingDateTime") if b.get("IsHouseBill") else b.get("PassedSenateFirstReadingDateTime")),
                 "passed_house": _date(b.get("PassedHouseThirdReadingDateTime")), "passed_senate": _date(b.get("PassedSenateThirdReadingDateTime")),
                 "royal_assent": _date(b.get("ReceivedRoyalAssentDateTime"))}
        days = _days(dates["introduced"], dates["royal_assent"]) if dates["introduced"] and dates["royal_assent"] else None
        if fast(title, days):
            cats = cats + ["fast_passage"]
        if not cats:
            continue
        stage_dates = [v for k, v in b.items() if k.startswith(("Passed", "Received")) and k.endswith("DateTime") and _date(v)]
        out.append({"jurisdiction": "CA-federal", "id": f"CA-{sess}-{b['NumberCode']}", "number": b["NumberCode"], "session": sess,
                    "title": title, "long_title": (b.get("LongTitleEn") or "").strip(), "type": b.get("BillDocumentTypeNameEn"),
                    "status": b.get("StatusNameEn"), "stage": _stage_ca(b), "categories": cats, "dates": dates,
                    "latest": max(_date(v) for v in stage_dates) if stage_dates else dates["introduced"],
                    "sponsor": (b.get("SponsorPersonName") or "").strip() or None, "sponsor_role": b.get("SponsorAffiliationTitleEn"), "days_to_assent": days,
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
        f0 = next((x["date"] for x in evs if x["stage"] == "First Reading"), None)
        ra = next((x["date"] for x in evs if x["event"].startswith("Royal Assent")), None)
        days = _days(f0, ra) if f0 and ra else None
        if fast(title, days):
            cats = cats + ["fast_passage"]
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
                    "procedure": proc, "days_to_assent": days, "events": evs[-10:], "url": "https://www.ola.org" + m.group(1)})
    if not out and 'views-row' not in page:
        raise ValueError("Ontario bills page had no bill list (layout changed?)")
    out.sort(key=lambda x: x["latest"] or "", reverse=True)
    return out


def _date_any(v):
    """'November 4, 2025 afternoon', 'on October 28, 2025', 'Oct 30, 2025' -> ISO date (None when no date)."""
    m = re.search(r"([A-Za-z]{3,9})\.? (\d{1,2}), (\d{4})", v or "")
    if not m:
        return None
    mon = next((i for name, i in _MONTHS.items() if name.startswith(m.group(1).lower()[:3])), None)
    return f"{m.group(3)}-{mon:02d}-{int(m.group(2)):02d}" if mon else None


def _stage_ab(steps):
    names = [x["stage"] for x in steps if x["date"]]
    if any(x["status"].lower() in ("defeated", "negatived", "lost") for x in steps):
        return "defeated"
    if "Royal Assent" in names:
        return "enacted"
    if any(x["stage"] == "Third Reading" and x["status"].lower().startswith("passed") for x in steps):
        return "passed"
    if "Third Reading" in names:
        return "third_reading"
    if "Committee of the Whole" in names:
        return "committee"
    if "Second Reading" in names:
        return "second_reading"
    return "introduced"


def alberta(cfg, cache=None, previous=()):
    """Legislative Assembly of Alberta: the current session's bill list, then each bill's page (stages with dates,
    Royal Assent and coming into force). Bill pages are refetched at most once a day and at most `max_details` per
    run; finished bills (in force) are not refetched. Non-commercial use with acknowledgement, not an official
    version (assembly.ab.ca disclaimer)."""
    import time as _t
    base = "https://www.assembly.ab.ca"
    raw = http_get(cfg.get("url", base + "/assembly-business/bills/bills-by-legislature"), timeout=60, retries=2, cache=cache)
    page = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw
    sess = re.search(r"legid=(\d+)_(\d+)", page)
    sess = f"{sess.group(1)}-{sess.group(2)}" if sess else None
    items, kind = [], None
    for m in re.finditer(r'<div class="header">([^<]+)</div>|<a href="/assembly-business/bills/bill\?billinfoid=(\d+)[^"]*">([^<]+)</a></div><div>([^<]*)</div>', page):
        if m.group(1):
            kind = _strip(m.group(1))
        else:
            items.append({"bid": m.group(2), "number": _strip(m.group(3)).replace("\xa0", " "), "title": _strip(m.group(4)), "type": kind})
    if not items:
        raise ValueError("Alberta bill list had no bills (layout changed?)")
    prev = {b.get("source_id"): b for b in previous or []}
    now, fetched = _t.time(), 0
    out = []
    for it in items:
        old = prev.get(it["bid"])
        final = old and old.get("in_force")
        due = not old or (not final and now - old.get("detail_fetched", 0) >= 86400)
        steps, info = (old or {}).get("events_raw", []), old or {}
        if due and fetched < cfg.get("max_details", 40):
            try:
                d = http_get(f"{base}/assembly-business/bills/bill?billinfoid={it['bid']}&from=bills", timeout=40, retries=1)
                d = d.decode("utf-8", "replace") if isinstance(d, bytes) else d
                fetched += 1
                steps = []
                for blk in re.split(r'<div class="b_header">', d)[1:]:
                    st = _strip((re.search(r'class="b_readingtitle">(.*?)</div>', blk) or [None, ""])[1])
                    for when, status in re.findall(r'class="rwd-hide">(.*?)</span></div>\s*<div class="b_status">(.*?)</div>', blk, re.S):
                        steps.append({"date": _date_any(_strip(when)), "when": _strip(when), "stage": st, "status": _strip(status)})
                sp = re.search(r"<div>Sponsor</div>\s*<div>(.*?)</div>", d, re.S)
                info = {"sponsor": _strip(sp.group(1)) if sp else None, "detail_fetched": now}
                _t.sleep(cfg.get("pause_seconds", 0.3))
            except Exception as e:                       # keep the previous detail; the list itself was fetched
                log("legislation CA-AB bill", it["bid"], "failed:", e)
        cif = next((x for x in steps if x["stage"] == "Comes into Force"), None)
        dated = [x for x in steps if x["date"] and x["stage"] != "Comes into Force"]
        first = next((x["date"] for x in dated if x["stage"] == "First Reading"), None)
        assent = next((x["date"] for x in dated if x["stage"] == "Royal Assent"), None)
        days = (_days(first, assent)) if first and assent else None
        cats = categories(it["title"]) + (["fast_passage"] if fast(it["title"], days) else [])
        rec = {"jurisdiction": "CA-AB", "id": f"CA-AB-{sess}-{it['number'].replace('Bill ', '')}", "source_id": it["bid"], "number": it["number"],
               "session": sess, "title": it["title"], "long_title": it["title"], "type": it["type"],
               "status": (f"{dated[-1]['stage']}: {dated[-1]['status']}" if dated else None), "stage": _stage_ab(steps), "categories": cats,
               "dates": {"introduced": first, "passed_house": next((x["date"] for x in dated if x["stage"] == "Third Reading" and x["status"].lower().startswith("passed")), None),
                         "passed_senate": None, "royal_assent": assent},
               "latest": dated[-1]["date"] if dated else None, "sponsor": info.get("sponsor"), "sponsor_role": "Member of the Legislative Assembly",
               "days_to_assent": days, "in_force": (cif["when"] + (" (" + cif["status"].strip() + ")" if cif["status"].strip() else "")) if cif else None,
               "events": [{"date": x["date"], "stage": x["stage"], "event": x["status"] or "recorded", "outcome": "", "committee": "-"} for x in dated][-10:],
               "detail_fetched": info.get("detail_fetched", 0), "url": f"{base}/assembly-business/bills/bill?billinfoid={it['bid']}"}
        rec["events_raw"] = steps                      # kept in state to avoid refetching; removed from the published file
        out.append(rec if cats else {**rec, "hidden": True})
    out.sort(key=lambda x: x["latest"] or "", reverse=True)
    return out


BC_TYPES = {1: "Government Bill", 2: "Members' Bill", 3: "Private Bill"}


def british_columbia(cfg, cache=None):
    """Legislative Assembly of British Columbia, from the data service its own website uses (api.lims.leg.bc.ca;
    undocumented, so a change there raises an error and the previous records are kept). The latest session with a
    start date is used; when that Parliament has been dissolved, bills not given Royal Assent are recorded as not
    proceeded with (they died on the order paper). Factual bill metadata only, with credit and official links."""
    api = cfg.get("api", "https://api.lims.leg.bc.ca")
    q = {"query": "query { allParliaments(orderBy: NUMBER_DESC, first: 2) { nodes { number id startDate endDate "
                  "sessionsByParliamentId(orderBy: NUMBER_DESC) { nodes { number id startDate endDate annotation } } } } }"}
    from .util import http_post_json
    parls = http_post_json(api + "/graphql", q, timeout=60)["data"]["allParliaments"]["nodes"]
    pick = next(((p, se) for p in parls for se in p["sessionsByParliamentId"]["nodes"] if se.get("startDate")), None)
    if not pick:
        raise ValueError("no BC session with a start date")
    par, se = pick
    ended = bool(se.get("endDate"))
    raw = http_get(f"{api}/pdms/bills/progress-of-bills/{se['id']}", headers={"Accept": "application/json"}, timeout=60, retries=2, cache=cache)
    bills = json.loads(raw)
    suf = lambda n: {1: "st", 2: "nd", 3: "rd"}.get(n if n < 20 else n % 10, "th")  # noqa: E731
    base = f"https://www.leg.bc.ca/parliamentary-business/overview/{par['number']}{suf(par['number'])}-parliament/{se['number']}{suf(se['number'])}-session/bills"
    out = []
    for b in bills:
        if b.get("ruledOutOfOrder"):
            continue
        d = {"first": b.get("firstReading"), "second": b.get("secondReading"), "committee": b.get("committeeReading"), "report": b.get("reportReading"),
             "third": b.get("thirdReading"), "assent": b.get("royalAssent")}
        days = _days(d["first"], d["assent"]) if d["first"] and d["assent"] else None
        cats = categories(b.get("title") or "") + (["fast_passage"] if fast(b.get("title"), days) else [])
        if not cats:
            continue
        stage = ("enacted" if d["assent"] else "not_proceeded" if ended else "passed" if d["third"] else "committee" if d["committee"] or d["report"]
                 else "second_reading" if d["second"] else "introduced")
        files = (b.get("files") or {}).get("nodes") or []
        last = files[-1] if files else None
        url = f"{base}/{last['path'].split('/')[-2]}/{last['fileName']}" if last and last.get("path") and last.get("fileName") else f"{base}/progress-of-bills"
        prefix = {2: "M ", 3: "Pr "}.get(b.get("billTypeId"), "")
        steps = [(k, v) for k, v in (("First reading", d["first"]), ("Second reading", d["second"]), ("Committee", d["committee"]), ("Report", d["report"]),
                                     ("Third reading", d["third"]), ("Royal Assent", d["assent"])) if v]
        out.append({"jurisdiction": "CA-BC", "id": f"CA-BC-{par['number']}-{se['number']}-{prefix.strip()}{b['billNumber']}", "number": f"Bill {prefix}{b['billNumber']}",
                    "session": f"{par['number']}-{se['number']}", "title": b.get("title") or "", "long_title": b.get("title") or "",
                    "type": BC_TYPES.get(b.get("billTypeId")), "status": (steps[-1][0] + (" (session ended)" if ended and not d["assent"] else "")) if steps else None,
                    "stage": stage, "categories": cats, "dates": {"introduced": d["first"], "passed_house": d["third"], "passed_senate": None, "royal_assent": d["assent"]},
                    "latest": steps[-1][1] if steps else None, "sponsor": b.get("memberAlias"), "sponsor_role": "Member of the Legislative Assembly",
                    "days_to_assent": days, **({"in_force": None, "chapter": f"SBC {d['assent'][:4]} c {b['chapterNumber']}"} if b.get("chapterNumber") and d["assent"] else {}),
                    "events": [{"date": v, "stage": k, "event": k, "outcome": "", "committee": "-"} for k, v in steps], "url": url})
    out.sort(key=lambda x: x["latest"] or "", reverse=True)
    return out


_SUPPLY = re.compile(r"\b(?:supply|appropriations?|interim supply|main estimates|supplementary estimates|loan act)\b", re.I)   # money bills


def fast(title, days):
    """Fast passage: 3 days or fewer from first reading to Royal Assent. Supply and appropriation bills are left out:
    they routinely pass in a day everywhere."""
    return days is not None and days <= 3 and not _SUPPLY.search(title or "")


def _pdf_words(data):
    """Words with positions from a PDF (optional dependency pdfplumber; without it the adapter fails and the previous
    records are kept)."""
    import io

    import pdfplumber
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        return [[{**w, "page": i, "h": pg.height} for w in pg.extract_words()] + [{"text": "\f", "x0": 0, "top": 1e9, "page": i, "h": pg.height}]
                for i, pg in enumerate(pdf.pages)]


_DATE_TXT = re.compile(r"([A-Z][a-z]{2,8})\.? ?(\d{1,2}), ?(\d{4})")


def _first_date(t):
    m = _DATE_TXT.search(t or "")
    return _date_any(f"{m.group(1)} {m.group(2)}, {m.group(3)}") if m else None


def manitoba(cfg, cache=None):
    """Legislative Assembly of Manitoba: the Clerk's "Status of Bills" PDF, read by word position (columns from the
    header row on each page). Bilingual titles are cut to the English part. Use under the Assembly's copyright
    statement (unaltered, source acknowledged, not an official publication)."""
    url = cfg.get("url", "https://www.gov.mb.ca/legislature/business/billstatus.pdf")
    data = http_get(url, timeout=60, retries=2, binary=True, cache=cache)
    pages = _pdf_words(data)
    flat = " ".join(w["text"] for w in pages[0][:200]) if pages else ""
    sm = re.search(r"(FIRST|SECOND|THIRD|FOURTH|FIFTH|SIXTH)\s+SESSION,\s+([A-Z-]+)\s+LEGISLATURE", flat)
    ordn = {"FIRST": 1, "SECOND": 2, "THIRD": 3, "FOURTH": 4, "FIFTH": 5, "SIXTH": 6}
    tens = {"FORTY": 40, "FIFTY": 50, "THIRTY": 30}
    units = {"FIRST": 1, "SECOND": 2, "THIRD": 3, "FOURTH": 4, "FIFTH": 5, "SIXTH": 6, "SEVENTH": 7, "EIGHTH": 8, "NINTH": 9, "TENTH": 10}
    sess = None
    if sm:
        parts = sm.group(2).split("-")
        leg = tens.get(parts[0], 0) + (units.get(parts[1], 0) if len(parts) > 1 else 0)
        sess = f"{leg}-{ordn[sm.group(1)]}"
    rows, kind = [], None
    for words in pages:
        hx = {w["text"]: w["x0"] for w in words if w["top"] < 200}
        if "1st" not in hx or "Royal" not in hx:
            continue
        cols = [("title", 85), ("sponsor", hx.get("Sponsor", 240) - 5), ("first", hx["1st"] - 5), ("second", hx.get("2nd", 360) - 5),
                ("committee", hx.get("Committee/", 405) - 5), ("amended", hx.get("Amended", 478) - 5), ("report", hx.get("Report", 528) - 5),
                ("third", hx.get("Concurrence", 578) - 5), ("assent", hx["Royal"] - 5), ("effect", hx.get("In", 700) - 5)]
        head_bottom = max(w["top"] for w in words if w["text"] in ("Reading", "Assent", "Effect") and w["top"] < 200) + 4
        foot = words[0].get("h", 1e9) - 45 if words else 1e9
        heads = {round(w["top"]): w["text"] for w in words if w["text"] in ("GOVERNMENT", "PRIVATE") and head_bottom < w["top"] < foot}
        cur = None
        for w in sorted((w for w in words if head_bottom < w["top"] < foot), key=lambda w: (round(w["top"]), w["x0"])):
            line = w["text"]
            if round(w["top"]) in heads:                                     # centred section heading, e.g. GOVERNMENT BILLS
                kind = {"GOVERNMENT": "Government Bills", "PRIVATE": "Private Members' Public Bills"}[heads[round(w["top"])]]
                cur = None
                continue
            if w["x0"] < 85 and re.fullmatch(r"\d{1,3}", line):
                cur = {"number": line, "type": kind, **{c: [] for c, _ in cols}}
                rows.append(cur)
                continue
            if cur is None or line == "\f":
                continue
            col = [c for c, x in cols if w["x0"] >= x]
            if col:
                cur[col[-1]].append(line)
    out = []
    for r in rows:
        title = " ".join(r["title"]).split("/Loi")[0].split("/ Loi")[0].strip()
        title = re.sub(r"\s+", " ", title)
        t = {c: " ".join(r[c]) for c in ("first", "second", "committee", "report", "third", "assent", "effect")}
        d = {c: _first_date(v) for c, v in t.items()}
        days = _days(d["first"], d["assent"]) if d["first"] and d["assent"] else None
        cats = categories(title) + (["fast_passage"] if fast(title, days) else [])
        if not cats or "FORMAL BILL" in " ".join(" ".join(v) for k, v in r.items() if isinstance(v, list)).upper():
            continue
        stage = "enacted" if d["assent"] else "passed" if d["third"] else "committee" if d["committee"] or d["report"] else "second_reading" if d["second"] else "introduced"
        steps = [(k, d[c]) for k, c in (("First reading", "first"), ("Second reading", "second"), ("Committee", "committee"), ("Report stage", "report"),
                                        ("Concurrence and third reading", "third"), ("Royal Assent", "assent")) if d[c]]
        committee = re.sub(r"\s+", " ", _DATE_TXT.sub("", t["committee"])).strip(" ,") or "-"
        out.append({"jurisdiction": "CA-MB", "id": f"CA-MB-{sess}-{r['number']}", "number": f"Bill {r['number']}", "session": sess, "title": title, "long_title": title,
                    "type": r["type"], "status": steps[-1][0] if steps else None, "stage": stage, "categories": cats,
                    "dates": {"introduced": d["first"], "passed_house": d["third"], "passed_senate": None, "royal_assent": d["assent"]},
                    "latest": steps[-1][1] if steps else None, "sponsor": " ".join(r["sponsor"]) or None, "sponsor_role": "Member of the Legislative Assembly",
                    "days_to_assent": days, **({"in_force": t["effect"].strip()} if t["effect"].strip() else {}),
                    "events": [{"date": v, "stage": k, "event": k, "outcome": "", "committee": committee if k == "Committee" else "-"} for k, v in steps],
                    "url": cfg.get("bills_url", "https://web2.gov.mb.ca/bills/sess/index.php")})
    if not rows:
        raise ValueError("Manitoba status PDF had no bill rows (layout changed?)")
    out.sort(key=lambda x: x["latest"] or "", reverse=True)
    return out


SK_CIF = {"A": "on assent", "OC": "by Order in Council", "SD": "on a specific date", "SE": "on a specific event"}


def saskatchewan(cfg, cache=None):
    """Legislative Assembly of Saskatchewan: the current "Progress of Bills" PDF linked from the bills page (its file
    name changes, so the link is found each time), read by word position. The Assembly publishes no reuse terms that
    WWAM could find; only factual bill metadata is used, with credit and links."""
    base = "https://www.legassembly.sk.ca"
    page = http_get(cfg.get("url", base + "/legislative-business/bills/"), timeout=60, retries=2, cache=cache)
    page = page.decode("utf-8", "replace") if isinstance(page, bytes) else page
    i = page.find("Current Bills before the Assembly")
    m = re.search(r'href="([^"]+\.pdf)"[^>]*>\s*Progress of Bills', page[i:] if i >= 0 else page)
    if not m:
        raise ValueError("Saskatchewan progress-of-bills link not found (layout changed?)")
    pdf_url = m.group(1) if m.group(1).startswith("http") else base + m.group(1)
    pages = _pdf_words(http_get(pdf_url, timeout=60, retries=2, binary=True))
    flat = " ".join(w["text"] for w in pages[0][:60]) if pages else ""
    sm = re.search(r"(\d+)(?:st|nd|rd|th) Legislature (\d+)(?:st|nd|rd|th) Session", flat)
    sess = f"{sm.group(1)}-{sm.group(2)}" if sm else None
    names = ["first", "rec", "comm1", "second", "committee", "amend", "third", "assent", "cif"]
    rows = []
    for words in pages:
        rec = next((w for w in words if w["text"] == "Rec."), None)
        if not rec:
            continue
        hdr = sorted((w for w in words if w["text"] in ("Reading", "Rec.", "Comm.", "Date", "Assent", "Force") and abs(w["top"] - rec["top"]) < 3), key=lambda w: w["x0"])
        if len(hdr) < 9:
            continue
        htop = max(w["top"] for w in hdr) + 4
        foot = words[0]["h"] - 45 if words else 1e9
        xs = [w["x0"] for w in hdr[:9]]
        bounds = [xs[0] - 8] + [(a + b) / 2 for a, b in zip(xs, xs[1:])]
        member_x = next((w["x0"] for w in words if w["text"] == "Member" and abs(w["top"] - hdr[0]["top"]) < 3), 244) - 12
        txt = " ".join(w["text"] for w in words if rec["top"] - 45 < w["top"] < rec["top"] - 12)    # the section title just above the header
        kind = "Private Members' Public Bills" if "Private Members" in txt else "Private Bills" if "Private Bills" in txt else "Government Bills"
        cur = None
        for w in sorted((w for w in words if htop < w["top"] < foot and w["text"] != "\f"), key=lambda w: (round(w["top"]), w["x0"])):
            if w["x0"] < 45 and re.fullmatch(r"\d{1,4}", w["text"]):
                cur = {"number": w["text"], "type": kind, "title": [], "member": [], **{n: [] for n in names}}
                rows.append(cur)
                continue
            if cur is None or w["x0"] < 85:
                continue
            if w["x0"] < member_x:
                cur["title"].append(w["text"])
            elif w["x0"] < bounds[0]:
                cur["member"].append(w["text"])
            else:
                k = sum(1 for b in bounds if w["x0"] >= b) - 1
                cur[names[min(k, 8)]].append(w["text"])
    if not rows:
        raise ValueError("Saskatchewan progress PDF had no bill rows (layout changed?)")
    out = []
    for r in rows:
        title = re.sub(r"\s+", " ", " ".join(r["title"]).split(" / ")[0]).strip()
        t = {n: " ".join(r[n]) for n in names}
        d = {n: _first_date(t[n]) for n in ("first", "second", "committee", "third", "assent")}
        days = _days(d["first"], d["assent"]) if d["first"] and d["assent"] else None
        cats = categories(title) + (["fast_passage"] if fast(title, days) else [])
        if not cats:
            continue
        stage = "enacted" if d["assent"] else "passed" if d["third"] else "committee" if d["committee"] or re.search(r"\b[A-Z]{2,3}\b", t["committee"]) else \
            "second_reading" if d["second"] else "introduced"
        cif = t["cif"].strip()
        cif_txt = " and ".join(SK_CIF.get(c, c) for c in cif.split("-")) if cif else None
        steps = [(k, d[c]) for k, c in (("First reading", "first"), ("Second reading", "second"), ("Committee", "committee"), ("Third reading", "third"),
                                        ("Royal Assent", "assent")) if d[c]]
        committee = re.sub(r"\s+", " ", _DATE_TXT.sub("", t["committee"])).strip(" ,") or "-"
        out.append({"jurisdiction": "CA-SK", "id": f"CA-SK-{sess}-{r['number']}", "number": f"Bill {r['number']}", "session": sess, "title": title, "long_title": title,
                    "type": r["type"], "status": steps[-1][0] if steps else None, "stage": stage, "categories": cats,
                    "dates": {"introduced": d["first"], "passed_house": d["third"], "passed_senate": None, "royal_assent": d["assent"]},
                    "latest": steps[-1][1] if steps else None, "sponsor": " ".join(r["member"]) or None, "sponsor_role": "Member of the Legislative Assembly",
                    "days_to_assent": days, **({"in_force": f"comes into force {cif_txt} ({cif})"} if cif_txt and d["assent"] else {}),
                    "events": [{"date": v, "stage": k, "event": k, "outcome": "", "committee": committee if k == "Committee" else "-"} for k, v in steps],
                    "url": pdf_url})
    out.sort(key=lambda x: x["latest"] or "", reverse=True)
    return out


def _nb_stage(status):
    t = (status or "").lower()
    if "royal assent" in t or "assent" in t:
        return "enacted"
    if "defeated" in t or "negatived" in t:
        return "defeated"
    if "third reading" in t:
        return "passed"
    if "committee" in t:
        return "committee"
    if "second reading" in t:
        return "second_reading"
    return "introduced"


def new_brunswick(cfg, cache=None):
    """Legislative Assembly of New Brunswick: the bill list (newest first), read page by page until the session changes
    (at most `max_pages`). Each bill shows its introduction date, type, sponsor and current status."""
    base = "https://www.legnb.ca"
    url = cfg.get("url", base + "/en/legislation/bills")
    out, sess0 = [], None
    for page in range(1, cfg.get("max_pages", 6) + 1):
        raw = http_get(url + (f"?page={page}" if page > 1 else ""), timeout=60, retries=2, cache=cache if page == 1 else None)
        html_ = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw
        items = re.findall(r'<article class="list-item bill-list-item">(.*?)</article>', html_, re.S)
        if not items:
            if page == 1:
                raise ValueError("New Brunswick bill list not found (layout changed?)")
            break
        stop = False
        for it in items:
            link = re.search(r'href="(/en/legislation/bills/(\d+)/(\d+)/(\d+)/[^"]*)"', it)
            if not link:
                continue
            sess = f"{link.group(2)}-{link.group(3)}"
            sess0 = sess0 or sess
            if sess != sess0:
                stop = True
                break
            meta = {_strip(a).rstrip(":"): _strip(b) for a, b in re.findall(r"<li>\s*<span>(.*?)</span>\s*<span>(.*?)</span>", it, re.S)}
            title = _strip((re.search(r'class="bill-title">(.*?)</span>', it, re.S) or [None, ""])[1])
            intro = meta.get("Introduced", "")
            m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", intro)
            intro_iso = f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}" if m else None
            status = meta.get("Status", "")
            cats = categories(title)
            if not cats:
                continue
            stage = _nb_stage(status)
            out.append({"jurisdiction": "CA-NB", "id": f"CA-NB-{sess}-{link.group(4)}", "number": f"Bill {link.group(4)}", "session": sess, "title": title,
                        "long_title": title, "type": meta.get("Bill Type"), "status": status or None, "stage": stage, "categories": cats,
                        "dates": {"introduced": intro_iso, "passed_house": None, "passed_senate": None, "royal_assent": None}, "latest": intro_iso,
                        "sponsor": meta.get("Sponsored by"), "sponsor_role": "Member of the Legislative Assembly", "days_to_assent": None,
                        "events": [{"date": intro_iso, "stage": "First reading", "event": "Introduced", "outcome": "", "committee": "-"}] if intro_iso else [],
                        "url": base + link.group(1)})
        if stop:
            break
    out.sort(key=lambda x: x["latest"] or "", reverse=True)
    return out


def nunavut(cfg, cache=None):
    """Legislative Assembly of Nunavut: the table of bills before the Assembly with the date of every stage (notice,
    readings, committee reports, assent). Nunavut has a consensus government, without parties."""
    url = cfg.get("url", "https://assembly.nu.ca/bills-and-legislation")
    raw = http_get(url, timeout=60, retries=2, cache=cache)
    page = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw
    rows = re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S)
    out = []
    small = {"a", "an", "and", "the", "to", "of", "for", "in", "on", "no"}
    for r in rows:
        cells = re.findall(r'<td headers="([^"]+)"[^>]*>(.*?)</td>', r, re.S)
        if not cells:
            continue
        c = {h.replace("view-", "").replace("-table-column", ""): v for h, v in cells}
        head = c.get("title", "")
        num = re.search(r"BILL\s+(\d+)", head)
        tl = _strip((re.search(r"<a [^>]*>(.*?)</a>", head, re.S) or [None, ""])[1]) or _strip(re.sub(r"BILL\s+\d+", "", head))
        if not num or not tl:
            continue
        title = " ".join(w if i and w.lower() in small else w.capitalize() for i, w in enumerate(tl.lower().split()))
        get = lambda k, c=c: (re.search(r'datetime="(\d{4}-\d{2}-\d{2})', c.get(k, "")) or [None, None])[1]  # noqa: E731
        d = {"first": get("field-first-reading"), "second": get("field-second-reading"), "committee": get("field-reported") or get("field-reported-whole"),
             "third": get("field-third-reading"), "assent": get("field-date-of-assent")}
        days = _days(d["first"], d["assent"]) if d["first"] and d["assent"] else None
        cats = categories(title) + (["fast_passage"] if fast(title, days) else [])
        if not cats:
            continue
        steps = [(k, d[v]) for k, v in (("First reading", "first"), ("Second reading", "second"), ("Committee", "committee"), ("Third reading", "third"),
                                        ("Assent", "assent")) if d[v]]
        stage = "enacted" if d["assent"] else "passed" if d["third"] else "committee" if d["committee"] else "second_reading" if d["second"] else "introduced"
        pdf = re.search(r'href="([^"]+\.pdf)"', head)
        out.append({"jurisdiction": "CA-NU", "id": f"CA-NU-{num.group(1)}-{d['first'] or ''}", "number": f"Bill {num.group(1)}", "session": None, "title": title,
                    "long_title": title, "type": None, "status": steps[-1][0] if steps else None, "stage": stage, "categories": cats,
                    "dates": {"introduced": d["first"], "passed_house": d["third"], "passed_senate": None, "royal_assent": d["assent"]},
                    "latest": steps[-1][1] if steps else None, "sponsor": None, "sponsor_role": None, "days_to_assent": days,
                    "events": [{"date": v, "stage": k, "event": k, "outcome": "", "committee": "-"} for k, v in steps],
                    "url": ("https://assembly.nu.ca" + pdf.group(1)) if pdf and pdf.group(1).startswith("/") else url})
    if not rows:
        raise ValueError("Nunavut bill table not found (layout changed?)")
    out.sort(key=lambda x: x["latest"] or "", reverse=True)
    return out


NS_STAGE = {"1": "introduced", "2": "second_reading", "PB": "committee", "LA": "committee", "PL": "committee", "WH": "committee",
            "3": "passed", "RA": "enacted"}
NS_NAME = {"1": "First Reading", "2": "Second Reading", "PB": "Public Bills Committee", "LA": "Law Amendments Committee",
           "PL": "Private and Local Bills Committee", "WH": "Committee of the Whole House", "3": "Third Reading", "RA": "Royal Assent"}


def ns_detail(page):
    """Stage dates and sponsor from a Nova Scotia bill status page."""
    tbl = re.search(r'<table class="views-table bill-metadata-table">(.*?)</table>', page, re.S)
    steps = []
    for st, when in re.findall(r"<tr[^>]*><td>(.*?)</td><td>(.*?)</td>", tbl.group(1) if tbl else "", re.S):
        d = _date_any(_strip(when))
        if d:
            steps.append({"date": d, "stage": _strip(st), "event": _strip(st), "outcome": "", "committee": "-"})
    sp = re.search(r"<p>Introduced by (.*?)</p>", page, re.S)
    return {"steps": steps, "sponsor": re.sub(r"^Honourable\s+", "", _strip(sp.group(1))) if sp else None,
            "introduced": next((x["date"] for x in steps if x["stage"] == "First Reading"), None),
            "passed": next((x["date"] for x in steps if x["stage"] == "Third Reading"), None),
            "assent": next((x["date"] for x in steps if x["stage"] == "Royal Assent"), None)}


def nova_scotia(cfg, cache=None, previous=()):
    """Nova Scotia House of Assembly: the session's status table (title, type, number, status key, last activity,
    party), found from the current-bills page. Stage dates come from each bill's status page, fetched only when its
    status changes and at most `max_details` per run, `pause_seconds` apart (the site asks crawlers for a 10-second
    delay). Non-commercial reproduction is permitted (nslegislature.ca copyright notice)."""
    import time as _t
    base = "https://nslegislature.ca"
    sess = cfg.get("session")
    if not sess:
        cur = http_get(base + "/legislative-business/bills-statutes/current-bills", timeout=60, retries=2)
        cur = cur.decode("utf-8", "replace") if isinstance(cur, bytes) else cur
        m = re.search(r"/bills-statutes/bills/(assembly-\d+-session-\d+)/bill-", cur)
        if not m:
            raise ValueError("Nova Scotia current session not found (layout changed?)")
        sess = m.group(1)
        _t.sleep(cfg.get("pause_seconds", 10))
    raw = http_get(f"{base}/legislative-business/bills-statutes/bills/{sess}", timeout=60, retries=2, cache=cache)
    page = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw
    tbl = re.search(r'<table\s+class="views-table cols-5">(.*?)</table>', page, re.S)
    if not tbl:
        raise ValueError("Nova Scotia bill status table not found (layout changed?)")
    sid = "-".join(re.findall(r"\d+", sess))
    prev = {b.get("number"): b for b in previous or []}
    now, fetched = _t.time(), 0
    out = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", tbl.group(1), re.S)[1:]:
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        if len(cells) < 5:
            continue
        link = re.search(r'href="(/legislative-business/bills-statutes/bills/[^"]+)">(.*?)</a>(?:<br>)?(.*)', cells[0], re.S)
        if not link:
            continue
        title, btype, num = _strip(link.group(2)).rstrip("*").strip(), _strip(link.group(3)) or None, _strip(cells[1])
        key, last, party = _strip(cells[2]).upper(), _date_any(_strip(cells[3])), _strip(cells[4]) or None
        number = f"Bill {num}"
        old = prev.get(number) or {}
        det = old.get("detail") or {}
        changed = old.get("status_key") != key or old.get("latest_list") != last
        cats = categories(title)
        if (cats or key == "RA") and (changed or not det) and not (det and key == "RA" and det.get("assent")) and fetched < cfg.get("max_details", 8):
            try:
                if fetched:
                    _t.sleep(cfg.get("pause_seconds", 10))
                d = http_get(base + link.group(1), timeout=40, retries=1)
                det, fetched = ns_detail(d.decode("utf-8", "replace") if isinstance(d, bytes) else d), fetched + 1
                det["fetched"] = now
            except Exception as e:
                log("legislation CA-NS bill", num, "failed:", e)
        elif changed and det:
            det = {**det, "stale": True}               # status moved on; the stage dates are refreshed on a later run
        days = _days(det["introduced"], det["assent"]) if det.get("introduced") and det.get("assent") else None
        if fast(title, days):
            cats = cats + ["fast_passage"]
        steps = det.get("steps") or []
        rec = {"jurisdiction": "CA-NS", "id": f"CA-NS-{sid}-{num}", "number": number, "session": sid, "title": title, "long_title": title,
               "type": btype, "status": NS_NAME.get(key, key) or None, "stage": NS_STAGE.get(key, "introduced"), "categories": cats,
               "dates": {"introduced": det.get("introduced"), "passed_house": det.get("passed"), "passed_senate": None,
                         "royal_assent": det.get("assent") or (last if key == "RA" else None)},
               "latest": last, "sponsor": det.get("sponsor"), "sponsor_role": "Member of the House of Assembly", "party": party,
               "days_to_assent": days, "events": steps[-10:], "url": base + link.group(1),
               "detail": det, "detail_fetched": det.get("fetched", 0), "status_key": key, "latest_list": last}
        out.append(rec if cats else {**rec, "hidden": True})
    if not out:
        raise ValueError("Nova Scotia bill status table had no bills (layout changed?)")
    out.sort(key=lambda x: x["latest"] or "", reverse=True)
    return out


def _nl_session(index_html):
    s = [(int(a), int(b)) for a, b in re.findall(r'href="ga(\d+)session(\d+)/"', index_html)]
    return max(s) if s else None


def newfoundland(cfg, cache=None):
    """House of Assembly of Newfoundland and Labrador: the current session's Progress of Bills table (every stage
    date, amendments, statute chapter), found from the Bills index. Excerpts may be cited for research and review
    with credit (assembly.nl.ca copyright statement); the printed version remains the official one."""
    base = cfg.get("url", "https://www.assembly.nl.ca/HouseBusiness/Bills/")
    idx = http_get(base, timeout=60, retries=2)
    sess = _nl_session(idx.decode("utf-8", "replace") if isinstance(idx, bytes) else idx)
    if not sess:
        raise ValueError("Newfoundland and Labrador session list not found (layout changed?)")
    url = f"{base}ga{sess[0]}session{sess[1]}/"
    raw = http_get(url, timeout=60, retries=2, cache=cache)
    page = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw
    tbl = re.search(r'<table class="bills[^"]*">(.*?)</table>', page, re.S)
    if not tbl:
        raise ValueError("Newfoundland and Labrador progress table not found (layout changed?)")
    asof = _date_any(_strip((re.search(r"PROGRESS OF BILLS as of ([^<]+)", page) or [None, ""])[1]))
    sid, out = f"{sess[0]}-{sess[1]}", []
    names = [("First Reading", "first"), ("Second Reading", "second"), ("Committee", "committee"), ("Third Reading", "third"), ("Royal Assent", "assent")]
    for row in re.findall(r"<tr>(.*?)</tr>", tbl.group(1), re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        if len(cells) < 9:
            continue
        num = _strip(cells[0]).rstrip(".")
        link = re.search(r'href="([^"]+)"', cells[1])
        title = _strip(cells[1])
        if not num.isdigit() or not title:
            continue
        txt = {k: _strip(cells[i]) for k, i in (("first", 2), ("second", 3), ("committee", 4), ("third", 6), ("assent", 7))}   # 5 = amendments
        d = {k: _date_any(v) for k, v in txt.items()}
        days = _days(d["first"], d["assent"]) if d["first"] and d["assent"] else None
        cats = categories(title) + (["fast_passage"] if fast(title, days) else [])
        if not cats:
            continue
        steps = [{"date": d[k], "stage": n, "event": n, "outcome": txt[k] if not re.fullmatch(r"[A-Za-z]+ \d{1,2}, \d{4}", txt[k]) else "",
                  "committee": "-"} for n, k in names if d[k]]
        stage = "enacted" if d["assent"] else "passed" if d["third"] else "committee" if d["committee"] else "second_reading" if d["second"] else "introduced"
        chap = _strip(cells[8])
        out.append({"jurisdiction": "CA-NL", "id": f"CA-NL-{sid}-{num}", "number": f"Bill {num}", "session": sid, "title": title, "long_title": title,
                    "type": None, "status": steps[-1]["stage"] if steps else None, "stage": stage, "categories": cats,
                    "dates": {"introduced": d["first"], "passed_house": d["third"], "passed_senate": None, "royal_assent": d["assent"]},
                    "latest": max((x["date"] for x in steps), default=None), "sponsor": None, "sponsor_role": None, "days_to_assent": days,
                    "amended": {"yes.": True, "yes": True, "no.": False, "no": False}.get(_strip(cells[5]).lower()),
                    **({"chapter": "SNL " + (d["assent"] or "")[:4] + " " + chap} if chap and d["assent"] else {}),
                    "events": steps, "as_of": asof, "url": url + link.group(1) if link and not link.group(1).startswith("http") else (link.group(1) if link else url)})
    out.sort(key=lambda x: x["latest"] or "", reverse=True)
    return out


QC_STAGES = [("sanction", "enacted"), ("adoption du principe", "second_reading"), ("consultations", "second_reading"), ("étude détaillée", "committee"),
             ("prise en considération", "committee"), ("adoption", "passed"), ("présentation", "introduced")]


def quebec_detail(page):
    """Stage dates, recorded votes, assent, statute chapter and coming into force from a Quebec bill's stages page."""
    txt = re.sub(r"\s+", " ", _strip(re.sub(r"<[^>]+>", " | ", re.sub(r"<script.*?</script>|<style.*?</style>", "", page, flags=re.S))))
    i, j = txt.find("Stages in the consideration of the Bill"), txt.find("Who may consult")
    body = txt[i:j if j > i else None] if i >= 0 else ""
    heads = ["Introduction", "Adoption in principle", "Committee stage", "Report stage", "Passage", "Assent", "Coming into force"]
    pos = sorted((body.find(" " + h + " "), h) for h in heads if body.find(" " + h + " ") >= 0)
    steps, det = [], {}
    for k, (p0, h) in enumerate(pos):
        seg = body[p0:pos[k + 1][0] if k + 1 < len(pos) else None]
        for dm in re.finditer(r"Sitting held on (?:\| )?([A-Z][a-z]+ \d{1,2}, \d{4})(?:[ |]*\(([^)]*)\))?", seg):
            steps.append({"date": _date_any(dm.group(1)), "stage": h, "event": h, "outcome": (dm.group(2) or "").strip(), "committee": "-"})
        if h == "Assent":
            a = re.search(r"Date of assent:(?: \|)? ([A-Z][a-z]+ \d{1,2}, \d{4})", seg)
            c = re.search(r"Statutes of Québec:(?: \|)? ([^|]+)", seg)
            if a:
                det["assent"] = _date_any(a.group(1))
                steps.append({"date": det["assent"], "stage": "Assent", "event": "Assent", "outcome": "", "committee": "-"})
            if c:
                det["chapter"] = "SQ " + c.group(1).strip()
        if h == "Coming into force":
            det["in_force"] = re.sub(r"[ |]+", " ", seg[len(h) + 1:]).strip()[:160] or None
    det["introduced"] = next((x["date"] for x in steps if x["stage"] == "Introduction"), None)
    det["passed"] = next((x["date"] for x in steps if x["stage"] == "Passage" and "Vote" in x["outcome"]), None) or \
        next((x["date"] for x in steps if x["stage"] == "Passage"), None)
    det["latest"] = max((x["date"] for x in steps if x["date"]), default=None)
    det["exceptional"] = bool(re.search(r"procédure législative d.exception|exceptional legislative procedure", body, re.I))
    det["steps"] = steps
    return det


def quebec(cfg, cache=None, previous=()):
    """Assemblée nationale du Québec: the session's bill list with the last stage completed (the Assembly's own
    wording, in French). Reproduction allowed for reasonable, non-commercial use, unaltered and credited
    (assnat.qc.ca terms of use). Stage dates are not on the list and are not tracked yet."""
    url = cfg.get("url", "https://www.assnat.qc.ca/en/travaux-parlementaires/projets-loi/projets-loi-44-1.html")
    raw = http_get(url, timeout=60, retries=2, cache=cache)
    page = raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw
    tbl = re.search(r'<table id="tblListeProjetLoi".*?</table>', page, re.S)
    if not tbl:
        raise ValueError("Quebec bill table not found (layout changed?)")
    sess = re.search(r"projets-loi-(\d+)-(\d+)\.html", url)
    sess = f"{sess.group(1)}-{sess.group(2)}" if sess else None
    import time as _t
    prev = {b["number"].replace("Bill ", ""): b for b in previous or []}
    now, fetched = _t.time(), 0
    out = []
    for row in re.findall(r"<tr>(.*?)</tr>", tbl.group(0), re.S)[1:]:
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        if len(cells) < 4:
            continue
        number = _strip(cells[0])
        title = _strip((re.search(r'<span style="display:none;">(.*?)</span>', cells[1], re.S) or [None, ""])[1]) or _strip(cells[1])
        cats = categories(title)
        if not number:
            continue
        last = _strip(cells[3])
        stage = next((v for k, v in QC_STAGES if k in last.lower()), "introduced")
        link = re.search(r"href='(/en/travaux-parlementaires/projets-loi/projet-loi-[^']+)'", cells[1])
        det = {}
        if link:
            old = prev.get(number)
            if old and (old.get("stage") == "enacted" or now - old.get("detail_fetched", 0) < 86400):
                det = old.get("detail") or {}
            elif fetched < cfg.get("max_details", 30):
                try:
                    d = http_get("https://www.assnat.qc.ca" + link.group(1), timeout=40, retries=1)
                    det, fetched = quebec_detail(d.decode("utf-8", "replace") if isinstance(d, bytes) else d), fetched + 1
                    det["fetched"] = now
                    _t.sleep(cfg.get("pause_seconds", 0.3))
                except Exception as e:
                    log("legislation CA-QC bill", number, "failed:", e)
                    det = (old or {}).get("detail") or {}
        days = _days(det["introduced"], det["assent"]) if det.get("introduced") and det.get("assent") else None
        if fast(title, days):
            cats = cats + ["fast_passage"]
        if det.get("exceptional"):
            cats = cats + ["expedited_procedure"]
        if not cats:
            continue
        out.append({"jurisdiction": "CA-QC", "detail": det, "detail_fetched": det.get("fetched", 0), "days_to_assent": days,
                    "procedure": ["exceptional legislative procedure"] if det.get("exceptional") else [],
                    **({"chapter": det["chapter"]} if det.get("chapter") else {}), **({"in_force": det["in_force"]} if det.get("in_force") else {}),
                    "events": det.get("steps", [])[-10:], "id": f"CA-QC-{sess}-{number}", "number": f"Bill {number}", "session": sess, "title": title, "long_title": title,
                    "type": _strip(cells[2]) or None, "status": f"Last stage completed: {last}" if last else None, "stage": stage, "categories": cats,
                    "dates": {"introduced": det.get("introduced"), "passed_house": det.get("passed"), "passed_senate": None, "royal_assent": det.get("assent")},
                    "latest": det.get("latest"), "sponsor": None, "sponsor_role": "Member of the National Assembly",
                    "url": "https://www.assnat.qc.ca" + link.group(1) if link else url})
    return out


UK_API = "https://bills-api.parliament.uk/api/v1/Bills"


def _stage_uk(b):
    """WWAM stage for a UK Parliament bill, from the Bills API (the official stage name is kept as `status`)."""
    d = ((b.get("currentStage") or {}).get("description") or "").lower()
    if b.get("isAct") or "royal assent" in d:
        return "enacted"
    if b.get("isDefeated"):
        return "defeated"
    if b.get("billWithdrawn"):
        return "not_proceeded"
    if "amendment" in d or "ping pong" in d:
        return "passed"
    if "3rd reading" in d or "third reading" in d:
        return "third_reading"
    if "committee" in d or "report" in d:
        return "committee"
    if "2nd reading" in d or "second reading" in d:
        return "second_reading"
    return "introduced"


def uk_parliament(cfg, cache=None):
    """UK Parliament bills from the official Bills API (bills-api.parliament.uk; public, no key; robots.txt allows it):
    the most recently updated bills, a few pages with pauses. Titles only are categorised, like every legislature."""
    import time as _t
    out, seen = [], set()
    for page in range(cfg.get("pages", 4)):
        url = f"{UK_API}?SortOrder=DateUpdatedDescending&Take=100&Skip={page * 100}"
        data = json.loads(http_get(url, headers={"Accept": "application/json"}, timeout=60, retries=2, cache=cache))
        items = data.get("items") or []
        for b in items:
            bid = b.get("billId")
            if bid in seen or not b.get("shortTitle"):
                continue
            seen.add(bid)
            title = b["shortTitle"].strip()
            cats = categories(title)
            if not cats:
                continue
            st = b.get("currentStage") or {}
            sit = sorted(x.get("date", "")[:10] for x in st.get("stageSittings") or [] if x.get("date"))
            house = st.get("house") or b.get("currentHouse")
            out.append({"jurisdiction": "GB-UK", "id": f"UK-{bid}", "number": str(bid), "session": str(b.get("introducedSessionId") or ""),
                        "title": title, "long_title": "", "type": None,
                        "status": f"{st.get('description') or 'Introduced'} ({house})" if house else st.get("description"),
                        "stage": _stage_uk(b), "categories": cats,
                        "dates": {"withdrawn": _date(b.get("billWithdrawn")) if b.get("billWithdrawn") else None,
                                  "next_or_last_sitting": sit[-1] if sit else None},
                        "latest": (b.get("lastUpdate") or "")[:10] or None, "sponsor": None, "sponsor_role": None, "days_to_assent": None,
                        "url": f"https://bills.parliament.uk/bills/{bid}"})
        if len(items) < 100:
            break
        _t.sleep(cfg.get("pause_seconds", 1.0))
    out.sort(key=lambda x: x["latest"] or "", reverse=True)
    return out


# United States Congress (1.19.0): the official Congress.gov API (Library of Congress). It needs a free api.data.gov
# key, read from the CONGRESS_API_KEY environment variable (a repository secret) and sent in a header, so it never
# appears in a URL, a log or the published data. Without the key the jurisdiction is simply not collected.
US_API = "https://api.congress.gov/v3/bill"
US_KEY_ENV = "CONGRESS_API_KEY"
US_TYPES = {"hr": ("H.R.", "house-bill"), "s": ("S.", "senate-bill"), "hjres": ("H.J.Res.", "house-joint-resolution"),
            "sjres": ("S.J.Res.", "senate-joint-resolution")}      # bills and joint resolutions: the measures that can become law


def _ordinal(n):
    n = int(n)
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def _stage_us(text):
    """WWAM stage from a bill's latest action (the action itself is kept as `status`)."""
    t = (text or "").lower()
    if re.search(r"became (?:public|private) law|signed by (?:the )?president", t):
        return "enacted"
    if re.search(r"vetoed|failed of passage|on passage failed|failed passage", t):
        return "defeated"
    if re.search(r"presented to (?:the )?president|cleared for white house|resolving differences|passed (?:the )?senate.*house|"
                 r"conference report", t):
        return "passed"
    if re.match(r"(?:on )?(?:amendment|motion|agreeing)|[sh]\.? ?amdt", t):
        return "second_reading"          # an amendment or motion vote: the bill is on the floor
    if re.search(r"passed(?:/agreed to)? (?:in )?(?:the )?(?:house|senate)|agreed to in (?:the )?(?:house|senate)", t):
        return "third_reading"
    if re.search(r"placed on (?:the )?(?:union |house |senate legislative )?calendar|motion to proceed", t):
        return "second_reading"
    if re.search(r"referred to|committee|subcommittee|reported|hearings? held|markup", t):
        return "committee"
    return "introduced"


def us_congress(cfg, cache=None, key=None):
    """The most recently updated bills and joint resolutions, `pages` pages of 250, with pauses. Titles only are
    categorised, like every legislature."""
    import os
    import time as _t
    key = key or os.environ.get(US_KEY_ENV)
    if not key:
        raise RuntimeError(f"needs an api.data.gov key ({US_KEY_ENV} not set)")
    out, seen = [], set()
    for page in range(cfg.get("pages", 4)):
        url = f"{US_API}?format=json&limit=250&offset={page * 250}&sort=updateDate+desc"
        data = json.loads(http_get(url, headers={"Accept": "application/json", "X-Api-Key": key}, timeout=60, retries=2))
        items = data.get("bills") or []
        for b in items:
            typ = (b.get("type") or "").lower()
            if typ not in US_TYPES or not b.get("title") or not b.get("number") or not b.get("congress"):
                continue
            bid = f"US-{b['congress']}-{typ}-{b['number']}"
            if bid in seen:
                continue
            seen.add(bid)
            title = re.sub(r"\s+", " ", b["title"]).strip()
            cats = categories(title)
            if not cats:
                continue
            act = b.get("latestAction") or {}
            label, slug = US_TYPES[typ]
            out.append({"jurisdiction": "US", "id": bid, "number": f"{label} {b['number']}", "session": f"{_ordinal(b['congress'])} Congress",
                        "title": title, "long_title": "", "type": "joint resolution" if "jres" in typ else "bill",
                        "status": re.sub(r"\s+", " ", act.get("text") or "").strip() or None,
                        "stage": _stage_us(act.get("text")), "categories": cats,
                        "dates": {"latest_action": _date(act.get("actionDate"))},
                        "latest": _date(act.get("actionDate")) or (b.get("updateDate") or "")[:10] or None,
                        "sponsor": None, "sponsor_role": None, "days_to_assent": None,
                        "url": f"https://www.congress.gov/bill/{_ordinal(b['congress'])}-congress/{slug}/{b['number']}"})
        if len(items) < 250:
            break
        _t.sleep(cfg.get("pause_seconds", 1.0))
    out.sort(key=lambda x: x["latest"] or "", reverse=True)
    return out


# Municipal pilot (Waterloo Region, 1.18.0): council and committee agendas published through eSCRIBE, the meeting
# portal both municipalities use (public pages; robots.txt disallows only one unrelated crawler). Agenda item titles
# are categorised like bill titles; an item on an agenda is a subject that will be discussed, not a decision.
ESCRIBE = {"CA-ON-WR": "pub-regionofwaterloo", "CA-ON-KIT": "pub-kitchener"}
PROCEDURAL = re.compile(r"^\s*(?:(?:declarations?|disclosures?)(?: of)? (?:\w+ )*?interests?|commencement$|discussion items?$|"
                        r"elections? of (?:the )?(?:committee |board |council )?(?:chairs?|vice|co-chairs?|officers?)|"
                        r"(?:.* )?appointments? (?:of|to) (?:[\w&,-]+ )*?(?:committees?|boards?)|approval of (?:the )?(?:minutes|agenda)|"
                        r"adoption of (?:the )?(?:minutes|agenda)|minutes of|land acknowledge?ment|call to order|welcome|adjourn\w*|motions? to (?:go into|move into|reconvene)|"
                        r"closed (?:session|meeting)|next meeting|confirmatory by-?law|(?:new|unfinished) business$|delegations?$|correspondence$|"
                        r"information items?$|consent agenda$|notice of motions?$|questions?$|presentations?$|reports?$)", re.I)
_EITEM = re.compile(r"class='AgendaItemCounter'[^>]*>([^<]*)</DIV>.*?class='AgendaItemTitle'[^>]*>\s*(?:<a[^>]*>)?(.*?)</", re.S)


def escribe_items(page):
    """(number, title) for every item on an eSCRIBE agenda page, procedural items left out."""
    import html as _h
    out = []
    for num, title in _EITEM.findall(page):
        t = re.sub(r"\s+", " ", _h.unescape(re.sub(r"<[^>]+>", " ", title))).strip()
        if t and not PROCEDURAL.match(t):
            out.append((num.strip().rstrip("."), t))
    return out


def _muni_categories(title):
    return categories(re.sub(r"quasi-judicial", " ", title, flags=re.I))     # a municipal committee type, not the courts


def _refilter(recs):
    out = []
    for r in recs:
        if r.get("hidden"):
            out.append(r)
        elif not PROCEDURAL.match(r.get("title", "")) and (cats := _muni_categories(r.get("title", ""))):
            out.append({**r, "categories": cats})
    return out


def escribe(jid, cfg, cache=None, prev=None, today=None, post=None, get=None, sleep=None):
    """Agenda items whose titles touch civil liberties, from meetings in the last `days_back` and next `days_ahead`
    days. A meeting's agenda is read once, again while the meeting is near (agendas change until it is held), and
    never more than `max_agendas` pages per run, with pauses; a refusal or "too many requests" ends reading for the
    run (unread meetings wait for the next one). Items stay listed for a year after their meeting."""
    import time as _t
    from datetime import date, timedelta

    from .util import http_post_json
    host = f"https://{ESCRIBE[jid]}.escribemeetings.com"
    today = today or date.today()
    post = post or (lambda url, body: http_post_json(url, body, timeout=45))
    get = get or (lambda url: http_get(url, timeout=45, retries=0))
    sleep = sleep or _t.sleep
    start, end = today - timedelta(days=cfg.get("days_back", 45)), today + timedelta(days=cfg.get("days_ahead", 30))
    meetings = post(f"{host}/MeetingsCalendarView.aspx/GetCalendarMeetings",
                    {"calendarStartDate": start.isoformat(), "calendarEndDate": end.isoformat()}).get("d") or []
    prev = _refilter(prev or [])          # stored items follow the current rules, without reading the agenda again
    marks = {r["meeting_id"]: r for r in prev if r.get("hidden") and r.get("meeting_id")}
    items_by = {}
    for r in prev:
        if not r.get("hidden") and r.get("meeting_id"):
            items_by.setdefault(r["meeting_id"], []).append(r)
    out, fetched, seen, refused = [], 0, set(), False
    for m in sorted(meetings, key=lambda m: m.get("StartDate") or ""):
        mid, day = m.get("ID"), (m.get("StartDate") or "")[:10].replace("/", "-")
        link = next((d.get("Url") for d in m.get("MeetingDocumentLink") or [] if d.get("Type") == "Agenda" and d.get("Format") == "HTML"), None)
        if not mid or not link or not re.fullmatch(r"\d{4}-\d\d-\d\d", day):
            continue
        seen.add(mid)
        mark = marks.get(mid)
        near_now = abs((date.fromisoformat(day) - today).days) <= 2
        if mark and not (near_now and mark.get("checked") != today.isoformat()):
            out += [mark] + items_by.get(mid, [])
            continue
        if refused or fetched >= cfg.get("max_agendas", 6):
            out += ([mark] if mark else []) + items_by.get(mid, [])
            continue
        if fetched:
            sleep(cfg.get("pause_seconds", 6.0))
        url = host + link if link.startswith("/") else link
        try:
            items = escribe_items(get(url))
        except Exception as ex:
            log("legislation", jid, "agenda failed:", str(ex)[:80])
            out += ([mark] if mark else []) + items_by.get(mid, [])
            if re.search(r"HTTP Error (?:4\d\d)", str(ex)):
                refused = True         # the site asked us to stop (429) or refused: no more pages this run
            continue
        fetched += 1
        name = re.sub(r"\s+", " ", m.get("MeetingName") or "Meeting").strip()
        out.append({"jurisdiction": jid, "id": f"{jid}-m-{mid}", "meeting_id": mid, "hidden": True, "checked": today.isoformat(), "meeting_date": day})
        for num, title in items:
            cats = _muni_categories(title)
            if cats:
                out.append({"jurisdiction": jid, "id": f"{jid}-{mid[:8]}-{num}", "meeting_id": mid, "number": num, "session": f"{name}, {day}",
                            "title": title, "long_title": "", "type": "agenda item", "status": f"On the agenda: {name}, {day}",
                            "stage": "agenda", "categories": cats, "dates": {"meeting": day}, "latest": day, "sponsor": None,
                            "sponsor_role": None, "days_to_assent": None, "url": url})
    keep_from = (today - timedelta(days=365)).isoformat()      # items from meetings now outside the calendar window
    out += [r for r in prev if r.get("meeting_id") not in seen and (r.get("meeting_date") or r.get("latest") or "") >= keep_from]
    return out


def region_of_waterloo(cfg, cache=None, prev=None):
    return escribe("CA-ON-WR", cfg, cache, prev)


def kitchener(cfg, cache=None, prev=None):
    return escribe("CA-ON-KIT", cfg, cache, prev)


def _days(a, b):
    from datetime import date
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


ADAPTERS = {"CA-federal": ("Canada (federal Parliament)", "LEGISinfo, Parliament of Canada", canada_federal, "https://www.parl.ca/legisinfo/"),
            "CA-ON": ("Ontario (Legislative Assembly)", "Legislative Assembly of Ontario", ontario, "https://www.ola.org/en/legislative-business/bills/current"),
            "CA-AB": ("Alberta (Legislative Assembly)", "Legislative Assembly of Alberta", alberta, "https://www.assembly.ab.ca/assembly-business/bills/bills-by-legislature"),
            "CA-BC": ("British Columbia (Legislative Assembly)", "Legislative Assembly of British Columbia", british_columbia, "https://www.leg.bc.ca/"),
            "CA-QC": ("Quebec (National Assembly)", "Assemblée nationale du Québec", quebec, "https://www.assnat.qc.ca/en/travaux-parlementaires/projets-loi/index.html"),
            "CA-MB": ("Manitoba (Legislative Assembly)", "Legislative Assembly of Manitoba", manitoba, "https://www.gov.mb.ca/legislature/business/billstatus.pdf"),
            "CA-SK": ("Saskatchewan (Legislative Assembly)", "Legislative Assembly of Saskatchewan", saskatchewan, "https://www.legassembly.sk.ca/legislative-business/bills/"),
            "CA-NB": ("New Brunswick (Legislative Assembly)", "Legislative Assembly of New Brunswick", new_brunswick, "https://www.legnb.ca/en/legislation/bills"),
            "CA-NU": ("Nunavut (Legislative Assembly)", "Legislative Assembly of Nunavut", nunavut, "https://assembly.nu.ca/bills-and-legislation"),
            "CA-NS": ("Nova Scotia (House of Assembly)", "Nova Scotia House of Assembly", nova_scotia,
                      "https://nslegislature.ca/legislative-business/bills-statutes/current-bills"),
            "CA-NL": ("Newfoundland and Labrador (House of Assembly)", "House of Assembly of Newfoundland and Labrador", newfoundland,
                      "https://www.assembly.nl.ca/HouseBusiness/Bills/"),
            "GB-UK": ("United Kingdom (Parliament)", "UK Parliament Bills API", uk_parliament, "https://bills.parliament.uk/"),
            "US": ("United States (Congress)", "Congress.gov API (Library of Congress)", us_congress, "https://www.congress.gov/"),
            "CA-ON-WR": ("Region of Waterloo (regional council and committees; municipal pilot)", "Regional Municipality of Waterloo, eSCRIBE agendas",
                         region_of_waterloo, "https://pub-regionofwaterloo.escribemeetings.com/"),
            "CA-ON-KIT": ("City of Kitchener (council and committees; municipal pilot)", "City of Kitchener, eSCRIBE agendas", kitchener,
                          "https://pub-kitchener.escribemeetings.com/")}


def transient(j):
    """A failure worth retrying within the hour: timeouts, connection errors and 5xx. A 4xx answer (such as 403) is a
    refusal and waits for the normal schedule; WWAM never tries to get around it."""
    return not j.get("ok", True) and not re.search(r"HTTP Error 4\d\d", j.get("error", ""))


def _one(jid, cfg, cache, prev_recs):
    """Fetch one jurisdiction: (jurisdiction record, bills). A failure keeps the previous records, marked stale."""
    import inspect
    name, source, fn, src_url = ADAPTERS[jid]
    try:
        recs = fn(cfg.get(jid, {}), cache, prev_recs) if len(inspect.signature(fn).parameters) >= 3 else fn(cfg.get(jid, {}), cache)
        return {"id": jid, "name": name, "source": source, "source_url": src_url, "ok": True, "bills": sum(1 for r in recs if not r.get("hidden"))}, recs
    except NotModified:
        return {"id": jid, "name": name, "source": source, "source_url": src_url, "ok": True, "bills": len(prev_recs), "unchanged": True}, prev_recs
    except Exception as e:
        log("legislation", jid, "failed:", e)
        return ({"id": jid, "name": name, "source": source, "source_url": src_url, "ok": False, "error": str(e)[:120], "bills": len(prev_recs),
                 "stale": True}, prev_recs)


NEEDS_KEY = {"US": US_KEY_ENV}


def active(jid):
    """False for a source that needs a key nobody has provided: it is left out, not reported as failing."""
    import os
    return jid not in NEEDS_KEY or bool(os.environ.get(NEEDS_KEY[jid]))


def collect(cfg, previous, cache=None, only=None, workers=6):
    """Fetch every configured jurisdiction (or only those in `only`), several legislatures at a time (each adapter
    keeps its own pauses between requests to the same site); a failing source keeps its previous records (marked
    stale). Output order follows the configuration."""
    from concurrent.futures import ThreadPoolExecutor
    juris, bills = [], []
    prev_by, prev_j = {}, {j["id"]: j for j in (previous or {}).get("jurisdictions", [])}
    for b in (previous or {}).get("bills", []):
        prev_by.setdefault(b["jurisdiction"], []).append(b)
    ids = [j for j in cfg.get("jurisdictions", ["CA-federal"]) if active(j)]
    todo = [j for j in ids if only is None or j in only or j not in prev_j]
    with ThreadPoolExecutor(max(1, min(workers, len(todo) or 1))) as ex:
        done = dict(zip(todo, ex.map(lambda j: _one(j, cfg, cache, prev_by.get(j, [])), todo)))
    for jid in ids:
        rec, recs = done.get(jid) or (prev_j[jid], prev_by.get(jid, []))
        juris.append(rec)
        bills += recs
    return {"jurisdictions": juris, "bills": bills,
            "categories": {k: v[0] for k, v in CATEGORIES.items()},
            "stages": {"introduced": "Introduced", "second_reading": "Second reading (US: on the calendar, awaiting a floor vote)",
                       "committee": "In committee or report stage",
                       "third_reading": "Third reading (US: passed one chamber)",
                       "passed": "Passed, awaiting Royal Assent (US: passed both chambers, awaiting the President)",
                       "enacted": "Enacted: Royal Assent or signed into law (may not yet be in force)",
                       "defeated": "Defeated", "not_proceeded": "Not proceeded with",
                       "agenda": "On a municipal council or committee agenda (a subject for discussion, not a decision)"},
            "note": "Descriptive tracking of bills whose titles touch civil liberties. Never scored. A category is a subject, "
                    "not a judgement; proposed bills are not law."}
