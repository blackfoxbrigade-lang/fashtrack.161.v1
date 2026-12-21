"""Build the machine-readable source registry (config/source_registry.json) from config/config.json.

Usage: python scripts/build_source_registry.py [--check]
The registry records, for every source: URL, coverage, language, type, access method, licence and redistribution
terms, attribution, rate limits, failure behaviour and how its reliability is (or is not) assessed. Live health
(last success, failures) is merged in by the pipeline into data/sources.json. --check fails if the registry is stale."""
import json
import os
import sys
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RIGHTS = {"Amnesty International", "Human Rights Watch", "Committee to Protect Journalists", "Access Now", "Article 19", "Freedom House",
          "SPLC", "GNET", "Hindutva Watch", "Citizen Lab", "OONI", "IFEX", "Global Voices Advox", "Front Line Defenders",
          "Canadian Civil Liberties Association"}
INVESTIGATIVE = {"Bellingcat", "ProPublica", "Coda Story", "Rest of World", "InSight Crime"}
HUMANITARIAN = {"ReliefWeb updates"}
RSS_TERMS = {"licence": "Publisher copyright", "redistribution": "Headline, link, date and source name only; article text is never stored or republished",
             "attribution": "Source name shown with every headline; headline links to the publisher",
             "collection": "Public RSS/Atom feed, fetched at most once per hourly run with conditional requests (ETag / Last-Modified)",
             "rate_limit": "1 request per run (about hourly); honours Retry-After",
             "failure_behaviour": "Retried with backoff; after 3 consecutive failed runs quarantined for 3 h, doubling to 48 h; shown on the Data page",
             "reliability": "Not rated. WWAM does not score outlets; corroboration across independent outlets is what raises an event's weight."}
OTHER = [
    {"id": "gdelt-gkg", "name": "GDELT Global Knowledge Graph 2.0", "url": "http://data.gdeltproject.org/gdeltv2/", "type": "event metadata",
     "coverage": "global", "language": "en (English-language GKG)", "access": "15-minute CSV files",
     "licence": "GDELT open data: unrestricted use with citation", "redistribution": "Headlines and links derived from it are published; themes used internally",
     "attribution": "The GDELT Project", "collection": "Each 15-minute file processed once", "rate_limit": "Static files; no API calls",
     "failure_behaviour": "Missing files skipped and retried next run", "reliability": "Machine-extracted; themes and locations are noisy"},
    {"id": "legisinfo", "name": "LEGISinfo, Parliament of Canada", "url": "https://www.parl.ca/legisinfo/", "type": "legislative record",
     "coverage": "Canada, federal Parliament", "language": "en", "access": "Official JSON bill list", "licence": "Parliamentary copyright (see parl.ca Important Notices); only bill metadata is used, with attribution",
     "redistribution": "Bill number, title, stage, dates, sponsor and official link", "attribution": "Parliament of Canada (LEGISinfo)",
     "collection": "Every 6 hours, conditional requests", "rate_limit": "1 request per 6 h", "failure_behaviour": "Previous records kept and marked stale",
     "reliability": "Official record; categories come from bill titles and are descriptive only", "scored": False},
    {"id": "ola-bills", "name": "Legislative Assembly of Ontario, current bills", "url": "https://www.ola.org/en/legislative-business/bills/current", "type": "legislative record",
     "coverage": "Ontario, provincial legislature", "language": "en", "access": "Official HTML bill list with each bill's status table (no API offered)",
     "licence": "Speaker's permission for reasonable, fair, non-commercial use of excerpts with credit (ola.org copyright and privacy page)",
     "redistribution": "Bill number, title, stage, dates, sponsors, procedural steps and official links; no bill text",
     "attribution": "Legislative Assembly of Ontario", "collection": "Every 6 hours, conditional requests; robots.txt permits the bill pages",
     "rate_limit": "1 request per 6 h", "failure_behaviour": "Previous records kept and marked stale; a page without a bill list raises an error",
     "reliability": "Official record; categories come from bill titles, except time allocation and closure, which come from the procedural record", "scored": False},
    {"id": "ab-bills", "name": "Legislative Assembly of Alberta, bills", "url": "https://www.assembly.ab.ca/assembly-business/bills/bills-by-legislature",
     "type": "legislative record", "coverage": "Alberta, provincial legislature", "language": "en", "access": "Official HTML bill list and bill pages (no API offered)",
     "licence": "Speaker's permission for personal or public non-commercial use with acknowledgement, unaltered except for length, not presented as an official version (assembly.ab.ca disclaimer)",
     "redistribution": "Bill number, title, stages with dates, Royal Assent and coming-into-force notes, sponsor and official links; no bill text",
     "attribution": "Legislative Assembly of Alberta", "collection": "Bill list every 6 hours; each bill page at most once a day (at most 40 per run, 0.3 s apart); bills in force are not refetched",
     "rate_limit": "About 70 requests a day", "failure_behaviour": "Previous records kept; a failed bill page keeps its previous details",
     "reliability": "Official record; categories come from bill titles, except fast passage, which comes from the official dates", "scored": False},
    {"id": "bc-bills", "name": "Legislative Assembly of British Columbia, progress of bills", "url": "https://www.leg.bc.ca/", "type": "legislative record",
     "coverage": "British Columbia, provincial legislature", "language": "en",
     "access": "The public data service the Assembly's website uses (api.lims.leg.bc.ca: one GraphQL session lookup and one progress-of-bills request); undocumented, so a change raises an error and the previous records are kept",
     "licence": "Copyright claimed by the Legislative Assembly and the King's Printer for British Columbia; only factual bill metadata is used, with credit and links (the Speaker permits excerpts for research, criticism and review)",
     "redistribution": "Bill number, title, reading dates, Royal Assent, statute chapter, sponsor and official links; no bill text",
     "attribution": "Legislative Assembly of British Columbia", "collection": "Every 6 hours (2 requests)", "rate_limit": "8 requests a day",
     "failure_behaviour": "Previous records kept and marked stale", "reliability": "Official record; categories come from bill titles, except fast passage", "scored": False},
    {"id": "qc-bills", "name": "Assemblée nationale du Québec, bills", "url": "https://www.assnat.qc.ca/en/travaux-parlementaires/projets-loi/index.html",
     "type": "legislative record", "coverage": "Quebec, National Assembly", "language": "en (stage names in French)", "access": "Official HTML bill list for the session and each bill's stages page",
     "licence": "Reproduction free of charge for reasonable, fair, non-commercial use, unaltered, crediting the Assemblée nationale du Québec (assnat.qc.ca terms of use)",
     "redistribution": "Bill number, title, type, last stage completed and official links; no bill text", "attribution": "Assemblée nationale du Québec",
     "collection": "Bill list every 6 hours; each bill's stages page at most once a day (at most 30 per run, 0.3 s apart), never again once assented; robots.txt permits the bill pages", "rate_limit": "Under 40 requests a day at the current session's size", "failure_behaviour": "Previous records kept and marked stale",
     "reliability": "Official record; categories from bill titles, except fast passage and the exceptional legislative procedure, which come from the bill's stages page", "scored": False},
    {"id": "mb-bills", "name": "Legislative Assembly of Manitoba, status of bills", "url": "https://www.gov.mb.ca/legislature/business/billstatus.pdf",
     "type": "legislative record", "coverage": "Manitoba, provincial legislature", "language": "en (bilingual titles cut to English)", "access": "The Clerk's Status of Bills PDF, read by word position",
     "licence": "Non-commercial reproduction permitted, unaltered except for length, source acknowledged, not presented as published under the Assembly's authority (gov.mb.ca/legislature copyright statement)",
     "redistribution": "Bill number, title, sponsor, stage dates, committee and official links; no bill text", "attribution": "Legislative Assembly of Manitoba",
     "collection": "Every 6 hours (1 request)", "rate_limit": "4 requests a day", "failure_behaviour": "Previous records kept and marked stale; a PDF without bill rows raises an error",
     "reliability": "Official record; reading a PDF table by position can misplace a cell if the layout changes; categories from titles, except fast passage", "scored": False},
    {"id": "sk-bills", "name": "Legislative Assembly of Saskatchewan, progress of bills", "url": "https://www.legassembly.sk.ca/legislative-business/bills/",
     "type": "legislative record", "coverage": "Saskatchewan, provincial legislature", "language": "en", "access": "The current Progress of Bills PDF linked from the bills page (found each time), read by word position",
     "licence": "No reuse terms published that WWAM could find; only factual bill metadata is used, with credit and links",
     "redistribution": "Bill number, title, member, stage dates, committee, coming-into-force code and official links; no bill text", "attribution": "Legislative Assembly of Saskatchewan",
     "collection": "Every 6 hours (2 requests)", "rate_limit": "8 requests a day", "failure_behaviour": "Previous records kept and marked stale",
     "reliability": "Official record; reading a PDF table by position can misplace a cell if the layout changes; categories from titles, except fast passage", "scored": False},
    {"id": "nb-bills", "name": "Legislative Assembly of New Brunswick, bills", "url": "https://www.legnb.ca/en/legislation/bills", "type": "legislative record",
     "coverage": "New Brunswick, provincial legislature", "language": "en", "access": "Official HTML bill list, read page by page until the session changes (at most 6 pages)",
     "licence": "Reproduction permitted without charge for research or reporting, with due diligence on accuracy and not as an official version (legnb.ca disclaimer)",
     "redistribution": "Bill number, title, type, sponsor, introduction date, status and official links; no bill text", "attribution": "Legislative Assembly of New Brunswick",
     "collection": "Every 6 hours (up to 6 requests)", "rate_limit": "Under 25 requests a day", "failure_behaviour": "Previous records kept and marked stale",
     "reliability": "Official record; only the introduction date and current status are on the list; categories from titles", "scored": False},
    {"id": "nu-bills", "name": "Legislative Assembly of Nunavut, bills", "url": "https://assembly.nu.ca/bills-and-legislation", "type": "legislative record",
     "coverage": "Nunavut, territorial legislature (consensus government)", "language": "en", "access": "Official HTML table with every stage date",
     "licence": "No reuse terms found on the page; only factual bill metadata is used, with credit and links",
     "redistribution": "Bill number, title, stage dates and official links; no bill text", "attribution": "Legislative Assembly of Nunavut",
     "collection": "Every 6 hours (1 request)", "rate_limit": "4 requests a day", "failure_behaviour": "Previous records kept and marked stale",
     "reliability": "Official record; categories from titles, except fast passage", "scored": False},
    {"id": "ns-bills", "name": "Nova Scotia House of Assembly, status of bills", "url": "https://nslegislature.ca/legislative-business/bills-statutes/current-bills",
     "type": "legislative record", "coverage": "Nova Scotia, provincial legislature", "language": "en",
     "access": "Official HTML status table for the session, plus each bill's status page when its status changes",
     "licence": "Crown copyright; download and reproduction for non-commercial use permitted (nslegislature.ca copyright notice)",
     "redistribution": "Bill number, title, type, party of sponsor, status, stage dates and official links; no bill text",
     "attribution": "Nova Scotia House of Assembly", "collection": "Every 6 hours (2 requests, plus up to 8 bill pages)",
     "rate_limit": "10 seconds between requests (robots.txt crawl delay)", "failure_behaviour": "Previous records kept and marked stale",
     "reliability": "Official record; categories from titles, except fast passage", "scored": False},
    {"id": "nl-bills", "name": "House of Assembly of Newfoundland and Labrador, progress of bills", "url": "https://www.assembly.nl.ca/HouseBusiness/Bills/",
     "type": "legislative record", "coverage": "Newfoundland and Labrador, provincial legislature", "language": "en",
     "access": "Official HTML progress table for the current session (every stage date, amendments, chapter)",
     "licence": "Excerpts may be cited for research, review and fair comment, with credit (assembly.nl.ca copyright statement); the printed version is official",
     "redistribution": "Bill number, title, stage dates, chapter and official links; no bill text", "attribution": "House of Assembly of Newfoundland and Labrador",
     "collection": "Every 6 hours (2 requests)", "rate_limit": "8 requests a day", "failure_behaviour": "Previous records kept and marked stale",
     "reliability": "Official record (electronic version for information); categories from titles, except fast passage", "scored": False},
    {"id": "geoboundaries", "name": "geoBoundaries (gbOpen ADM1)", "url": "https://www.geoboundaries.org/", "type": "boundaries", "coverage": "Kenya and the DR Congo (overrides)",
     "language": "n/a", "access": "API and simplified GeoJSON (boundary-overrides workflow)", "licence": "As stated per country by geoBoundaries; used only when clearly open (checked by the script)",
     "redistribution": "Simplified province shapes published", "attribution": "geoBoundaries (William & Mary geoLab) and its sources", "collection": "On demand",
     "rate_limit": "n/a", "failure_behaviour": "Natural Earth shapes kept", "reliability": "Current administrative units; simplified for display"},
    {"id": "wikidata-blocs", "name": "Wikidata: country memberships of blocs", "url": "https://query.wikidata.org/", "type": "network (connections)",
     "coverage": "27 security, political and economic blocs", "language": "n/a", "access": "SPARQL query service, once a week (1 request)",
     "licence": "CC0", "redistribution": "Memberships with start and end dates published in data/network.json", "attribution": "Wikidata",
     "collection": "Weekly", "rate_limit": "1 request a week", "failure_behaviour": "Previous connections kept", "reliability": "Community-edited; each bloc links to its item", "scored": False},
    {"id": "fara-bulk", "name": "US Department of Justice, FARA bulk data (foreign principals)", "url": "https://efile.fara.gov/", "type": "network (connections)",
     "coverage": "Firms registered to act for foreign governments, active or ended since 2010", "language": "en", "access": "Bulk CSV (zip), once a week (1 request)",
     "licence": "US government work, public domain", "redistribution": "Firm names, registration numbers, government principals and dates; individuals excluded",
     "attribution": "US Department of Justice, National Security Division, FARA Unit", "collection": "Weekly", "rate_limit": "1 request a week",
     "failure_behaviour": "Previous connections kept", "reliability": "Official filings; amounts are in the filings, not in the bulk file", "scored": False},
    {"id": "freedomhouse-owid", "name": "Freedom House, Freedom in the World scores (via Our World in Data)", "url": "https://freedomhouse.org/report/freedom-world",
     "type": "external comparison", "coverage": "About 195 countries, yearly", "language": "n/a", "access": "OWID grapher CSV, once a week",
     "licence": "Freedom House's terms (OWID: third-party data stays under the provider's terms); used only to compute statistics",
     "redistribution": "Not republished: only rank correlations and the countries ranked most differently", "attribution": "Freedom House; Our World in Data",
     "collection": "Weekly (2 requests)", "rate_limit": "2 requests a week", "failure_behaviour": "Previous statistics kept",
     "reliability": "Expert survey, yearly; a validity check, never an input", "scored": False},
    {"id": "un-m49", "name": "UN M49 regions (via lukes/ISO-3166-Countries-with-Regional-Codes)", "url": "https://unstats.un.org/unsd/methodology/m49/",
     "type": "classification", "coverage": "Every ISO 3166 country", "language": "n/a", "access": "CSV on GitHub (scripts/build_regions.py)",
     "licence": "CC BY-SA 4.0 (the tabulation); M49 by the UN Statistics Division", "redistribution": "Region and sub-region per country published (geo/regions.json)",
     "attribution": "UN Statistics Division; Luke Duncalfe and contributors", "collection": "On demand", "rate_limit": "n/a",
     "failure_behaviour": "Regions are optional; the briefing section and filters are left out", "reliability": "Standard statistical grouping; not a political classification"},
    {"id": "vdem-owid", "name": "V-Dem indices via Our World in Data", "url": "https://ourworldindata.org/", "type": "expert-coded baseline",
     "coverage": "about 180 countries, yearly", "language": "n/a", "access": "OWID grapher CSV", "licence": "CC BY 4.0 (OWID); V-Dem data CC BY-SA 4.0",
     "redistribution": "Derived risk baselines published with attribution", "attribution": "V-Dem Institute; Our World in Data",
     "collection": "Refreshed every 14 days", "rate_limit": "A few requests per refresh", "failure_behaviour": "Previous baseline kept",
     "reliability": "Peer-reviewed expert survey; lags events by up to a year"},
    {"id": "geonames", "name": "GeoNames", "url": "https://www.geonames.org/", "type": "gazetteer", "coverage": "global", "language": "multilingual names",
     "access": "Dump files (build-geo workflow)", "licence": "CC BY 4.0", "redistribution": "Place names and coordinates published", "attribution": "GeoNames",
     "collection": "Rebuilt on demand", "rate_limit": "n/a", "failure_behaviour": "Previous gazetteer kept", "reliability": "Community-maintained"},
    {"id": "natural-earth", "name": "Natural Earth admin-1 and country boundaries", "url": "https://www.naturalearthdata.com/", "type": "boundaries",
     "coverage": "global", "language": "n/a", "access": "Files (build-geo workflow; datamaps 0.5.9 world topology)", "licence": "Public domain",
     "redistribution": "Boundaries published", "attribution": "Natural Earth", "collection": "Rebuilt on demand", "rate_limit": "n/a",
     "failure_behaviour": "Previous files kept", "reliability": "Generalised boundaries; out-of-date provinces (Kenya, DR Congo) are replaced from geoBoundaries"},
    {"id": "nasa-gibs", "name": "NASA EOSDIS GIBS imagery", "url": "https://gibs.earthdata.nasa.gov/", "type": "imagery", "coverage": "global, daily",
     "language": "n/a", "access": "WMS mosaic (cached 6 h) and WMTS tiles in the browser", "licence": "NASA imagery: no copyright, credit requested",
     "redistribution": "Daily mosaic published", "attribution": "NASA EOSDIS GIBS / Worldview", "collection": "One mosaic per 6 h",
     "rate_limit": "Tiles fetched by readers' browsers only when zoomed in", "failure_behaviour": "Falls back to Blue Marble, then a generated texture",
     "reliability": "Cloud cover and swath gaps"},
    {"id": "bluesky", "name": "Bluesky Jetstream (public firehose)", "url": "https://docs.bsky.app/", "type": "social sample", "coverage": "Bluesky users",
     "language": "mostly en", "access": "WebSocket, 90-second sample per run", "licence": "Bluesky terms of service",
     "redistribution": "Aggregate topic counts only; no posts, accounts or identifiers stored", "attribution": "Bluesky",
     "collection": "90 seconds per run", "rate_limit": "One connection per run", "failure_behaviour": "Section hidden if no sample",
     "reliability": "One platform, not representative of public opinion; never used in scores"},
    {"id": "acled", "name": "ACLED (optional)", "url": "https://acleddata.com/", "type": "conflict events", "coverage": "global",
     "language": "en", "access": "API with credentials (off unless configured)", "licence": "ACLED terms: no redistribution of event data",
     "redistribution": "Never republished; may only influence scores when credentials are configured", "attribution": "ACLED",
     "collection": "Off by default", "rate_limit": "Per ACLED terms", "failure_behaviour": "Skipped", "reliability": "Researcher-coded"},
]


def build():
    cfg = json.load(open(os.path.join(ROOT, "config", "config.json"), encoding="utf-8"))
    out = []
    for f in cfg.get("rss", []):
        n = f["name"]
        typ = "rights monitor" if n in RIGHTS else "investigative" if n in INVESTIGATIVE else "humanitarian" if n in HUMANITARIAN else "news"
        geo = f.get("geo") or {}
        out.append({"id": "rss:" + urlparse(f["url"]).netloc.replace("www.", "") + urlparse(f["url"]).path.rstrip("/"), "name": n, "url": f["url"],
                    "site": urlparse(f["url"]).netloc.replace("www.", ""), "type": typ, "access": "RSS/Atom",
                    "coverage": geo.get("iso3", "international") + ("/" + geo["province_code"] if geo.get("province_code") else "") + ("/" + geo["city"] if geo.get("city") else ""),
                    "language": f.get("lang", "en"), "scored": True, **RSS_TERMS})
    return {"note": "Generated by scripts/build_source_registry.py from config/config.json. Live health: data/sources.json.",
            "sources": out + [{**o, "scored": o["id"] in ("gdelt-gkg", "vdem-owid")} for o in OTHER]}


if __name__ == "__main__":
    reg = build()
    path = os.path.join(ROOT, "config", "source_registry.json")
    text = json.dumps(reg, indent=1, ensure_ascii=False) + "\n"
    if "--check" in sys.argv:
        cur = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
        sys.exit(0 if cur == text else "source registry is stale: run python scripts/build_source_registry.py")
    open(path, "w", encoding="utf-8").write(text)
    print(len(reg["sources"]), "sources written to", path)
