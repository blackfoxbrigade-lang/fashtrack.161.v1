import json
import os
import shutil
import sys
import tempfile
import unittest
from datetime import UTC, date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import baseline, classify, run, scoring
from pipeline.countries import find_countries
from pipeline.store import Store

NOW = 1_800_000_000


def _j(p):
    with open(p) as f:
        return json.load(f)



def ev(title, iso="HUN", typ="press", sev=2, ts=NOW - 86400, domains=("a.com",)):
    return {"id": title, "ts": ts, "iso3": [iso], "type": typ, "sev": sev, "title": title, "url": "https://x.com/" + title,
            "source": "x", "domains": list(domains), "publish": True, "origin": "rss"}


class Tests(unittest.TestCase):
    def test_gazetteer(self):
        self.assertEqual(find_countries("Papua New Guinea court"), ["PNG"])
        self.assertEqual(find_countries("Niger coup, not Nigeria"), ["NER", "NGA"])
        self.assertEqual(find_countries("Georgia Republican senate race"), ["USA"])   # the US state
        self.assertEqual(find_countries("Hungary's parliament"), ["HUN"])

    def test_classify(self):
        c = classify.classify({"title": "Hungary: journalists arrested after protest", "url": "https://a.com/1", "ts": NOW, "source": "a.com"})
        self.assertEqual(c["type"], "press"); self.assertEqual(c["iso3"], ["HUN"])
        c = classify.classify({"title": "Court rules parliament must hold election in Peru", "url": "https://a.com/2", "ts": NOW, "source": "a.com"})
        self.assertIsNone(c)
        c = classify.classify({"title": "Serbia cancels election amid protesters killed", "url": "https://a.com/3", "ts": NOW, "source": "a.com"})
        self.assertEqual(c["sev"], 3)
        self.assertIsNone(classify.classify({"title": "Football club in Spain wins title", "url": "https://a.com/4", "ts": NOW, "source": "a.com"}))
        self.assertIsNone(classify.classify({"title": "Journalists detained somewhere", "url": "https://a.com/5", "ts": NOW, "source": "a.com"}))

    def test_weak_signal_tier(self):
        it = {"title": "Authorities in Rwanda question critics over remarks", "url": "https://a.com/9", "ts": NOW, "source": "a.com"}
        self.assertIsNone(classify.classify(it))
        c = classify.classify(it, allow_weak=True)
        self.assertEqual(c["type"], "unreviewed")
        flood = {"title": "Families flee floods, protest over aid in Pakistan", "url": "https://a.com/8", "ts": NOW, "source": "a.com"}
        self.assertIsNone(classify.classify(flood, allow_weak=True))

    def test_llm_reply_cannot_inject(self):
        # whatever the model returns, only validated enums/ISO codes/org names are applied
        self.assertTrue(classify.ORG_WORDS.search("Brannmark Defense League"))
        self.assertFalse(classify.ORG_WORDS.search("John Smith"))

    def test_rejects_non_http_urls(self):
        self.assertIsNone(classify.classify({"title": "Journalists arrested in Turkey", "url": "javascript:alert(1)", "ts": NOW, "source": "x"}))

    def test_ideology_is_tag_only(self):
        c = classify.classify({"title": "Far-right rally in Germany draws thousands", "url": "https://a.com/6", "ts": NOW, "source": "a.com"})
        self.assertEqual(c["type"], "context"); self.assertIn("far-right", c["ideo"])
        s = scoring.compute([c], {}, NOW, CFG)
        self.assertNotIn("DEU", s)

    def test_scoring_bounds_and_monotonic(self):
        base = {"HUN": {"press": 50, "courts": 50, "elections": 50, "minorities": 50}}
        s0 = scoring.compute([], base, NOW, CFG)["HUN"]["score"]
        evs = [ev(f"story {i} unique words{i}", sev=3) for i in range(40)]
        s1 = scoring.compute(evs, base, NOW, CFG)["HUN"]
        self.assertGreater(s1["score"], s0)
        self.assertLessEqual(s1["score"], 100)
        self.assertLessEqual(s1["adjustment"], 25.0)  # bounded by adjust_max_points
        self.assertEqual(s1["confidence"], "medium")

    def test_old_events_decay(self):
        recent = scoring.compute([ev("a", ts=NOW - 86400)], HB, NOW, CFG)["HUN"]["adjustment"]
        older = scoring.compute([ev("a", ts=NOW - 20 * 86400)], HB, NOW, CFG)["HUN"]["adjustment"]
        self.assertGreater(recent, older)

    def test_corroboration_weighs_more(self):
        one = scoring.compute([ev("a", domains=("a.com",))], HB, NOW, CFG)["HUN"]["adjustment"]
        many = scoring.compute([ev("a", domains=("a.com", "b.com", "c.com"))], HB, NOW, CFG)["HUN"]["adjustment"]
        self.assertGreater(many, one)

    def test_diminishing_returns(self):
        one = scoring.compute([ev("s0 w0")], HB, NOW, CFG)["HUN"]["adjustment"]
        ten = scoring.compute([ev(f"s{i} w{i}") for i in range(10)], HB, NOW, CFG)["HUN"]["adjustment"]
        self.assertGreater(ten, one)
        self.assertLess(ten, 10 * one)

    def test_adjustment_independent_of_baseline(self):
        evs = [ev(f"s{i} w{i}") for i in range(6)]
        lo = scoring.compute(evs, {"HUN": {"press": 20}}, NOW, CFG)["HUN"]["adjustment"]
        hi = scoring.compute(evs, {"HUN": {"press": 50}}, NOW, CFG)["HUN"]["adjustment"]
        self.assertAlmostEqual(lo, hi, places=1)

    def test_minimum_evidence_without_baseline(self):
        self.assertEqual(scoring.compute([ev("one event", iso="TUV")], {}, NOW, CFG), {})
        three_src = ev("one event", iso="TUV", domains=("a.com", "b.com", "c.com"))
        self.assertIn("TUV", scoring.compute([three_src], {}, NOW, CFG))

    def test_local_pressure(self):
        e1 = {**ev("a1 b1"), "places": ["city:1"]}; e2 = {**ev("c2 d2", domains=("b.com",)), "places": ["city:1"]}
        lp = scoring.local_pressure([e1, e2], NOW, CFG, "city:1")
        self.assertEqual(lp["events"], 2); self.assertEqual(lp["sources"], 2); self.assertGreater(lp["pressure"], 0)
        self.assertEqual(scoring.local_pressure([e1], NOW, CFG, "city:2")["pressure"], 0)

    def test_clustering(self):
        with tempfile.TemporaryDirectory() as d:
            st = Store(d)
            self.assertTrue(st.add(ev("Hungary arrests journalist covering protest", domains=("a.com",))))
            # a near-identical copy on another site is syndication: merged, but not an independent outlet
            self.assertFalse(st.add(ev("Hungary arrests journalist covering the protest", domains=("b.com",))))
            self.assertEqual(st.events[0]["domains"], ["a.com"]); self.assertEqual(st.events[0]["syndicated"], ["b.com"])
            # an independently written report of the same incident is corroboration
            self.assertFalse(st.add(ev("Hungary arrests journalist covering protest, union says", domains=("c.com",))))
            self.assertEqual(sorted(st.events[0]["domains"]), ["a.com", "c.com"]); self.assertEqual(st.events[0]["articles"], 3)

    def test_baseline_parse(self):
        csv_text = "Entity,Code,Year,Index\nHungary,HUN,2023,0.4\nHungary,HUN,2024,0.35\nWorld,OWID_WRL,2024,0.3\nKosovo,OWID_KOS,2024,0.6\n"
        p = baseline.parse_csv(csv_text)
        self.assertEqual(p["HUN"], (2024, 0.35)); self.assertIn("KOS", p); self.assertNotIn("OWID_WRL", p)

    def test_trend(self):
        # sparse legacy history: weekly samples are taken only where an observation exists (no padding, no carrying forward)
        h = [["2026-10-01", 40], ["2026-10-20", 50], ["2026-11-10", 60]]
        t = scoring.trend(h, date(2026, 11, 10))
        self.assertEqual(len(t["trend"]), 13); self.assertEqual(t["trend"][-1], 60); self.assertEqual(t["trend"][9], 50)
        self.assertIsNone(t["trend"][0]); self.assertIsNone(t["trend"][10]); self.assertEqual(t["history"]["days"], 40)

    def test_end_to_end_offline(self):
        with tempfile.TemporaryDirectory() as d:
            fx = os.path.join(d, "fx.json")
            now = int(__import__("time").time())
            tw = ["Journalists arrested in Turkey over protest coverage", "Turkey police arrest journalists covering protests, union says",
                  "Rights groups condemn arrest of journalists in Turkey after protest coverage"]
            items = [{"title": tw[i], "url": f"https://news{i}.example/a", "ts": now - 3600, "source": f"news{i}.example"} for i in range(3)]
            items.append({"title": "Election postponed in Zimbabwe", "url": "https://z.example/1", "ts": now - 7200, "source": "z.example"})
            json.dump(items, open(fx, "w"), indent=0)
            out, stt = os.path.join(d, "out"), os.path.join(d, "state")
            root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            rc = run.main(["--fixture", fx, "--out", out, "--state", stt, "--config", os.path.join(root, "config", "config.json"),
                           "--entities", os.path.join(root, "config", "entities.json")])
            self.assertEqual(rc, 0)
            c = _j(os.path.join(out, "countries.json"))["countries"]
            self.assertIn("TUR", c); self.assertNotIn("ZWE", c)  # 1 event, no baseline: below minimum evidence
            e = _j(os.path.join(out, "events.json"))["events"]
            self.assertTrue(all("url" in x for x in e))
            rc = run.main(["--fixture", fx, "--out", out, "--state", stt, "--config", os.path.join(root, "config", "config.json"),
                           "--entities", os.path.join(root, "config", "entities.json")])
            e2 = _j(os.path.join(out, "events.json"))["events"]
            self.assertEqual(len(e), len(e2))  # re-running adds nothing

    def test_entity_validation(self):
        from pipeline import entities
        ok = {"id": "example-group", "name": "Example Defence League", "type": "group", "iso3": "HUN", "sources": ["https://a.com"],
              "reviewed_by": "me", "reviewed_on": "2026-11-01"}
        self.assertEqual(entities.validate(ok), [])
        self.assertTrue(entities.validate({**ok, "sources": []}))
        self.assertTrue(entities.validate({**ok, "home_address": "1 Main St"}))
        self.assertTrue(entities.validate({**ok, "type": "person"}))                      # person needs public role
        self.assertTrue(entities.validate({**ok, "summary": "reach them at a@b.com"}))   # private detail
        self.assertTrue(entities.validate({**ok, "summary": "phone +1 416 555 0199"}))
        person = {**ok, "id": "minister-x", "name": "Jane Doe", "type": "person", "public_role": "Minister", "role_kind": "office_holder"}
        self.assertEqual(entities.validate(person), [])
        good, bad = entities.load_all([ok, ok, {"id": "bad"}])
        self.assertEqual(len(good), 1); self.assertEqual(len(bad), 2)

    def test_candidates_are_organisations_only(self):
        from pipeline import entities
        evs = [{"id": str(i), "ts": NOW - i, "iso3": ["HUN"], "type": "violence", "sev": 2, "url": "https://a.com/%d" % i, "domains": ["a%d.com" % (i % 2)],
                "title": "Brannmark Defense League marches" if i < 4 else "Jane Doe arrested in Hungary"} for i in range(8)]
        names = [c["name"] for c in entities.suggest_candidates(evs, [], NOW)]
        self.assertIn("Brannmark Defense League", names); self.assertNotIn("Jane Doe", names)

    def test_places_and_rollup(self):
        from pipeline import geo
        g = geo.load([os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "gazetteer_seed.json")])
        ids = g.find("Police detain journalists in Lahore, Pakistan", ["PAK"])
        self.assertEqual(g.by_id[ids[0]]["n"], "Lahore"); self.assertEqual(g.by_id[ids[1]]["k"], "province")
        self.assertEqual(g.find("Police detain journalists in Lahore", ["KEN"]), [])        # wrong country: no tag
        self.assertEqual(g.infer("Arrests in Nairobi"), ["KEN"])
        self.assertEqual(g.infer("Washington says"), [])

    def test_end_to_end_places_and_exports(self):
        with tempfile.TemporaryDirectory() as d:
            now = int(__import__("time").time())
            items = [{"title": f"Police detain journalists in Lahore, Pakistan over protest coverage {i}", "url": f"https://news{i}.example/p{i}", "ts": now - 3600, "source": f"news{i}.example"} for i in range(2)]
            items += [{"title": "Court dissolves opposition party in Lahore, Pakistan, say lawyers", "url": "https://other.example/q", "ts": now - 3000, "source": "other.example"}]
            fx = os.path.join(d, "fx.json"); json.dump(items, open(fx, "w"))
            root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            out = os.path.join(d, "dist", "data")
            run.main(["--fixture", fx, "--out", out, "--state", os.path.join(d, "st"), "--config", os.path.join(root, "config", "config.json"),
                      "--entities", os.path.join(root, "config", "entities.json"), "--seed-gazetteer", os.path.join(root, "config", "gazetteer_seed.json")])
            pl = _j(os.path.join(out, "places.json"))["places"]
            self.assertTrue(any(p["name"] == "Lahore" and p["kind"] == "city" for p in pl))
            self.assertTrue(any(p["kind"] == "province" for p in pl))
            for f in ("countries.csv", "events.csv", "places.csv"):
                self.assertTrue(os.path.getsize(os.path.join(out, f)) > 20)
            self.assertIn("<feed", open(os.path.join(d, "dist", "feed.xml"), encoding="utf-8").read())


    def test_owid_csv_with_extra_region_column(self):
        from pipeline.baseline import parse_csv
        t = ("Entity,Code,Year,Electoral democracy index,World region according to OWID\n"
             "Afghanistan,AFG,2024,0.019,Asia\nAfghanistan,AFG,2025,0.02,Asia\nAfrica,,2025,0.4,\nZimbabwe,ZWE,2025,0.268,Africa\n")
        self.assertEqual(parse_csv(t), {"AFG": (2025, 0.02), "ZWE": (2025, 0.268)})

    def test_gdelt_gkg_slice(self):
        import io
        import time
        import zipfile

        from pipeline import sources
        def row(url, title, coll="1"):
            c = [""] * 27; c[1] = "20261218040000"; c[2] = coll; c[3] = "x.com"; c[4] = url
            c[26] = "<PAGE_TITLE>%s</PAGE_TITLE>" % title; return "\t".join(c)
        b = io.BytesIO(); z = zipfile.ZipFile(b, "w")
        z.writestr("s.csv", "\n".join([row("https://x.com/1", "Police arrest journalists covering protest in Tbilisi"),
                                         row("https://x.com/2", "Local bakery wins award for best croissant in town"),
                                         row("https://x.com/1", "Police arrest journalists covering protest in Tbilisi"),
                                         row("https://x.com/3", "Opposition candidate barred from election", coll="2")]) + "\n"); z.close()
        out = sources.parse_gkg(b.getvalue(), int(time.time()))
        self.assertEqual([o["url"] for o in out], ["https://x.com/1"])


    def test_recheck_and_site_suffix(self):
        from pipeline import classify
        self.assertEqual(classify.strip_site_suffix("Journalists arrested in Turkey over coverage | Reuters"), "Journalists arrested in Turkey over coverage")
        self.assertEqual(classify.strip_site_suffix("Hungary – parliament passes new media law"), "Hungary – parliament passes new media law")
        ev = [{"title": "Nicolas Maduro again asks court to dismiss US charges", "type": "courts", "origin": "gdelt"},
              {"title": "Journalists arrested in Turkey over protest coverage", "type": "violence", "origin": "rss"},
              {"title": "Nicolas Maduro again asks court to dismiss US charges", "type": "courts", "origin": "gdelt", "llm": True}]
        self.assertEqual(classify.recheck(ev), (1, 1))
        self.assertEqual([e["type"] for e in ev], ["drop", "press", "courts"])


    def test_gkg_location_and_nearest_city(self):
        from pipeline import geo, sources
        v2 = "1#Pakistan#PK##0#30#70#PK#10;4#Lahore, Punjab, Pakistan#PK#PK04#0#31.5497#74.3436#-1919#55;5#Punjab#PK#PK04#0#31#72#PK04#120"
        self.assertEqual(sources.gkg_lead_location(v2), [31.55, 74.344, "city"])
        self.assertIsNone(sources.gkg_lead_location("1#Pakistan#PK##0#30#70#PK#10"))
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        g = geo.load([os.path.join(root, "config", "gazetteer_seed.json")])
        ids = g.nearest(31.55, 74.34, "PAK", "city")
        self.assertTrue(ids and ids[0].startswith("c:") and g.by_id[ids[0]]["n"] == "Lahore")
        self.assertEqual(g.nearest(31.55, 74.34, "BRA", "city"), [])     # wrong country: nothing

    def test_imagery_cache(self):
        import json as _j
        import subprocess
        import sys
        from datetime import datetime
        with tempfile.TemporaryDirectory() as d:
            cache, out = os.path.join(d, "cache"), os.path.join(d, "out")
            os.makedirs(cache)
            open(os.path.join(cache, "earth.jpg"), "wb").write(b"\xff\xd8cached")
            _j.dump({"generated": datetime.now(UTC).isoformat(), "date": "2026-12-17"}, open(os.path.join(cache, "meta.json"), "w"))
            root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            r = subprocess.run([sys.executable, "-m", "pipeline.imagery", "--out", out, "--cache", cache], cwd=root, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0)
            self.assertEqual(open(os.path.join(out, "earth.jpg"), "rb").read(), b"\xff\xd8cached")   # no network used


    def test_place_from_article_location(self):
        with tempfile.TemporaryDirectory() as d:
            now = int(__import__("time").time())
            titles = ["Police detain journalists covering protest in Pakistan", "Opposition leader arrested ahead of vote in Pakistan"]
            items = [{"title": t, "url": f"https://n{i}.example/x", "ts": now - 600,
                      "source": f"n{i}.example", "origin": "gdelt", "loc": [31.55, 74.34, "city"]} for i, t in enumerate(titles)]
            fx = os.path.join(d, "fx.json"); json.dump(items, open(fx, "w"))
            root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            out = os.path.join(d, "dist", "data")
            run.main(["--fixture", fx, "--out", out, "--state", os.path.join(d, "st"), "--config", os.path.join(root, "config", "config.json"),
                      "--entities", os.path.join(root, "config", "entities.json"), "--seed-gazetteer", os.path.join(root, "config", "gazetteer_seed.json")])
            ev = _j(os.path.join(out, "events.json"))["events"]
            self.assertTrue(ev and all(e["places"] for e in ev), ev)
            pl = _j(os.path.join(out, "places.json"))["places"]
            self.assertTrue(any(p["name"] == "Lahore" for p in pl))


    def test_local_outlet_geography(self):
        from pipeline import classify, geo
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        g = geo.load([os.path.join(root, "config", "gazetteer_seed.json")])
        prov = next(p for p in g.by_id.values() if p["k"] == "province" and p["c"] == "PAK")
        ids = g.resolve_feed_geo({"iso3": "PAK", "province": prov["n"]})
        self.assertEqual(ids, [prov["id"]])
        city = next(p for p in g.by_id.values() if p["k"] == "city" and p["c"] == "PAK" and p.get("a"))
        self.assertEqual(g.resolve_feed_geo({"iso3": "PAK", "city": city["n"]})[:2], [city["id"], city["a"]])
        ev = classify.classify({"title": "Police arrest journalists covering protest at state capitol", "url": "https://x.example/1",
                                "ts": 0, "source": "x", "geo": {"iso3": "PAK", "province": prov["n"]}}, gaz=g)
        self.assertEqual(ev["iso3"], ["PAK"])
        self.assertEqual(ev["geo"]["province"], prov["n"])


HB = {"HUN": {"press": 50, "courts": 50, "elections": 50, "minorities": 50, "violence": 50}}
CFG = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config", "config.json")))["scoring"]

class ImageryWebpTest(unittest.TestCase):
    def test_webp_copies_are_smaller_and_flagged(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow not installed")
        from pipeline import imagery
        d = tempfile.mkdtemp()
        try:
            im = Image.new("RGB", (512, 256))
            for x in range(0, 512, 4):
                for y in range(0, 256, 4):
                    im.putpixel((x, y), ((x * 7) % 256, (y * 5) % 256, (x + y) % 256))
            im.save(os.path.join(d, "earth.jpg"), "JPEG", quality=80)
            im.resize((256, 128)).save(os.path.join(d, "earth-2k.jpg"), "JPEG", quality=84)
            self.assertTrue(imagery.webp_copies(d))
            for n in ("earth.webp", "earth-2k.webp"):
                self.assertEqual(Image.open(os.path.join(d, n)).format, "WEBP")
            self.assertIn("earth.webp", imagery.FILES)
        finally:
            shutil.rmtree(d)


if __name__ == "__main__":
    unittest.main()
