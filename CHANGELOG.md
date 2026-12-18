# Changelog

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
