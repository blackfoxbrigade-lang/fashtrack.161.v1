"""Office-holders used to recognise the acting government in a headline ("Milei decrees...", "Rubio orders...").

Heads of state and government of every sovereign state, plus the offices listed in config ("offices"), come from
Wikidata (CC0) and are refreshed daily. Nothing here is typed in by hand: when an office changes hands, the new
holder's name starts attributing and the former holder's name stops, on the next refresh. A failed refresh keeps the
previous list (and says so). Names are matched only to decide which government a story is about; nobody is scored.
"""
import json
import re
import unicodedata
import urllib.parse

from .util import http_get, log

SPARQL = "https://query.wikidata.org/sparql?format=json&query="
EVERY_HOURS = 24
V = 2      # bump when the queries change, so the list is fetched again at once

# family names shared by too many public figures to point at one government on their own (the full name still does)
COMMON = {"Lee", "Kim", "Park", "Choi", "Chung", "Khan", "Singh", "Kumar", "Ali", "Ahmed", "Ahmad", "Mohammed", "Muhammad", "Hassan",
          "Hussein", "Abdullah", "Ibrahim", "Rahman", "Aziz", "Said", "Saleh", "Sharif", "Smith", "Jones", "Brown", "Williams", "Johnson",
          "King", "May", "Price", "Rich", "Young", "Bush", "Rice", "Love", "Wong", "Chan", "Nguyen", "Tran", "Le", "Wang", "Li", "Zhang",
          "Liu", "Chen", "Garcia", "Rodriguez", "Martinez", "Lopez", "Gonzalez", "Perez", "Sanchez", "Silva", "Santos", "Costa", "Diallo",
          "Traore", "Toure", "Kone", "Ba", "Sy", "Mohamed", "Musa", "Bello", "Ruto", "Al", "Bin", "Ben", "Abu", "Van", "De", "Da", "Von"}
COMMON |= {"Fernandez", "Hernandez", "Gomez", "Diaz", "Torres", "Flores", "Rivera", "Morales", "Ortiz", "Castro", "Romero", "Alvarez",
           "Ruiz", "Mendoza", "Vargas", "Herrera", "Medina", "Ramos", "Pereira", "Ferreira", "Oliveira", "Souza", "Lima", "Gomes", "Martins",
           "Rocha", "Alves", "Ribeiro", "Levy", "Cohen", "Hasan", "Mahmood", "Mahmoud", "Ahmadi", "Mohammadi", "Novak", "Horvat", "Nagy",
           "Toth", "Martin", "Thomas", "Robert", "Richard", "Muller", "Schmidt", "Fischer", "Weber", "Meyer", "Wagner", "Rossi", "Russo",
           "Popov", "Ivanov", "Petrov", "Mensah", "Banda", "Phiri", "Moyo", "Diop", "Ndiaye", "Barry", "Camara", "Keita", "Coulibaly",
           "Traore", "Abbas", "Mahama", "Kaya", "Yilmaz", "Celik", "Demir", "Sahin",
           # English family names and words, and common given names, that appear in headlines about other people
           "Davis", "Mason", "Taylor", "Wilson", "Moore", "White", "Harris", "Clark", "Lewis", "Walker", "Hall", "Allen", "Wright",
           "Scott", "Green", "Baker", "Adams", "Nelson", "Hill", "Campbell", "Mitchell", "Roberts", "Carter", "Phillips", "Evans",
           "Turner", "Parker", "Collins", "Edwards", "Stewart", "Morris", "Murphy", "Cook", "Rogers", "Morgan", "Cooper", "Reed",
           "Bailey", "Bell", "Kelly", "Howard", "Ward", "Watson", "Brooks", "Bennett", "Gray", "James", "Hughes", "Ross", "Foster",
           "Powell", "Perry", "Russell", "Graham", "Marshall", "Hamilton", "Wells", "West", "Cole", "Hayes", "Jordan", "Ford",
           "Gibson", "Ellis", "Stevens", "Murray", "Wallace", "Grant", "Hunter", "Black", "Stone", "Holmes", "Palmer", "Mills",
           "Rose", "Dean", "Hart", "Lane", "Hope", "Little", "Pavel", "Heine", "Salam", "Rama", "Talon", "Neves", "Haas", "Addo",
           "Paul", "John", "Peter", "David", "Daniel", "Michael", "Joseph", "George", "Francis", "Grace", "Faith", "Mercy", "Pierre",
           "Michal", "Marcos", "Browne", "Burton", "Simons", "Serrano", "Connolly", "Barrow", "Carvalho", "Ortega", "Marrero",
           "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday", "January", "February", "March", "April",
           "June", "July", "August", "September", "October", "November", "December"}
ROMAN = re.compile(r"^(?:[IVX]+|[IVX]+\.)$")
# well-known names that begin with an office-holder's family name but are something else
MASK = re.compile(r"Boko\s+Haram")


def _q(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')


def heads_query():
    """Current heads of state (P35) and government (P6) of sovereign states. A statement with an end date, a
    deprecated statement or a holder who has died is not current."""
    return """SELECT ?iso ?role ?person ?personLabel (SAMPLE(?start) AS ?since)
  (GROUP_CONCAT(DISTINCT ?famLabel; separator="|") AS ?fams) (GROUP_CONCAT(DISTINCT ?citIso; separator="|") AS ?cits) WHERE {
  ?country wdt:P31 wd:Q3624078 ; wdt:P298 ?iso .
  FILTER NOT EXISTS { ?country wdt:P576 ?dissolved }
  VALUES (?p ?ps ?role) { (p:P35 ps:P35 "head of state") (p:P6 ps:P6 "head of government") }
  ?country ?p ?st . ?st ?ps ?person . ?person wdt:P31 wd:Q5 .
  ?st wikibase:rank ?rank . FILTER(?rank != wikibase:DeprecatedRank)
  FILTER NOT EXISTS { ?st pq:P582 ?end }
  FILTER NOT EXISTS { ?person wdt:P570 ?died }
  OPTIONAL { ?st pq:P580 ?start }
  ?person rdfs:label ?personLabel . FILTER(lang(?personLabel) = "en")
  OPTIONAL { ?person wdt:P734 ?fam . ?fam rdfs:label ?famLabel . FILTER(lang(?famLabel) = "en") }
  OPTIONAL { ?person wdt:P27 ?cit . ?cit wdt:P298 ?citIso }
} GROUP BY ?iso ?role ?person ?personLabel"""


def offices_query(offices):
    """Current holders of named offices (config "offices": [{"office": "<English Wikidata label>", "iso3": ...}]),
    from the holders' own "position held" (P39) statements. The office must belong to that country (labels such as
    "Minister of the Interior" are shared by many countries)."""
    vals = " ".join(f'("{_q(o["office"])}"@en "{o["iso3"]}")' for o in offices)
    return f"""SELECT ?iso ?role ?person ?personLabel (SAMPLE(?start) AS ?since)
  (GROUP_CONCAT(DISTINCT ?famLabel; separator="|") AS ?fams) (GROUP_CONCAT(DISTINCT ?citIso; separator="|") AS ?cits) WHERE {{
  VALUES (?role ?iso) {{ {vals} }}
  ?pos rdfs:label ?role ; (wdt:P1001|wdt:P17) ?jur . ?jur wdt:P298 ?iso .
  ?person p:P39 ?st . ?st ps:P39 ?pos . ?person wdt:P31 wd:Q5 .
  ?st wikibase:rank ?rank . FILTER(?rank != wikibase:DeprecatedRank)
  FILTER NOT EXISTS {{ ?st pq:P582 ?end }}
  FILTER NOT EXISTS {{ ?person wdt:P570 ?died }}
  OPTIONAL {{ ?st pq:P580 ?start }}
  ?person rdfs:label ?personLabel . FILTER(lang(?personLabel) = "en")
  OPTIONAL {{ ?person wdt:P734 ?fam . ?fam rdfs:label ?famLabel . FILTER(lang(?famLabel) = "en") }}
  OPTIONAL {{ ?person wdt:P27 ?cit . ?cit wdt:P298 ?citIso }}
}} GROUP BY ?iso ?role ?person ?personLabel"""


def parse(js):
    """SPARQL JSON -> records, keeping for each country and office only the most recently started holder(s). Where
    no start date tells old from new and more than three holders remain, the office is left out rather than guessed."""
    def v(b, k):
        return (b.get(k) or {}).get("value") or ""
    rows = {}
    for b in js.get("results", {}).get("bindings", []):
        iso, role = v(b, "iso").upper(), str(b.get("role", {}).get("value", ""))
        if not re.fullmatch(r"[A-Z]{3}", iso) or not v(b, "personLabel"):
            continue
        rows.setdefault((iso, role), []).append({
            "iso3": iso, "office": role, "name": v(b, "personLabel"), "qid": v(b, "person").rsplit("/", 1)[-1],
            "since": v(b, "since")[:10] if re.match(r"\d{4}-\d\d-\d\d", v(b, "since")) else None, "family": [f for f in v(b, "fams").split("|") if f],
            "citizenship": sorted({c.upper() for c in v(b, "cits").split("|") if c})})
    out = []
    for (_iso, _role), rs in sorted(rows.items()):
        dated = [r for r in rs if r["since"]]
        if dated:
            top = max(r["since"] for r in dated)
            keep = [r for r in dated if r["since"] == top]
        else:
            keep = rs if len(rs) <= 3 else []
        out += sorted(keep, key=lambda r: r["qid"])
    return out


def refresh(prev, offices, now, fetch=True, get=None):
    """Re-query at most once a day (or when the rules or the office list change); keep the previous list on failure."""
    prev = prev or {}
    key = f"{V}:" + json.dumps(offices or [], sort_keys=True)
    out = {"fetched": prev.get("fetched", 0), "key": prev.get("key"), "people": prev.get("people") or [], "status": prev.get("status")}
    if not fetch or (now - out["fetched"] < EVERY_HOURS * 3600 and out["key"] == key and out["people"]):
        return out
    get = get or (lambda q: json.loads(http_get(SPARQL + urllib.parse.quote(q), timeout=90, retries=1,
                                                headers={"Accept": "application/sparql-results+json"})))
    try:
        people = parse(get(heads_query()))
        if len(people) < 100:          # a partial answer would silently drop most governments
            raise ValueError(f"only {len(people)} heads of state and government returned")
        found = parse(get(offices_query(offices))) if offices else []
        people += found
        out.update(people=people, fetched=now, key=key,
                   status=f"ok: {len(people)} office-holders in {len({p['iso3'] for p in people})} countries; "
                          f"{len({p['office'] for p in found})} of {len(offices or [])} configured offices found")
    except Exception as ex:
        log("leaders: Wikidata failed:", ex)
        out["status"] = f"failed: {str(ex)[:100]} (previous list kept)"
    return out


def _fold(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def _alt(s):
    s = s.strip()
    return {s, _fold(s)}


def patterns(people, is_place=lambda s: False):
    """(regex, iso3) pairs. Every holder's full name matches; the family name alone matches only when it is
    distinctive: at least four letters, not shared with another office-holder, not a very common name, not a place. A person who heads
    several states (a monarch of several realms, the French president as co-prince of Andorra) is matched to the
    state of their citizenship, or not at all if that does not settle it."""
    by_person = {}
    for p in people:
        by_person.setdefault(p["qid"], {"p": p, "iso": set()})["iso"].add(p["iso3"])
    fam_count = {}
    for d in by_person.values():
        f = (d["p"].get("family") or [""])[0]
        if f:
            fam_count[f] = fam_count.get(f, 0) + 1
    out = []
    for d in sorted(by_person.values(), key=lambda d: d["p"]["qid"]):
        p, isos = d["p"], d["iso"]
        if len(isos) > 1:
            isos = isos & set(p.get("citizenship") or [])
        if len(isos) != 1:
            continue
        names = _alt(p["name"])
        fam = (p.get("family") or [""])[0]
        if (fam and fam_count.get(fam) == 1 and _fold(fam) not in COMMON and len(_fold(fam)) >= 4 and not ROMAN.match(fam)
                and fam in p["name"] and not is_place(fam) and not is_place(_fold(fam))):
            names |= _alt(fam)
        alts = sorted((n for n in names if n), key=len, reverse=True)
        rx = re.compile(r"(?<![\w-])(?:" + "|".join(re.escape(n).replace(r"\ ", " ").replace(" ", r"\s+") for n in alts) + r")(?![\w-])")
        out.append((rx, next(iter(isos))))
    return out
