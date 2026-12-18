"""Ingestion: HTTP caching/retries, URL canonicalization, feed quarantine, GDELT themes. Standard library only."""
import http.server
import os
import sys
import tempfile
import threading
import unittest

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
        with self.assertRaises(Exception):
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


if __name__ == "__main__":
    unittest.main()
