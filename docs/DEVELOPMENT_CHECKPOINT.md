# Development checkpoint

Last updated: 19 December 2026, end of the 1.2.0 work session (live, all checks passing).

* **Branch and deployment:** `main`, deployed continuously to GitHub Pages (owner-approved). State on `data`.
* **Last completed phases:** 0 (baseline), 1 (reliability repairs), 2 (archive, evaluation infrastructure), 3 (coverage
  measurement, shadow models, explanations), parts of 4–5 (AI pass, geography, syndication, sources), parts of 7
  (compare, filters, accessibility) and 9 (pinned actions, timeouts, concurrency, recovery docs).
* **Measured results:** VALIDATION_REPORT.md. Simulations: COVERAGE_BIAS.md. Benchmarks: MODEL_COMPARISON.md.

## Outstanding defects and open items

1. Kenya and other out-of-date admin-1 boundaries (L8).
2. Pre-1.2 events keep inflated outlet counts until they age out (by 18 Jan 2027).
3. Manual accessibility checks (ACCESSIBILITY.md).
4. No private corrections channel configured (owner decision: set `corrections_email` or `corrections_form_url` in `web/site.json`).

## Next exact steps

1. From 2 Jan 2027: compare production (A) and model C daily from `data/experimental.json`; decide per COVERAGE_BIAS.md.
2. From mid-January 2027 (28 days of history): publish model D's deterioration/recovery flag as a separate signal.
3. Rank-correlation check against Freedom House and RSF yearly scores (inputs never used in scoring).
4. Canada legislative monitor pilot (LEGISinfo): verify machine-readable access from Actions, then a descriptive,
   stage-aware timeline that is never scored automatically.
5. History page with a timeline slider once 30 archived days exist.
6. GDELT translingual GKG for coverage counts in non-English media (counts only until performance can be measured).

## Added in 1.2

Profile approval workflow (`approve-profile.yml`, `scripts/apply_profile_approval.py`, `#/review`), automated
geography measurement (`scripts/geo_eval.py`, `geo_agreement`), legislative monitor (`pipeline/legislation.py`,
`#/legislation`), non-English pipeline (`pipeline/languages.py`, `docs/LANGUAGES.md`), descriptive indicators and
recovery (`pipeline/indicators.py`, `docs/INDICATORS.md`).

## Added in 1.2.1

Map overlays and legends, local watchlist, Russian/Turkish/Persian/Chinese feeds, per-language crime and inter-state
filters for non-English stories (a model veto was measured ineffective and is off), ISO-8859-1 feed decoding.
Watch next: the share of non-English candidates kept per run (`meta.json` → `counts.nli.multilingual`) and the
per-language gate in `data/languages.json`.

## Decisions needing the owner

* Approve or ignore organisation drafts in the review queue (`#/review`); nothing is published without approval.
* Corrections stay on GitHub Issues (owner decision, 19 Dec 2026).
* Whether to adopt model C once the 14-day comparison is in (the evidence and recommendation will be in COVERAGE_BIAS.md).
