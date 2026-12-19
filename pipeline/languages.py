"""Automated evidence gate for scoring non-English stories (no human labels).

A language's stories are shown and counted from the start, but they only enter scores once an automated proxy for
precision passes: among the last 30 days of stories the multilingual model kept in that language, the share that are
corroborated by an English-language story about the same country and indicator within 3 days. False positives rarely
have an English counterpart, so a high share suggests the model keeps real events. It is a proxy, not an accuracy
measurement, and it favours events English media also covers; it is used only to decide when to start scoring."""


def gate(events, now, cfg):
    win = cfg.get("window_days", 30) * 86400
    eng = {}
    for e in events:
        if not e.get("lang") and e["type"] not in ("drop", "unreviewed", "candidate") and e["ts"] >= now - win - 3 * 86400:
            for c in e["iso3"]:
                eng.setdefault((c, e["type"]), []).append(e["ts"])
    out = {}
    for e in events:
        lang = e.get("lang")
        if not lang or e["type"] in ("drop", "unreviewed", "candidate") or e["ts"] < now - win:
            continue
        r = out.setdefault(lang, {"kept": 0, "corroborated": 0})
        r["kept"] += 1
        r["corroborated"] += any(abs(t - e["ts"]) <= 3 * 86400 for c in e["iso3"] for t in eng.get((c, e["type"]), ()))
    for r in out.values():
        r["rate"] = round(r["corroborated"] / r["kept"], 3) if r["kept"] else None
        r["enabled"] = r["kept"] >= cfg.get("min_events", 40) and (r["rate"] or 0) >= cfg.get("min_corroborated", 0.5)
    return out


def enabled(gate_result, cfg):
    mode = cfg.get("score", "auto")
    if mode == "auto":
        return ["en"] + sorted(lang for lang, r in gate_result.items() if r["enabled"])
    return list(cfg.get("score_list", ["en"]))
