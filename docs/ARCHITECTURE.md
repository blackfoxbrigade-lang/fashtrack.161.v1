# Architecture

WWAM is a static site plus a scheduled data pipeline. There is no server and no database: GitHub Actions runs the
pipeline every hour, state lives on a single-commit `data` branch, and GitHub Pages serves the result. Total cost: $0.

## Data flow

```mermaid
flowchart LR
  subgraph Sources["Sources (all fetched concurrently)"]
    RSS["121 RSS feeds<br/>40 national/international<br/>81 local, with default geography"]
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
| Classify | `classify.py`, `nli.py` | Rules (proximity patterns per category, filters for hazards, inter-state war, ordinary crime and nationality adjectives) decide most headlines. Headlines with political vocabulary or GDELT signal themes that no rule matched go to a local zero-shot model (DeBERTa-v3-base, CPU, ≤ 500 per run) which can only *add* a story, at ≥ 99 % confidence. |
| Place | `geo.py` | Country from the headline; else the local outlet's country; else GDELT's article location. Province/city from the headline (cities ≥ 50,000 only, to avoid false hits), else the local outlet's default place, else the article's dateline location matched to the nearest gazetteer city. |
| Merge | `store.py` | Near-duplicate headlines (same country and type, Jaccard ≥ 0.5, within 3 days) merge into one event that counts distinct outlets. |
| Score | `scoring.py` | Country: V-Dem baseline + an event adjustment capped at 25 points per indicator, with diminishing returns per extra event. Places: local pressure from tagged reports only, published with ≥ 2 events from ≥ 2 outlets. See `METHODOLOGY.md`. |
| Link | `entities.py` | Human-reviewed group/public-figure profiles (strict whitelist; no private data) get their recent reports linked. |
| Export | `exports.py`, `run.py` | `data/*.json`, CSVs, `feed.xml`, `feeds/<ISO3>.xml`, `review_sample.json`. |
| Gate | `scripts/healthcheck.py` | Refuses to publish a broken build (too few countries, stale data, scores out of range, too few working sources); the last good site stays live. |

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

- Vanilla JavaScript, no build step. `early.js` starts the data downloads before the 3D libraries load. Libraries come
  from jsDelivr with Subresource Integrity hashes; a Content-Security-Policy limits scripts to this site and jsDelivr.
- `globe.gl` 2.46 renders the globe. Levels: world → country → state/province (boundaries lazy-loaded per country from
  `geo/adm1/<ISO3>.json`) → city (`geo/places/<ISO3>.json`, every city ≥ 15,000). NASA GIBS tiles replace the 4K daily
  mosaic when zoomed in. Day/night shading is a 360×180 mask scaled over the image and updated in place in the texture.
- Hash routes are shareable (`#/c/TUR`, `#/p/USA/a:USA.FL`, `#/e/<id>`, `#/rankings`, `#/news`, `#/data`, `#/method`).
- The page checks for a new pipeline run every 2 minutes and updates in place without moving the camera.
- `label.html`: keyboard-driven labelling of a random sample of recently judged headlines (kept and rejected), with
  live precision/recall and export to the test format. Nothing leaves the browser.
- PWA: manifest and service worker (network-first for data and code, cache-first for CDN assets).

## Workflows (`.github/workflows/`)

| Workflow | When | Purpose |
|---|---|---|
| `update.yml` | hourly (heartbeat), cron backup, push | gate → tests → collect/classify/score → imagery → save state → publish gate → deploy |
| `heartbeat.yml` | self-restarting chain | GitHub's cron fired once in the repo's first 12 hours; this starts `update` hourly |
| `ci.yml` | push / PR | lint (ruff), unit tests, classifier gates, entity validation, JS syntax, browser tests |
| `live-check.yml` | after each deploy | real Chromium + real libraries: load, zoom to state and city level, performance, CSP/SRI errors; screenshots to the `screenshots` branch |
| `build-geo.yml` | manual | rebuild gazetteer, boundaries and place lists |
| `eval-nli.yml` | manual / model changes | score every labelled set with candidate zero-shot models |
| `diagnose.yml` | manual | probe candidate feeds, sample real headlines for labelling |

## State (`data` branch, one force-pushed commit)

`events.json` (90-day events), `history.json` (daily scores), `baseline.json`, `http_cache.json`, `feed_health.json`,
`gkg_done.json`, `review_pool.json`, `social_history.json`, `imagery/` (6-hour cache), `last_run.txt`, `last_sha.txt`.
