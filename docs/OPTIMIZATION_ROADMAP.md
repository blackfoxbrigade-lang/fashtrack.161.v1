# Optimization roadmap

Ordered by expected impact on reliability and evidence quality. Status values: PASS, PASS WITH LIMITATIONS,
ENGINEERING REVIEW REQUIRED, HUMAN REVIEW REQUIRED, INSUFFICIENT EVIDENCE, BLOCKED. Updated 19 Dec 2026 (release 1.1.0).

## Done in 1.1 (see CHANGELOG.md)

| Item | Status |
|---|---|
| App starts without the globe; 2D and table renderers; WebGL loss handling | PASS (45 resilience checks) |
| Honest trend windows with methodology fingerprints | PASS (13 unit tests) |
| Atomic, checksum-verified releases | PASS |
| Service worker: namespaced caches, no error caching, offline start | PASS |
| Corrections page and log; private channel only when configured | PASS WITH LIMITATIONS (no private channel configured) |
| Score explanations and change reasons | PASS |
| Daily archive | PASS (history accumulates from 19 Dec 2026) |
| Coverage measurement | PASS (30-day window full on 18 Jan 2027) |
| Coverage-bias models A–F with simulations | INSUFFICIENT EVIDENCE for a production change; C in shadow mode |
| Syndicated copies not counted as corroboration (methodology 1.2) | PASS |
| AI pass: cache, carry-over, fair order, float32 loading, INT8 option, metrics | PASS WITH LIMITATIONS (INT8 not enabled until its accuracy effect is measured) |
| Geography: province names, qualified places, Georgia, organisations | PASS on 22 regression cases; real-world accuracy INSUFFICIENT EVIDENCE |
| 32 verified regional feeds; source registry with live health | PASS |
| Compare view, news filters, WCAG contrast fixes, automated axe checks | PASS WITH LIMITATIONS (manual accessibility checks open) |
| Self-hosted libraries and fonts; no third-party requests | PASS |
| Actions pinned to commits; timeouts and concurrency on every workflow | PASS |

## Done in 1.2

| Item | Status |
|---|---|
| One-click owner approval of organisation profiles (people still by pull request) | PASS (approval safeguards tested) |
| Automated geography measurement: GDELT agreement each run, generated-headline stress test as CI gate | PASS WITH LIMITATIONS (proxy, not ground truth) |
| Legislative monitor pilot: Canada federal, LEGISinfo, stage-aware, descriptive | PASS |
| Non-English collection and classification (fr, es, pt, de, ar) with an automated scoring gate | PASS WITH LIMITATIONS (no language scored yet) |
| Expanded descriptive indicators and recovery signals; recovery not counted as deterioration (methodology 1.3) | PASS WITH LIMITATIONS (pattern accuracy unmeasured) |

## Next, in priority order

| # | Item | Why | Depends on |
|---|---|---|---|
| R1 | Decide on model C after 14 days of shadow comparison (from 2 Jan 2027) | Largest known bias: duplicated and syndicated coverage | Live coverage and experimental data |
| R2 | Enable INT8 if `bench-nli` shows decision agreement ≥ 0.99 and no loss on labelled sets | 1.5–3x more candidates judged per run | Benchmark results |
| R3 | Deterioration/recovery signal from model D as a separate, labelled indicator | Distinguish sudden change from level | 28 days of history (mid-January 2027) |
| R4 | ~~External comparison~~ Freedom House done in 1.12.0 (weekly, statistics only). RSF still open: the Our World in Data copy ends in 2021, before RSF's 2022 method change | Validity check that does not reuse V-Dem | RSF data with clear reuse terms |
| R5 | More languages (Russian, Turkish, Persian, Chinese, Hindi) through the same gate; GDELT translingual GKG for coverage counts | English dominance | Verified feeds; the gate opening for the first five languages |
| R6 | Legislative monitor: Ontario and other provinces, coming-into-force dates, more countries | Directive v1.7 | Machine-readable sources per legislature |
| R7 | Boundary dataset versioning; Kenya counties | Out-of-date provinces | New admin-1 source with a compatible licence |
| R8 | ~~History page with timeline slider~~ Done in 1.12.0 as map playback over archived days; becomes more useful as days accumulate | Research use | — |
| R9 | Map overlays for the descriptive indicators and recovery; any weighting only after sensitivity tests | Directive v1.6 / v1.8 | Enough tagged history |
| R10 | Alternative to the idle heartbeat runner (keep it until a replacement proves as reliable) | Runner use | Measured cron reliability |
| R11 | Manual accessibility pass (screen readers, 320 px reflow) | WCAG AA claims | A person with assistive technology |
| R12 | Social sampling over rotating intervals | One 90-second sample per hour is not representative | Lowest priority; never used in scores |

## Explicitly not planned

* Human labelling workflows (owner decision, 19 Dec 2026).
* Automatic profiles of individuals or automated allegations: excluded by the project constraints. Organisation and
  public-figure profiles remain human-reviewed only, so without a reviewer none are added.
* Paid APIs or servers.
