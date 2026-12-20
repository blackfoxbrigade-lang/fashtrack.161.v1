"""Shared helpers: HTTP, JSON files, logging. Standard library only."""
import gzip
import hashlib
import json
import os
import random
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from urllib.parse import urlparse

UA = "WWAM-monitor/1.0 (open research monitor; contact via the project repository)"


def log(*a):
    print(*a, file=sys.stderr, flush=True)


class NotModified(Exception):
    """Raised by http_get when a conditional request returns 304: the resource has not changed."""


class HttpCache:
    """ETag / Last-Modified validators per URL, kept between runs so unchanged feeds cost one empty response."""

    def __init__(self, path=None):
        self.path = path
        self.v = load_json(path, {}) if path else {}
        self._lock = threading.Lock()

    def headers(self, url):
        e = self.v.get(url) or {}
        h = {}
        if e.get("etag"):
            h["If-None-Match"] = e["etag"]
        if e.get("lm"):
            h["If-Modified-Since"] = e["lm"]
        return h

    def store(self, url, resp_headers):
        et, lm = resp_headers.get("ETag"), resp_headers.get("Last-Modified")
        with self._lock:
            if et or lm:
                self.v[url] = {"etag": et, "lm": lm}
            else:
                self.v.pop(url, None)

    def save(self):
        if self.path:
            save_json(self.path, self.v)


RETRYABLE = {408, 425, 429, 500, 502, 503, 504}


def http_get(url, headers=None, timeout=30, retries=2, binary=False, cache=None):
    """GET with retries (exponential backoff + jitter, honours Retry-After up to 30 s), optional conditional request.
    Raises NotModified on 304, the last error after retries, and does not retry other 4xx responses."""
    h = {"User-Agent": UA, "Accept-Encoding": "gzip"}
    h.update(headers or {})
    if cache:
        h.update(cache.headers(url))
    last = None
    for i in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=h)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    data = gzip.decompress(data)
                if cache:
                    cache.store(url, r.headers)
            return data if binary else decode_text(data)
        except urllib.error.HTTPError as e:
            if e.code == 304:
                raise NotModified(url) from None
            last = e
            if e.code not in RETRYABLE:
                break
            wait = e.headers.get("Retry-After") if e.headers else None
            delay = min(30.0, float(wait)) if wait and wait.isdigit() else 1.5 * 2 ** i
        except Exception as e:  # timeouts, DNS, resets: expected on the open web, callers record them
            last = e
            delay = 1.5 * 2 ** i
        if i < retries:
            time.sleep(delay + random.uniform(0, 0.5))
    raise last


TRACKING = ("utm_", "fbclid", "gclid", "mc_cid", "mc_eid", "ocid", "cmpid", "ref", "ref_src", "smid", "sh", "taid", "at_medium", "at_campaign")


def canonical_url(url):
    """Strip tracking parameters and fragments so the same article from two feeds de-duplicates."""
    try:
        p = urllib.parse.urlsplit(url.strip())
    except ValueError:
        return url
    q = [(k, v) for k, v in urllib.parse.parse_qsl(p.query, keep_blank_values=True)
         if not any(k.lower().startswith(t) if t.endswith("_") else k.lower() == t for t in TRACKING)]
    host = p.netloc.lower()
    path = p.path.rstrip("/") or "/"
    return urllib.parse.urlunsplit((p.scheme.lower() or "https", host, path, urllib.parse.urlencode(q), ""))


def http_post(url, body, headers=None, timeout=60, as_json=True):
    h = {"User-Agent": UA}
    h.update(headers or {})
    if as_json:
        data = json.dumps(body).encode()
        h["Content-Type"] = "application/json"
    else:
        data = urllib.parse.urlencode(body).encode()
        h["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=data, headers=h, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return decode_text(r.read())


def sha(s):
    return hashlib.sha1(s.encode("utf-8")).hexdigest()[:16]


def domain(url):
    try:
        d = urlparse(url).netloc.lower()
    except Exception:
        return ""
    return d[4:] if d.startswith("www.") else d


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def decode_text(data):
    """Bytes to text, honouring an XML encoding declaration (some feeds are ISO-8859-1, e.g. Folha); UTF-8 otherwise."""
    import re as _re
    m = _re.match(rb"\s*(?:\xef\xbb\xbf)?<\?xml[^>]*encoding=[\"']([A-Za-z0-9._-]+)[\"']", data[:200])
    enc = m.group(1).decode() if m else "utf-8"
    try:
        text = data.decode(enc)
    except (LookupError, UnicodeDecodeError):
        text = data.decode("utf-8", "replace")
    if m and enc.lower().replace("_", "-") not in ("utf-8", "utf8"):
        text = _re.sub(r"(<\?xml[^>]*encoding=[\"'])[A-Za-z0-9._-]+", r"\1utf-8", text, count=1)    # the text is now Unicode
    return text


def save_json(path, obj):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)


def http_post_json(url, payload, timeout=30):
    """POST a JSON body and parse the JSON answer (used for one public GraphQL endpoint)."""
    import urllib.request
    req = urllib.request.Request(url, json.dumps(payload).encode(), {"User-Agent": UA, "Content-Type": "application/json", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))

