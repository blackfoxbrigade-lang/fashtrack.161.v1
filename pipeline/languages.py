"""Cross-language corroboration and the language eligibility state machine (no human labels).

Corroboration is event-level: a kept non-English story is corroborated only by a story in another language about the
same country within 3 days that shares a concrete anchor (the same province or city, a distinctive number, or a shared
proper name), from a different outlet that is not a syndicated copy. Matching is one-to-one, so one English article
can never corroborate several unrelated stories, and English is not required: any other language counts. The share
of matches that would occur by accident is estimated by repeating the matching with the other stories' dates
shifted by 10, 14, 17, 21 and 24 days in both directions (only where the collected period allows the shift),
and is subtracted. Indicator agreement alone never establishes corroboration.

Eligibility moves through states once per day with hysteresis, so a language near a threshold does not flip scores
back and forth: collecting -> under_evaluation -> eligible -> active -> degraded -> suspended -> recovering -> active.
Only active and degraded languages are scored; every transition is logged."""
import re
import unicodedata
from datetime import UTC, datetime

DAY = 86400
STATES = ["collecting", "under_evaluation", "eligible", "active", "degraded", "suspended", "recovering"]
DEFAULTS = {"window_days": 30, "recent_days": 10, "min_events": 40, "keep_events": 30, "min_recent": 10, "activate": 0.40, "suspend": 0.25,
            "sustain_days": 14, "suspend_days": 7}
_YEAR = re.compile(r"^(?:19|20)\d\d$")


def _fold(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c)).lower()


_CYR = dict(zip("абвгдеёжзийклмнопрстуфхцчшщъыьэюя", ["a", "b", "v", "g", "d", "e", "e", "zh", "z", "i", "y", "k", "l", "m", "n", "o", "p", "r", "s", "t",
                                                    "u", "f", "kh", "ts", "ch", "sh", "shch", "", "y", "", "e", "yu", "ya"]))
_NAME = re.compile(r"(?<![\w'’])[A-ZÀ-ÞА-ЯЁ][\w-]{3,}")
_START = re.compile(r"(?:^|[.!?«\"“]\s*)$")
_COMMON = {"breaking", "update", "live", "watch", "etat", "estado", "estados", "governo", "gouvernement", "gobierno", "regierung", "president",
           "presidente", "ministre", "ministro", "minister", "police", "policia", "polizei", "justice", "justica", "justicia", "court", "tribunal"}


def _stopnames():
    from . import classify, countries
    out = set(_COMMON)
    terms = list(countries._TERMS) + [n for v in classify._I18N.values() for n in (v if isinstance(v, dict) else {})]
    for t in terms:
        for w in re.findall(r"\w{4,}", str(t)):
            out.add(_stem(w))
    return out


_STOP = None


def _stem(w):
    w = _fold(w).replace("’", "'")
    if re.search("[а-я]", w):
        w = "".join(_CYR.get(ch, ch) for ch in w)
    return w[:5]


def anchors(e, initial=True):
    """Concrete, language-independent details of a story: place ids, distinctive numbers, proper names (Cyrillic names are
    transliterated; names are compared by their first five letters; country names and common titles are ignored; with
    initial=False a sentence-initial capital is not taken for a name, for the sentence-case side of a comparison).
    Arabic, Persian and Chinese headlines have no name anchors, so they can be corroborated only by places or numbers."""
    global _STOP
    if _STOP is None:
        _STOP = _stopnames()
    t = e.get("title", "")
    nums = {n for n in re.findall(r"\d+(?:[.,]\d+)?", t) if len(n) >= 2 and not _YEAR.match(n)}
    names = {_stem(p) for m in _NAME.finditer(t) if initial or not _START.search(t[:m.start()]) for p in m.group().split("-") if len(p) >= 4} - _STOP
    pl = set(e.get("places") or [])
    return {"cities": {p for p in pl if not p.startswith("a:")}, "regions": {p for p in pl if p.startswith("a:")}, "nums": nums, "names": names}


def _anchor_score(a, b):
    """City 2, province 1, number 1, name 1; a pair needs 2. Indicator or country agreement alone never counts."""
    return 2 * len(a["cities"] & b["cities"]) + len(a["regions"] & b["regions"]) + len(a["nums"] & b["nums"]) + len(a["names"] & b["names"])


CONTROL_SHIFT_DAYS = (10, 14, 17, 21, 24)   # each applied forwards and backwards: ten temporal controls
MIN_CONTROL_PAIRS = 30                      # story-control pairs needed before an accidental rate is trusted
MIN_EXPOSURE = 0.5                          # share of possible story-control pairs that the collected period allows


def match(events, now, cfg, shift=0, start=None, links=None):
    """One-to-one event-level matching of kept non-English stories against stories in other languages. With a
    temporal shift (a control), a story takes part only if the whole shifted window lies inside the collected period
    [start, now]: otherwise the control could not have found a match, and counting the story would make the
    accidental rate look lower than it is."""
    win = cfg.get("window_days", 30) * DAY
    kept = [e for e in events if e["type"] not in ("drop", "unreviewed", "candidate") and e["ts"] >= now - win - 4 * DAY]
    by_c = {}
    for e in kept:
        for c in e["iso3"]:
            by_c.setdefault(c, []).append(e)
    used, res = set(), {}
    pairs = []
    for f in kept:
        lang = f.get("lang")
        if not lang or f["ts"] < now - win:
            continue
        if shift and start is not None and not (start <= f["ts"] - shift - 3 * DAY and f["ts"] - shift + 3 * DAY <= now):
            continue                               # the control window falls outside what was collected
        fa, fd = anchors(f, initial=False), set(f.get("domains") or []) | set(f.get("syndicated") or [])
        best = None
        for c in f["iso3"]:
            for o in by_c.get(c, ()):
                if o is f or (o.get("lang") or "en") == lang or abs(o["ts"] + shift - f["ts"]) > 3 * DAY:
                    continue
                od = set(o.get("domains") or []) | set(o.get("syndicated") or [])
                if fd & od:
                    continue                       # same outlet or a syndicated copy: not independent
                s = _anchor_score(fa, anchors(o))
                if s >= 2 and (best is None or s > best[0] or (s == best[0] and o["id"] < best[1])):
                    best = (s, o["id"])
        pairs.append((f, best))
    # strongest matches first; ties broken by story id, so the result never depends on the input order
    for f, best in sorted(pairs, key=lambda p: (-(p[1][0] if p[1] else 0), p[0]["id"], p[1][1] if p[1] else "")):
        r = res.setdefault(f["lang"], {"kept": 0, "corroborated": 0, "related_subject": 0})
        r["kept"] += 1
        if best and best[1] not in used:
            used.add(best[1])
            if links is not None:
                links[f["id"]] = best[1]
            r["corroborated"] += 1
        elif any((o.get("lang") or "en") != f["lang"] and o["type"] == f["type"] and abs(o["ts"] + shift - f["ts"]) <= 3 * DAY
                 for c in f["iso3"] for o in by_c.get(c, ())):
            r["related_subject"] += 1                # same country and indicator only: reported, never counted
    return res


def _measure(events, now, cfg):
    """Corroboration rate per language, the accidental rate from ten temporal controls (shifted dates, same country,
    same independence rules), and the net rate. The control counts only story-shift pairs the collected period
    allows; with too few of them the control is "incomplete" and no net rate is given, so a short history can never
    make a language look better corroborated than it is."""
    import math
    start = min((e["ts"] for e in events), default=now)
    real = match(events, now, cfg)
    shifts = [sg * d * DAY for d in CONTROL_SHIFT_DAYS for sg in (1, -1)]
    ctrl = [match(events, now, cfg, s, start) for s in shifts]
    out = {}
    for lang, r in real.items():
        k = r["kept"]
        n = sum(x.get(lang, {}).get("kept", 0) for x in ctrl)
        hits = sum(x.get(lang, {}).get("corroborated", 0) for x in ctrl)
        acc = hits / n if n else None
        exposure = n / (k * len(shifts)) if k else 0.0
        complete = n >= MIN_CONTROL_PAIRS and exposure >= MIN_EXPOSURE
        rate = r["corroborated"] / k if k else None
        out[lang] = {**r, "rate": round(rate, 3) if rate is not None else None,
                     "accidental_rate": round(acc, 3) if acc is not None else None,
                     "net_rate": round(rate - acc, 3) if complete and rate is not None else None,
                     "control": {"state": "complete" if complete else "incomplete", "pairs": n, "exposure": round(exposure, 3),
                                 "shifts_days": list(CONTROL_SHIFT_DAYS), "standard_error": round(math.sqrt(acc * (1 - acc) / n), 3) if n else None}}
    return out


def gate(events, now, cfg):
    """Corroboration measures per language over the main window, plus a short recent window used only to notice a
    sudden loss of precision quickly (a 30-day window alone takes about three weeks to reflect a collapse)."""
    cfg = {**DEFAULTS, **cfg}
    out = _measure(events, now, cfg)
    recent = _measure(events, now, {**cfg, "window_days": cfg["recent_days"]})
    for lang, r in out.items():
        rr = recent.get(lang, {})
        r["recent_kept"], r["recent_net_rate"] = rr.get("kept", 0), rr.get("net_rate")
    return out


def step(state, measures, now, cfg):
    """Advance each language's eligibility once per UTC day; returns the updated state with a transition log."""
    cfg = {**DEFAULTS, **cfg}
    day = datetime.fromtimestamp(now, UTC).date().isoformat()
    st = state or {"languages": {}, "transitions": [], "day": None}
    if st.get("day") == day:
        for lang in measures:                                   # a language first seen after today's evaluation
            st["languages"].setdefault(lang, {"state": "collecting", "days": 0})
        return st
    st["day"] = day
    for lang in sorted(set(measures) | set(st["languages"])):
        m = measures.get(lang, {"kept": 0, "net_rate": None})
        s = st["languages"].setdefault(lang, {"state": "collecting", "days": 0})
        enough = m["kept"] >= cfg["min_events"]
        ctl = (m.get("control") or {}).get("state", "complete") == "complete" and m.get("net_rate") is not None
        good = enough and ctl and m["net_rate"] >= cfg["activate"]
        # an incomplete control (too little history) neither qualifies nor disqualifies a language: it holds its state
        recent_bad = m.get("recent_kept", 0) >= cfg["min_recent"] and m.get("recent_net_rate") is not None and m["recent_net_rate"] < cfg["suspend"]
        bad = m["kept"] < cfg["keep_events"] or (ctl and m["net_rate"] < cfg["suspend"]) or recent_bad
        cur, nxt = s["state"], s["state"]
        if cur in ("collecting", "under_evaluation"):
            nxt = "eligible" if good else "under_evaluation" if enough else "collecting"
        elif cur in ("eligible", "recovering"):
            s["days"] = s["days"] + 1 if good else 0
            nxt = "active" if s["days"] >= cfg["sustain_days"] else cur if good else ("under_evaluation" if cur == "eligible" else "suspended")
        elif cur == "active":
            nxt = "degraded" if bad else "active"
        elif cur == "degraded":
            s["days"] = s["days"] + 1 if bad else 0
            nxt = "suspended" if s["days"] >= cfg["suspend_days"] else ("active" if not bad else "degraded")
        elif cur == "suspended":
            nxt = "recovering" if good else "suspended"
        if nxt != cur:
            if nxt in ("eligible", "recovering", "degraded"):
                s["days"] = 0
            st["transitions"].append({"date": day, "language": lang, "from": cur, "to": nxt, "kept": m["kept"], "net_rate": m.get("net_rate"),
                                      "reason": f"{m['kept']} kept stories, net corroboration {m.get('net_rate')}"})
            s["state"] = nxt
    st["transitions"] = st["transitions"][-500:]
    return st


def enabled(state, cfg):
    if cfg.get("score", "auto") != "auto":
        return list(cfg.get("score_list", ["en"]))
    return ["en"] + sorted(lang for lang, s in (state or {}).get("languages", {}).items() if s["state"] in ("active", "degraded"))
