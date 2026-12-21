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
        nodes, edges = N.parse_fara(fara_zip(), {"TURKEY": "TUR"})
        self.assertEqual([n["id"] for n in nodes], ["fara:100"])            # individual, non-government and pre-2010 rows dropped
        e = edges[0]
        self.assertEqual((e["source"], e["target"], e["since"], e["until"]), ("fara:100", "TUR", "2019-01-05", None))   # still active
        self.assertEqual(e["principals"], ["Embassy of Example", "Ministry of Example Affairs"])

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
        import hashlib
        version = hashlib.sha256((N.blocs_query() + str(N.FARA_SINCE) + N.GOV.pattern + N.PERSON.pattern + N.SOLE.pattern).encode()).hexdigest()[:10]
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


if __name__ == "__main__":
    unittest.main()
