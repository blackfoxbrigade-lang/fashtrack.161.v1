"""Network map: documented connections only, with sources and dates; no individuals."""
import io
import os
import sys
import unittest
import zipfile
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import entities  # noqa: E402
from pipeline import network as N


def b(name, org, iso, start=None, end=None):
    r = {"name": {"value": name}, "org": {"value": "http://www.wikidata.org/entity/" + org}, "iso": {"value": iso}}
    if start:
        r["start"] = {"value": start}
    if end:
        r["end"] = {"value": end}
    return r


FARA_CSV = ("Foreign Principal Termination Date,Foreign Principal,Foreign Principal Registration Date,Country/Location Represented,"
            "Registration Number,Registrant Date,Registrant Name,Address 1,Address 2,City,State,Zip\n"
            ",Embassy of Example,12/17/2026,TURKEY,100,01/01/2000,Example Strategies LLC,,,,,\n"
            "06/30/2021,Ministry of Example Affairs,01/05/2019,TURKEY,100,01/01/2000,Example Strategies LLC,,,,,\n"
            ",Embassy of Example,03/03/2024,TURKEY,200,01/01/2020,\"Doe, Jane\",,,,,\n"
            ",Example Tourism Board,03/03/2024,TURKEY,300,01/01/2020,Other Group Inc,,,,,\n"
            "01/01/2003,Government of Example,01/01/2001,TURKEY,400,01/01/2001,Old Firm LLC,,,,,\n"
            ",Republic of Nowhere,03/03/2024,ATLANTIS,500,01/01/2020,Some Firm LLC,,,,,\n"
            ",Embassy of Example,03/03/2024,TURKEY,600,01/01/2020,Law Office of Jane Doe,,,,,\n")


def fara_zip():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("FARA_All_ForeignPrincipals.csv", FARA_CSV.encode("latin-1"))
    return buf.getvalue()


class NetworkTest(unittest.TestCase):
    def test_blocs_pick_the_item_with_most_members_and_keep_dates(self):
        data = {"results": {"bindings": [b("NATO", "Q7184", "fra"), b("NATO", "Q7184", "DEU"), b("NATO", "Q99", "USA"),
                                         b("Collective Security Treaty Organization", "Q4224", "ARM", "1992-05-15T00:00:00Z"),
                                         b("Collective Security Treaty Organization", "Q4224", "UZB", "1992-05-15T00:00:00Z", "2012-06-28T00:00:00Z")]}}
        nodes, edges = N.parse_blocs(data)
        self.assertEqual({n["id"] for n in nodes}, {"Q7184", "Q4224"})
        self.assertEqual({n["name"]: n["kind"] for n in nodes}["NATO"], "security")
        uzb = next(e for e in edges if e["source"] == "UZB")
        self.assertEqual((uzb["target"], uzb["since"], uzb["until"]), ("Q4224", "1992-05-15", "2012-06-28"))
        self.assertIn({"source": "FRA", "target": "Q7184", "type": "member_of", "since": None, "until": None}, edges)

    def test_fara_governments_only_firms_only_merged_with_dates(self):
        nodes, edges, audit = N.parse_fara(fara_zip(), {"TURKEY": "TUR"})
        self.assertEqual([n["id"] for n in nodes], ["fara:100"])            # individual, non-government and pre-2010 rows dropped
        e = edges[0]
        self.assertEqual((e["source"], e["target"], e["since"], e["until"]), ("fara:100", "TUR", "2019-01-05", None))   # still active
        self.assertEqual(e["principals"], ["Embassy of Example", "Ministry of Example Affairs"])
        self.assertEqual([(p["since"], p["until"]) for p in e["periods"]], [("2019-01-05", "2021-06-30"), ("2026-12-17", None)])   # the gap is kept
        self.assertEqual(audit["held_by_reason"], {"personal name (Last, First)": 1, "sole practitioner (law office of)": 1})
        self.assertNotIn("Doe", str({k: v for k, v in audit.items() if k != "review"}))     # the audit never names anyone

    def test_profile_links_never_for_people_and_validated(self):
        org = {"id": "example-group", "name": "Example Group", "type": "group", "iso3": "HUN", "sources": ["https://example.org/a"],
               "reviewed_by": "owner", "reviewed_on": "2026-12-01",
               "links": [{"to": "RUS", "type": "funded_by", "since": "2019", "source": "https://example.org/annual-report"}]}
        self.assertEqual(entities.validate(org), [])
        self.assertTrue(entities.validate({**org, "links": [{"to": "RUS", "type": "funded_by"}]}))           # no source
        self.assertTrue(entities.validate({**org, "links": [{"to": "RUS", "type": "knows", "source": "https://x.org"}]}))
        person = {**org, "id": "example-person", "type": "person", "role_kind": "office_holder", "public_role": "Minister"}
        self.assertIn("links are allowed on organisation profiles only", entities.validate(person))
        nodes, edges = N.profile_links([org, {**person, "links": org["links"]}])
        self.assertEqual([n["id"] for n in nodes], ["p:example-group"])
        self.assertEqual((edges[0]["target"], edges[0]["type"], edges[0]["source_url"]), ("RUS", "funded_by", "https://example.org/annual-report"))

    def test_weekly_refresh_failure_keeps_previous_and_publish_adds_governments(self):
        version = N.rules_version()
        prev = {"fetched": 1000, "version": version, "blocs": {"nodes": [{"id": "Q1", "type": "bloc", "name": "Bloc", "kind": "security"}],
                                           "edges": [{"source": "TUR", "target": "Q1", "type": "member_of", "since": None, "until": None}]},
                "fara": {"nodes": [], "edges": []}, "status": {}}
        self.assertIs(N.build(True, prev, {}, [], 1000 + 86400)["blocs"], prev["blocs"])   # within the week: no download
        with mock.patch.object(N, "http_get", side_effect=OSError("down")), mock.patch.object(N, "log"):
            st = N.build(True, prev, {}, [], 1000 + 8 * 86400)
        self.assertEqual(st["blocs"], prev["blocs"])
        self.assertIn("previous data kept", st["status"]["blocs"])
        pub = N.publish(st, {"TUR": {"score": 76, "name": "Türkiye"}}, [], "g")
        gov = next(n for n in pub["nodes"] if n["id"] == "TUR")
        self.assertEqual((gov["type"], gov["score"], gov["degree"]), ("government", 76, 1))
        self.assertIn("no private individual", pub["note"])


    def test_duplicate_memberships_merge_into_spells(self):
        E = lambda a, b: {"source": "X", "target": "Q1", "type": "member_of", "since": a, "until": b}   # noqa: E731
        spells = lambda es: [(e["since"], e["until"]) for e in N.merge_memberships(es)]                  # noqa: E731
        self.assertEqual(spells([E("1949", None), E("1949-04-04", None)]), [("1949-04-04", None)])     # two precisions, one spell
        self.assertEqual(spells([E("1973", None), E(None, None), E("1973-01-01", "2020-01-31")]), [("1973-01-01", "2020-01-31")])
        self.assertEqual(spells([E("1950", "1960"), E("1970", None)]), [("1950", "1960"), ("1970", None)])   # left and rejoined
        self.assertEqual(spells([E("1955", "1990"), E("1990-10-03", None)]), [("1955", None)])
        self.assertEqual(spells([E("1992", "2002"), E("2006", "2002"), E("1992", "2012")]), [("1992", "2012")])   # impossible combinations dropped
        self.assertEqual(spells([E(None, None), E(None, None)]), [(None, None)])

    def test_layout_is_deterministic_stable_and_puts_firms_by_their_government(self):
        nodes = [{"id": "Q1", "type": "bloc"}, {"id": "Q2", "type": "bloc"}] + [{"id": c, "type": "government"} for c in ("AAA", "BBB", "CCC", "DDD", "EEE")] \
            + [{"id": f"fara:{i}", "type": "firm"} for i in range(6)]
        edges = [{"source": c, "target": "Q1", "type": "member_of"} for c in ("AAA", "BBB", "CCC")] + \
            [{"source": c, "target": "Q2", "type": "member_of"} for c in ("CCC", "DDD")] + \
            [{"source": f"fara:{i}", "target": "AAA" if i < 4 else "EEE", "type": "foreign_agent"} for i in range(6)]
        a, b = N.layout3d(nodes, edges), N.layout3d(nodes, edges)
        self.assertEqual(a, b)
        self.assertEqual(set(a), {n["id"] for n in nodes})
        d = lambda p, q: sum((x - y) ** 2 for x, y in zip(a[p], a[q])) ** .5       # noqa: E731
        self.assertLess(max(d(f"fara:{i}", "AAA") for i in range(4)), min(d(f"fara:{i}", "EEE") for i in range(4)))
        warm = N.layout3d(nodes, edges, a)                                       # a warm restart barely moves anything
        self.assertLess(max(sum((x - y) ** 2 for x, y in zip(a[k], warm[k])) ** .5 for k in a), 2.5)
        sc = N.scaled(a)
        r = sorted(sum(v * v for v in p) ** .5 for p in sc.values())
        self.assertAlmostEqual(r[int(len(r) * .95)], 100, delta=1)

    def test_publish_adds_positions_and_caches_the_layout(self):
        st = {"fetched": 1, "blocs": {"nodes": [{"id": "Q1", "type": "bloc", "name": "Bloc", "kind": "security"}],
                                      "edges": [{"source": "TUR", "target": "Q1", "type": "member_of", "since": None, "until": None},
                                                {"source": "HUN", "target": "Q1", "type": "member_of", "since": "2004", "until": None}]},
              "fara": {"nodes": [], "edges": []}, "status": {}}
        pub = N.publish(st, {}, [], "g")
        self.assertTrue(all(len(n["xyz"]) == 3 for n in pub["nodes"]))
        key = st["layout"]["key"]
        with mock.patch.object(N, "layout3d", side_effect=AssertionError("recomputed")):
            N.publish(st, {"TUR": {"score": 70}}, [], "g2")                          # same graph, new scores: cached layout
        self.assertEqual(st["layout"]["key"], key)


    def test_registrants_need_positive_organisational_evidence(self):
        cases = {   # name -> published?
            "Alex Example": False, "Alex Example LLC": False, "Doe, Jane": False, "Law Offices of Jane Doe": False,
            "Jane Doe, Esq.": False, "Dr. Jane Doe": False, "Bakr Assad Ali": False, "Beckerman": False, "": False, "1234": False,
            "Example Strategies LLC": True, "King & Spalding LLP": True, "Hunton Andrews Kurth LLP": True, "Sidley Austin LLP": True,
            "Smith, Jones and Brown": True, "Williams Group": True, "Bahamas Tourist Office": True, "Example University": True,
            "Friends of Example Foundation": True, "Grupo Ejemplo S.A.": True, "Société Exemple Conseil": True, "Beispiel Stiftung": True,
            "AH5 Ventures LLC": True, "LS2group": True, "APCO Worldwide, Inc.": True, "Asterix LLC": False,
        }
        for name, want in cases.items():
            self.assertEqual(N.org_evidence(name)[0], want, name)
        self.assertEqual(N.org_evidence("Alex Example LLC", approved=True), (True, "approved by the owner"))
        self.assertFalse(N.org_evidence("Doe, Jane", approved=True)[0])          # approval never publishes a person-shaped name

    def test_relationship_periods_keep_gaps_and_merge_only_overlaps(self):
        P = N.periods
        self.assertEqual(P([("2011-01-01", "2012-01-01"), ("2024-01-01", None)]), [("2011-01-01", "2012-01-01"), ("2024-01-01", None)])
        self.assertEqual(P([("2011-01-01", "2012-01-01"), ("2011-06-01", "2013-01-01")]), [("2011-01-01", "2013-01-01")])   # overlap
        self.assertEqual(P([("2011-01-01", "2012-01-01"), ("2012-01-20", "2013-01-01")]), [("2011-01-01", "2013-01-01")])   # within 31 days
        self.assertEqual(P([("2011-01-01", "2012-01-01"), ("2012-03-01", "2013-01-01")]), [("2011-01-01", "2012-01-01"), ("2012-03-01", "2013-01-01")])
        self.assertEqual(P([("2011-01-01", None), ("2015-01-01", "2016-01-01")]), [("2011-01-01", None)])   # an open registration covers later ones
        self.assertEqual(P([(None, "2012-01-01"), ("2020-01-01", None)]), [(None, "2012-01-01"), ("2020-01-01", None)])   # unknown start kept
        self.assertEqual(P([("2011-01-01", "2012-01-01"), ("2011-01-01", "2012-01-01")]), [("2011-01-01", "2012-01-01")])   # duplicate filing

    def test_interrupted_registration_with_two_principals_and_held_individual(self):
        csv_text = ("Foreign Principal Termination Date,Foreign Principal,Foreign Principal Registration Date,Country/Location Represented,"
                    "Registration Number,Registrant Date,Registrant Name,Address 1,Address 2,City,State,Zip\n"
                    "01/31/2012,Embassy of Example,01/15/2011,TURKEY,700,01/01/2011,Example Partners LLC,,,,,\n"
                    ",Ministry of Example Affairs,01/10/2024,TURKEY,700,01/01/2011,Example Partners LLC,,,,,\n"
                    ",Embassy of Example,03/03/2024,TURKEY,701,01/01/2020,Alex Example,,,,,\n"
                    "01/01/2010,Embassy of Example,01/01/2015,TURKEY,702,01/01/2015,Valid Group LLC,,,,,\n")
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("FARA_All_ForeignPrincipals.csv", csv_text.encode("latin-1"))
        nodes, edges, audit = N.parse_fara(buf.getvalue(), {"TURKEY": "TUR"}, today="2026-12-21")
        self.assertEqual([n["name"] for n in nodes], ["Example Partners LLC"])          # Alex Example held, not published
        e = edges[0]
        self.assertEqual([(p["since"], p["until"]) for p in e["periods"]], [("2011-01-15", "2012-01-31"), ("2024-01-10", None)])
        self.assertEqual({p["name"]: p["periods"] for p in e["principal_periods"]},
                         {"Embassy of Example": [{"since": "2011-01-15", "until": "2012-01-31"}],
                          "Ministry of Example Affairs": [{"since": "2024-01-10", "until": None}]})
        self.assertEqual((e["id"], e["periods"][1]["id"], e["verified"]), ("fa:700:TUR", "fa:700:TUR:2", "2026-12-21"))
        self.assertEqual(audit["held_by_reason"], {"no organisational evidence (held for review)": 1})
        self.assertEqual(audit["rows_with_invalid_dates"], 1)                            # end before start
        self.assertEqual(audit["review"], [{"registration": "701", "reason": "no organisational evidence (held for review)"}])

    def test_publish_drops_person_shaped_firms_from_older_state(self):
        st = {"fetched": 1, "blocs": {"nodes": [], "edges": []}, "status": {},
              "fara": {"nodes": [{"id": "fara:1", "type": "firm", "name": "Alex Example"}, {"id": "fara:2", "type": "firm", "name": "Example Group LLC"}],
                       "edges": [{"source": "fara:1", "target": "TUR", "type": "foreign_agent", "since": "2020", "until": None},
                                 {"source": "fara:2", "target": "TUR", "type": "foreign_agent", "since": "2020", "until": None}]},
              "fara_audit": {"published_firms": 1, "review": [{"registration": "1", "reason": "x"}]}}
        pub = N.publish(st, {}, [], "g")
        self.assertEqual(sorted(n["id"] for n in pub["nodes"]), ["TUR", "fara:2"])
        self.assertTrue(all(e["source"] != "fara:1" for e in pub["edges"]))
        self.assertNotIn("review", pub["fara_audit"])                                   # the review list stays in state
        self.assertTrue(all(e.get("id") and e.get("date_precision") for e in pub["edges"]))


    def test_matching_benchmark_optimal_never_below_greedy(self):
        import importlib.util
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
        import bench_matching as B
        edges = {("f1", "o1"): 3, ("f1", "o2"): 2, ("f2", "o1"): 3}      # contested: greedy finds 1 pair, optimal 2
        self.assertEqual(len(B.greedy(edges)), 1)
        if importlib.util.find_spec("scipy") is None:
            self.skipTest("scipy (optional, benchmark only) not installed")
        self.assertEqual(B.optimal(edges), {"f1": "o2", "f2": "o1"})


if __name__ == "__main__":
    unittest.main()
