# Development checkpoint

Last updated: 21 December 2026, 1.17.0 (directive sections 3 and 4 done; parts of 5, 6, 10, 13, 14, 16 and 18 done;
all checks passing; releases are published automatically after a successful deployment and live check). Requirement-by-requirement
status: IMPLEMENTATION_MATRIX.md (directive rows D3.x at the top).

* **Branch and deployment:** `main`, deployed continuously to GitHub Pages (owner-approved). State on `data`
  (force-pushed single commit by the approved pipeline; never rewritten by hand). Probes on `samples`.
* **Active phase:** 1.18.0 (interface and performance: French interface, high-contrast theme, printable network
  diagram), then 1.19.0 qualification. Regression scenarios: docs/REGRESSION_SCENARIOS.md (48 covered, 6 partial,
  8 not covered). Measured performance: docs/PERFORMANCE.md.
* **Measured results:** VALIDATION_REPORT.md. Simulations: COVERAGE_BIAS.md, tests/test_health.py. Benchmarks: MODEL_COMPARISON.md.

## Outstanding defects and open items

1. Out-of-date admin-1 boundaries outside Kenya and the DR Congo (L8).
2. Pre-1.2 events keep inflated outlet counts until they age out (by 18 Jan 2027).
3. Manual accessibility checks (ACCESSIBILITY.md): needs a person with a screen reader.
4. Publication health thresholds are experimental (L25): recalibrate from `run_history.json` after a few weeks.
5. FARA registrants held for lack of organisational evidence (L24): owner confirmation by registration number.
6. Firefox and Safari untested (L15): add both engines to CI browser tests.

## Owner decisions outstanding

* Public name and address (the URL contains `fashtrack.161.v1`; renaming the repository changes the Pages address).
* An About statement saying who runs the monitor (or that it is run anonymously).
* Corrections stay on GitHub Issues (decided).

## Next exact steps

1. 1.18.0: French interface (string catalogue for navigation, page titles, panel labels, status line; `lang`
   attribute; language switch in More); high-contrast theme; printable network diagram; side-by-side network focus.
2. Close "Not covered" regression scenarios where data allows: internet-shutdown fixture (4), inconsistent model
   results check (19), state-controlled source flag (27), publication versus event date (47).
3. More legislatures: US Congress needs a free api.data.gov key (owner action: add it as a repository secret);
   probe the official APIs of Australia, New Zealand and the EU from the runners before writing adapters.
4. Municipal pilot (Waterloo Region): probe the eight municipalities' agenda systems from the runners; adapters
   only where public records are machine-readable and terms allow; no private resident data.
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
