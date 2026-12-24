"""Collectors. Each returns raw items: {id?, title, url, ts, source, origin}. Standard library only
(Bluesky streaming needs the optional `websockets` package)."""
import html
import io
import json
import re
import time
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from datetime import UTC, datetime, timedelta
from email.utils import parsedate_to_datetime
from urllib.parse import urlencode

from . import langcheck
from .classify import strip_site_suffix
from .util import NotModified, canonical_url, domain, http_get, http_post, log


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
        d = d.replace(tzinfo=UTC)
    return int(d.timestamp())


def _clean(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", t or ""))).strip()


def _first(el, *names):
    for c in el:
        if c.tag.split("}")[-1] in names:
            return c
    return None


_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")
_ENT = re.compile(r"&(?:([A-Za-z][A-Za-z0-9]{1,31})|#[0-9]{1,7}|#x[0-9A-Fa-f]{1,6});|&")


def repair_xml(xml_text):
    """Make a slightly broken feed parseable: drop characters XML forbids, escape bare ampersands and turn HTML-only
    named entities (&nbsp;, &eacute; ...) into numeric references. Used only after a normal parse fails."""
    from html.entities import name2codepoint
    s = xml_text.decode("utf-8", "replace") if isinstance(xml_text, bytes) else xml_text
    s = re.sub(r"^\s*<\?xml[^>]*\?>", "", _CTRL.sub("", s))

    def ent(m):
        name = m.group(1)
        if m.group(0) == "&":
            return "&amp;"
        if name is None or name in ("amp", "lt", "gt", "quot", "apos"):
            return m.group(0)
        return f"&#{name2codepoint[name]};" if name in name2codepoint else "&amp;" + m.group(0)[1:]
    return _ENT.sub(ent, s)


def parse_feed(xml_text):
    """Parse RSS 2.0 / Atom into [{title,url,ts}]; a feed with stray control characters, bare ampersands or HTML
    entities is repaired and parsed again rather than lost."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        root = ET.fromstring(repair_xml(xml_text))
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


class FeedHealth:
    """Per-feed reliability across runs. A feed failing 3 runs in a row is quarantined (skipped) for 3 h, doubling
    on each further failure up to 48 h; one success clears it. Quarantined feeds are reported, never silently lost."""

    def __init__(self, data):
        self.d = data if isinstance(data, dict) else {}

    def skip(self, name, now):
        return self.d.get(name, {}).get("until", 0) > now

    def record(self, name, ok, now, error=None):
        e = self.d.setdefault(name, {"fails": 0})
        if ok:
            e.update({"fails": 0, "until": 0, "last_ok": now})
            e.pop("error", None)
        else:
            e["fails"] = e.get("fails", 0) + 1
            e["error"] = (error or "")[:120]
            if e["fails"] >= 3:
                e["until"] = now + min(48, 3 * 2 ** (e["fails"] - 3)) * 3600

    def info(self, name):
        return self.d.get(name, {})


def fetch_rss(feeds, now, max_age_days=3, workers=12, cache=None, health_state=None):
    """Fetch feeds in parallel with conditional requests (unchanged feeds return 304 and cost nothing).
    Results keep the configured order. health_state: a FeedHealth, for quarantine across runs."""
    from concurrent.futures import ThreadPoolExecutor
    cutoff = now - max_age_days * 86400
    fh = health_state or FeedHealth({})

    def one(f):
        h, got = {"name": f["name"], "kind": "rss", "ok": False, "count": 0}, []
        if fh.skip(f["name"], now):
            info = fh.info(f["name"])
            h.update({"quarantined": True, "error": f"skipped until {time.strftime('%H:%M UTC', time.gmtime(info['until']))} "
                                                   f"after {info['fails']} failed runs: {info.get('error', '')}"[:160]})
            return got, h
        try:
            parsed = parse_feed(http_get(f["url"], timeout=20, retries=1, cache=cache))[:80]
            lang = f.get("lang", "en")
            mis = langcheck.feed_language([x["title"] for x in parsed], lang)
            if mis:                       # headlines clearly in another language: route them by what they are, and report it
                h["language_mismatch"], lang = mis, mis["detected"]
            for x in parsed:
                ts = x["ts"] or now
                if ts >= cutoff:
                    url = canonical_url(x["url"])
                    it = {"title": x["title"], "url": url, "ts": min(ts, now), "source": domain(url) or f["name"], "origin": "rss"}
                    if f.get("geo"):
                        it["geo"] = f["geo"]          # local outlet: its default country/province/city
                    if lang != "en":
                        it["lang"] = lang             # non-English: classified by the multilingual model only
                    got.append(it)
            h["ok"], h["count"] = True, len(got)
        except NotModified:
            h.update({"ok": True, "not_modified": True})
        except Exception as e:
            h["error"] = str(e)[:120]
            log("rss failed:", f["name"], e)
        fh.record(f["name"], h["ok"], now, h.get("error"))
        return got, h

    items, health = [], []
    with ThreadPoolExecutor(max(1, min(workers, len(feeds)))) as ex:
        for got, h in ex.map(one, feeds):
            items += got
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
            raw = http_get(base + urlencode(params), timeout=40, retries=0)
            arts = json.loads(raw).get("articles", []) if raw.strip().startswith("{") else []
            for a in arts:
                try:
                    ts = int(datetime.strptime(a["seendate"], "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC).timestamp())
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
            if "429" in str(e):  # GDELT throttles shared cloud IPs; stop instead of burning the run
                health.append(h)
                log("gdelt search API refused (429); skipping remaining queries")
                break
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
        end = datetime.fromtimestamp(now, UTC).date()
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
                ts = int(datetime.strptime(r["event_date"], "%Y-%m-%d").replace(tzinfo=UTC).timestamp())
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


# ---- GDELT 2.0 raw Global Knowledge Graph files (15-minute slices, no rate limit, no key) ----
GKG_LAST = "http://data.gdeltproject.org/gdeltv2/lastupdate.txt"
GKG_URL = "http://data.gdeltproject.org/gdeltv2/{}.gkg.csv.zip"
# Cheap pre-filter so only plausibly political headlines reach the classifier.
GKG_PRE = re.compile(r"(?i)\b(arrest|detain|jail|prison|sentenc|journalist|reporter|media|press|censor|internet|ban(?:s|ned)?\b|"
                     r"elect|vote|ballot|poll|candidate|opposition|court|judge|judic|constitution|emergency|martial|decree|coup|"
                     r"protest|crackdown|tear gas|riot police|militia|paramilitar|extremis|far-right|neo-nazi|fascis|nazi|"
                     r"white supremac|nationalis|authoritarian|dictator|junta|persecut|deport|minorit|refugee|hate crime|"
                     r"ethnic|lgbt|surveillance|spyware|activist|dissident|purge|exile|torture|killed|assassinat|massacre)")
TITLE_RE = re.compile(r"<PAGE_TITLE>(.*?)</PAGE_TITLE>", re.S)


# GDELT GKG themes that signal the kinds of events this monitor tracks (GDELT's own article-level coding).
SIGNAL_THEMES = {"ARREST", "MEDIA_CENSORSHIP", "FREESPEECH", "ELECTION_FRAUD", "SURVEILLANCE", "TORTURE", "PROTEST",
                 "REFUGEES", "DISCRIMINATION", "HATE_SPEECH", "POLITICAL_PRISONER", "CRACKDOWN", "COUP", "IMPEACHMENT",
                 "EXTREMISM", "PERSECUTION", "DISAPPEARANCE", "INTERNET_BLACKOUT", "LGBT", "STATE_OF_EMERGENCY",
                 "MARTIAL_LAW"}


def gkg_themes(field):
    """Signal themes present in a GKG V2Themes ('THEME,offset;...') or V1 Themes ('THEME;...') field."""
    out = set()
    for ent in field.split(";"):
        t = ent.split(",", 1)[0]
        if t in SIGNAL_THEMES:
            out.add(t)
    return sorted(out)


def gkg_lead_location(v2):
    """First-mentioned sub-national location in an article (usually the dateline), from GKG V2Locations:
    type#name#country#adm1#adm2#lat#lon#featureid#offset. Types 3/4 = city, 2/5 = state/province.
    Returns [lat, lon, 'city'|'adm1'] or None."""
    best = None
    for ent in v2.split(";"):
        f = ent.split("#")
        if len(f) < 9 or f[0] not in ("2", "3", "4", "5"):
            continue
        try:
            lat, lon, off = float(f[5]), float(f[6]), int(f[8] or 0)
        except ValueError:
            continue
        kind = "city" if f[0] in ("3", "4") else "adm1"
        rank = (off, 0 if kind == "city" else 1)
        if best is None or rank < best[0]:
            best = (rank, [round(lat, 3), round(lon, 3), kind])
    return best[1] if best else None


def _gkg_rows(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z, z.open(z.namelist()[0]) as f:
        for line in io.TextIOWrapper(f, encoding="utf-8", errors="replace"):
            cols = line.rstrip("\n").split("\t")
            if len(cols) >= 27:
                yield cols


def parse_gkg(data, now, seen_urls=None, limit=3000):
    """Return items {title,url,ts,source,origin} from one GKG zip, keeping only titles that pass GKG_PRE."""
    out, seen = [], seen_urls if seen_urls is not None else set()
    for c in _gkg_rows(data):
        if c[2] != "1":           # 1 = web article; skip other collections
            continue
        url = c[4]
        if not url.startswith("http") or url in seen:
            continue
        m = TITLE_RE.search(c[26])
        if not m:
            continue
        title = strip_site_suffix(_clean(html.unescape(m.group(1))))
        th = gkg_themes(c[8] if len(c) > 8 else c[7])
        # keep politically worded headlines, plus any GDELT itself coded with a signal theme
        if not title or len(title) < 25 or not (GKG_PRE.search(title) or th):
            continue
        try:
            ts = int(datetime.strptime(c[1], "%Y%m%d%H%M%S").replace(tzinfo=UTC).timestamp())
        except ValueError:
            ts = now
        seen.add(url)
        it = {"title": title, "url": canonical_url(url), "ts": min(ts, now), "source": c[3] or domain(url), "origin": "gdelt"}
        if th:
            it["themes"] = th
        loc = gkg_lead_location(c[10] if len(c) > 10 else "")
        if loc:
            it["loc"] = loc
        out.append(it)
        if len(out) >= limit:
            break
    return out


def fetch_gdelt_files(cfg, now, done=None):
    """Download recent 15-minute GKG slices in parallel, skipping slices processed by an earlier run.
    done: set of slice stamps already processed (updated in place)."""
    from concurrent.futures import ThreadPoolExecutor
    h = {"name": "GDELT knowledge graph files", "kind": "gdelt", "ok": False, "count": 0}
    done = done if done is not None else set()
    items, seen = [], set()
    try:
        try:
            last = http_get(GKG_LAST, timeout=30, retries=2)
            stamp = next(ln.split()[-1] for ln in last.splitlines() if ln.strip().endswith(".gkg.csv.zip"))
            t0 = datetime.strptime(re.search(r"(\d{14})", stamp).group(1), "%Y%m%d%H%M%S")
            if not now - 5400 <= t0.replace(tzinfo=UTC).timestamp() <= now:
                raise ValueError("stale or future GKG index")
        except Exception as exc:
            # Probe only the usual bounded window, using completed UTC intervals.
            t0 = datetime.fromtimestamp((now // 900 - 1) * 900, UTC)
            h["index_fallback"] = True
            log("GKG index unavailable, using UTC window", exc)
        stamps = [(t0 - timedelta(minutes=cfg.get("gkg_step_minutes", 15) * k)).strftime("%Y%m%d%H%M%S") for k in range(cfg.get("gkg_slices", 6))]
        todo = [s for s in stamps if s not in done]

        def get(sl):
            try:
                return sl, http_get(GKG_URL.format(sl), timeout=90, retries=1, binary=True)
            except Exception as e:
                log("gkg slice failed:", sl, e)
                return sl, None

        with ThreadPoolExecutor(4) as ex:
            got = [(sl, data) for sl, data in ex.map(get, todo) if data]
        parsed = 0
        for sl, data in sorted(got, reverse=True):
            try:
                candidate_seen = seen.copy()
                batch = parse_gkg(data, now, candidate_seen, limit=cfg.get("gkg_max_per_slice", 1500))
            except Exception as exc:
                log("gkg unreadable slice:", sl, exc)
                continue
            seen = candidate_seen
            items.extend(batch)
            done.add(sl)
            parsed += 1
        h.update({"ok": parsed == len(todo), "count": len(items), "slices": parsed,
                  "failed_slices": len(todo) - parsed, "skipped_already_done": len(stamps) - len(todo)})
    except Exception as e:
        h["error"] = str(e)[:120]
        log("gkg failed:", e)
    return items, [h]
