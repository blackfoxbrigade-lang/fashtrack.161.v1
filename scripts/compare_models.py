"""Deterministic simulations comparing the coverage-bias models in pipeline/models.py (A is production).

Usage: python scripts/compare_models.py [--markdown]
Synthetic scenarios only: they show how each model reacts to coverage artefacts, not real-world accuracy."""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import models  # noqa: E402

rng = random.Random(7)


def ev(story, outlet, typ="press", sev=2, multi=False, group=None):
    return {"id": f"{story}@{outlet}", "story": story, "type": typ, "w": sev * (1.0 if multi else 0.75), "outlet": outlet,
            **({"outlet_group": group} if group else {})}


def world():
    """30 background countries with varied coverage and a few events, so reference exposure and pooled rate are realistic."""
    w = {}
    for i in range(30):
        h = int(40 * (1.18 ** i))
        n = max(0, int(h / 120))
        w[f"BG{i:02d}"] = {"headlines": h, "events": [ev(f"bg{i}-{k}", f"bg{i}-o{k % 7}", IND[k % 5]) for k in range(n)], "history": []}
    return w


IND = ["violence", "press", "courts", "elections", "minorities"]
S = {}
S["S1a identical incidents, 2 outlets each"] = {"headlines": 60, "events": [ev(f"i{k}", f"o{k}", multi=True) for k in range(5)]}
S["S1b same incidents, 20 outlets each, unmerged"] = {"headlines": 2000, "events": [ev(f"i{k}", f"o{j}", multi=True) for k in range(5) for j in range(20)]}
S["S2 one event copied by 100 outlets"] = {"headlines": 400, "events": [ev("wire", f"d{j}", group="AP") for j in range(100)]}
S["S3 syndicated story, 10 publishers"] = {"headlines": 150, "events": [ev("wire2", f"d{j}", group="Reuters") for j in range(10)]}
S["S4 twenty independent events"] = {"headlines": 300, "events": [ev(f"x{k}", f"o{k}", IND[k % 5]) for k in range(20)]}
S["S5 single severe event"] = {"headlines": 100, "events": [ev("sev", "o1", "violence", sev=3, multi=True)]}
S["S6 sparse reporting (5 headlines)"] = {"headlines": 5, "events": [ev("sp", "o1")]}
S["S7 state-controlled media, no reports"] = {"headlines": 200, "events": []}
S["S8 = S4 with half the outlets offline"] = {"headlines": 150, "events": [ev(f"x{k}", f"o{k}", IND[k % 5]) for k in range(0, 20, 2)]}
S["S9 = S4 plus 3 duplicate feeds per story"] = {"headlines": 1200, "events": S["S4 twenty independent events"]["events"] +
                                                 [ev(f"x{k}", f"dup{k}-{j}", IND[k % 5]) for k in range(20) for j in range(3)]}
S["S10 election week, 8 events"] = {"headlines": 300, "events": [ev(f"e{k}", f"o{k}", "elections") for k in range(8)]}
S["S11 sudden deterioration (vs own history)"] = {"headlines": 300, "events": [ev(f"x{k}", f"o{k}", IND[k % 5], sev=3) for k in range(20)],
                                                  "history": [round(2 + rng.uniform(-.5, .5), 2) for _ in range(40)]}
S["S12 recovery (vs own history)"] = {"headlines": 300, "events": [ev("r1", "o1")], "history": [round(14 + rng.uniform(-1, 1), 2) for _ in range(40)]}
S["S13 new country, no history"] = {"headlines": 300, "events": [ev(f"x{k}", f"o{k}") for k in range(5)], "history": []}
S["S15 persistent repression, little news"] = {"headlines": 30, "events": [ev("pr", "o1", "courts")]}
S["S17 one incident, 100 independent outlets"] = {"headlines": 400, "events": [ev("big", f"ind{j}", multi=True) for j in range(100)]}
S["S18 = S4 after 50 new feeds (5x headlines, same events)"] = {"headlines": 1500, "events": S["S4 twenty independent events"]["events"]}
S["S19 coup: 10 severe events in 3 days"] = {"headlines": 600, "events": [ev(f"cp{k}", f"o{k}", ["violence", "elections", "courts", "press", "minorities"][k % 5], sev=3, multi=True) for k in range(10)]}
S["S20 = S4 plus 10 more independent events"] = {"headlines": 300, "events": S["S4 twenty independent events"]["events"] + [ev(f"y{k}", f"p{k}", IND[k % 5]) for k in range(10)]}
S["S16 free press covering its own government"] = {"headlines": 5000, "events": [ev(f"f{k}", f"dom{(k * 7 + j) % 40}", IND[k % 5], multi=j == 0) for k in range(30) for j in range(2)]}


def main(md=False):
    countries = {**world(), **{k: {"history": [], **v} for k, v in S.items()}}
    r = models.run_all(countries)
    rows = []
    for k in S:
        m = r["countries"][k]
        rows.append((k, m["A"]["points"], m["B"]["points"], m["C"]["points"], m["D"]["state"] + (f" z={m['D']['z']}" if m["D"]["z"] is not None else ""),
                     f'{m["E"]["points"]} [{m["E"]["low"]}–{m["E"]["high"]}]', m["F"]["points"],
                     ",".join(sorted({m["B"]["state"], m["E"]["state"], m["F"]["state"]} - {"ok"})) or "ok"))
    get = lambda name, mdl: r["countries"][name][mdl]["points"]
    s4, s8, s9 = "S4 twenty independent events", "S8 = S4 with half the outlets offline", "S9 = S4 plus 3 duplicate feeds per story"
    metrics = []
    for mdl in "ABCEF":
        a, b = get(s4, mdl), get(s9, mdl)
        metrics.append((mdl, f"{100 * (b - a) / a:+.0f}%", f"{100 * (get(s8, mdl) - a) / a:+.0f}%",
                        f"{get('S1b same incidents, 20 outlets each, unmerged', mdl) / max(.01, get('S1a identical incidents, 2 outlets each', mdl)):.2f}",
                        f"{get('S2 one event copied by 100 outlets', mdl) / max(.01, get('S5 single severe event', mdl)):.2f}",
                        f"{get('S16 free press covering its own government', mdl):.1f}",
                        f"{100 * (get('S18 = S4 after 50 new feeds (5x headlines, same events)', mdl) - a) / a:+.0f}%",
                        f"{100 * (get('S20 = S4 plus 10 more independent events', mdl) - a) / a:+.0f}%",
                        f"{get('S17 one incident, 100 independent outlets', mdl) / max(.01, get('S5 single severe event', mdl)):.2f}"))
    if md:
        print(f"Reference exposure (median headlines, countries with ≥20): {r['reference_headlines']}; pooled event rate per headline: {r['pooled_rate']}\n")
        print("| Scenario | A (production) | B exposure | C source-balanced | D anomaly | E pooled [90%] | F hybrid | Flags |\n|---|---|---|---|---|---|---|---|")
        for x in rows:
            print("| " + " | ".join(str(v) for v in x) + " |")
        print("\n| Model | Duplicate feeds (S9 vs S4) | Half outlets offline (S8 vs S4) | Same incidents, 10x coverage (S1b/S1a) | One story x100 copies vs one severe event (S2/S5) | Free press, 30 incidents (S16 points) | 50 new feeds, same events (S18 vs S4) | 50% more real events (S20 vs S4) | One incident x100 independent outlets (S17/S5) |\n|---|---|---|---|---|---|---|---|---|")
        for x in metrics:
            print("| " + " | ".join(x) + " |")
    else:
        for x in rows:
            print(x)
        for x in metrics:
            print(x)
    return r


if __name__ == "__main__":
    main("--markdown" in sys.argv)
