"""Collectors. Each returns raw items: {id?, title, url, ts, source, origin}. Standard library only
(Bluesky streaming needs the optional `websockets` package)."""
import html
import json
import re
import time
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlencode

from .util import domain, http_get, http_post, log, sha


def _ts(s):
    if not s:
        return None
    s = s.strip()
    try:
        d = parsedate_to_datetime(s)
    except Exception:
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except Exception:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return int(d.timestamp())


def _clean(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", t or ""))).strip()


def _first(el, *names):
    for c in el:
        if c.tag.split("}")[-1] in names:
            return c
    return None


def parse_feed(xml_text):
    """Parse RSS 2.0 / Atom into [{title,url,ts}]."""
    root = ET.fromstring(xml_text)
    out = []
    for it in root.iter():
        if it.tag.split("}")[-1] not in ("item", "entry"):
            continue
        t = _first(it, "title")
        l = _first(it, "link")
        d = _first(it, "pubDate", "published", "updated", "date")
        title = _clean(t.text if t is not None else "")
        link = ((l.get("href") or l.text or "") if l is not None else "").strip()
        ts = _ts(d.text) if d is not None and d.text else None
        if title and link.startswith("http"):
            out.append({"title": title, "url": link, "ts": ts})
    return out


def fetch_rss(feeds, now, max_age_days=3):
    items, health = [], []
    cutoff = now - max_age_days * 86400
    for f in feeds:
        h = {"name": f["name"], "kind": "rss", "ok": False, "count": 0}
        try:
            for x in parse_feed(http_get(f["url"], timeout=25, retries=1))[:80]:
                ts = x["ts"] or now
                if ts >= cutoff:
                    items.append({"title": x["title"], "url": x["url"], "ts": min(ts, now),
                                  "source": domain(x["url"]) or f["name"], "origin": "rss"})
                    h["count"] += 1
            h["ok"] = True
        except Exception as e:
            h["error"] = str(e)[:120]
            log("rss failed:", f["name"], e)
        health.append(h)
    return items, health


def fetch_gdelt(cfg, now):
    """GDELT DOC 2.0 article search (free, no key). Be gentle: one request per ~5 seconds."""
    items, health = [], []
    base = "https://api.gdeltproject.org/api/v2/doc/doc?"
    for q in cfg.get("queries", []):
        h = {"name": "GDELT: " + q[:40], "kind": "gdelt", "ok": False, "count": 0}
        params = {"query": q + " sourcelang:english", "mode": "ArtList", "format": "json",
                  "maxrecords": "250", "sort": "DateDesc", "timespan": cfg.get("timespan", "6h")}
        try:
            raw = http_get(base + urlencode(params), timeout=40, retries=1)
            arts = json.loads(raw).get("articles", []) if raw.strip().startswith("{") else []
            for a in arts:
                try:
                    ts = int(datetime.strptime(a["seendate"], "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc).timestamp())
                except Exception:
                    ts = now
                title = _clean(a.get("title"))
                if title and a.get("url"):
                    items.append({"title": title, "url": a["url"], "ts": min(ts, now),
                                  "source": a.get("domain") or domain(a["url"]), "origin": "gdelt"})
                    h["count"] += 1
            h["ok"] = True
        except Exception as e:
            h["error"] = str(e)[:120]
            log("gdelt failed:", q[:40], e)
        health.append(h)
        time.sleep(5.5)
    return items, health


def fetch_acled(cfg, now, email, password):
    """ACLED (free research account). Counted in scores but never republished event-by-event."""
    h = {"name": "ACLED", "kind": "acled", "ok": False, "count": 0}
    items = []
    try:
        tok = json.loads(http_post("https://acleddata.com/oauth/token",
                                   {"username": email, "password": password,
                                    "grant_type": "password", "client_id": "acled"}, as_json=False))["access_token"]
        end = datetime.fromtimestamp(now, timezone.utc).date()
        start = end - timedelta(days=cfg.get("days", 14))
        q = urlencode({"event_date": f"{start}|{end}", "event_date_where": "BETWEEN", "limit": 5000, "_format": "json"})
        data = json.loads(http_get("https://acleddata.com/api/acled/read?" + q,
                                   headers={"Authorization": "Bearer " + tok}, timeout=90, retries=1))
        keep = {"Excessive force against protesters", "Protest with intervention", "Arrests"}
        for r in data.get("data", []):
            et, st = r.get("event_type", ""), r.get("sub_event_type", "")
            if not (et == "Violence against civilians" or st in keep):
                continue
            try:
                fat = int(r.get("fatalities") or 0)
                ts = int(datetime.strptime(r["event_date"], "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())
            except Exception:
                continue
            items.append({"id": "acled:" + str(r.get("event_id_cnty")), "title": f"{st or et} in {r.get('location','')}, {r.get('country','')}",
                          "url": "https://acleddata.com/", "ts": min(ts, now), "source": "acleddata.com", "origin": "acled",
                          "pre": {"type": "violence", "sev": 1 if fat == 0 else 2 if fat < 10 else 3}, "publish": False})
            h["count"] += 1
        h["ok"] = True
    except Exception as e:
        h["error"] = str(e)[:120]
        log("acled failed:", e)
    return items, [h]


def fetch_bluesky(seconds, topics, find_countries):
    """Aggregate-only social signal from the public Bluesky Jetstream. Stores counts, never posts or accounts."""
    h = {"name": "Bluesky Jetstream", "kind": "social", "ok": False, "count": 0}
    try:
        from websockets.sync.client import connect
    except Exception:
        h["error"] = "websockets not installed"
        return None, [h]
    pats = {k: re.compile("|".join(v), re.I) for k, v in topics.items()}
    total, tc, cc = 0, Counter(), Counter()
    try:
        end = time.time() + seconds
        url = "wss://jetstream2.us-east.bsky.network/subscribe?wantedCollections=app.bsky.feed.post"
        with connect(url, open_timeout=15, max_size=2 ** 20) as ws:
            while time.time() < end:
                try:
                    msg = ws.recv(timeout=max(0.1, min(5, end - time.time())))
                except TimeoutError:
                    continue
                try:
                    ev = json.loads(msg)
                except ValueError:
                    continue
                c = ev.get("commit") or {}
                if ev.get("kind") != "commit" or c.get("operation") != "create":
                    continue
                text = (c.get("record") or {}).get("text") or ""
                total += 1
                hit = [k for k, p in pats.items() if p.search(text)]
                for k in hit:
                    tc[k] += 1
                if hit:
                    for code in find_countries(text)[:2]:
                        cc[code] += 1
        h["ok"], h["count"] = True, total
    except Exception as e:
        h["error"] = str(e)[:120]
        log("bluesky failed:", e)
    return {"window_seconds": seconds, "posts_seen": total, "topics": dict(tc), "countries": dict(cc)}, [h]
