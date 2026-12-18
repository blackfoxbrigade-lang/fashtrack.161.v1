"""Shared helpers: HTTP, JSON files, logging. Standard library only."""
import hashlib
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from urllib.parse import urlparse

UA = "WWAM-monitor/1.0 (open research monitor; contact via the project repository)"


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def http_get(url, headers=None, timeout=30, retries=2, binary=False):
    h = {"User-Agent": UA}
    h.update(headers or {})
    last = None
    for i in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=h)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = r.read()
            return data if binary else data.decode("utf-8", "replace")
        except Exception as e:  # network failures are expected; callers handle them
            last = e
            time.sleep(1.5 * (i + 1))
    raise last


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
        return r.read().decode("utf-8", "replace")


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


def save_json(path, obj):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)
