# Development checkpoint

Last updated: 21 December 2026, 1.15.1 (critical repairs of the master directive, section 3, complete; all checks
passing; releases are published automatically after a successful deployment and live check). Requirement-by-requirement
status: IMPLEMENTATION_MATRIX.md (directive rows D3.x at the top).

* **Branch and deployment:** `main`, deployed continuously to GitHub Pages (owner-approved). State on `data`
  (force-pushed single commit by the approved pipeline; never rewritten by hand). Probes on `samples`.
* **Active phase:** directive section 4 (1.16.0, methodological integrity), then sections 5–15 by the version sequence
  in section 21.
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

1. 1.16.0 (directive 4): accidental-control exposure accounting and incomplete-control states; greedy vs optimal
   matching benchmark for cross-language corroboration; evidence lifecycle states; score sensitivity explorer
   (recalculations in the browser from published contributions, never changing official scores); classification
   research benchmark extensions.
2. 1.17.0 (directives 5–13): network relationship-period playback and filters; transparency dashboard; citation
   formats (APA, MLA, Chicago, BibTeX); primary-source library from legislative records; UK Parliament bills adapter if
   its official API is reachable from runners; institution timelines.
3. 1.18.0 (directive 13–14): Explore / Monitor / Research navigation; mobile bottom navigation; French interface;
   font size and data-saving settings.
4. 2 Jan 2027: interim review of model C; from 16 Jan 2027: production recommendation possible (not automatic).
5. ~18 Jan 2027: first 30-day comparisons; public announcement recommended after that (release candidate 2.0.0-rc.1).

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
