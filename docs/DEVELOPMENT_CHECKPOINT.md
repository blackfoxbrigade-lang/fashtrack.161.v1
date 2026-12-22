# Development checkpoint

Last updated: 21 December 2026, 1.18.0 (directive sections 3 and 4 done; parts of 5, 6, 7.3, 10, 13, 14, 15, 16 and
18 done; all checks passing; releases are published automatically after a successful deployment and live check).
Requirement-by-requirement status: IMPLEMENTATION_MATRIX.md (directive rows D3.x at the top).

* **Branch and deployment:** `main`, deployed continuously to GitHub Pages (owner-approved). State on `data`
  (force-pushed single commit by the approved pipeline; never rewritten by hand). Probes on `samples`.
* **Active phase:** 1.19.0 qualification (stability, recalibration from run history, remaining regression scenarios).
  Regression scenarios: docs/REGRESSION_SCENARIOS.md (50 covered, 6 partial, 6 not covered). Measured performance:
  docs/PERFORMANCE.md.
* **Measured results:** VALIDATION_REPORT.md. Simulations: COVERAGE_BIAS.md, tests/test_health.py. Benchmarks: MODEL_COMPARISON.md.

## Outstanding defects and open items

1. Out-of-date admin-1 boundaries outside Kenya and the DR Congo (L8).
2. Pre-1.2 events keep inflated outlet counts until they age out (by 18 Jan 2027).
3. Manual accessibility checks (ACCESSIBILITY.md): needs a person with a screen reader.
4. Publication health thresholds are experimental (L25): recalibrate from `run_history.json` after a few weeks.
5. FARA registrants held for lack of organisational evidence (L24): owner confirmation by registration number.
6. Office-holder names depend on Wikidata being current (L26); one configured office label matched no country-specific
   office (France's interior minister) and is not used.
7. Pillow CVE-2026-137940 accepted in the audit (L27): remove the exception from ci.yml when Pillow ships a fix.

## Owner decisions outstanding

* Public name and address (the URL contains `fashtrack.161.v1`; renaming the repository changes the Pages address).
* An About statement saying who runs the monitor (or that it is run anonymously).
* Corrections stay on GitHub Issues (decided).

## Next exact steps

1. Watch the municipal pilot for a few runs (it backfills 6 agendas per municipality per run and stops at any
   refusal); then consider Cambridge, Wilmot and Woolwich (also eSCRIBE) after checking each portal's robots.txt.
2. Close "Not covered" regression scenarios where data allows: inconsistent model results check (19), state-controlled
   source flag (27, needs a documented classification such as Wikidata), publication versus event date (47),
   organisational renames (14), reversed recovery (44), source ownership (25).
3. More legislatures: US Congress adapter built (1.19.0); it starts once the owner adds the `CONGRESS_API_KEY`
   repository secret (key to be replaced before the public launch). Australia (firewall), New Zealand (404), the EU Legislative Observatory (404) and EUR-Lex (challenge) refused or
   failed automated requests and are not worked around.
4. Side-by-side network comparison; network density and node-size controls.
5. 2 Jan 2027: interim review of model C; from 16 Jan 2027: production recommendation possible (not automatic).
6. ~18 Jan 2027: first 30-day comparisons; then 2.0.0-rc.1 after fourteen days of unattended stable operation.

## Continuation directive (for a new session)

Read this file, then IMPLEMENTATION_MATRIX.md and the latest CHANGELOG section. Verify the repository state
(`git log -5`, `python -m pytest -q tests`, `python scripts/check_docs.py`). Continue with "Next exact steps" in order.
Keep every constraint in the master directive sections 1 and 25: $0, static front end, no private individuals, no
fabricated data or results, never work around access restrictions, ideology never scored, AI labels never presented
as human. Release by moving `## Unreleased` to a version heading and bumping `pyproject.toml`; the release workflow
publishes only after the deployment is live-checked. Update this file at each milestone.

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
