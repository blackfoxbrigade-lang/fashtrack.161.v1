"""Ingestion: HTTP caching/retries, URL canonicalization, feed quarantine, GDELT themes. Standard library only."""
import http.server
import os
import sys
import tempfile
import threading
import unittest
import urllib.error

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import sources  # noqa: E402
from pipeline.util import HttpCache, NotModified, canonical_url, http_get  # noqa: E402

RSS = b"""<?xml version="1.0"?><rss><channel><item><title>Police detain journalists covering protest in Tbilisi, Georgia</title>
<link>https://news.example/a?utm_source=rss&amp;id=7</link><pubDate>Fri, 18 Dec 2026 10:00:00 GMT</pubDate></item></channel></rss>"""


class Handler(http.server.BaseHTTPRequestHandler):
    hits = {"ok": 0, "flaky": 0, "gone": 0}

    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path == "/feed":
            Handler.hits["ok"] += 1
            if self.headers.get("If-None-Match") == '"v1"':
                self.send_response(304); self.end_headers(); return
            self.send_response(200); self.send_header("ETag", '"v1"'); self.end_headers(); self.wfile.write(RSS)
        elif self.path == "/flaky":
            Handler.hits["flaky"] += 1
            if Handler.hits["flaky"] == 1:
                self.send_response(503); self.send_header("Retry-After", "0"); self.end_headers(); return
            self.send_response(200); self.end_headers(); self.wfile.write(b"ok")
        else:
            Handler.hits["gone"] += 1
            self.send_response(404); self.end_headers()


class IngestionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def test_conditional_get_and_cache_file(self):
        with tempfile.TemporaryDirectory() as d:
            c = HttpCache(os.path.join(d, "c.json"))
            self.assertIn("Tbilisi", http_get(self.base + "/feed", cache=c))
            with self.assertRaises(NotModified):
                http_get(self.base + "/feed", cache=c)
            c.save()
            self.assertEqual(HttpCache(os.path.join(d, "c.json")).headers(self.base + "/feed"), {"If-None-Match": '"v1"'})

    def test_retry_on_503_but_not_on_404(self):
        self.assertEqual(http_get(self.base + "/flaky", retries=2), "ok")
        before = Handler.hits["gone"]
        with self.assertRaises(urllib.error.HTTPError):
            http_get(self.base + "/gone", retries=3)
        self.assertEqual(Handler.hits["gone"] - before, 1)        # 404 is final: no retries

    def test_fetch_rss_unchanged_feed_and_canonical_urls(self):
        c = HttpCache()
        feeds = [{"name": "t", "url": self.base + "/feed"}]
        items, h = sources.fetch_rss(feeds, 1797600000, cache=c)
        self.assertEqual(items[0]["url"], "https://news.example/a?id=7")
        items2, h2 = sources.fetch_rss(feeds, 1797600000, cache=c)
        self.assertEqual(items2, [])
        self.assertTrue(h2[0]["ok"] and h2[0]["not_modified"])

    def test_quarantine_after_three_failures_and_recovery(self):
        fh = sources.FeedHealth({})
        feeds = [{"name": "dead", "url": self.base + "/gone"}]
        for _ in range(3):
            sources.fetch_rss(feeds, 1000, health_state=fh)
        self.assertTrue(fh.skip("dead", 1001))
        _, h = sources.fetch_rss(feeds, 1001, health_state=fh)
        self.assertTrue(h[0]["quarantined"])
        self.assertFalse(fh.skip("dead", 1000 + 3 * 3600 + 1))       # quarantine expires
        fh.record("dead", True, 99999)
        self.assertEqual(fh.info("dead")["fails"], 0)

    def test_canonical_url(self):
        self.assertEqual(canonical_url("https://WWW.Ex.com/a/b/?utm_campaign=x&show=1&fbclid=z#frag"), "https://www.ex.com/a/b?show=1")
        self.assertEqual(canonical_url("https://ex.com/a/?ref=home"), "https://ex.com/a")

    def test_gkg_themes(self):
        self.assertEqual(sources.gkg_themes("ARREST,120;TAX_FNCACT_POLICE,130;MEDIA_CENSORSHIP,300"), ["ARREST", "MEDIA_CENSORSHIP"])
        self.assertEqual(sources.gkg_themes("ECON_STOCKMARKET;SPORTS"), [])


class AIPassBudgetTest(unittest.TestCase):
    def test_unjudged_candidates_are_dropped_when_time_runs_out(self):
        import json
        from unittest.mock import patch

        from pipeline import nli, run

        class Fake:
            model = "fake"
            calls = []

            def score(self, titles, budget_s=None):
                Fake.calls.append((len(titles), budget_s))
                return [{"press": 0.995, "courts": .1, "elections": .1, "violence": .1, "minorities": .1, "context": .1}]  # only the first

        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        orig = nli.load_scorer
        nli.load_scorer = lambda cfg: Fake()
        try:
            with tempfile.TemporaryDirectory() as d:
                cfg = json.load(open(os.path.join(root, "config", "config.json")))
                cfg["nli"].update({"enabled": True, "offline_ok": True})
                json.dump(cfg, open(os.path.join(d, "cfg.json"), "w"))
                # headlines no rule matches, but with political vocabulary: candidates for the AI pass
                items = [{"title": f"Turkey: {w} in the capital draws questions", "url": f"https://x{i}.example/a", "ts": 1797600000 + i,
                          "source": f"x{i}.example"} for i, w in enumerate(["opposition gathering", "regime statement", "media regulator move"])]
                json.dump(items, open(os.path.join(d, "fx.json"), "w"))
                # Freeze only the orchestrator clock so these candidates never age out of the 14-day export.
                with patch.object(run, "time") as clock:
                    clock.time.return_value = max(item["ts"] for item in items) + 60
                    run.main(["--fixture", os.path.join(d, "fx.json"), "--out", os.path.join(d, "out", "data"), "--state", os.path.join(d, "st"),
                              "--config", os.path.join(d, "cfg.json"), "--entities", os.path.join(root, "config", "entities.json")])
                meta = json.load(open(os.path.join(d, "out", "data", "meta.json")))
                self.assertEqual(Fake.calls[0][1], cfg["nli"]["time_budget_s"])
                self.assertEqual(meta["counts"]["nli_judged"], 1)
                self.assertEqual(meta["counts"]["nli_kept"], 1)
                self.assertEqual(len(json.load(open(os.path.join(d, "out", "data", "events.json")))["events"]), 1)
        finally:
            nli.load_scorer = orig


if __name__ == "__main__":
    unittest.main()


class FeedRepairTest(unittest.TestCase):
    def test_broken_feed_is_repaired_not_lost(self):
        from pipeline.sources import parse_feed
        bad = ('<?xml version="1.0" encoding="UTF-8"?>\n<rss><channel><item><title>Tom &amp; Jerry & friends&nbsp;caf&eacute; \x0b&bogus;</title>'
               '<link>https://x.example/a?b=1&c=2</link><pubDate>Sat, 19 Dec 2026 10:00:00 GMT</pubDate></item></channel></rss>')
        for data in (bad, bad.encode("utf-8")):
            out = parse_feed(data)
            self.assertEqual(len(out), 1)
            self.assertEqual(out[0]["title"], "Tom & Jerry & friends café &bogus;")
            self.assertEqual(out[0]["url"], "https://x.example/a?b=1&c=2")

    def test_valid_feed_parsed_unchanged(self):
        from pipeline.sources import parse_feed
        ok = "<rss><channel><item><title>A &amp; B</title><link>https://x.example/1</link></item></channel></rss>"
        self.assertEqual(parse_feed(ok), [{"title": "A & B", "url": "https://x.example/1", "ts": None}])
