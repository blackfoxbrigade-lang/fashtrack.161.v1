# Changelog

## 1.1.0 — 19 Dec 2026

Reliability repairs after external review (ChatGPT, 19 Dec), plus the first pieces of the scientific-validity work.
Details and evidence: `docs/ENGINEERING_AUDIT.md`.

**Start-up never depends on the globe.** Data, routing, panels, rankings, news, search and downloads start first. The
map is drawn by whichever renderer works: the 3D globe (only if WebGL works and the library loads within 20 s), a new
dependency-free 2D SVG map, or an accessible table. Lost WebGL contexts switch to 2D. The choice is remembered.
Lightweight mode (no satellite imagery), reduced-motion support, zoom, reset and full-screen buttons, keyboard pan and zoom.

**Honest trends.** 13 weekly samples over 12 weeks with real dates and `null` gaps (never back-filled). Changes over 7,
30, 84 and 365 days only when the history covers them, and never across a methodology change (each daily observation
now carries a methodology fingerprint). `delta` is now the 84-day change and `null` until it exists.

**Atomic data releases.** `data/release.json` lists every file's SHA-256, versions and collection window. The page
verifies each file, refetches mismatches for the current release and never replaces a complete release with a partial
one. Status bar: Live, Delayed, Stale, Updating, Offline, Incomplete, source degradation, with Retry.

**Offline mode rebuilt.** Namespaced caches that never touch other apps on the same origin, no caching of error
responses, offline start from the installed app, bounded cache sizes, and a "Delete offline copy" button.

**Score explanations.** Every country has a machine-readable `explain` breakdown and an Explain tab: baseline source,
per-indicator baseline, events, event points, corroboration, recency settings, limitations and why the score changed
since the previous day (new events, ageing events, baseline or methodology changes).

**Daily archive.** One compact snapshot per day (`data/archive/YYYY-MM.json`), never back-filled or recalculated.

**Corrections.** Public corrections page and log (`data/corrections.json`), with a configurable private channel that is
only shown once configured.

**Privacy and speed.** No third-party requests except NASA imagery tiles: globe.gl, fonts and borders are self-hosted and
d3/datamaps are gone. CSP is now `script-src 'self'`.

**Coverage measurement.** `data/coverage.json`: per country, headlines collected (before relevance is decided),
outlets, single-outlet share, concentration, domestic-outlet share, relevant stories and a coverage-confidence label.
Six candidate normalisation models with deterministic simulations (`docs/COVERAGE_BIAS.md`); the source-balanced
model C runs in shadow mode (`data/experimental.json`, Explain tab). Production scoring unchanged except below.

**Syndication is not corroboration (methodology 1.2).** A near-identical copy of a headline already in a story cluster
counts as a syndicated copy, not as another independent outlet. Events now publish `n_articles` and `n_syndicated`
beside `n_src` (independent outlets).

**AI pass.** Result cache keyed by normalised headline, model, hypotheses, precision and input length; candidates not
reached in the time budget carry over to the next run instead of being dropped; candidates are interleaved by
country and outlet so the budget is not spent on one country; optional INT8 quantization; per-run metrics in
`meta.json` (considered, evaluated, cache hits, accepted, carried over, throughput). Benchmark workflow `bench-nli`.

**Tests.** 57 unit tests (22 new for trends, releases and the archive), 77 offline browser checks, and a new resilience
suite of 45 checks: WebGL missing, globe exception, lost context, missing library, failed imagery, slow data, missing
optional files, mixed generations, corrupted data, offline restart, cache ownership and low memory.

## 1.0.0 — 18 Dec 2026

First public release: live at https://blackfoxbrigade-lang.github.io/fashtrack.161.v1/

**Ingestion.** 121 RSS feeds (81 local or regional, each with a default geography). GDELT GKG 15-minute files are
processed once each, using GDELT themes and article locations. Bluesky aggregate counts. Optional ACLED. All sources run
concurrently. Conditional GET (ETag / Last-Modified) cache. Retries with jittered exponential backoff that honour
`Retry-After`, with no retries on other 4xx. Canonical URLs and cross-feed de-duplication. Feed quarantine with
exponential back-off, reported on the Data page.

**Classification.** Per-category proximity rules with filters for hazards, inter-state war, crime and nationality.
An add-only local zero-shot model (DeBERTa-v3-base, CPU, at most 500 headlines and 4 minutes per run). Blind evaluation
on real headlines (`docs/EVALUATION.md`), a labelling page, and learned-combiner tooling.

**Geography.** GeoNames gazetteer (36,790 places). Natural Earth state and province boundaries reconciled to GeoNames.
Places resolved from the headline, then the outlet's home, then the article's dateline.

**Scoring.** V-Dem baseline plus a bounded event adjustment (at most 25 points per indicator, with diminishing returns).
Local pressure for provinces and cities. Minimum-evidence rules. Weekly trends.

**Front end.** 3D globe with world, country, state/province and city levels, lazy-loaded boundaries and cities, NASA
GIBS tiles when zoomed in, and live day and night. Shareable routes. Rankings, news, open data and the method page.
Reviewed profiles. Pages refresh in place every 2 minutes. PWA. CSP, SRI, and data fetched in parallel with the libraries.

**Operations.** Hourly heartbeat, publish gate, post-deploy browser check with screenshots, CI with lint, unit tests,
classifier gates and browser tests, and a runbook.
