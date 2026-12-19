"""Province and city gazetteer and matching.

Matching is deliberately conservative: a place is tagged only when its capitalised name appears in the headline
AND it belongs to a country already detected in that headline (or, for very large unambiguous cities, when it
implies the country). Events tagged to a city also count for the city's province.
Data: GeoNames (CC BY 4.0), built by scripts/build_gazetteer.py; config/gazetteer_seed.json is a small fallback."""
import re
import unicodedata

SUFFIX = re.compile(r"\s+(?:Province|Region|State|Governorate|Oblast|County|District|Department|Area|Prefecture|Municipality|Territory|Capital Territory|Metropolitan Area|Autonomous Region)$")
# Names that are also everyday words, other places, or political metonyms (e.g. "Washington says").
STOP = set(["Washington", "Georgia", "Jordan", "Chad", "Turkey", "Nice", "Reading", "Mobile", "Orange", "Bath", "Buffalo", "Phoenix", "Jackson", "Salem", "Hamilton", "Victoria", "Columbia", "Jersey", "Santiago", "Mexico", "Panama", "Lima", "Granada", "Guinea", "Niger", "Congo", "Sudan", "Cuba", "Peru", "Iran", "Iraq", "Syria", "China", "India", "Brazil", "Russia", "Israel", "Madison", "Lincoln", "Providence", "Charlotte", "Marion", "Mercy", "Bristol", "Cork", "Derby", "Hull", "Lancaster", "Windsor", "Bishop", "Cambridge", "Oxford", "Springfield", "Richmond", "Kingston", "Aurora", "Independence", "Liberty", "Union", "Central", "North", "South", "East", "West", "Capital", "National", "Federal", "Royal", "Holy", "Grand", "Bay", "Cape", "Mount", "Lake", "River", "Fort", "Port", "Saint", "Santa", "San"])
# province and state names that are also common words, directions or generic terms: never used to infer a country
ADM_STOP = {"Rivers", "Plateau", "Centre", "Center", "Coast", "Lakes", "Upper", "Lower", "Delta", "Western", "Northern", "Southern",
            "Eastern", "Northeast", "Northwest", "Southeast", "Southwest", "Littoral", "Nord", "Sud", "Est", "Ouest", "Islands", "Island",
            "Highlands", "Valley", "Metropolitan", "District", "Region", "Province", "City", "Kent", "Durham", "Essex", "Victoria",
            "Georgia", "Washington", "Florida", "Paris", "Mayo", "Bolivar", "Sucre", "Colon", "Amazonas", "Distrito Federal", "Wales",
            "England", "Scotland", "Northern Ireland", "Limerick", "Leon", "Cordoba", "Santa Cruz", "Guarda", "Lagos", "Kano", "Mexico"}
# major provinces whose name is also a much smaller city abroad (Ontario, California; Virginia, South Africa)
PREFER_PROVINCE = {"Ontario": "CAN", "Virginia": "USA"}
# "City, Province" qualifiers: abbreviations used by English-language outlets
QUALIFIERS = {"Ont.": ("CAN", "Ontario"), "B.C.": ("CAN", "British Columbia"), "BC": ("CAN", "British Columbia"), "Que.": ("CAN", "Quebec"),
              "Alta.": ("CAN", "Alberta"), "Man.": ("CAN", "Manitoba"), "Sask.": ("CAN", "Saskatchewan"), "N.S.": ("CAN", "Nova Scotia"),
              "N.B.": ("CAN", "New Brunswick"), "Nfld.": ("CAN", "Newfoundland and Labrador"), "P.E.I.": ("CAN", "Prince Edward Island"),
              "Ga.": ("USA", "Georgia"), "Wash.": ("USA", "Washington"), "Calif.": ("USA", "California"), "Fla.": ("USA", "Florida"),
              "Tex.": ("USA", "Texas"), "Mass.": ("USA", "Massachusetts"), "Va.": ("USA", "Virginia"), "Pa.": ("USA", "Pennsylvania"),
              "Ill.": ("USA", "Illinois"), "Mich.": ("USA", "Michigan"), "Ohio": ("USA", "Ohio"), "N.Y.": ("USA", "New York"),
              "NSW": ("AUS", "New South Wales"), "Vic.": ("AUS", "Victoria"), "Qld": ("AUS", "Queensland")}
FOLD = lambda s: "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def assemble(cities, min_pop=0):
    """cities: dicts {id, n, c, lat, lng, p, a1 (admin1 code or ''), a1n (admin1 name or ''), alt (optional)}.
    Returns the place list: every city plus one province per (country, admin1) with population-weighted centroid."""
    places, groups = [], {}
    for c in cities:
        if c["p"] < min_pop:
            continue
        pid = None
        if c.get("a1"):
            pid = f"a:{c['c']}.{c['a1']}"
            g = groups.setdefault(pid, {"n": c.get("a1n") or c["n"], "c": c["c"], "lat": 0.0, "lng": 0.0, "p": 0})
            g["lat"] += c["lat"] * c["p"]; g["lng"] += c["lng"] * c["p"]; g["p"] += c["p"]
        alt = [x for x in c.get("alt", []) if x and x != c["n"]]
        if FOLD(c["n"]) != c["n"]:
            alt.append(FOLD(c["n"]))
        places.append({"id": c["id"], "k": "city", "n": c["n"], "c": c["c"], "lat": round(c["lat"], 3), "lng": round(c["lng"], 3),
                       "p": int(c["p"]), "a": pid, "alt": sorted(set(alt))})
    for pid, g in groups.items():
        short = SUFFIX.sub("", g["n"])
        alt = [short] if short != g["n"] else []
        places.append({"id": pid, "k": "province", "n": g["n"], "c": g["c"], "lat": round(g["lat"] / g["p"], 3),
                       "lng": round(g["lng"] / g["p"], 3), "p": g["p"], "a": None, "alt": alt})
    return places


def _rx(names):
    names = sorted(names, key=len, reverse=True)
    return re.compile(r"(?<![\w])(?:" + "|".join(re.escape(n) for n in names) + r")(?![\w])") if names else None


class Gazetteer:
    def __init__(self, places=None, title_min_pop=50000):
        """title_min_pop: smaller towns are kept for coordinates (article locations, the map) but are not matched
        by name in headlines, where short or common names would cause false hits."""
        self.by_id = {p["id"]: p for p in (places or [])}
        self.by_cn = {}       # iso3 -> {name: place}
        names_big = {}
        for p in self.by_id.values():
            if p["k"] == "city" and p.get("p", 0) < title_min_pop:
                continue
            for nm in [p["n"]] + p.get("alt", []):
                if len(nm) < 4 or nm in STOP:
                    continue
                cur = self.by_cn.setdefault(p["c"], {}).get(nm)
                if cur is None or self._better(p, cur):
                    self.by_cn[p["c"]][nm] = p
                if p["k"] == "city" and p["p"] >= 1_000_000:
                    names_big.setdefault(nm, set()).add(p["c"])
                if p["k"] == "city":
                    self._pop_by_name = getattr(self, "_pop_by_name", {})
                    self._pop_by_name.setdefault(nm, {})
                    self._pop_by_name[nm][p["c"]] = max(self._pop_by_name[nm].get(p["c"], 0), p.get("p", 0))
        self._rx = {c: _rx(list(d)) for c, d in self.by_cn.items()}
        # every place by (country, name), whatever its size, for explicitly qualified names ("Cambridge, Ontario")
        self.by_name = {}
        provs = {}
        big_cities = {}
        for p in self.by_id.values():
            for nm in [p["n"]] + p.get("alt", []):
                key = (p["c"], nm)
                if key not in self.by_name or self._better(p, self.by_name[key]):
                    self.by_name[key] = p
                if p["k"] == "province":
                    provs.setdefault(nm, set()).add(p["c"])
                elif p.get("p", 0) >= 100000:
                    big_cities.setdefault(nm, set()).add(p["c"])
        # province/state names that identify one country: unique among provinces, not a large city elsewhere,
        # not a country name and not a common word
        from .countries import find_countries
        self._adm = {}
        for nm, cs in provs.items():
            if len(cs) != 1 or len(nm) < 5 or nm in STOP or nm in ADM_STOP or (big_cities.get(nm, set()) - cs) or find_countries(nm):
                continue
            self._adm[nm] = next(iter(cs))
        for nm, c in PREFER_PROVINCE.items():
            if c in provs.get(nm, ()):
                self._adm[nm] = c
        self._adm_rx = _rx(list(self._adm))
        quals = {nm for (c, nm), p in self.by_name.items() if p["k"] == "province"} | set(QUALIFIERS)
        self._qual_rx = re.compile(r"\b([A-Z][\w'’.-]+(?:\s[A-Z][\w'’.-]+){0,2}),\s(" + "|".join(re.escape(q) for q in sorted(quals, key=len, reverse=True)) + r")(?![\w])")
        def dominant(nm, c):
            pops = getattr(self, "_pop_by_name", {}).get(nm, {})
            return all(v < 0.3 * pops.get(c, 0) for cc, v in pops.items() if cc != c)
        # a big city's name implies its country only if no same-named city abroad has 30% of its population
        # ("Valencia": Venezuela 1.4M, Spain 0.8M, so no; "Alexandria": Egypt 5M, US 0.15M, so Egypt)
        uniq = {nm: next(iter(cs)) for nm, cs in names_big.items() if len(cs) == 1 and dominant(nm, next(iter(cs)))}
        self._big = uniq
        self._big_rx = _rx(list(uniq))

    @staticmethod
    def _better(new, old):
        """Name collision inside one country: a city beats a province; otherwise the larger place wins."""
        if new["k"] != old["k"]:
            return new["k"] == "city"
        return new["p"] > old["p"]

    def __len__(self):
        return len(self.by_id)

    def resolve_feed_geo(self, g):
        """A local outlet's default location -> place ids (city first, then its province), if the gazetteer knows them.
        g: {"iso3", "province_code" | "province", "city"}."""
        c3, out = g.get("iso3"), []
        if not c3:
            return out
        def by_name(kind, name):
            name = name.lower()
            best = None
            for p in self.by_id.values():
                if p["c"] == c3 and p["k"] == kind and (p["n"].lower() == name or name in (a.lower() for a in p.get("alt", []))):
                    if best is None or p.get("p", 0) > best.get("p", 0):
                        best = p
            return best
        if g.get("city"):
            cp = by_name("city", g["city"])
            if cp:
                out.append(cp["id"])
                if cp.get("a") in self.by_id:
                    out.append(cp["a"])
        pid = None
        if g.get("province_code"):
            pid = f"a:{c3}.{g['province_code']}"
        elif g.get("province"):
            pp = by_name("province", g["province"])
            pid = pp["id"] if pp else None
        if pid and pid in self.by_id and pid not in out:
            out.append(pid)
        return out

    def _grid(self):
        """1-degree spatial index of cities, built once (country_at runs for thousands of items per run)."""
        g = getattr(self, "_g", None)
        if g is None:
            g = self._g = {}
            for p in self.by_id.values():
                if p["k"] == "city":
                    g.setdefault((int(p["lat"] // 1), int(p["lng"] // 1)), []).append(p)
        return g

    def nearest_city(self, lat, lng, max_km=60):
        """(city, distance km) of the nearest gazetteer city within max_km, else (None, None)."""
        import math
        g, cl = self._grid(), math.cos(math.radians(lat))
        best, bd = None, 1e9
        ci, cj = int(lat // 1), int(lng // 1)
        for di in (-1, 0, 1):
            for dj in (-2, -1, 0, 1, 2):
                for p in g.get((ci + di, (cj + dj + 180) % 360 - 180), ()):
                    d = 111.2 * math.hypot(p["lat"] - lat, (p["lng"] - lng) * cl)
                    if d < bd:
                        best, bd = p, d
        return (best, bd) if best is not None and bd <= max_km else (None, None)

    def country_at(self, lat, lng, max_km=60):
        """Country of the nearest gazetteer city to a point, if one lies within max_km (used when a GDELT
        article's own location is known but the headline names no country)."""
        p, _ = self.nearest_city(lat, lng, max_km)
        return p["c"] if p else None

    def nearest(self, lat, lng, code, kind="city"):
        """Nearest gazetteer city in country `code` to a point. kind='city' needs <= 30 km; kind='adm1' (a
        province-level location) accepts <= 250 km and returns only that city's province. Returns place ids."""
        import math
        cities = getattr(self, "_cities", None)
        if cities is None:
            cities = self._cities = {}
            for p in self.by_id.values():
                if p["k"] == "city":
                    cities.setdefault(p["c"], []).append(p)
        best, bd = None, 1e9
        cl = math.cos(math.radians(lat))
        for p in cities.get(code, []):
            d = 111.2 * math.hypot(p["lat"] - lat, (p["lng"] - lng) * cl)
            if d < bd:
                best, bd = p, d
        if best is None:
            return []
        if kind == "city" and bd <= 30:
            return [best["id"]] + ([best["a"]] if best.get("a") in self.by_id else [])
        if bd <= (250 if kind == "adm1" else 60) and best.get("a") in self.by_id:
            return [best["a"]]
        return []

    def find(self, title, codes):
        """Place ids mentioned in `title` that belong to one of `codes`. Cities also yield their province."""
        hits = []
        for code in codes:
            rx = self._rx.get(code)
            if not rx:
                continue
            for m in rx.finditer(title):
                hits.append((m.start(), self.by_cn[code][m.group(0)]))
        for s0, _, c, p in self.qualified(title):
            if c in codes and p:
                hits = [h for h in hits if h[1]["n"] != p["n"]]
                hits.append((s0, p))
        for code in codes:
            if self._adm_rx:
                for m in self._adm_rx.finditer(title):
                    if self._adm[m.group(0)] == code:
                        pv = self._prov(code, m.group(0))
                        if pv:
                            hits.append((m.start(), pv))
        hits.sort(key=lambda x: x[0])
        out = []
        for _, pl in hits:
            for pid in (pl["id"], pl.get("a")):
                if pid and pid not in out:
                    out.append(pid)
        return out[:4]

    def qualified(self, title):
        """Places named with their province or state ("London, Ontario", "Victoria, B.C.", "Washington, D.C."):
        [(start, end, iso3, place)]. Explicit qualifiers override the usual size and ambiguity limits."""
        out = []
        for m in re.finditer(r"\bWashington,?\s(?:D\.C\.|DC)\b", title):
            p = self.by_name.get(("USA", "Washington"))
            out.append((m.start(), m.end(), "USA", p))
        for m in re.finditer(r"\bWashington [Ss]tate\b", title):
            out.append((m.start(), m.end(), "USA", self.by_name.get(("USA", "Washington"), None) if False else self._prov("USA", "Washington")))
        if self._qual_rx:
            for m in self._qual_rx.finditer(title):
                place, q = m.group(1), m.group(2)
                c, prov = QUALIFIERS.get(q, (None, q))
                cands = [p for (cc, nm), p in self.by_name.items() if nm == place and p["k"] == "city" and (c is None or cc == c)]
                pv, hit = None, False
                for p in cands:
                    pv = self.by_id.get(p.get("a"))
                    if pv and (pv["n"] == prov or prov in pv.get("alt", [])):
                        out.append((m.start(), m.end(), p["c"], p))
                        hit = True
                        break
                if not hit:
                    # unknown small town, known province: "Terrace, British Columbia" -> British Columbia, Canada
                    pc = c or self._adm.get(prov)
                    pvp = self._prov(pc, prov) if pc else None
                    if pvp:
                        out.append((m.start(), m.end(), pc, pvp))
        return out

    def spans(self, title):
        """Character spans of every place name the gazetteer recognises (qualified places, big cities, province
        names). Country detection ignores text inside them, so "British Columbia" is not Britain and "Benin City" is
        not Benin."""
        out = [(s, e) for s, e, _, _ in self.qualified(title)]
        for rx in (self._big_rx, self._adm_rx):
            if rx:
                out += [(m.start(), m.end()) for m in rx.finditer(title)]
        return out

    def _prov(self, c, name):
        p = self.by_name.get((c, name))
        return p if p and p["k"] == "province" else next((x for (cc, nm), x in self.by_name.items() if cc == c and nm == name and x["k"] == "province"), None)

    def infer(self, title):
        """Countries implied by the headline when it names no country: explicitly qualified places, very large and
        globally unambiguous city names, and province or state names that belong to one country only."""
        out, spans = [], []
        for s, e, c, _ in self.qualified(title):
            spans.append((s, e))
            if c not in out:
                out.append(c)
        inside = lambda m: any(s <= m.start() < e for s, e in spans)
        for rx, table in ((self._big_rx, self._big), (self._adm_rx, self._adm)):
            if not rx:
                continue
            for m in rx.finditer(title):
                if inside(m):
                    continue
                c = table[m.group(0)]
                if c not in out:
                    out.append(c)
        return out


def load(path_list):
    import json
    for p in path_list:
        try:
            with open(p, "r", encoding="utf-8") as f:
                return Gazetteer(json.load(f)["places"])
        except (OSError, ValueError, KeyError):
            continue
    return Gazetteer([])


def build_from_geonames(cities_text, country_text, admin1_text, min_pop=100000, valid_iso3=None):
    """Parse GeoNames dump files (tab separated) into the gazetteer place list.
    cities: cities15000.txt; country_text: countryInfo.txt; admin1_text: admin1CodesASCII.txt."""
    iso2_to_3 = {}
    for line in country_text.splitlines():
        if line and not line.startswith("#"):
            f = line.split("\t")
            if len(f) > 1:
                iso2_to_3[f[0]] = f[1]
    a1_names = {}
    for line in admin1_text.splitlines():
        f = line.split("\t")
        if len(f) >= 3:
            a1_names[f[0]] = f[2] or f[1]          # "KE.30" -> ascii name
    cities = []
    for line in cities_text.splitlines():
        f = line.split("\t")
        if len(f) < 15:
            continue
        try:
            pop = int(f[14] or 0)
            lat, lng = float(f[4]), float(f[5])
        except ValueError:
            continue
        iso3 = iso2_to_3.get(f[8])
        if not iso3 or pop < min_pop or (valid_iso3 and iso3 not in valid_iso3):
            continue
        a1 = f[10]
        cities.append({"id": "c:" + f[0], "n": f[1], "c": iso3, "lat": lat, "lng": lng, "p": pop,
                       "a1": a1, "a1n": a1_names.get(f"{f[8]}.{a1}", "") if a1 else "", "alt": [f[2]] if f[2] and f[2] != f[1] else []})
    return assemble(cities)
