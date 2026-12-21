# Validation and release qualification report: WWAM 1.1.0 to 1.18.0

**1.18.0 (21 Dec 2026):** 199 unit tests (office-holders: parsing, ambiguity, leadership change, daily refresh and
failure; assembly bans; municipal agendas including the stop on "too many requests"; feed language check; shutdown
scenario), 148 offline browser checks (French interface, documents, network image download added), 49 resilience
checks and 19 accessibility views pass; clean-environment tests pass. Classifier: identical results on every
evaluation set before and after the new rules (real blind2 n=150, real holdout n=100, real tuning n=77, synthetic
holdout n=70, synthetic tuning n=131), so the assembly rules added no false positives there. Live: Wikidata returned
385 office-holders in 194 countries and 7 of 9 configured offices (an office label shared by several countries is
now tied to its country; one that matched the wrong country's minister is no longer used). The municipal pilot read
18 agendas; Kitchener answered "too many requests" to the first, faster run, after which the adapter was slowed and
now stops at the first refusal. Status: PASS WITH LIMITATIONS.

**1.17.0 (21 Dec 2026):** 172 unit tests (UK Parliament adapter added), 142 offline browser checks (transparency
page, network as-of year and interrupted periods, sensitivity), 49 resilience checks and 18 accessibility views
(transparency and sensitivity added) pass; the Chromium engine smoke test passes locally, Firefox and WebKit run in
CI. The UK Bills API answered from GitHub's runners (diagnose probe, 21 Dec 2026; robots.txt allows it). Status: PASS
WITH LIMITATIONS.

**1.16.0 (21 Dec 2026):** 171 unit tests (sensitivity: default reproduces official scores, options only remove
reports, browser port equals the Python reference; language controls complete and incomplete; lifecycle precedence;
matching benchmark), 139 offline browser checks, 49 resilience checks, 16 accessibility views pass. On live data the
browser recalculation reproduces all 177 published scores, and agrees with the Python reference on 1,416 of 1,416
country-condition pairs. Greedy and optimal cross-language matching agree on the live data (5 of 5). Status: PASS
WITH LIMITATIONS (language controls incomplete until enough history exists, by design).

**1.15.1 (21 Dec 2026):** 165 unit tests (25 new: manifest, health, release qualification, organisation evidence,
relationship periods), 137 offline browser checks, 49 resilience checks and 16 accessibility views pass; security
checks, schemas and the documentation check pass. Classifier: no change on any evaluation set (real blind2 n=150,
real holdout n=100, real tuning n=77, synthetic holdout n=70, synthetic tuning n=131; same figures before and after).
Measured on live stored events (1,134): 201 duplicate reports merged, 27 re-attributed from a nationality to the acting
government, 10 dropped under the tightened rules. FARA, current file: 647 firms published, 258 registrations held, 71
relationships with a previously hidden gap. Status: PASS WITH LIMITATIONS (health thresholds experimental; manual
accessibility checks still outstanding).

**1.15.0 (21 Dec 2026):** 140 unit tests, 137 offline browser checks (3D network: positions on every node, keyboard
turning and zooming, selecting a node in 3D, the flat drawing on request), 49 resilience checks and 16 accessibility
views pass with no serious or critical violations; security checks and `pip-audit` pass. Measured on the live network
data: the layout takes 0.6 s cold and 0.1 s warm (median movement 0.9 units on a radius of 100 when restarted), and
the overview draws in about 3 ms a frame (253 nodes, 379 connections). Bloc memberships: 537 rows merged into 459
spells (NATO 32 members). Status: PASS WITH LIMITATIONS.

**1.14.0 (20 Dec 2026):** 137 unit tests, 133 offline browser checks, 49 resilience checks and 16 accessibility views
(network map added) pass with no serious or critical violations; security checks and `pip-audit` pass. Live: the
network map read 23 blocs (537 memberships with dates) from Wikidata and 799 firms (1,419 firm-government links since
2010) from the FARA bulk data; the AI pass runs on ONNX Runtime float32 (measured: identical decisions, 1.32x
throughput; INT8 rejected again, recall 0); 21 new feeds bring the total to 205. Status: PASS WITH LIMITATIONS.

**1.13.0 (20 Dec 2026):** 132 unit tests, 128 offline browser checks, 49 resilience checks (including one that
reproduces the old service-worker bug, where opening a data file replaced the offline page) and 15 accessibility views
pass with no serious or critical violations; security checks and `pip-audit` pass. A first visit on a desktop no longer
downloads the 4K satellite image (about 2.1 MB) unless the visitor zooms in, and WebP versions cut the remaining
imagery by about a quarter; the live check now enforces a 1.8 MB first-visit budget. Status: PASS WITH LIMITATIONS.

**1.12.0 (20 Dec 2026):** 127 unit tests, 124 offline browser checks, 48 resilience checks (module download failures
added) and 15 accessibility views pass with no serious or critical violations; static security checks and `pip-audit`
pass (no known vulnerabilities in production dependencies); docs consistency and schema validation (9 schemas) pass;
the daily restoration drill rebuilt the site offline from a backup. New measurements: start-up JavaScript 118 KB to
88 KB (40 KB to 29 KB compressed); rank correlation with Freedom House 0.944 (overall), 0.956 (baseline), 0.09 (event
adjustment), 170 countries. Status: PASS WITH LIMITATIONS.

**1.3.0 (19 Dec 2026, 23:45 UTC):** 90 unit tests, 95 offline browser checks, 45 resilience checks and 15 accessibility
views (briefing and event pages added) pass with no serious or critical violations; geography gate passes; docs
consistency check passes; CI and deployment succeeded. New measurements: on live data the event-level corroboration
counts 2 of 6 French and 0 of 6 Russian stories as corroborated (the old rule would have counted all 6 Russian ones),
accidental rate 0 %; 60 of 494 live events carry wholly or partly pre-1.2 outlet counts; event archive about 1.9 MB a month.
Language gate calibration and model scenarios: LANGUAGES.md and COVERAGE_BIAS.md. Status: PASS WITH LIMITATIONS.

**1.2.0 (19 Dec 2026, 18:15 UTC):** 81 unit tests, 81 offline browser checks, 45 resilience checks and 13 accessibility
views pass; geography gate passes (wrong answers 0–4 % by template); production run: English AI pass 62 headlines in
17 s (float32, 2 threads, 47 cache hits), multilingual pass 46 headlines in 20 s (7 kept, not scored until the gate
opens), legislation 42 tracked bills; live check in real Chromium: all passed, page load 0.5 s on that runner, no
third-party requests. Status: PASS WITH LIMITATIONS.

Live check after the final deploy (manual dispatch, 17:10 UTC): all checks passed in real Chromium with WebGL.

Date: 19 December 2026. Deployed to production (owner-approved continuous deployment). Every figure below was produced
by a test or measurement that can be re-run; nothing is estimated unless it says so.

## Overall status: PASS WITH LIMITATIONS

The reliability repairs pass. Scientific validity remains limited by small, AI-labelled evaluation sets and a short
history; see KNOWN_LIMITATIONS.md. 1.1.0 is not V2.0.0.

## Test results (local run on the fixture site, and in CI on every push)

| Suite | Result |
|---|---|
| Unit and integration tests (`python -m unittest discover -s tests`) | 71 run, 71 passed, 0 skipped (the geography test skips only when the full gazetteer is absent; it is present) |
| Lint (`ruff check .`) | clean |
| Offline browser checks (`tests/e2e/run.js`) | 78 passed, 0 failed |
| Resilience suite (`tests/e2e/resilience.js`) | 45 passed, 0 failed: WebGL available and unavailable, globe exception, lost context, missing library, failed imagery, view persistence, low memory, reduced motion, missing optional files, slow and very slow data, mixed generation, corrupted data, offline restart, cache ownership, error responses not cached, offline copy deletion |
| Accessibility (`tests/e2e/a11y.js`, axe-core WCAG 2.2 A/AA) | 11 views and modes, no violations; manual checks open (ACCESSIBILITY.md) |
| Classifier regression gates (synthetic sets) | unchanged: tuning 1.00, holdout recall 0.73 at precision 1.00 |
| Geography regression cases | 22 of 22 |
| Live check on the deployed site (real Chromium, real WebGL, after deploy) | all passed: 3D, zoom to state and city, 2D, table, no page errors, no third-party requests |
| Source registry consistency (`build_source_registry.py --check`) | in CI |

Skipped or not executed: cross-browser tests (Firefox, Safari: not executed); sentence-embedding, SetFit and ONNX
benchmarks (not executed); manual screen-reader testing (requires a person).

## Before and after (live site, real Chromium on a GitHub runner)

| Measure | 1.0.0 (brief, 19 Dec 03:30) | 1.1.0 (19 Dec 16:51) |
|---|---|---|
| Data ready | 546 ms | 354 to 593 ms (three runs) |
| Page load event | 3,081 ms | 1,712 to 3,305 ms (three runs) |
| Libraries | 474 KB from jsDelivr | 519 KB self-hosted (3D view only; not downloaded in 2D or table mode) |
| Fonts | Google Fonts | 53 KB self-hosted |
| Third-party hosts contacted | jsDelivr, Google Fonts, NASA | NASA imagery tiles only (none on first load) |
| Works without WebGL | no (blank page) | yes (2D map or table) |
| Data | 59 KB | 112 KB (adds score explanations, coverage, corrections) |

Runner-to-runner variation is large; these are single measurements, not averages.

## Methodological checks

| Check | Result | Status |
|---|---|---|
| Trend windows | 7/30/84/365-day changes only when history covers them; methodology changes block comparison | PASS |
| Coverage bias | Measured per country from 19 Dec; simulations favour model C; production unchanged except syndication | INSUFFICIENT EVIDENCE for a model switch |
| Syndication | Near-identical copies no longer counted as independent outlets (methodology 1.2) | PASS |
| Classifier accuracy (real headlines, AI-assigned labels) | Precision 0.44 to 0.67, recall 0.37 to 0.57, wide intervals | INSUFFICIENT EVIDENCE |
| AI pass | float32 fixes the throughput swings; INT8 rejected (recall 0) | PASS WITH LIMITATIONS |
| Geographic accuracy on real headlines | not measured | INSUFFICIENT EVIDENCE |
| External agreement (Freedom House 2025 scores, 20 Dec 2026, 170 countries) | Rank correlation of the overall score 0.944 (95% about 0.92 to 0.96; as published in `data/validation_external.json`); structural baseline 0.956; recent event adjustment 0.09 (about −0.07 to 0.25). Agreement comes mostly from the V-Dem baseline; the event adjustment is close to independent of yearly expert scores, as designed. Largest rank differences: India and the United States (WWAM higher risk), Central African Republic, Gambia and Somalia (WWAM lower risk) | PASS (validity check, never an input) |
| Restricted data | ACLED never republished; headlines and links only; social data aggregate | PASS |
| Profiles of people | none published; human review still required | HUMAN REVIEW REQUIRED (for any future profile) |

## Operating cost

$0. GitHub Actions minutes are free for public repositories; the benchmark and diagnose workflows run only when their
files change. No new service, account or API key.

## Compatibility

All URLs and routes kept. Data files keep their fields; additions are documented in API.md. One semantic change:
`countries.json` `delta` is now the 84-day change and `null` until it exists (it was the change since the first
observation). `trend` now has 13 entries that can be `null`.

## Production readiness

Ready for continued public operation as a monitoring and research aid with its stated limits. Not ready to be cited as
a validated index of authoritarianism: that needs the evidence listed in OPTIMIZATION_ROADMAP.md (R1, R3, R4, R5).
