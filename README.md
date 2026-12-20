# World Wide Authoritarianism Monitor

[![ci](https://github.com/blackfoxbrigade-lang/fashtrack.161.v1/actions/workflows/ci.yml/badge.svg)](https://github.com/blackfoxbrigade-lang/fashtrack.161.v1/actions/workflows/ci.yml)
[![update](https://github.com/blackfoxbrigade-lang/fashtrack.161.v1/actions/workflows/update.yml/badge.svg)](https://github.com/blackfoxbrigade-lang/fashtrack.161.v1/actions/workflows/update.yml)
[![live-check](https://github.com/blackfoxbrigade-lang/fashtrack.161.v1/actions/workflows/live-check.yml/badge.svg)](https://github.com/blackfoxbrigade-lang/fashtrack.161.v1/actions/workflows/live-check.yml)
![code: MIT](https://img.shields.io/badge/code-MIT-blue) ![data: CC BY-SA 4.0](https://img.shields.io/badge/data-CC%20BY--SA%204.0-blue)

**Live: https://blackfoxbrigade-lang.github.io/fashtrack.161.v1/**

An open, automated monitor of threats to democratic governance (political violence, press freedom, courts and the
rule of law, elections, and minority rights), from countries down to states, provinces and cities. Every hour it reads
121 news feeds and GDELT's global news graph, classifies and places each story, scores countries against an expert
baseline, and republishes a 3D globe, rankings, a news page, open data and Atom feeds. Every story links to its
original publisher. It runs entirely on free infrastructure: GitHub Actions and GitHub Pages, with no server or database.

| Globe | State level | City level |
|---|---|---|
| ![globe](docs/img/globe.jpg) | ![states](docs/img/states.jpg) | ![city](docs/img/city.jpg) |

*Screenshots are taken automatically after each deploy by `live-check`, in Chromium with the real 3D libraries.*

**What changed in 1.1:** see [CHANGELOG.md](CHANGELOG.md), the [engineering audit](docs/ENGINEERING_AUDIT.md),
[validation report](docs/VALIDATION_REPORT.md), [coverage-bias analysis](docs/COVERAGE_BIAS.md) and
[roadmap](docs/OPTIMIZATION_ROADMAP.md).

**Reviewing this project?** Start with the [technical analysis and optimization brief (PDF, 15 pages)](docs/WWAM_Technical_Brief.pdf):
what it does today, measured accuracy and performance, known weaknesses, a prioritized roadmap and specific questions for reviewers. It describes release 1.0.0 (18–19 Dec 2026); see CHANGELOG.md for 1.1. Its "real headline" test sets were labelled by an AI model (Claude), not by people.

## What it does

- **Countries:** a 0–100 risk score per country and per indicator: V-Dem expert baseline plus a bounded adjustment
  from recent, corroborated events ([methodology](docs/METHODOLOGY.md)). 177 countries, 12-week trends, things to watch.
- **States, provinces, cities:** zoom in and the map loads that country's state/province boundaries, then every city of
  15,000+ people with sharp NASA satellite tiles. Places with reports get a *local pressure* score; every place can be opened.
- **Local news:** 101 state, provincial and city outlets in English (US statehouse newsrooms in 49 states, CBC's regional
  desks, BBC nations, The Hindu's state and city pages…), 52 national and international English sources, 31 feeds in nine
  other languages (scored only once a language qualifies, see [languages](docs/LANGUAGES.md)) and GDELT.
- **News, rankings, profiles:** filterable daily news, sortable rankings (countries, places, reviewed profiles), and
  human-reviewed profiles of groups and public figures with sources, right of reply and an activity index (not a verdict).
- **Open data:** JSON, CSV, a global Atom feed and one per country ([API](docs/API.md)).
- **Live:** hourly updates; open pages refresh in place within two minutes. Installable as a phone app (PWA).
- **Measurable accuracy:** labelled real-headline test sets, blind evaluation and automated quality audits ([evaluation](docs/EVALUATION.md)).

## How it works

```mermaid
flowchart LR
  S["184 RSS feeds · GDELT GKG<br/>Bluesky counts · ACLED (opt.)<br/>V-Dem baseline"] --> I["Ingest<br/>parallel, conditional GET,<br/>dedupe, quarantine"]
  I --> C["Classify<br/>rules + local AI model"] --> G["Place<br/>headline · outlet · dateline"]
  G --> M["Cluster<br/>near-duplicates"] --> SC["Score<br/>countries · places"] --> Q{"Publish<br/>gate"} --> W["Static site<br/>GitHub Pages"]
```

Details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). In short:

- **Ingestion** (`pipeline/sources.py`, `pipeline/util.py`): all sources fetched concurrently. RSS uses ETag and
  Last-Modified, so unchanged feeds cost a single 304 response. Backoff with jitter honours `Retry-After`. URLs are
  canonicalised and de-duplicated across feeds. A feed that fails 3 runs in a row is paused with exponential back-off and
  shown on the Data page. GDELT 15-minute files are processed once each, using GDELT's own themes and article locations.
- **Classification** (`pipeline/classify.py`, `pipeline/nli.py`): per-category proximity rules, with filters for natural
  hazards, inter-state war, ordinary crime and nationality adjectives. Rule-missed headlines with political vocabulary
  or GDELT signal themes go to a free local zero-shot model (DeBERTa-v3-base on CPU). It can only *add* a story, and only
  at ≥ 99% confidence, within a time budget.
- **Geography** (`pipeline/geo.py`): GeoNames gazetteer (36,790 places) and Natural Earth boundaries reconciled to
  GeoNames provinces (`build-geo` workflow). Place resolution tries the headline, then the outlet's home, then the
  article's dateline.
- **Scoring** (`pipeline/scoring.py`): `indicator = min(100, baseline + 25 × (1 − e^(−weighted events / 5)))`. Events
  are weighted by severity, number of outlets and recency (10-day half-life), with diminishing returns per extra event.
  Ideology labels are descriptive and never change a score.
- **Reliability:** a publish gate keeps the last good site live if a build looks wrong. An hourly heartbeat covers
  GitHub's unreliable cron. A post-deploy browser check zooms the real globe, measures performance and fails on any
  console, CSP or integrity error.

## Accuracy, honestly

On **real headlines labelled before scoring** (by an AI model, not by people), precision is about 0.4–0.7 and recall about 0.4–0.6, depending on the
sample. The samples are small: 8 and 19 relevant headlines. Synthetic test sets score far higher and are only used as
regression gates. The full tables, what was tried (larger models, a learned combiner) and why the deployed
configuration was chosen are in [docs/EVALUATION.md](docs/EVALUATION.md). The quickest way to improve accuracy is more
independent signals; see docs/EVALUATION.md for the automated audits.

## Run it

```bash
git clone https://github.com/blackfoxbrigade-lang/fashtrack.161.v1 && cd fashtrack.161.v1
python -m venv .venv && . .venv/bin/activate          # Windows: py -m venv .venv; .venv\Scripts\Activate.ps1
pip install -r requirements.txt                         # optional AI pass: pip install -r requirements-ml.txt

python -m unittest discover -s tests                    # 35 tests, offline
python scripts/make_fixture_site.py fixture-site && python -m http.server -d fixture-site 8000   # front end, test data

python -m pipeline.run --state state --out dist/data    # real build (internet), then:
python scripts/healthcheck.py dist/data && python scripts/build_site.py dist && python -m http.server -d dist 8000
```

Step-by-step launch, testing and troubleshooting: [docs/RUNBOOK.md](docs/RUNBOOK.md).

**Deploy your own copy:** fork, then Settings → Pages → Source: GitHub Actions, then Actions → update-and-deploy → Run
workflow. Optional secrets: `ACLED_EMAIL` and `ACLED_PASSWORD` (event data), `ANTHROPIC_API_KEY` with the variable
`WWAM_LLM=1` (paid Claude second pass, off by default).

## Repository map

| Path | Contents |
|---|---|
| `pipeline/` | Ingestion, classification, AI pass, geography, clustering, scoring, exports (Python, standard library + optional ML) |
| `web/` | Static front end: `app.js` (2D/table renderers, panels, routing, rankings, news), `modules/evidence.js` (event pages, briefing, citations), `modules/globe3d.js` and `modules/views.js` (3D globe; data, corrections, compare, legislation and review pages; loaded on first use), service worker, self-hosted `vendor/` and `fonts/`, `geo/` boundaries and place lists |
| `config/` | Sources (`config.json`), reviewed profiles (`entities.json`), relevance-model tooling output |
| `geo/` | GeoNames gazetteer used by the pipeline (built by `build-geo`) |
| `scripts/` | Evaluation, training, geography builds, healthcheck, site build, diagnostics |
| `tests/` | Unit and integration tests, labelled headline sets, browser tests (`tests/e2e/`) |
| `docs/` | Architecture, API, methodology, evaluation, editorial policy, privacy, data sources, runbook |

## Principles

- Scores come from observable actions, applied the same way to every government and movement.
- Headlines and links only: every story links to the original publisher. ACLED data is never republished.
- Social data is aggregate counts only. No posts or accounts are stored.
- No private individuals and no personal identifiers anywhere. Profiles cover public roles only, with sources and human
  review ([editorial policy](docs/EDITORIAL_POLICY.md), [privacy](docs/PRIVACY.md)).
- Scores are prompts for investigation, not verdicts, and the site says so.

## Known limits

- English-language sources dominate, so countries with little English coverage are undercounted.
- Classification misses many relevant headlines and keeps some irrelevant ones (see above). Categories overlap.
- Local pressure has no expert baseline and reflects local media coverage as well as events.
- Some countries' provinces are merged into larger regions where GeoNames and Natural Earth disagree (e.g. Kenya).
- Imagery is a daily mosaic, hours behind real time. CDN libraries and Google Fonts are third-party requests.
- Legal review is advised before publishing any person profile.

## Contributing, security, licence

[CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md) · [CHANGELOG.md](CHANGELOG.md). Code: MIT. Data:
CC BY-SA 4.0. Sources and credits: V-Dem (via Our World in Data), GDELT, ACLED (optional), GeoNames (CC BY 4.0), Natural
Earth (public domain), UN M49 regions (via lukes/ISO-3166-Countries-with-Regional-Codes, CC BY-SA 4.0), NASA EOSDIS GIBS, Bluesky Jetstream, and the zero-shot model `MoritzLaurer/deberta-v3-base-zeroshot-v2.0`
(MIT). Libraries: globe.gl, three.js, d3 and datamaps. Details: [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md).
