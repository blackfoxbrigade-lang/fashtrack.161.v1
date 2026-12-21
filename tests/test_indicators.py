"""Descriptive indicator tags and recovery signals (never scored)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import indicators, scoring

NOW = 1_800_000_000


class InstitutionWatchTest(unittest.TestCase):
    POS = {"Erdogan fires central bank governor": ["central_bank"], "Trump fires BLS chief after weak jobs report": ["statistics"],
           "Poland's government takes over public broadcaster": ["public_media"], "Tunisia's president dissolves Supreme Judicial Council": ["judiciary"],
           "Hungary's parliament votes to strip Constitutional Court of powers": ["judiciary"], "Guatemala prosecutors raid electoral tribunal": ["electoral_body"],
           "Israel's government moves to fire attorney general": ["prosecution"], "Peru's Congress removes ombudsman": ["oversight_body"],
           "Musk's DOGE fires thousands of federal workers": ["civil_service"], "Tunisia's Saied suspends parliament": ["legislature"],
           "Supreme Court justices were removed by decree": ["judiciary"], "Protesters storm parliament in Belgrade": ["legislature"],
           "Electoral commission chief sacked ahead of vote": ["electoral_body"]}
    NEG = ["President to dissolve parliament, Fiji heads to election", "'These are homes, not commercial strip malls': Judge sides with Rutherford County",
           "Maduro's lawyer urges US judge to grant ousted Venezuelan president immunity", "Congress Leader Arrested in Thiruvananthapuram",
           "Central bank governor says inflation is easing", "Supreme Court hears challenge to election law",
           "Supreme Court judge removed from case"]

    def test_actions_against_institutions(self):
        for t, want in self.POS.items():
            self.assertEqual(indicators.institutions(t), want, t)
        for t in self.NEG:
            self.assertEqual(indicators.institutions(t), [], t)

    def test_country_summary_counts_institutions(self):
        ev = [{"ts": NOW, "iso3": ["TUR"], "type": "courts", "inst": ["central_bank"]}, {"ts": NOW, "iso3": ["TUR"], "type": "courts", "inst": ["central_bank"]}]
        self.assertEqual(indicators.country_summary(ev, NOW)["TUR"]["institutions"], {"central_bank": 2})


class IndicatorTest(unittest.TestCase):
    def test_tags(self):
        self.assertIn("emergency_powers", indicators.tag("Myanmar junta extends state of emergency")[0])
        self.assertIn("surveillance", indicators.tag("Uganda blocks access to Facebook ahead of vote")[0])
        self.assertIn("assembly", indicators.tag("Hungary bans Pride march")[0])
        self.assertIn("judicial_independence", indicators.tag("Tunisia judges dismissed by presidential decree")[0])
        self.assertEqual(indicators.tag("Football club wins the cup")[0], [])

    def test_recovery_is_split_from_announcements(self):
        self.assertEqual(indicators.tag("Belarus frees 52 political prisoners")[1], "implemented")
        self.assertEqual(indicators.tag("Court strikes down foreign agents law in Georgia")[1], "implemented")
        self.assertEqual(indicators.tag("Government announces plan to release jailed journalists")[1], "announced")
        self.assertIsNone(indicators.tag("Police release suspect in robbery case")[1])

    def test_recovery_news_never_raises_a_score(self):
        cfg = {"window_days": 30, "half_life_days": 10, "pressure_k": 5, "adjust_max_points": 25}
        ev = {"id": "a", "ts": NOW - 3600, "iso3": ["BLR"], "type": "courts", "sev": 2, "domains": ["x.com", "y.com"], "title": "Belarus frees 52 political prisoners",
              "url": "https://x.com/a", "recovery": "implemented"}
        s = scoring.compute([ev], {"BLR": {i: 80 for i in scoring.IND}}, NOW, cfg)["BLR"]
        self.assertEqual(s["adjustment"], 0)
        summ = indicators.country_summary([ev], NOW)
        self.assertEqual(summ["BLR"]["recovery"]["implemented"], 1)


if __name__ == "__main__":
    unittest.main()


class LanguageTest(unittest.TestCase):
    def test_foreign_headlines_need_country_and_vocabulary(self):
        from pipeline import classify
        ev = classify.classify({"title": "Tunisie : un journaliste condamné à deux ans de prison", "url": "https://x.example/1", "ts": NOW, "source": "x", "lang": "fr"}, candidates=True)
        self.assertEqual((ev["type"], ev["iso3"], ev["lang"]), ("candidate", ["TUN"], "fr"))
        self.assertIsNone(classify.classify({"title": "Le PSG remporte le match", "url": "https://x.example/2", "ts": NOW, "source": "x", "lang": "fr"}, candidates=True))
        self.assertIsNone(classify.classify({"title": "Tunisie : journaliste condamné", "url": "https://x.example/3", "ts": NOW, "source": "x", "lang": "fr"}, candidates=False))

    def test_gate_and_scoring_exclusion(self):
        from pipeline import languages

        def ev(i, title, lang=None, dom=None, ts=None, places=()):
            return {"id": f"{lang or 'en'}{i}", "ts": ts or NOW - i * 3600, "iso3": ["TUN"], "type": "press", "title": title,
                    "domains": [dom or f"o{i}.example"], "lang": lang, "places": list(places)}
        eng = [ev(0, "Tunisian court jails journalist Mourad Zeghidi and Borhen Bsaies")]
        same = ev(1, "Tunisie : le journaliste Mourad Zeghidi et Borhen Bsaies condamnés", "fr")
        unrelated = [ev(i, f"Tunisie : un autre journaliste condamné n{i}", "fr") for i in range(2, 6)]
        g = languages.gate(eng + [same] + unrelated, NOW, {})
        self.assertEqual((g["fr"]["kept"], g["fr"]["corroborated"], g["fr"]["related_subject"]), (5, 1, 4))   # topic alone never counts
        # one English story cannot corroborate several French stories, even when they all share its anchors
        dup = [ev(i, "Tunisie : Mourad Zeghidi et Borhen Bsaies en prison", "fr") for i in range(10, 14)]
        self.assertEqual(languages.gate(eng + dup, NOW, {})["fr"]["corroborated"], 1)
        # a syndicated copy on the same outlet is not independent
        syn = {**same, "domains": ["o0.example"]}
        self.assertEqual(languages.gate(eng + [syn], NOW, {})["fr"]["corroborated"], 0)
        # simultaneous incidents in different cities do not match; the same city does
        a = ev(20, "Protest in Sfax dispersed", places=["c:1", "a:TUN.1"])
        b = ev(21, "Manifestation dispersée à Gabès", "fr", places=["c:2", "a:TUN.2"])
        c = ev(22, "Manifestation dispersée à Sfax", "fr", places=["c:1", "a:TUN.1"])
        r = languages.gate([a, b, c], NOW, {})["fr"]
        self.assertEqual(r["corroborated"], 1)
        # transliterated Cyrillic names match their Latin spelling; a non-English language can corroborate another
        ru = {**ev(30, "Суд арестовал политолога Кынева и журналиста Зеленского", "ru"), "iso3": ["TUN"]}
        de = ev(31, "Gericht: Politologe Kynew? Nein - Kynev und Zelensky verhaftet", "de")
        self.assertEqual(languages.gate([ru, de], NOW, {})["ru"]["corroborated"], 1)
        # with too little history the temporal control is incomplete: no accidental rate is trusted, no net rate given
        weekly = [ev(40 + i, "Tunisie : le président Kais Saied limoge le gouverneur Ahmed Souab", "fr", ts=NOW - i * 17 * 86400) for i in range(2)]
        weekly_en = [ev(50 + i, "President Kais Saied sacks governor Ahmed Souab", ts=NOW - i * 17 * 86400) for i in range(2)]
        r = languages.gate(weekly + weekly_en, NOW, {"window_days": 30})["fr"]
        self.assertEqual((r["control"]["state"], r["net_rate"]), ("incomplete", None))
        # a recurring story over two months: matches that also occur at shifted dates are accidental and subtracted
        rec = [ev(60 + i, "Tunisie : le président Kais Saied limoge le gouverneur Ahmed Souab", "fr", ts=NOW - int(i * 1.5 * 86400)) for i in range(40)]
        rec_en = [ev(200 + i, "President Kais Saied sacks governor Ahmed Souab", ts=NOW - int(i * 1.5 * 86400) - 3600) for i in range(40)]
        r = languages.gate(rec + rec_en, NOW, {"window_days": 30})["fr"]
        self.assertEqual(r["control"]["state"], "complete")
        self.assertGreaterEqual(r["control"]["pairs"], 30)
        self.assertGreater(r["accidental_rate"], 0)
        self.assertLess(r["net_rate"], r["rate"])
        # the result does not depend on the order of the input
        self.assertEqual(languages.gate(list(reversed(rec + rec_en)), NOW, {"window_days": 30})["fr"], r)

    def test_incomplete_control_holds_language_state(self):
        from pipeline import languages
        m = {"fr": {"kept": 60, "net_rate": None, "control": {"state": "incomplete"}, "recent_kept": 20, "recent_net_rate": None}}
        st = languages.step({"languages": {"fr": {"state": "active", "days": 0}}, "transitions": [], "day": None}, m, NOW, {})
        self.assertEqual(st["languages"]["fr"]["state"], "active")          # not degraded for lack of history
        st = languages.step(None, m, NOW, {})
        self.assertEqual(st["languages"]["fr"]["state"], "under_evaluation")  # enough stories, but never eligible yet

    def test_eligibility_state_machine(self):
        from pipeline import languages
        good = {"fr": {"kept": 60, "net_rate": 0.5, "recent_kept": 20, "recent_net_rate": 0.5}}
        bad = {"fr": {"kept": 60, "net_rate": 0.1, "recent_kept": 20, "recent_net_rate": 0.1}}
        mid = {"fr": {"kept": 60, "net_rate": 0.33, "recent_kept": 20, "recent_net_rate": 0.33}}
        st, day = None, 0

        def go(m, n=1):
            nonlocal st, day
            for _ in range(n):
                day += 1
                st = languages.step(st, m, NOW + day * 86400, {})
            return st["languages"]["fr"]["state"]
        self.assertEqual(go(good), "eligible")
        self.assertEqual(languages.enabled(st, {"score": "auto"}), ["en"])        # eligible is not yet scored
        self.assertEqual(go(good, 13), "eligible")
        self.assertEqual(go(good), "active")
        self.assertEqual(languages.enabled(st, {"score": "auto"}), ["en", "fr"])
        self.assertEqual(go(mid, 30), "active")                                    # between thresholds: no flapping
        self.assertEqual(go(bad), "degraded")
        self.assertEqual(go(good), "active")                                       # recovers without a new sustain period
        self.assertEqual(go(bad, 8), "suspended")
        self.assertEqual(languages.enabled(st, {"score": "auto"}), ["en"])
        self.assertEqual(go(good), "recovering")
        n = len(st["transitions"])
        st2 = languages.step(st, bad, NOW + day * 86400 + 3600, {})                # same day: no second evaluation
        self.assertEqual((st2["languages"]["fr"]["state"], len(st2["transitions"])), ("recovering", n))
        t = st["transitions"][-1]
        self.assertEqual((t["from"], t["to"], t["language"]), ("suspended", "recovering", "fr"))
        self.assertIn("net corroboration", t["reason"])
        st3 = languages.step(st, {"tr": {"kept": 1, "net_rate": 0}}, NOW + day * 86400 + 7200, {})    # first seen later the same day
        self.assertEqual(st3["languages"]["tr"]["state"], "collecting")
        fr = [{"id": "f0", "ts": NOW, "iso3": ["TUN"], "type": "press", "lang": "fr"}]
        cfg = {"window_days": 30, "half_life_days": 10, "pressure_k": 5, "adjust_max_points": 25, "languages_enabled": ["en"]}
        ev = {**fr[0], "sev": 2, "domains": ["a.fr"], "title": "x", "url": "https://a.fr/x"}
        self.assertEqual(scoring.compute([ev], {"TUN": {i: 60 for i in scoring.IND}}, NOW, cfg)["TUN"]["adjustment"], 0)
        self.assertGreater(scoring.compute([ev], {"TUN": {i: 60 for i in scoring.IND}}, NOW, {**cfg, "languages_enabled": ["en", "fr"]})["TUN"]["adjustment"], 0)
