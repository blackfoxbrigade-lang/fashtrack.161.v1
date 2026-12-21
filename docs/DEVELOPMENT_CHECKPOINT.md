# Development checkpoint

Last updated: 20 December 2026, 1.14.0 (live, all checks passing; releases are published automatically by the release workflow). Requirement-by-requirement
status of the external directive: IMPLEMENTATION_MATRIX.md.

* **Branch and deployment:** `main`, deployed continuously to GitHub Pages (owner-approved). State on `data`.
* **Last completed phases:** 0 (baseline), 1 (reliability repairs), 2 (archive, evaluation infrastructure), 3 (coverage
  measurement, shadow models, explanations), parts of 4–5 (AI pass, geography, syndication, sources), parts of 7
  (compare, filters, accessibility) and 9 (pinned actions, timeouts, concurrency, recovery docs).
* **Measured results:** VALIDATION_REPORT.md. Simulations: COVERAGE_BIAS.md. Benchmarks: MODEL_COMPARISON.md.

## Outstanding defects and open items

1. Out-of-date admin-1 boundaries outside Kenya and the DR Congo, which were replaced from geoBoundaries (L8).
2. Pre-1.2 events keep inflated outlet counts until they age out (by 18 Jan 2027); flagged per country with a
   lower-bound series in `data/experimental.json` since 1.2.2.
3. Manual accessibility checks (ACCESSIBILITY.md).
4. No private corrections channel configured (owner decision: set `corrections_email` or `corrections_form_url` in `web/site.json`).

## Next exact steps

1. 2 Jan 2027: interim engineering review of model C (no adoption); from 16 Jan 2027 (28 days) a production
   recommendation is possible under the criteria in COVERAGE_BIAS.md.
2. From mid-January 2027 (28 days of history): publish model D's deterioration/recovery flag as a separate signal.
3. Rank-correlation check against Freedom House and RSF yearly scores (inputs never used in scoring).
4. Legislatures: 11 of 14 Canadian legislatures are monitored. Prince Edward Island (search webform only), Yukon (bot
   challenge) and the Northwest Territories (403 to automated requests) need another route; none is worked around.
5. History page with a timeline slider once 30 archived days exist.
6. Watch the first Nova Scotia detail fetches (8 bill pages per 6-hour cycle) and the institution watch's first live
   matches; check the daily backup-and-restore-drill runs.
7. GDELT translingual GKG for coverage counts in non-English media (counts only until performance can be measured).

## Added in 1.2.2 and 1.3.0

Event-level cross-language corroboration and language eligibility state machine (`pipeline/languages.py`,
`scripts/sim_language_gate.py`); separate version identifiers; evidence dimensions; legacy outlet flag; docs
consistency check (`scripts/check_docs.py`); evidence fields and the sharded event archive (`pipeline/evidence.py`);
the daily briefing (`pipeline/briefing.py`); event pages, briefing page, since-last-visit, citations and local settings
in `web/app.js`. Tests: 90 unit, 95 offline browser checks, 45 resilience checks, 15 accessibility views.

## Added in 1.2

Profile approval workflow (`approve-profile.yml`, `scripts/apply_profile_approval.py`, `#/review`), automated
geography measurement (`scripts/geo_eval.py`, `geo_agreement`), legislative monitor (`pipeline/legislation.py`,
`#/legislation`), non-English pipeline (`pipeline/languages.py`, `docs/LANGUAGES.md`), descriptive indicators and
recovery (`pipeline/indicators.py`, `docs/INDICATORS.md`).

## Added in 1.2.2 and 1.3.0

Event-level cross-language corroboration and language eligibility state machine (`pipeline/languages.py`,
`scripts/sim_language_gate.py`); separate version identifiers; evidence dimensions; legacy outlet flag; docs
consistency check (`scripts/check_docs.py`); evidence fields and the sharded event archive (`pipeline/evidence.py`);
the daily briefing (`pipeline/briefing.py`); event pages, briefing page, since-last-visit, citations and local settings
in `web/app.js`. Tests: 90 unit, 95 offline browser checks, 45 resilience checks, 15 accessibility views.

## Added in 1.2.1

Map overlays and legends, local watchlist, Russian/Turkish/Persian/Chinese feeds, per-language crime and inter-state
filters for non-English stories (a model veto was measured ineffective and is off), ISO-8859-1 feed decoding.
Watch next: the share of non-English candidates kept per run (`meta.json` → `counts.nli.multilingual`) and the
per-language gate in `data/languages.json`.

## Decisions needing the owner

* Approve or ignore organisation drafts in the review queue (`#/review`); nothing is published without approval.
* Corrections stay on GitHub Issues (owner decision, 19 Dec 2026).
* Whether to adopt model C once the 14-day comparison is in (the evidence and recommendation will be in COVERAGE_BIAS.md).
