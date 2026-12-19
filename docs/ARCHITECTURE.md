# Architecture

WWAM is a static site plus a scheduled data pipeline. There is no server and no database: GitHub Actions runs the
pipeline every hour, state lives on a single-commit `data` branch, and GitHub Pages serves the result. Total cost: $0.

## Data flow

```mermaid
flowchart LR
  subgraph Sources["Sources (all fetched concurrently)"]
    RSS["184 RSS feeds<br/>52 national/international (English)<br/>101 local, with default geography<br/>31 in nine other languages"]
    GKG["GDELT GKG 15-min files<br/>titles, themes, article location"]
    BSKY["Bluesky Jetstream<br/>aggregate counts only"]
    ACLED["ACLED (optional)<br/>scores only, never republished"]
    VDEM["V-Dem via OWID<br/>baseline, every 14 days"]
  end
  subgraph Pipeline["pipeline/ (Python, GitHub Actions, hourly)"]
    ING["Ingestion<br/>conditional GET, retries,<br/>canonical URLs, quarantine"]
    CLS["Classification<br/>rules → local AI pass"]
    GEO["Geography<br/>headline → outlet → article location"]
    MRG["Clustering<br/>near-duplicates, outlet count"]
    SCO["Scoring<br/>baseline + bounded adjustment<br/>local pressure"]
    OUT["Exports<br/>JSON, CSV, Atom, review sample"]
  end
  subgraph Site["web/ (static, GitHub Pages)"]
    UI["Globe, panels, rankings,<br/>news, data, labelling"]
  end
  Sources --> ING --> CLS --> GEO --> MRG --> SCO --> OUT --> UI
  STATE[("data branch<br/>events, history, caches,<br/>feed health, imagery")] <--> Pipeline
  GATE{"Publish gate<br/>healthcheck"} 
  OUT --> GATE --> UI
```

## Pipeline stages (`pipeline/run.py`)

| Stage | Module | What it does |
|---|---|---|
| Collect | `sources.py`, `util.py` | All source groups run in parallel threads; one failing source never stops the run. RSS uses `If-None-Match`/`If-Modified-Since` (unchanged feeds return 304 and cost nothing), retries 5xx/429 with jittered exponential backoff and honours `Retry-After`, never retries other 4xx. Feeds failing 3 runs in a row are paused for 3 h, doubling to 48 h, and shown as *paused* on the Data page. GDELT slices are downloaded in parallel and each is processed once. URLs are canonicalised (tracking parameters stripped) and de-duplicated across feeds. |
| Coverage | `coverage.py` | Every newly collected headline is counted per country (event location, outlet, outlet's home) before relevance is decided: the denominators behind `data/coverage.json`. |
| Classify | `classify.py`, `nli.py` | Rules (proximity patterns per category, filters for hazards, inter-state war, ordinary crime and nationality adjectives) decide most headlines. Headlines with political vocabulary or GDELT signal themes that no rule matched go to a local zero-shot model (DeBERTa-v3-base in float32, CPU, ≤ 500 per run, 4-minute budget) which can only *add* a story, at ≥ 99 % confidence. Candidates are interleaved by country and outlet; results are cached by normalised headline and model version; candidates not reached carry over to the next run. |
| Place | `geo.py` | Country from the headline (names, then qualified places, unique large cities and province names that identify one country); else the local outlet's country; else GDELT's article location. Each story records which step placed it. Province/city from the headline (cities ≥ 50,000 only, to avoid false hits), else the local outlet's default place, else the article's dateline location matched to the nearest gazetteer city. |
| Merge | `store.py` | Near-duplicate headlines (same country and type, Jaccard ≥ 0.5, within 3 days) merge into one event that counts distinct independent outlets; near-identical copies are recorded as syndicated, not as corroboration. |
| Score | `scoring.py` | Country: V-Dem baseline + an event adjustment capped at 25 points per indicator, with diminishing returns per extra event, plus a machine-readable explanation. Trends from dated daily observations carrying a methodology fingerprint. Places: local pressure from tagged reports only, published with ≥ 2 events from ≥ 2 outlets. See `METHODOLOGY.md`. |
| Shadow models | `models.py` | Coverage-bias candidates A–F computed beside production into `data/experimental.json`; never used in scores (COVERAGE_BIAS.md). |
| Link | `entities.py` | Human-reviewed group/public-figure profiles (strict whitelist; no private data) get their recent reports linked. |
| Export | `exports.py`, `run.py`, `archive.py`, `release.py` | `data/*.json`, CSVs, `feed.xml`, `feeds/<ISO3>.xml`, the daily archive (`data/archive/`), the source registry with live health (`data/sources.json`), and last the release manifest (`data/release.json`) with every file's SHA-256 and the versions used. |
| Gate | `scripts/healthcheck.py` | Refuses to publish a broken build (too few countries, stale data, scores out of range, too few working sources, a manifest that does not match the files); the last good site stays live. |

## Classification decision

```mermaid
flowchart TD
  H[Headline] --> N{Negative / hazard /<br/>inter-state war filter}
  N -- filtered --> X[Drop]
  N --> C{Country found?<br/>headline · outlet · article location}
  C -- no --> X
  C --> R{Rule match?}
  R -- yes --> K[Keep, rule's category]
  R -- no --> P{Political vocabulary<br/>or GDELT signal theme?}
  P -- no --> X
  P -- yes --> M{Local AI model<br/>max entailment ≥ 0.99?}
  M -- yes --> K2[Keep, model's category]
  M -- no --> X
```

Why add-only: as a veto the model removed more correct stories than wrong ones on the tuning sets, so it may only add.
A learned combiner (`pipeline/relevance.py`, `scripts/train_relevance.py`) is kept as tooling but not enabled: in
cross-validation on blind real headlines it was not significantly better (see `EVALUATION.md`).

## Front end (`web/`)

- Vanilla JavaScript, no build step, no third-party requests except NASA imagery tiles: `globe.gl` (MIT), the fonts
  (OFL) and the world borders are served from this site. Content-Security-Policy: `script-src 'self'`.
- **Start-up never depends on the globe.** `early.js` starts the manifest, data and border downloads (and the globe
  library only if the 3D view will be used). Data, routing, panels, rankings, news, compare, search and downloads start
  first; the map is then drawn by the first renderer that works: 3D globe (WebGL), 2D map (plain SVG, pan, zoom, pinch,
  keyboard) or an accessible table. A lost WebGL context switches to 2D. The reader's choice is remembered.
- **Verified releases.** Each data file is checked against `data/release.json` (SHA-256); mismatches are refetched for
  the current release; an update that does not verify never replaces a complete one. The status bar shows Live,
  Delayed, Stale, Updating, Offline or Incomplete, with Retry.
- 3D levels: world → country → state/province (boundaries lazy-loaded per country from `geo/adm1/<ISO3>.json`) → city
  (`geo/places/<ISO3>.json`, every city ≥ 15,000). NASA GIBS tiles replace the daily mosaic when zoomed in. Day/night
  shading is a 360×180 mask updated in place in the texture. Lightweight mode removes imagery.
- Hash routes are shareable (`#/c/TUR`, `#/c/TUR/Explain`, `#/p/USA/a:USA.FL`, `#/e/<id>`, `#/rankings`, `#/news`,
  `#/compare/USA,CAN`, `#/data`, `#/method`, `#/corrections`).
- The page checks for a new release every 2 minutes and updates in place without moving the camera.
- PWA: service worker with caches namespaced to this site (`wwam:<path>:...`), network-first data that never stores
  error responses, offline start, bounded cache sizes and a reader-controlled "Delete offline copy".

## Workflows (`.github/workflows/`)

| Workflow | When | Purpose |
|---|---|---|
| `update.yml` | hourly (heartbeat), cron backup, push | gate → tests → collect/classify/score → imagery → save state → publish gate → deploy |
| `heartbeat.yml` | self-restarting chain | GitHub's cron fired once in the repo's first 12 hours; this starts `update` hourly |
| `ci.yml` | push / PR | lint (ruff), unit tests, classifier gates, entity validation, JS syntax, browser tests |
| `live-check.yml` | after each deploy | real Chromium + real libraries: load, zoom to state and city level, 2D and table views, performance, third-party requests, page errors; screenshots to the `screenshots` branch |
| `bench-nli.yml` | on change | AI-pass benchmark on a free runner: FP32 vs INT8, threads, drift, agreement with labelled sets |
| `build-geo.yml` | manual | rebuild gazetteer, boundaries and place lists |
| `eval-nli.yml` | manual / model changes | score every labelled set with candidate zero-shot models |
| `diagnose.yml` | manual | probe candidate feeds, sample real headlines for labelling |

## State (`data` branch, one force-pushed commit)

`events.json` (90-day events), `history.json` (daily scores with methodology fingerprints), `archive/YYYY-MM.json`
(daily snapshots), `coverage.json` (35 days of per-country headline counts), `pressure_history.json` (for the anomaly
model), `nli_cache.json`, `nli_backlog.json`, `baseline.json`, `http_cache.json`, `feed_health.json`, `gkg_done.json`,
`review_pool.json`, `social_history.json`, `imagery/` (6-hour cache), `last_run.txt`, `last_sha.txt`.
