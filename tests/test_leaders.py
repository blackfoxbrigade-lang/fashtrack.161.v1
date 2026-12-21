"""Regression scenario 13 (government leadership changes): office-holders come from Wikidata and follow changes of
office by themselves; names attribute a headline to the acting government only while their holder is in office."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import classify, leaders  # noqa: E402
from pipeline.countries import actor_countries, find_countries, set_leaders  # noqa: E402

NOW = 2_000_000_000


def P(qid, name, iso, office="head of state", family=(), cit=(), since=None):
    return {"iso3": iso, "office": office, "name": name, "qid": qid, "since": since, "family": list(family), "citizenship": list(cit)}


# test records shaped like leaders.parse() output (fictional people are named "Example")
PEOPLE = [P("Q22686", "Donald Trump", "USA", family=["Trump"], cit=["USA"]),
          P("Q324546", "Marco Rubio", "USA", "United States Secretary of State", ["Rubio"], ["USA"]),
          P("Q3052772", "Emmanuel Macron", "FRA", family=["Macron"], cit=["FRA"]),
          P("Q3052772", "Emmanuel Macron", "AND", family=["Macron"], cit=["FRA"]),
          P("Q43274", "Charles III", "GBR", family=["Mountbatten-Windsor"], cit=["GBR"]),
          P("Q43274", "Charles III", "CAN", family=["Mountbatten-Windsor"], cit=["GBR"]),
          P("Q57553", "Javier Milei", "ARG", family=["Milei"], cit=["ARG"]),
          P("Q57641", "Viktor Orbán", "HUN", "head of government", ["Orbán"], ["HUN"]),
          P("Q1", "Lee Jae-myung", "KOR", family=["Lee"], cit=["KOR"]),
          P("Q2", "Ana Jordan Example", "XXA", family=["Jordan"], cit=["XXA"])]


def sparql(rows):
    def b(r):
        return {"iso": {"value": r[0]}, "role": {"value": r[1]}, "person": {"value": "http://www.wikidata.org/entity/" + r[2]},
                "personLabel": {"value": r[3]}, **({"since": {"value": r[4]}} if r[4] else {}), "fams": {"value": r[5]}, "cits": {"value": r[6]}}
    return {"results": {"bindings": [b(r) for r in rows]}}


def tearDownModule():
    set_leaders([])


class ParseTest(unittest.TestCase):
    def test_latest_holder_wins_and_undated_crowds_are_left_out(self):
        js = sparql([("AAA", "head of state", "Q10", "Old Example", "2015-01-01T00:00:00Z", "Example", "AAA"),
                     ("AAA", "head of state", "Q11", "New Example", "2024-05-01T00:00:00Z", "Newexample", "AAA"),
                     ("BBB", "head of government", "Q12", "Undated Example", None, "", ""),
                     *[("CCC", "head of state", f"Q2{i}", f"Council Example {i}", None, "", "") for i in range(4)],
                     ("X1", "head of state", "Q30", "Bad Code", None, "", "")])
        out = leaders.parse(js)
        self.assertEqual([(p["iso3"], p["name"]) for p in out], [("AAA", "New Example"), ("BBB", "Undated Example")])
        self.assertEqual(out[0]["since"], "2024-05-01")


class PatternTest(unittest.TestCase):
    def setUp(self):
        set_leaders(PEOPLE)

    def test_names_identify_the_acting_government(self):
        self.assertEqual(actor_countries("Milei decree curbs street protests"), ["ARG"])
        self.assertEqual(actor_countries("Orban government bans Pride march"), ["HUN"])          # accents folded
        self.assertEqual(actor_countries("Trump's order on federal troops"), ["USA"])
        self.assertEqual(actor_countries("Lee Jae-myung signs press law"), ["KOR"])

    def test_ambiguous_names_do_not_attribute(self):
        self.assertEqual(actor_countries("Macron dissolves parliament"), ["FRA"])      # co-prince of Andorra: citizenship decides
        self.assertEqual(actor_countries("Charles III opens a new session"), ["GBR"])     # monarch of several realms
        self.assertEqual(actor_countries("Lee says press law will pass"), [])           # very common family name
        self.assertEqual(actor_countries("Jordan bans protests"), [])                   # family name that is a place
        self.assertTrue(find_countries("Jordan bans protests"))

    def test_leadership_change_moves_attribution(self):
        self.assertEqual(actor_countries("Milei signs decree"), ["ARG"])
        changed = [p for p in PEOPLE if p["iso3"] != "ARG"] + [P("Q9", "Sam Samexample", "ARG", family=["Samexample"], cit=["ARG"])]
        set_leaders(changed)
        self.assertEqual(actor_countries("Milei signs decree"), [])                     # former holder: no longer the government
        self.assertEqual(actor_countries("Samexample signs decree"), ["ARG"])

    def test_headline_naming_no_country_is_placed_by_its_office_holder(self):
        ev = classify.classify({"title": "Milei government arrests journalists", "url": "https://x.example/1", "ts": NOW, "source": "x"})
        self.assertEqual((ev["iso3"], ev["cfrom"]), (["ARG"], "actor"))
        ev = classify.classify({"title": "Argentina: Milei government arrests journalists", "url": "https://x.example/2", "ts": NOW, "source": "x"})
        self.assertEqual((ev["iso3"], ev["cfrom"]), (["ARG"], "headline"))


class RefreshTest(unittest.TestCase):
    ROWS = [("Z" + chr(65 + i // 26 % 26) + chr(65 + i % 26), "head of state", f"Q{100 + i}", f"Person Example {i}", None, "", "") for i in range(120)]

    def big(self):
        return sparql(self.ROWS)

    def test_daily_refresh_keeps_last_good_list(self):
        calls = []

        def ok(q):
            calls.append(q)
            return self.big() if "P35" in q else sparql([])
        r = leaders.refresh(None, [{"office": "Example Office", "iso3": "ZZZ"}], NOW, get=ok)
        self.assertEqual((len(r["people"]), len(calls)), (120, 2))
        self.assertIn("0 of 1 configured offices found", r["status"])
        same = leaders.refresh(r, [{"office": "Example Office", "iso3": "ZZZ"}], NOW + 3600, get=ok)
        self.assertEqual(len(calls), 2)                                                   # within a day: not asked again
        self.assertIs(same["people"], r["people"])

        def fail(q):
            raise OSError("timeout")
        kept = leaders.refresh(r, [{"office": "Example Office", "iso3": "ZZZ"}], NOW + 90000, get=fail)
        self.assertEqual(len(kept["people"]), 120)
        self.assertTrue(kept["status"].startswith("failed"))
        partial = leaders.refresh(r, [], NOW + 90000, get=lambda q: sparql(self.ROWS[:5]))
        self.assertEqual(len(partial["people"]), 120)                                     # a partial answer never replaces the list
        self.assertIn("only 5", partial["status"])

    def test_queries_ask_only_for_current_holders(self):
        q = leaders.heads_query()
        self.assertIn("FILTER NOT EXISTS { ?st pq:P582 ?end }", q)
        self.assertIn("FILTER NOT EXISTS { ?person wdt:P570 ?died }", q)
        self.assertIn('("Home \\"Office\\""@en "GBR")', leaders.offices_query([{"office": 'Home "Office"', "iso3": "GBR"}]))


if __name__ == "__main__":
    unittest.main()
