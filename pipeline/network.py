"""Network map: documented connections between governments, blocs and organisations (descriptive, never scored).

Every connection comes from a public record and carries its source and dates; nothing is inferred from news
co-mentions, and no private individual is a node. Three kinds, each refreshed at most once a week:

* member_of: a country's membership of a security, political or economic bloc, with start and end dates where the
  record has them (Wikidata, CC0; e.g. membership of the CSTO, NATO, the SCO, ECOWAS or the Alliance of Sahel States).
* foreign_agent: a firm registered under the US Foreign Agents Registration Act to act for a foreign government,
  ministry, embassy or ruling body (paid lobbying, public relations or legal work), with registration and termination
  dates (US Department of Justice FARA bulk data, public domain). Registrants who are individuals are left out, and so
  are principals that are not governments or political bodies. Amounts are in the filings, not in the bulk data.
* profile links: connections recorded in an owner-approved organisation profile (config/entities.json `links`), each
  with its own source (for example funding disclosed in an annual report or a court finding).
"""
import csv
import io
import json
import re
import urllib.parse
import zipfile

from .countries import NAMES
from .util import http_get, log

EVERY_DAYS = 7
SPARQL = "https://query.wikidata.org/sparql?format=json&query="
FARA_FP = "https://efile.fara.gov/bulk/zip/FARA_All_ForeignPrincipals.csv.zip"
FARA_SINCE = 2010
# English labels as in Wikidata; for each, the item with the most member countries is used (labels are ambiguous)
BLOCS = [
    ("NATO", "security"), ("Collective Security Treaty Organization", "security"), ("Shanghai Cooperation Organisation", "security"),
    ("Alliance of Sahel States", "security"), ("AUKUS", "security"), ("Quadrilateral Security Dialogue", "security"),
    ("BRICS", "political"), ("Union State", "political"), ("Commonwealth of Independent States", "political"),
    ("Bolivarian Alliance for the Peoples of Our America", "political"), ("Non-Aligned Movement", "political"),
    ("Community of Democracies", "political"), ("Council of Europe", "political"), ("Organisation of Islamic Cooperation", "political"),
    ("European Union", "economic"), ("Eurasian Economic Union", "economic"), ("Gulf Cooperation Council", "economic"),
    ("OPEC", "economic"), ("Mercosur", "economic"), ("Economic Community of West African States", "economic"),
    ("East African Community", "economic"), ("Southern African Development Community", "economic"),
    ("African Union", "regional"), ("Arab League", "regional"), ("Association of Southeast Asian Nations", "regional"),
    ("Organization of American States", "regional"), ("Organization for Security and Co-operation in Europe", "regional"),
]
TYPES = {"member_of": "Member of a bloc (Wikidata)",
         "foreign_agent": "Registered to act for a government (US FARA: paid lobbying, PR or legal work)",
         "funded_by": "Funded by (owner-approved profile, sourced)", "affiliated_with": "Affiliated with (owner-approved profile, sourced)",
         "allied_with": "Allied with (owner-approved profile, sourced)", "owned_by": "Owned or controlled by (owner-approved profile, sourced)",
         "split_from": "Split from (owner-approved profile, sourced)"}
SOURCES = {"member_of": {"name": "Wikidata (CC0)", "url": "https://www.wikidata.org/", "note": "Each bloc links to its Wikidata item; "
                         "membership dates are the item's start and end qualifiers where recorded."},
           "foreign_agent": {"name": "US Department of Justice, FARA bulk data (public domain)", "url": FARA_FP,
                             "note": "Registration number, foreign principals and dates as filed; terminated since " + str(FARA_SINCE) + " or still active. "
                                     "Look up a registration at https://efile.fara.gov/ for the filings, including amounts."}}
GOV = re.compile(r"\b(?:government|embassy|ministry|minist[eè]re|ministerio|office of the (?:president|prime minister)|presidency|president of|"
                 r"prime minister|royal court|kingdom of|republic of|state of|permanent mission|mission of|consulate|parliament|"
                 r"national assembly|cabinet|council of ministers|central bank|armed forces|ruling party|political party|party)\b", re.I)
PERSON = re.compile(r"^[A-Z][A-Za-z'’\-]+,\s+[A-Z]")      # "Lastname, Firstname": an individual registrant
SOLE = re.compile(r"\blaw offices? of\b", re.I)               # a sole practitioner's office: a person in practice, left out
CORP = re.compile(r"\b(?:llc|inc|l\.l\.c|llp|ltd|corp|co\.|group|associates|partners|strategies|consulting|company|law|pllc|international|"
                  r"global|communications|affairs|public|advisors|advisers|lp|plc|gmbh|firm|solutions|holdings)\b", re.I)


def _year(v):
    m = re.search(r"(\d{4})", v or "")
    return int(m.group(1)) if m else None


def _iso_date(v):
    """'12/17/2026' (FARA) or '2022-05-16T00:00:00Z' (Wikidata) -> '2026-12-17'; None when empty."""
    v = (v or "").strip()
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", v)
    if m:
        return f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}"
    m = re.match(r"[+]?(\d{4})-(\d{2})-(\d{2})", v)
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}".replace("-00", "-01") if m else None


def blocs_query():
    names = " ".join('"' + n.replace('"', "") + '"@en' for n, _ in BLOCS)
    # the name may be the item's label or an alias; membership may be recorded on the country ("member of") or on the
    # bloc ("has part"); only items with an ISO 3166 alpha-3 code (countries) count
    return ("SELECT ?name ?org ?iso ?start ?end WHERE { VALUES ?name { " + names + " } ?org rdfs:label|skos:altLabel ?name . "
            "{ ?c p:P463 ?st . ?st ps:P463 ?org . } UNION { ?org p:P527 ?st . ?st ps:P527 ?c . } "
            "?c wdt:P298 ?iso . OPTIONAL { ?st pq:P580 ?start } OPTIONAL { ?st pq:P582 ?end } }")


def parse_blocs(data):
    """Wikidata answer -> (bloc nodes, member_of edges). For each label the item with the most member countries wins."""
    kind = dict(BLOCS)
    rows = (data.get("results") or {}).get("bindings") or []
    by = {}
    for r in rows:
        name, org, iso = r["name"]["value"], r["org"]["value"].rsplit("/", 1)[-1], r["iso"]["value"].upper()
        by.setdefault(name, {}).setdefault(org, []).append((iso, _iso_date((r.get("start") or {}).get("value")), _iso_date((r.get("end") or {}).get("value"))))
    nodes, edges = [], []
    for name, orgs in sorted(by.items()):
        org, members = max(orgs.items(), key=lambda kv: (len({m[0] for m in kv[1]}), kv[0]))
        nodes.append({"id": org, "type": "bloc", "name": name, "kind": kind.get(name, "regional"), "source_url": f"https://www.wikidata.org/wiki/{org}"})
        seen = {}
        for iso, start, end in members:
            if len(iso) != 3:
                continue
            k = (iso, start, end)
            if k not in seen:
                seen[k] = 1
                edges.append({"source": iso, "target": org, "type": "member_of", "since": start, "until": end})
    # a country listed both with and without an end date (rejoined, or an undated duplicate) keeps both rows
    return nodes, edges


def parse_fara(raw_zip, countries):
    """FARA foreign-principals bulk file -> (firm nodes, foreign_agent edges), one edge per firm and country."""
    with zipfile.ZipFile(io.BytesIO(raw_zip)) as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        text = z.read(name).decode("latin-1")
    links = {}
    for r in csv.DictReader(io.StringIO(text)):
        fp, reg, firm = (r.get("Foreign Principal") or "").strip(), (r.get("Registration Number") or "").strip(), (r.get("Registrant Name") or "").strip()
        iso = countries.get((r.get("Country/Location Represented") or "").strip())
        if not (fp and reg and firm and iso) or not GOV.search(fp):
            continue
        if (PERSON.match(firm) and not CORP.search(firm)) or SOLE.search(firm):
            continue
        start, end = _iso_date(r.get("Foreign Principal Registration Date")), _iso_date(r.get("Foreign Principal Termination Date"))
        if end and int(end[:4]) < FARA_SINCE:
            continue
        k = (reg, iso)
        e = links.setdefault(k, {"source": f"fara:{reg}", "target": iso, "type": "foreign_agent", "since": start, "until": end, "principals": [],
                                 "_firm": firm, "_active": False})
        e["since"] = min(x for x in (e["since"], start) if x) if (e["since"] or start) else None
        if not end:
            e["_active"] = True
        else:
            e["until"] = max(x for x in (e["until"], end) if x) if e["until"] else end
        if fp not in e["principals"] and len(e["principals"]) < 6:
            e["principals"].append(fp)
    nodes, edges = {}, []
    for (reg, _), e in sorted(links.items()):
        if e.pop("_active"):
            e["until"] = None
        firm = e.pop("_firm")
        nodes[f"fara:{reg}"] = {"id": f"fara:{reg}", "type": "firm", "name": firm, "registration": reg}
        edges.append(e)
    return list(nodes.values()), edges


def profile_links(entities):
    """Connections recorded in owner-approved profiles (validated by scripts/validate_entities.py)."""
    nodes, edges = [], []
    for p in entities or []:
        if p.get("type") == "person" or p.get("status") == "retired":
            continue                                                 # people are never network nodes
        links = p.get("links") or []
        if not links:
            continue
        nodes.append({"id": "p:" + p["id"], "type": "organisation", "name": p["name"], "iso3": p.get("iso3"), "ideology": p.get("ideology", []),
                      "profile": p["id"]})
        for ln in links:
            tgt = ln["to"]
            tgt = tgt if re.fullmatch(r"[A-Z]{3}|Q\d+", tgt) else "p:" + tgt
            edges.append({"source": "p:" + p["id"], "target": tgt, "type": ln["type"], "since": ln.get("since"), "until": ln.get("until"),
                          "source_name": "Owner-approved profile", "source_url": ln["source"], "note": ln.get("note")})
    return nodes, edges


def build(fetch=True, previous=None, countries=None, entities=None, now=0):
    """Rebuild the sourced parts at most every EVERY_DAYS (keeping the previous part when a source fails), then add
    profile links (always current). Returns the record kept in state."""
    prev = previous or {}
    import hashlib
    version = hashlib.sha256((blocs_query() + str(FARA_SINCE) + GOV.pattern + PERSON.pattern + SOLE.pattern).encode()).hexdigest()[:10]
    out = {"fetched": prev.get("fetched", 0), "version": prev.get("version"), "blocs": prev.get("blocs") or {"nodes": [], "edges": []},
           "fara": prev.get("fara") or {"nodes": [], "edges": []}, "status": dict(prev.get("status") or {})}
    if fetch and (now - out["fetched"] >= EVERY_DAYS * 86400 or out["version"] != version):     # weekly, or when the rules change
        out["version"] = version
        try:
            q = SPARQL + urllib.parse.quote(blocs_query())
            n, e = parse_blocs(json.loads(http_get(q, timeout=90, retries=1, headers={"Accept": "application/sparql-results+json"})))
            if n:
                out["blocs"] = {"nodes": n, "edges": e}
            out["status"]["blocs"] = f"ok: {len(n)} blocs, {len(e)} memberships"
        except Exception as ex:
            log("network: Wikidata blocs failed:", ex)
            out["status"]["blocs"] = f"failed: {str(ex)[:100]} (previous data kept)"
        try:
            n, e = parse_fara(http_get(FARA_FP, timeout=120, retries=1, binary=True), countries or {})
            if n:
                out["fara"] = {"nodes": n, "edges": e}
            out["status"]["fara"] = f"ok: {len(n)} firms, {len(e)} firm-government links since {FARA_SINCE}"
        except Exception as ex:
            log("network: FARA failed:", ex)
            out["status"]["fara"] = f"failed: {str(ex)[:100]} (previous data kept)"
        out["fetched"] = now
        log("network:", out["status"])
    return out


def publish(state, scores, entities, generated):
    """The published graph: sourced parts from state, profile links, and a node for every government involved."""
    pn, pe = profile_links(entities)
    nodes = {n["id"]: n for n in state["blocs"]["nodes"] + state["fara"]["nodes"] + pn}
    edges = state["blocs"]["edges"] + state["fara"]["edges"] + pe
    for e in edges:
        for end in (e["source"], e["target"]):
            if re.fullmatch(r"[A-Z]{3}", end) and end not in nodes:
                s = scores.get(end) or {}
                nodes[end] = {"id": end, "type": "government", "name": s.get("name") or NAMES.get(end, end),
                              **({"score": s["score"]} if "score" in s else {})}
    edges = [e for e in edges if e["source"] in nodes and e["target"] in nodes]
    deg = {}
    for e in edges:
        for end in (e["source"], e["target"]):
            deg[end] = deg.get(end, 0) + 1
    return {"generated": generated, "fetched": state.get("fetched"), "status": state.get("status", {}), "types": TYPES, "sources": SOURCES,
            "nodes": sorted(({**n, "degree": deg.get(n["id"], 0)} for n in nodes.values()), key=lambda n: (n["type"], n["name"])),
            "edges": edges,
            "note": "Documented connections only, each with its source and dates; nothing is inferred from news reports, and no "
                    "private individual is shown. A connection is not an accusation: membership of a bloc and registered "
                    "lobbying are lawful and public. Descriptive; never part of any score."}
