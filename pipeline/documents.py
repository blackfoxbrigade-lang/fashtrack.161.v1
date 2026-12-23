"""Primary-source document library (directive 6.3).

One record per official document the monitor links to: every bill in the legislation monitor (any legislature) and
every reported development whose link is an official source (government, parliament, court or intergovernmental
domain). Each has a permanent identifier, its publisher, dates, jurisdiction, type, related indicators, evidence
status, link availability and a history of its stage, kept in state so a bill's progress becomes a timeline. Links are
checked a few at a time (oldest check first); nothing is copied: documents are linked, never republished."""
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit

from . import evidence

UA = "WWAM/1.1 (+https://github.com/blackfoxbrigade-lang/fashtrack.161.v1)"
REUSE = "linked only: open the official page; WWAM copies no document text"


def check_link(url, timeout=15):
    """HTTP status of an official page: HEAD first, GET when HEAD is refused. Never raises."""
    for method in ("HEAD", "GET"):
        try:
            req = urllib.request.Request(url, method=method, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status
        except urllib.error.HTTPError as e:
            if method == "HEAD" and e.code in (403, 405, 501):
                continue
            return e.code
        except Exception:                      # noqa: BLE001
            if method == "HEAD":
                continue
            return 0
    return 0


ELECTION_HOSTS = {
    "elections.ca", "www.elections.ca", "www.bundeswahlleiterin.de", "bundeswahlleiterin.de",
    "www.electoralcommission.org.uk", "www.aec.gov.au", "elections.nz", "www.elections.nz",
}


def election_source(url):
    try:
        parsed = urlsplit(url or "")
        return parsed.scheme == "https" and parsed.netloc.lower() in ELECTION_HOSTS
    except ValueError:
        return False


def build(bills, jurisdictions, events, registry, now, check=None, max_checks=40, generated="", records=()):
    """Returns (documents.json payload, updated registry). `check(url)` returns an HTTP status (0: unreachable)."""
    today = time.strftime("%Y-%m-%d", time.gmtime(now))
    jname = {j["id"]: j.get("name", j["id"]) for j in jurisdictions or []}
    docs = []
    for record in records:
        did = record["id"]
        registry.setdefault(did, {"first_seen": today, "history": []})
        docs.append({**record, "type": "archive"})
    for b in bills or []:
        did = f"bill:{b['jurisdiction']}:{b['id']}"
        r = registry.setdefault(did, {"first_seen": today, "history": []})
        if not r["history"] or r["history"][-1][1] != b.get("stage"):
            r["history"].append([today, b.get("stage")])
        docs.append({"id": did, "type": "bill", "title": b["title"], "publisher": jname.get(b["jurisdiction"], b["jurisdiction"]),
                     "jurisdiction": b["jurisdiction"], "date": b.get("latest") or (b.get("dates") or {}).get("introduced"),
                     "stage": b.get("stage"), "status": b.get("status"), "categories": b.get("categories", []), "url": b["url"]})
    for e in events or []:
        if not e.get("publish", True) or e.get("type") in ("drop", "unreviewed", "candidate"):
            continue
        if not (evidence._official(e.get("url")) or election_source(e.get("url"))):
            continue
        did = f"report:{e['id']}"
        registry.setdefault(did, {"first_seen": today, "history": []})
        docs.append({"id": did, "type": "official report", "title": e["title"], "publisher": e.get("source") or e["url"].split("/")[2],
                     "jurisdiction": ",".join(e.get("iso3", [])), "date": time.strftime("%Y-%m-%d", time.gmtime(e["ts"])),
                     "indicator": e.get("type"), "event": e["id"], "url": e["url"]})
    # link health: the documents checked longest ago first, a few per run
    if check:
        grouped = {}
        for d in docs:
            state = registry[d["id"]]
            if state.get("url", d["url"]) != d["url"]:
                state["previous"] = {"url": state["url"], "link": state.pop("link", None)}
                state.pop("last_ok", None)
            state["url"] = d["url"]
            grouped.setdefault(d["url"], []).append(state)

        def oldest(url):
            return min((s.get("link") or {}).get("checked", "") for s in grouped[url])

        for url in sorted(grouped, key=oldest)[:max_checks]:
            status = check(url)
            for state in grouped[url]:
                previous = state.get("link", {})
                if 200 <= status < 400:
                    state["last_ok"] = today
                elif 200 <= previous.get("status", 0) < 400:
                    state["last_ok"] = previous.get("checked")
                state["link"] = {"status": status, "checked": today}
    keep = {d["id"] for d in docs}
    for did in [k for k in registry if k not in keep]:            # documents gone from the sources: kept 90 days, then forgotten
        if registry[did].get("first_seen", today) < time.strftime("%Y-%m-%d", time.gmtime(now - 90 * 86400)):
            del registry[did]
    for d in docs:
        r = registry[d["id"]]
        link = r.get("link") or {}
        d.update({"last_ok": r.get("last_ok"), "first_seen": r["first_seen"], "history": r["history"], "reuse": REUSE,
                  "availability": ("available" if 200 <= link.get("status", 0) < 400 else f"unavailable ({link['status'] or 'no answer'})")
                  if link else "not yet checked", "last_verified": link.get("checked")})
    docs.sort(key=lambda d: (d.get("date") or "", d["id"]), reverse=True)
    return {"generated": generated, "count": len(docs), "documents": docs,
            "note": "Selected institutional archive records, bills from the legislation monitor and reported developments from official sources. "
                    "Links only; availability is checked a few documents at a time."}, registry
