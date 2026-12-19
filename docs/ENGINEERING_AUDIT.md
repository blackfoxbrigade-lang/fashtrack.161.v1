# Engineering audit

Started 19 December 2026 against commit `ff6113e` (release 1.0.0), the state described in the technical brief
(`docs/WWAM_Technical_Brief.pdf`). Figures below were measured, not estimated; where something could not be measured
it says so.

## Baseline (before any v1.1 change)

| Item | Result |
|---|---|
| Commit | `ff6113e` on `main`; state on the single-commit `data` branch, hourly runs succeeding (last 15:02 UTC, 19 Dec) |
| Version | 1.0.0 (`pyproject.toml`) |
| Runtime dependencies | Python 3.12 standard library + Pillow, websockets; optional torch 2.16 / transformers 5.x for the AI pass; front end: globe.gl 2.46.2, d3 3.5.17, datamaps 0.5.9 from jsDelivr; Google Fonts |
| Unit tests | 35 run, 35 pass (`python -m unittest discover -s tests`) |
| Lint | `ruff check .`: clean |
| Offline browser tests | 73 checks, all pass (`tests/e2e/run.js`, with stubbed libraries) |
| Rule-only evaluation, `headlines_real_blind2.txt` | n=150, relevance precision 0.50, recall 0.053 (headline only, no country resolution). This set was inspected while tuning and is now treated as consumed, not as an untouched holdout. |
| End-to-end (country-resolved) blind figures from the brief | P 0.44, R 0.37, F1 0.40: reference figures from 18 Dec, not reproduced in this audit (they need the production run's GDELT country fields) |
| Live performance (brief, 19 Dec 03:30 UTC) | data ready 546 ms, load 3,081 ms, 3.2 MB transferred (imagery 2.7 MB, libraries 474 KB, data 59 KB) |
| Sources | 121 RSS feeds (81 local), GDELT GKG files, Bluesky sample, V-Dem via OWID |

## Defects found and verified

| # | Defect | How it was verified | Status |
|---|---|---|---|
| D1 | **The whole app stopped if the 3D globe failed to start.** `const g = Globe()(...)` ran at the top level of `app.js`; any WebGL failure threw, nothing after it ran, and the page stayed on "Loading data" with `ReferenceError: Cannot access 'g' before initialization`. Affects browsers without WebGL, disabled hardware acceleration and some locked-down devices. | Reproduced in Chromium with a globe that throws: status bar stuck, 0 ranking rows, both errors in the console. Missed before because the browser tests always used a globe stub that never fails. | Fixed in 1.1 |
| D2 | **Trend labels overstated the period.** `trend()` produced 12 weekly points spanning 77 days, filled days before the first observation with the first score, and the UI said "+X in 12 weeks" once 14 days of history existed. | Read `pipeline/scoring.py` and `web/app.js`; unit tests reproduce each case. | Fixed in 1.1 |
| D3 | **Service worker deleted other apps' caches.** On activation it deleted every cache on the origin not named `wwam-v8`; all GitHub Pages projects of an account share one origin. | Read `web/sw.js`. | Fixed in 1.1 |
| D4 | **Service worker stored error responses**, so one failed download could replace good offline data. | Read `web/sw.js`; browser test now proves a 500 does not overwrite stored data. | Fixed in 1.1 |
| D5 | **The installed app could not open offline.** Navigation to the bare directory URL (the manifest's `start_url`) was not handled by the worker. | Read `web/sw.js` and `manifest.webmanifest`; browser test now restarts offline. | Fixed in 1.1 |
| D6 | **Mixed generations possible.** Nine data files were fetched independently and could come from different runs (CDN edges keep files up to 10 minutes). | Plausible from the design; not observed in the wild. | Fixed in 1.1 (release manifest + checksums) |
| D7 | **Third-party requests on every visit** (jsDelivr, Google Fonts), which also exposes visitors' IP addresses to those hosts. | CSP and `index.html`. | Fixed in 1.1 (self-hosted) |
| D8 | **Score changes could reflect method changes.** History stored only `[date, score]`. | Read `update_history`. | Fixed in 1.1 (methodology fingerprint) |
| D9 | **Corrections: no public log**, private channel shown as "not configured" without explanation. | `web/app.js`, `docs/EDITORIAL_POLICY.md`. | Fixed in 1.1 |
| D10 | **Coverage bias.** US: 49 of 81 local feeds, 89 of 271 stories, +14.9 adjustment. | Brief and live data. | Measured in 1.1 (`data/coverage.json`); models under test, see COVERAGE_BIAS.md |
| D11 | **AI pass throughput.** 96 of 500 candidates judged in 240 s, none kept at 0.99. | Production log (run for `3df7386`). | See MODEL_COMPARISON.md |

## Working functionality preserved

Hourly ingestion, publish gate, state branch, all URLs and routes (`#/c/ISO3`, `#/p/...`, `#/e/...`, `#/rankings`,
`#/news`, `#/data`, `#/method`), CSV/JSON/Atom outputs and their existing fields (one documented semantic change:
`delta` is now the 84-day change and `null` until it exists), search, rankings, news, profiles, label page.
