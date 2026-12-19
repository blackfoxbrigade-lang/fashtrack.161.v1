"""Calibrate the language eligibility state machine by simulation (no real data, no labels).

Each simulated day a language gets Poisson(rate) kept stories; each is corroborated with probability p (its true
propensity). The gate sees the rolling 30-day window, exactly as in production. We compare a single-threshold rule
(the pre-1.2.2 behaviour) with the hysteresis state machine on: state flips per year, days until scoring starts,
chance a poor language is ever scored, and days a language keeps being scored after its precision collapses.

    python scripts/sim_language_gate.py            # prints a JSON summary used in docs/LANGUAGES.md
"""
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipeline import languages  # noqa: E402

DAY = 86400


def poisson(rng, lam):
    L, k, p = pow(2.718281828459045, -lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= L:
            return k
        k += 1


def run(policy, p_of_day, rate, days, rng, params):
    win, hist, state, scored = [], [], None, []
    for d in range(days):
        n = poisson(rng, rate)
        win.append((n, sum(rng.random() < p_of_day(d) for _ in range(n))))
        win = win[-30:]
        kept, corr = sum(x[0] for x in win), sum(x[1] for x in win)
        rk, rc = sum(x[0] for x in win[-params["recent_days"]:]), sum(x[1] for x in win[-params["recent_days"]:])
        m = {"x": {"kept": kept, "net_rate": corr / kept if kept else None, "recent_kept": rk, "recent_net_rate": rc / rk if rk else None}}
        if policy == "single":
            on = kept >= params["min_events"] and (m["x"]["net_rate"] or 0) >= params["activate"]
        else:
            state = languages.step(state, m, (d + 1) * DAY, params)
            on = state["languages"]["x"]["state"] in ("active", "degraded")
        scored.append(on)
        hist.append(m["x"]["net_rate"])
    return scored


def metrics(policy, scenario, params, sims=300, seed=7):
    rng = random.Random(seed)
    flips, start, ever, after = [], [], 0, []
    for _ in range(sims):
        s = run(policy, scenario["p"], scenario["rate"], scenario["days"], rng, params)
        flips.append(sum(1 for a, b in zip(s, s[1:]) if a != b))
        if any(s):
            ever += 1
            start.append(s.index(True))
        if "collapse" in scenario:
            c = scenario["collapse"]
            tail = s[c:]
            after.append(tail.index(False) if False in tail else len(tail))
    med = lambda xs: sorted(xs)[len(xs) // 2] if xs else None  # noqa: E731
    out = {"flips_per_year_median": med(flips), "flips_per_year_max": max(flips), "share_ever_scored": round(ever / sims, 3),
           "days_to_first_scoring_median": med(start)}
    if after:
        out["days_scored_after_collapse_median"], out["days_scored_after_collapse_max"] = med(after), max(after)
    return out


SCENARIOS = {
    "good (p=0.55, 3/day)": {"p": lambda d: 0.55, "rate": 3, "days": 365},
    "borderline (p=0.40, 3/day)": {"p": lambda d: 0.40, "rate": 3, "days": 365},
    "poor (p=0.25, 3/day)": {"p": lambda d: 0.25, "rate": 3, "days": 365},
    "very poor (p=0.10, 3/day)": {"p": lambda d: 0.10, "rate": 3, "days": 365},
    "low volume (p=0.55, 1.4/day)": {"p": lambda d: 0.55, "rate": 1.4, "days": 365},
    "collapse at day 180 (0.55 -> 0.10)": {"p": lambda d: 0.55 if d < 180 else 0.10, "rate": 3, "days": 365, "collapse": 180},
}


def main():
    base = dict(languages.DEFAULTS)
    variants = {"single threshold (old behaviour)": ("single", base), "state machine (production)": ("machine", base),
                "state machine, no sustain (1 day)": ("machine", {**base, "sustain_days": 1, "suspend_days": 1}),
                "state machine, sustain 28 days": ("machine", {**base, "sustain_days": 28}),
                "state machine, no recent window, no count hysteresis": ("machine", {**base, "min_recent": 10 ** 6, "keep_events": base["min_events"]})}
    res = {name: {sc: metrics(pol, SCENARIOS[sc], prm) for sc in SCENARIOS} for name, (pol, prm) in variants.items()}
    print(json.dumps({"parameters": base, "results": res}, indent=1))


if __name__ == "__main__":
    main()
