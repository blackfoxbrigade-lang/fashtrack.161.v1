"""Build a throwaway site directory from invented test headlines, for tests/e2e/run.js.
Usage: python scripts/make_fixture_site.py <site_dir>
The headlines and the 'Example Defence League' profile are fictional test data and are never published."""
import json
import os
import shutil
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pipeline import run  # noqa: E402

HEADLINES = [("Police detain journalists in Lahore, Pakistan over protest coverage", 3),
             ("Court dissolves opposition party in Lahore, Pakistan, say lawyers", 1),
             ("Journalists arrested in Turkey over protest coverage", 3),
             ("Opposition leaders detained ahead of vote in Turkey", 2),
             ("Election postponed in Zimbabwe amid opposition arrests", 2),
             ("Journalists beaten at rally in Nairobi, Kenya", 2),
             ("Constitutional court ruling curbs opposition in Hungary, critics say", 2),
             ("Electoral commission bars candidates in Hungary", 2),
             ("Electoral commission chief sacked as opposition leaders detained in Lahore, Pakistan", 1)]
ENTITY = [{"id": "example-defence-league", "name": "Example Defence League", "type": "group", "iso3": "HUN", "ideology": [],
           "summary": "Fictional organisation used only to test the layout.", "sources": ["https://example.org/a"],
           "reviewed_by": "Test Reviewer", "reviewed_on": "2026-12-01"}]


def main(site):
    now = int(time.time())
    # each outlet words the story differently (identical headlines would be syndicated copies, not corroboration)
    vary = ["{t}", "Report: {t}, eyewitnesses describe the scene", "Update on {t} as rights groups react"]
    items = [{"title": vary[i % 3].format(t=t), "url": f"https://news{i}.example/{k}-{i}", "ts": now - 3600 * (k + 1) * (i + 1) // 2, "source": f"news{i}.example"}
             for k, (t, n) in enumerate(HEADLINES) for i in range(n)]
    shutil.rmtree(site, ignore_errors=True)
    shutil.copytree(os.path.join(ROOT, "web"), site)
    sys.path.insert(0, os.path.join(ROOT, "scripts"))
    from stamp_assets import stamp
    stamp(site)                     # tests run the same versioned script URLs as production
    with tempfile.TemporaryDirectory() as d:
        json.dump(items, open(os.path.join(d, "items.json"), "w"))
        # a fictional bill, so the legislation page can be tested offline
        os.makedirs(os.path.join(d, "state"), exist_ok=True)
        from pipeline import legislation
        json.dump({"fetched": now, "jurisdictions": [{"id": "CA-federal", "name": "Canada (federal Parliament)", "source": "LEGISinfo, Parliament of Canada", "ok": True, "bills": 1},
                                                       {"id": "CA-ON", "name": "Ontario (Legislative Assembly)", "source": "Legislative Assembly of Ontario", "source_url": "https://www.ola.org/en/legislative-business/bills/current", "ok": True, "bills": 1}],
                   "bills": [{"jurisdiction": "CA-federal", "id": "CA-45-1-C-999", "number": "C-999", "session": "45-1", "title": "Example Emergency Powers Act (fictional test bill)",
                              "long_title": "An Act respecting example emergency powers", "type": "House Government Bill", "status": "At consideration in committee in the House of Commons",
                              "stage": "committee", "categories": ["emergency_powers"], "dates": {"introduced": "2026-12-01"}, "latest": "2026-12-10", "sponsor": None,
                              "sponsor_role": None, "url": "https://www.parl.ca/legisinfo/en/bills"},
                             {"jurisdiction": "CA-ON", "id": "CA-ON-44-1-998", "number": "Bill 998", "session": "44-1", "title": "Example Streets Act, 2026 (fictional test bill)",
                              "long_title": "Example Streets Act, 2026 (fictional test bill)", "type": None, "status": "Royal Assent: Royal Assent received", "stage": "enacted",
                              "categories": ["expedited_procedure"], "dates": {"introduced": "2026-11-02", "royal_assent": "2026-12-05"}, "latest": "2026-12-05",
                              "sponsor": "Example, Member", "sponsor_role": "Member of Provincial Parliament", "procedure": ["closure", "time allocation"],
                              "events": [{"date": "2026-11-02", "stage": "First Reading", "event": "Vote", "outcome": "Carried", "committee": "-"},
                                         {"date": "2026-11-20", "stage": "Second Reading", "event": "Time allocated", "outcome": "", "committee": "-"},
                                         {"date": "2026-12-05", "stage": "Royal Assent", "event": "Royal Assent received", "outcome": "", "committee": "-"}],
                              "url": "https://www.ola.org/en/legislative-business/bills/current"},
                             {"jurisdiction": "CA-AB", "id": "CA-AB-31-2-997", "number": "Bill 997", "session": "31-2", "title": "Example Back to Class Act (fictional test bill)",
                              "long_title": "Example Back to Class Act (fictional test bill)", "type": "Government Bills", "status": "Royal Assent: outside of House sitting",
                              "stage": "enacted", "categories": ["fast_passage"], "dates": {"introduced": "2026-10-27", "royal_assent": "2026-10-28"}, "latest": "2026-10-28",
                              "sponsor": "Example", "sponsor_role": "Member of the Legislative Assembly", "days_to_assent": 1, "in_force": "on October 28, 2026 (SA 2026 cX-1)",
                              "url": "https://www.assembly.ab.ca/assembly-business/bills/bills-by-legislature"}],
                   "categories": {k: v[0] for k, v in legislation.CATEGORIES.items()}, "stages": {"committee": "In committee or report stage", "enacted": "Royal Assent"},
                   "note": "fixture"}, open(os.path.join(d, "state", "legislation.json"), "w"))
        json.dump(ENTITY, open(os.path.join(d, "entities.json"), "w"))
        # an invented network (fictional blocs and firm), so the network map can be tested offline
        json.dump({"fetched": now, "status": {"blocs": "fixture", "fara": "fixture"},
                   "blocs": {"nodes": [{"id": "Q900001", "type": "bloc", "name": "Example Security Pact (fixture)", "kind": "security", "source_url": "https://www.wikidata.org/wiki/Q900001"},
                                       {"id": "Q900002", "type": "bloc", "name": "Example Economic Union (fixture)", "kind": "economic", "source_url": "https://www.wikidata.org/wiki/Q900002"}],
                             "edges": [{"source": "PAK", "target": "Q900001", "type": "member_of", "since": "2001-06-15", "until": None},
                                       {"source": "TUR", "target": "Q900001", "type": "member_of", "since": "2010-01-01", "until": None},
                                       {"source": "HUN", "target": "Q900001", "type": "member_of", "since": "1999-03-12", "until": "2020-01-01"},
                                       {"source": "TUR", "target": "Q900002", "type": "member_of", "since": "1995-01-01", "until": None},
                                       {"source": "KEN", "target": "Q900002", "type": "member_of", "since": "2000-07-07", "until": None}]},
                   "fara": {"nodes": [{"id": "fara:9001", "type": "firm", "name": "Example Strategies LLC (fixture)", "registration": "9001"}],
                            "edges": [{"id": "fa:9001:TUR", "source": "fara:9001", "target": "TUR", "type": "foreign_agent", "since": "2012-03-01", "until": None, "principals": ["Embassy of Example"],
                                       "periods": [{"id": "fa:9001:TUR:1", "since": "2012-03-01", "until": "2013-01-31"}, {"id": "fa:9001:TUR:2", "since": "2019-01-05", "until": None}],
                                       "principal_periods": [{"name": "Embassy of Example", "periods": [{"since": "2012-03-01", "until": "2013-01-31"}, {"since": "2019-01-05", "until": None}]}],
                                       "registration": "9001", "evidence": "registration filed with the US Department of Justice", "verified": "2026-12-20"},
                                      {"source": "fara:9001", "target": "PAK", "type": "foreign_agent", "since": "2015-02-01", "until": "2017-03-01", "principals": ["Ministry of Example"]}]}},
                  open(os.path.join(d, "state", "network.json"), "w"))
        # invented comparison statistics (the real ones need the network), so the data page and schema can be tested offline
        json.dump({"computed": "2026-12-20T00:00:00+00:00", "computed_ts": now, "reference": "Freedom House, Freedom in the World (fixture: invented statistics)",
                   "reference_url": "https://freedomhouse.org/report/freedom-world", "reference_year": 2025, "countries_compared": 170,
                   "overall_score": {"rho": 0.9, "ci95": [0.87, 0.93], "n": 170}, "structural_baseline": {"rho": 0.92, "ci95": [0.89, 0.94], "n": 170},
                   "event_adjustment": {"rho": 0.1, "ci95": [-0.05, 0.25], "n": 170},
                   "largest_rank_differences": [{"iso3": "PAK", "name": "Pakistan", "wwam_score": 39, "percentile_gap": -20.0,
                                                 "direction": "WWAM ranks it as lower risk than Freedom House does"}], "note": "fixture"},
                  open(os.path.join(d, "state", "external.json"), "w"))
        code = run.main(["--fixture", os.path.join(d, "items.json"), "--entities", os.path.join(d, "entities.json"),
                         "--out", os.path.join(site, "data"), "--state", os.path.join(d, "state"),
                         "--config", os.path.join(ROOT, "config", "config.json"),
                         "--seed-gazetteer", os.path.join(ROOT, "config", "gazetteer_seed.json")])
        from research_package import build as research_package
        research_package(site)
        return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
