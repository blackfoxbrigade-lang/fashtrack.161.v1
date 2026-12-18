# World Wide Authoritarianism Monitor

A free-to-host site that tracks observable threats to democratic governance worldwide: a 3D globe over NASA satellite imagery with country scores, province and city "local pressure", reviewed group and public-figure profiles, rankings, open data and a daily news page. A scheduled pipeline collects news and event data, scores everything, and republishes the site automatically. It installs as a phone app (PWA).

**Cost: $0.** GitHub Pages for hosting, GitHub Actions for scheduling, free data sources.

> **Status: live.** https://blackfoxbrigade-lang.github.io/fashtrack.161.v1/ updates **every hour**, and open pages pick up new runs in place within 2 minutes (no reload). After each deploy, `live-check` loads the real site in Chromium (real globe.gl, software WebGL) and pushes screenshots to the `screenshots` branch. Data sources live since Dec 2026: 121 RSS feeds (each verified from GitHub's runners), including 81 local and regional outlets that carry a default state/province/city, GDELT knowledge-graph files, Bluesky (aggregate counts), V-Dem 2025 baseline (177 countries), NASA NOAA-21 VIIRS imagery.

## How it works

```
GitHub Actions (hourly)
  tests + entity validation
  collect   RSS, GDELT, optional ACLED, optional Bluesky stream (aggregate counts only)
  classify  rule-based tagging into 5 indicators, hazard/war filters, optional Claude second pass
  place     match headlines to provinces/cities (GeoNames gazetteer)
  merge     cluster near-duplicate headlines, count distinct outlets
  score     countries (V-Dem baseline + bounded event adjustment) and places (local pressure)
  link      attach recent reports to human-reviewed profiles
  gate      healthcheck refuses to publish a broken run
  imagery   NASA VIIRS daily mosaic
  deploy    static site + data/*.json + CSV + Atom feed
state lives on a single-commit `data` branch, so the repo never grows
```

Front end: `web/` (vanilla JS, globe.gl). Routes are shareable hash URLs: `#/c/TUR`, `#/p/<place>`, `#/e/<profile>`, `#/rankings`, `#/news`, `#/data`, `#/method`.

## Deploy (about 10 minutes)

1. Create a GitHub repository and push this folder to `main`.
2. **Settings > Pages > Source: GitHub Actions.**
3. **Actions > update-and-deploy > Run workflow.**
4. Open **Data > Pipeline status** on the site. Fix or remove failing feeds in `config/config.json`.
5. Work through `docs/LAUNCH_CHECKLIST.md` before announcing it publicly.

Optional secrets: `ACLED_EMAIL` + `ACLED_PASSWORD` (political-violence events; used in scores only, never republished), `ANTHROPIC_API_KEY` + variable `WWAM_LLM=1` (Claude second pass; costs money, off by default). Set variable `SITE_URL` for the sitemap and fill in `web/site.json` (`repo_url`, `corrections_email`).

GitHub's scheduler is unreliable for new repositories (it fired once in this repo's first 12 hours), so `heartbeat.yml` starts an update every hour and restarts itself every ~5 hours; cron entries restart it if it stops. To use an external timer instead, disable `heartbeat`, create a fine-grained token with *Contents: read and write* on this repo, and have a free cron service (e.g. cron-job.org) send hourly: `POST https://api.github.com/repos/<owner>/<repo>/dispatches` with header `Authorization: Bearer <token>` and body `{"event_type":"tick"}`.

## Run and test locally

```
pip install -r requirements.txt
python -m unittest discover -s tests                      # 21 tests, standard library only
python scripts/evaluate.py tests/headlines_tuning.txt --gate 0.95
python scripts/evaluate.py tests/headlines_holdout.txt --gate 0.75
python scripts/evaluate.py tests/headlines_real_tuning.txt --gate 0.90
python scripts/validate_entities.py config/entities.json
python scripts/sensitivity.py                             # how far events can move a score
python -m pipeline.run --state state --out dist/data      # needs network
python -m pipeline.imagery --out dist/imagery
python scripts/build_site.py dist && python -m http.server -d dist 8000
```

Browser test (needs Playwright with Chromium): `NODE_PATH=$(npm root -g) node tests/e2e/run.js <site-dir> <screenshot-dir>` after `python scripts/make_fixture_site.py <site-dir>` (invented headlines; test data only). It stubs the CDN libraries, so it checks the app's logic, routing, panels, search, rankings, news, escaping of hostile data, stale/missing-data banners and mobile layout, **not the 3D globe itself**.

## Map levels and local coverage

- **Zoom levels:** world → country (country scores) → state/province (boundaries load for the country under the view; coloured by local pressure) → city (every city and town of 15,000+, labelled by size; sharp NASA GIBS satellite tiles). Every province and city can be opened, even with no reports yet. A chip at the top of the map shows where you are (e.g. *City · World › United States › New Jersey › Newark*).
- **Geography** (`build-geo` workflow, run by hand when needed): GeoNames gazetteer (36,790 places: 34,107 cities ≥ 15,000 people and 2,683 provinces), Natural Earth admin-1 boundaries dissolved and reconciled to GeoNames provinces (2,442 of 2,683 provinces have a shape; a few countries, e.g. Kenya, are merged into larger regions because the two sources use different codes), and per-country place lists loaded on demand.
- **Local ingestion:** statehouse newsrooms in 49 US states, CBC's regional desks (11 Canadian regions), BBC England/Scotland/Wales/Northern Ireland, The Hindu's state and city pages and others. A story from a local outlet is tagged to that outlet's state/province/city unless its headline names another place. GDELT stories use the article's own dateline location. Only cities of 50,000+ are matched by name in headlines (smaller town names cause false hits).

## Scoring (details in `docs/METHODOLOGY.md`)

Higher = more risk, 0 to 100. Five indicators: political violence, press freedom, courts and law, elections, minority rights.

- **Baseline** = `100 x (1 - V-Dem index)` (via Our World in Data). Countries with no expert data start from a neutral prior and publish only with enough evidence (2+ events from 2+ outlets, or 3+ outlets).
- **Adjustment**: recent events add up to **25 points** per indicator: `25 x (1 - exp(-weighted events / 5))`. Within a country and indicator the k-th heaviest event counts `1/sqrt(k)`, so sheer volume of coverage cannot run away. Weight = severity x corroboration x recency (10-day half-life, 30-day window). A quiet month moves a score about +1, a typical month +8, a crisis +25, whatever the baseline (`scripts/sensitivity.py`).
- **Local pressure** (provinces, cities) uses only reports tagged to that place, published with 2+ events from 2+ outlets. It has no expert baseline and is shown next to the country score, never as a comparable risk rating.
- **Ideology** words are descriptive tags and never change a score. One rubric applies to every movement and government.
- **Profiles** show a documented-activity index (what has been reported in 90 days), explicitly not guilt or intent.

## Local AI pass (free)

Each hourly run loads `MoritzLaurer/deberta-v3-base-zeroshot-v2.0` (MIT licence) on GitHub's CPU and scores politically worded headlines the rules missed against six plain-English hypotheses (`pipeline/nli.py`). It is **add-only**: it never overrules a rule, and adds a headline only at ≥ 99% confidence. As a veto it removed more correct stories than wrong ones, so that role is off. Raw scores for every labelled set: `eval-nli` workflow; thresholds: `scripts/tune_nli.py` (tuning sets only).

## Reviewed profiles

Profiles live in `config/entities.json`, added by pull request, validated on every build. A strict whitelist rejects any address, phone, email or ID-number field or text. Each needs sources, a named reviewer and a date; people need a public role and are limited to office holders, candidates and public figures. The pipeline suggests organisations (never people) to a review queue; nothing is published without review. See `docs/ENTITY_SCHEMA.md` and `docs/EDITORIAL_POLICY.md`.

## What is and isn't verified

| Verified | Not verified |
|---|---|
| Live run: all RSS feeds, GDELT GKG files, Bluesky, V-Dem CSVs, GeoNames, NASA NOAA-21 imagery; real globe renders | ACLED (needs your account); GDELT search API (refuses GitHub's shared IPs, so the pipeline uses GDELT's raw files instead) |
| 24 unit tests incl. end-to-end pipeline on fixtures | |
| **Blind set #2 (150 overnight GDELT headlines, 19 relevant, labelled before scoring):** headline-only rules found 1 of 19 (most misses name no country in the headline; GDELT's article location now supplies it). Ignoring country: rules relevance F1 0.33 (P 0.45, R 0.26); with the local AI pass F1 0.40 (P 0.44, R 0.37). Larger open models were too slow on free CPUs (<1 headline/s). |
| Classifier, synthetic sets: tuning 1.00; holdout 0.81 accuracy, relevance recall 0.73. **Real headlines, blind (100 GDELT headlines, 8 relevant, labelled before scoring): relevance precision 0.67, recall 0.57.** Real regression set (77, used for tuning): 0.95 | On real GDELT headlines precision is visibly lower than on the synthetic sets: expect some crime or foreign-policy stories to be misfiled. Rule fixes now apply retroactively to stored events each run |
| Entity safeguards, healthcheck, gazetteer matching, imagery compositing (synthetic) | The Claude second-pass against real model output |
| 40+ browser checks: routing, panels, search, tables, escaping, stale/empty states, mobile overflow | Service worker; installing as an app on a real phone |

The holdout is now used up; write a new blind one from real headlines before tuning further.

## Performance (measured by `live-check` in Chromium on GitHub's runners, software WebGL)

Data ready ~1 s (≈20 KB compressed JSON); first real imagery ~0.5–1.7 s (2K image first, 4K swapped in on desktop); day/night repaint ~10–20 ms (texture updated in place; was ~1 s). Satellite imagery is cached in state and refreshed every 6 h, so NASA is asked 4 times a day, not 24.

## Design rules

- Scores come from observable actions, applied the same way to every government and movement.
- Headlines and links only; every story links to the original publisher. ACLED data is never republished.
- Social data is aggregate counts only. No posts or accounts are stored.
- No private individuals and no personal identifiers anywhere, in public or private storage.
- Scores are indicators for investigation, not verdicts, and the site says so.

## Known limits

- English-language sources dominate; countries with little English coverage are undercounted.
- Rule-based classification misses roughly a third of relevant headlines and will make false calls on real text.
- Imagery is a daily mosaic, hours behind real time.
- CDN libraries and Google Fonts are third-party requests (see `docs/PRIVACY.md`); self-host them before a privacy-sensitive launch.
- Legal review is advised before publishing any person profile.

## Credits

V-Dem (CC BY-SA) via Our World in Data; GDELT; ACLED (optional); GeoNames (CC BY 4.0); NASA EOSDIS GIBS/Worldview; Bluesky Jetstream (optional); globe.gl, d3 and datamaps (MIT/BSD). Code MIT; data CC BY-SA 4.0.
