"""Automated geography stress test: generated headlines from the gazetteer, no human labels.

Usage: python scripts/geo_eval.py [--n 3000] [--markdown]
Templates place known gazetteer entries in headline wording, so the right answer is known by construction:
  qualified   "Police detain protesters in {city}, {province}"      expect the city's country and the city
  province    "{province} government bans opposition rally"           expect the country if the name is unique, else abstain
  big_city    "Thousands protest in {city} over new law"              expect the country for unique cities of 1M+
  ambiguous   "Journalists arrested in {city}"                        names shared by 2+ countries: expect abstention
Reports, per template and per region: answered share, correct share of answers, wrong-answer share. This measures
the resolver's behaviour on these patterns. It does not measure accuracy on real headlines; for that see the
headline vs article-location agreement in data/coverage.json."""
import json
import os
import random
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pipeline import classify, geo  # noqa: E402

REGION = {}   # ISO3 -> region, from a compact table
for reg, codes in {
    "Africa": "DZA AGO BEN BWA BFA BDI CMR CPV CAF TCD COM COD COG CIV DJI EGY GNQ ERI SWZ ETH GAB GMB GHA GIN GNB KEN LSO LBR LBY MDG MWI MLI MRT MUS MAR MOZ NAM NER NGA RWA STP SEN SYC SLE SOM ZAF SSD SDN TZA TGO TUN UGA ZMB ZWE",
    "Americas": "ARG BOL BRA CAN CHL COL CRI CUB DOM ECU SLV GTM HTI HND JAM MEX NIC PAN PRY PER TTO URY USA VEN BLZ GUY SUR BHS BRB",
    "Asia-Pacific": "AFG AUS BGD BTN BRN KHM CHN FJI IND IDN JPN KAZ KGZ LAO MYS MDV MNG MMR NPL NZL PRK PAK PNG PHL KOR SGP SLB LKA TWN TJK THA TLS TKM UZB VNM VUT",
    "Europe": "ALB AND ARM AUT AZE BLR BEL BIH BGR HRV CYP CZE DNK EST FIN FRA GEO DEU GRC HUN ISL IRL ITA XKX LVA LTU LUX MLT MDA MNE NLD MKD NOR POL PRT ROU RUS SRB SVK SVN ESP SWE CHE TUR UKR GBR",
    "Middle East": "BHR IRN IRQ ISR JOR KWT LBN OMN PSE QAT SAU SYR ARE YEM"}.items():
    for c in codes.split():
        REGION[c] = reg


def build_cases(gaz, n, rng):
    cities = [p for p in gaz.by_id.values() if p["k"] == "city" and p.get("a") in gaz.by_id]
    by_name = defaultdict(set)
    for p in gaz.by_id.values():
        if p["k"] == "city" and p.get("p", 0) >= 50000:
            by_name[p["n"]].add(p["c"])
    provs = [p for p in gaz.by_id.values() if p["k"] == "province"]
    prov_names = defaultdict(set)
    for p in provs:
        prov_names[p["n"]].add(p["c"])
    cases = []
    for p in rng.sample(cities, min(n // 4, len(cities))):
        pv = gaz.by_id[p["a"]]
        cases.append(("qualified", f"Police detain protesters in {p['n']}, {pv['n']}", p["c"], p["id"]))
    for pv in rng.sample(provs, min(n // 4, len(provs))):
        # the province's own country is right; abstaining is allowed when the name is shared or a common word
        cases.append(("province", f"{pv['n']} government bans opposition rally", pv["c"], None))
    big = [p for p in cities if p.get("p", 0) >= 1_000_000 and len(by_name[p["n"]]) == 1]
    for p in rng.sample(big, min(n // 4, len(big))):
        cases.append(("big_city", f"Thousands protest in {p['n']} over new law", p["c"], None))
    amb = [p for p in cities if p.get("p", 0) >= 50000 and len(by_name[p["n"]]) >= 2]
    for p in rng.sample(amb, min(n // 4, len(amb))):
        pops = sorted(((q.get("p", 0), q["c"]) for q in gaz.by_id.values() if q["k"] == "city" and q["n"] == p["n"]), reverse=True)
        dom = pops[0][1] if len(pops) > 1 and pops[0][0] >= 3 * max(x[0] for x in pops[1:] if x[1] != pops[0][1]) else None
        # a much larger namesake (Alexandria, Egypt) may be named; otherwise the resolver must abstain
        cases.append(("ambiguous", f"Journalists arrested in {p['n']}", dom, None))
    return cases


def run(n=3000, seed=11):
    gaz = geo.load([os.path.join(ROOT, "geo", "gazetteer.json")])
    rng = random.Random(seed)
    stats = defaultdict(lambda: {"n": 0, "answered": 0, "correct": 0, "wrong": 0, "place_ok": 0, "place_n": 0})
    for kind, title, exp, place in build_cases(gaz, n, rng):
        rt = classify.strip_site_suffix(title)
        got = classify.resolve_countries(rt, gaz)
        for key in (kind, f"{kind} / {REGION.get(exp or '', 'n/a') if exp else 'abstain expected'}"):
            s = stats[key]
            s["n"] += 1
            if got:
                s["answered"] += 1
                if exp and got[0] == exp:
                    s["correct"] += 1
                else:
                    s["wrong"] += 1
            if place and got and got[0] == exp:
                s["place_n"] += 1
                s["place_ok"] += place in gaz.find(rt, got)
    return dict(stats)


if __name__ == "__main__":
    n = int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else 3000
    st = run(n)
    if "--gate" in sys.argv:
        bad = {k: round(v["wrong"] / v["n"], 3) for k, v in st.items() if "/" not in k and v["wrong"] / v["n"] > 0.05}
        print("geography gate:", "ok" if not bad else f"wrong-answer rate above 5%: {bad}")
        sys.exit(1 if bad else 0)
    if "--markdown" in sys.argv:
        print("| Template | Cases | Answered | Correct when answered | Wrong answers (of all cases) | City found when country right |\n|---|---|---|---|---|---|")
        for k in sorted(st, key=lambda k: ("/" in k, k)):
            s = st[k]
            ca = f"{s['correct'] / s['answered']:.2f}" if s["answered"] else "n/a"
            pl = f"{s['place_ok'] / s['place_n']:.2f}" if s["place_n"] else ""
            print(f"| {k} | {s['n']} | {s['answered'] / s['n']:.2f} | {ca} | {s['wrong'] / s['n']:.2f} | {pl} |")
    else:
        print(json.dumps(st, indent=1))
