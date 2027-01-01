# Data API

Everything the site shows is published as static files, refreshed every hour. Base URL:
`https://blackfoxbrigade-lang.github.io/fashtrack.161.v1/`

- No key, no rate limit beyond GitHub Pages' fair use. Please cache: files change at most once an hour (`generated` in each file).
- Licence: data CC BY-SA 4.0. Credit "World Wide Authoritarianism Monitor" and the underlying sources (`DATA_SOURCES.md`).
- Headlines and links only: every story links to its original publisher. ACLED data is used in scores but never republished.
- Schemas are stable within major version `meta.json → version`; fields may be added, not removed or renamed.

## Schemas

Machine-readable JSON Schemas (draft 2020-12) for the main datasets are published with the site at
`schemas/<name>.schema.json` (events, countries, places, release, briefing, legislation, languages) and checked
against every test build in CI (`scripts/validate_schemas.py`). Fields not listed in a schema may be added in later
releases; removing or renaming a listed field is a breaking change recorded in the changelog.

## Files

| Path | Content |
|---|---|
| `data/countries.json` | Country scores |
| `data/events.json` | Up to 600 eligible clusters worldwide from the past 14 days, newest first. Equal timestamps sort by ID. |
| `data/places.json` | Provinces/states and cities with a local score |
| `data/entities.json` | Human-reviewed group and public-figure profiles |
| `data/activity.json` | Stories per day and category, 30 days |
| `data/social.json` | Bluesky mention rates per 1,000 posts (aggregate; absent until sampled) |
| `data/meta.json` | Run statistics and per-source health |
| `data/review_sample.json` | Random sample of recently judged headlines (kept and rejected) for labelling |
| `data/countries.csv`, `data/events.csv`, `data/places.csv` | CSV versions |
| `feed.xml` | Atom feed, most significant stories of the last 3 days |
| `feeds/<ISO3>.xml` | Atom feed per country, last 30 days |
| `geo/adm1/<ISO3>.json` | State/province boundaries (GeoJSON, d3 winding), `id` = province id |
| `geo/places/<ISO3>.json` | Every gazetteer province and city ≥ 15,000 people in a country |
| `geo/places/_index.json` | Every province and city ≥ 100,000 worldwide (search index) |

## `data/explain.json`

Full score breakdowns per country (since 1.10.0): `indicators`, `recency`, `corroboration`, `limits`, `reasons`,
`baseline_source`, `calculated`, `methodology_version` and `dimensions` with counts. Loaded by the app only when
someone opens a country's Explain tab, compares countries, or opens an event page.

## `data/countries.json`

**Since 1.10.0** each country's `explain` here holds only `methodology_version` and `dimensions` (without counts);
the full breakdown moved to `data/explain.json` under the same field names. This roughly halves the file every visit
downloads.


```json
{"generated": "2026-12-18T20:39:00+00:00",
 "countries": {"TUR": {
   "name": "Turkey", "score": 71, "confidence": "high", "has_baseline": true,
   "components": {"violence": 48, "press": 82, "courts": 79, "elections": 70, "minorities": 77},
   "baseline": 68, "adjustment": 3,
   "events30": 14, "sources30": 9,
   "trend": [null, null, 70, 70, 71, 71, 71, 72, 72, 71, 72, 72, 73], "trend_dates": ["2026-09-26", "2026-12-19"],
   "changes": {"7d": 1, "30d": 2, "84d": null, "365d": null},
   "change_unavailable": {"7d": "", "84d": "insufficient_history", "365d": "insufficient_history"},
   "history": {"first": "2026-10-10", "last": "2026-12-19", "observations": 71, "days": 70}, "history_days": 70, "delta": null,
   "explain": {"baseline_source": "...", "indicators": {"press": {"baseline": 62, "events": 4, "weighted_events": 3.1,
     "event_points": 11.2, "score": 73, "weight": 0.2}}, "corroboration": {...}, "recency": {...},
     "methodology_version": "1.1", "calculated": "2026-12-19T15:02:43+00:00", "reasons": ["..."], "limits": ["..."]},
   "watch": [{"title": "…", "url": "https://publisher.example/…"}]}}}
```

| Field | Meaning |
|---|---|
| `score` | 0–100, higher = more risk. Weighted mean of `components` (violence .25, press .20, courts .20, elections .20, minorities .15) |
| `components.*` | Indicator risk: V-Dem baseline `100 × (1 − index)` plus a recent-event adjustment of at most 25 points |
| `baseline` / `adjustment` | Overall baseline and the part added by recent events |
| `confidence` | `high` (baseline + 5 or more outlets), `medium` (baseline), `low` (no expert baseline) |
| `trend` | 13 weekly samples covering the last 12 weeks (both ends included), oldest first; `null` where no observation exists on that date or in the 3 days before it. Never back-filled. |
| `trend_dates` | Dates of the first and last sample |
| `changes` | Score change over 7, 30, 84 and 365 days, or `null` when the history does not reach back that far or the methodology changed in between (`change_unavailable` says which) |
| `history` | First and last observation date, number of daily observations and days covered |
| `delta` | Kept for compatibility: the 84-day change, `null` until 84 days of comparable history exist (changed in 1.1: it used to be the change since the first observation) |
| `explain` | Machine-readable score breakdown: baseline source, per-indicator baseline, event count, weighted events, event points and score, corroboration, recency settings, methodology version, calculation time, reasons for the change since the previous day, and limitations |
| `watch` | Most significant recent stories (headline + publisher link) |

## `data/release.json`

Written last in each run. Lists every data file with its size, SHA-256 and generation time, plus the methodology,
classifier and source-configuration versions and the collection window. Load it first and check each file against it:
files from two different runs never match one manifest. Specification: [RELEASE_MANIFEST.md](RELEASE_MANIFEST.md).

## `data/archive.json` and `data/archive/YYYY-MM.json`

Daily snapshots of what each day's last run computed (normally what was published): country scores with indicator
contributions, local pressure and the versions used. Nothing is back-filled; a missing day is a gap. Design:
[HISTORICAL_ARCHIVE.md](HISTORICAL_ARCHIVE.md).

## `data/corrections.json`

Public corrections log, from `config/corrections.json`: `{date, scope, summary, link}` per correction, newest first.

## `data/events.json`

```json
{"generated": "…", "events": [{
  "id": "35a915e5f9490cea", "ts": 1797627139, "type": "press", "sev": 2,
  "iso3": ["PAK"], "places": ["c:1172451", "a:PAK.04"],
  "title": "Police detain journalists in Lahore over protest coverage",
  "url": "https://publisher.example/…", "source": "publisher.example", "n_src": 3, "ideo": []}]}
```

| Field | Meaning |
|---|---|
| `type` | `violence`, `press`, `courts`, `elections`, `minorities`, or `context` (mentions of an ideology/movement; not scored) |
| `sev` | Severity 1–3 from the wording (e.g. killings, mass arrests = 3) |
| `places` | Gazetteer ids: `c:<geonameid>` city, `a:<ISO3>.<admin1 code>` province/state |
| `n_src` | Distinct outlets that reported this story (near-duplicates merged) |
| `ideo` | Ideology words in the headline (descriptive only; never affects scores) |
| `evidence` | Reporting status (1.3.0): `corroborated` (two or more independent outlets), `syndicated_only` (one report reproduced by others; copies are not corroboration) or `single_report` (unconfirmed). Describes reporting, not truth |
| `basis` | What classified it: `rules`, `model` (rules then the English zero-shot model) or `multilingual model` |
| `domains`, `syndicated_domains` | Independent outlets and syndicated copies (up to 12 each) |
| `updated` | Time of the latest merged report (Unix seconds) |
| `place_names` | Names of `places`, same order |
| `scoring` | `counts` (true/false), `reason` when false, `severity`, `corroboration_factor`, `recency_factor` and `weight` (= their product; the share of a capped, non-linear adjustment is approximate) |
| `legacy_outlet_count` | Present when the event was merged before 1.2 and its outlet count may include syndicated copies |

**Since 1.5.0 `events.json` is the lean list the app loads on every visit** (`id`, `ts`, `iso3`, `places`, `type`, `sev`,
`title`, `url`, `source`, `n_src`, `evidence`, and `ideo`, `tags`, `inst` (institution watch, since 1.11.0), `recovery`, `lang`, `n_followups` only when not
empty; about 45 % smaller). The other fields in this table, plus `followups` (later reports that may be related:
`id`, `ts`, `title`, `url`, `source`, `kind` = reversal, confirmation, dispute or correction; automatic matches, never
a resolution) and `follows`, are in each event's archive record, written in the same run.

Every event has a permanent page at `#/ev/YYYY-MM/<id>`. After an event leaves the 14-day window its last published
record stays in `data/archive/events/YYYY-MM/<first character of id>.json` (same fields, plus `last_published` and
`methodology_version`; headline, link and metadata only, never article text).

## Institution watch fields (since 1.11.0, experimental)

Events carry `inst` (institutions a headline reports an action against: `judiciary`, `electoral_body`, `prosecution`,
`oversight_body`, `central_bank`, `public_media`, `statistics`, `civil_service`, `legislature`) when not empty; each
country in `countries.json` carries `institutions` (counts over 30 days) when not empty. Descriptive only, never
scored; criteria in docs/INDICATORS.md.

## `data/network.json` (since 1.14.0)

The network map: `nodes` (`id`, `type` = government | bloc | firm | organisation, `name`, `degree`, `xyz` (3D
position, since 1.15.0: about 95% of nodes within a radius of 100; stable from week to week), and `score` for
governments, `kind` for blocs, `registration` for firms, `profile` for organisations) and `edges` (`source`, `target`,
`type` = member_of | foreign_agent | funded_by | affiliated_with | allied_with | owned_by | split_from, `since`,
`until` (null while current), `principals` for FARA registrations, `source_url` for profile links). `types` and
`sources` describe each type and its source; `status` says when each source was last read (weekly) and whether it
failed. Bloc memberships come from Wikidata (CC0); `foreign_agent` edges from the US Justice Department's FARA bulk
data (firms only, governments and political bodies only, active or ended since 2010); profile links only from
owner-approved profiles. Descriptive; never part of any score.

Since 1.15.1 every edge also has `id` (stable), `date_precision` (`since`/`until`: day, month, year, unknown or open)
and `evidence`. FARA edges (`foreign_agent`) add `periods` (each separate period of registration, with its own `id`,
`since`, `until`; a gap of 31 days or more starts a new period, so `since`–`until` alone may span a gap: use
`periods`), `principal_periods` (each government principal with its own periods), `registration` and `verified` (date
of the reading that produced it). Firm nodes add `org_evidence` (why the registrant counts as an organisation). The
top-level `fara_audit` gives counts only: firms published, registrations held for lack of organisational evidence by
reason, and filing rows skipped for invalid dates. Held registrants appear nowhere in the public files.

## `data/wwam-release.zip` (research package)

The whole release as one ZIP, rebuilt at every deploy: every dataset listed in `data/release.json` plus the manifest
itself, the daily score and briefing archives, the CSV and GeoJSON exports and the JSON Schemas, under `wwam/`, with a
`README.txt` giving the release id, methodology, licence, citation and the SHA-256 of every file. The event archive
shards are not included (use `data/archive/events/`). `CITATION.cff` in the repository describes how to cite WWAM.

## `data/validation_external.json` (since 1.12.0)

Rank agreement between WWAM and Freedom House's Freedom in the World scores (political rights plus civil liberties,
inverted so that higher means less free), recomputed weekly: `overall_score`, `structural_baseline` and
`event_adjustment` each give Spearman's `rho`, an approximate 95% interval `ci95` and `n`; `largest_rank_differences`
lists up to 10 countries (`iso3`, `name`, `wwam_score`, `percentile_gap`, `direction`). Freedom House's values are used
in memory and not republished. Never an input to any score.

## `geo/regions.json`

Each country's UN M49 region and sub-region (`countries`: `{ISO3: [region, sub-region]}`, plus `regions`, `source`,
`licence`, `notes`), regenerated by `scripts/build_regions.py`. Taiwan and Kosovo, which M49 does not list, are placed
geographically and the placement is stated in `notes`. Used to group the briefing, filter rankings and search
(`region:`), and as the last two columns of `countries.csv` (`region`, `subregion`); never part of a score.

## `data/events/countries/<ISO3>.json`

Since 1.11.0, each country's published events of the last 30 days (`generated`, `iso3`, `days`, `events`; at most 400,
newest first, same lean fields as `events.json`). `events.json` holds the latest 600 events across all countries,
which is about two days at current volume, so a country's Events tab loads this file instead. Rewritten every run;
a country with no events in 30 days has no file.

## `data/briefing.json`, `data/archive/briefings/YYYY-MM.json`, `feeds/briefing.xml`

The daily briefing (1.3.0), built only from structured records: `summary` (sentences made of counts),
`developments` (up to 12 events of the last 24 hours, corroborated first), `score_changes` (against the previous
day's archived snapshot, with the archive's recorded reasons; empty with a `comparison_note` when the methodology
changed), `recovery`, `legislation` (steps since yesterday), `corrections` (last 7 days), `reporting_gaps`
(high-risk countries with little reporting), `sources` (feed health) and `observation`. One per day; later runs the
same day replace it. Permanent page: `#/briefing/YYYY-MM-DD`. Since 1.11.0 `regions` gives the last 24 hours by UN M49
region: `developments`, `corroborated`, `countries_with_developments`, `recovery`, `moved` (2 points or more),
`largest_moves` and `top_developments` (up to 3 each); an event naming countries in two regions counts in both.
Since 1.12.0 `month` gives the month to date (`month`, `through`, `developments`, `corroborated`, `recovery`,
`countries`, `by_indicator`, `most_reported_countries`, and `score_changes` since the month's first archived day when
the methodology is unchanged, else `score_note`), counted from every stored event; `week` is counted the same way.

## `data/places.json`

Each place: `id`, `name`, `kind` (`city` / `province`), `iso3`, `country`, `lat`, `lng`, `parent` / `parent_name`
(a city's province), `pressure` (0–100 local pressure from reports tagged here; **no expert baseline**, read next to the
country score), `events`, `sources`, `by_type`, `watch`.

## `data/legislation.json`

Tracked bills (descriptive, never scored). `jurisdictions`: one entry per legislature with `source`, `source_url`,
`ok` and `bills`. Each bill: `jurisdiction` (`CA-federal`, `CA-ON`, `CA-QC`, `CA-BC`, `CA-AB`, `CA-SK`, `CA-MB`, `CA-NB`, `CA-NU`), `id`, `number`, `session`, `title`, `stage`
(`introduced`, `second_reading`, `committee`, `third_reading`, `passed`, `enacted`, `defeated`, `not_proceeded`;
`agenda` for municipal agenda items, jurisdictions `CA-ON-WR` and `CA-ON-KIT`, since 1.18.0, with `dates.meeting`;
jurisdiction `US` since 1.19.0 when a key is configured, stage from the latest action, with `dates.latest_action`),
`status` (the official wording), `categories` (subjects from the title; `expedited_procedure` for Ontario bills with
time allocation or closure in the procedural record; `fast_passage` for bills with 3 days or fewer from first reading
to Royal Assent), `days_to_assent`, `in_force` (Alberta: coming-into-force note with statute chapter), `chapter` (British Columbia), `dates`, `latest`, `sponsor`, `url`, and for Ontario
`procedure` and `events` (date, stage, event, outcome, committee, `record` link to a recorded vote where published).

## `data/places.geojson`

The same provinces and cities as GeoJSON points (WGS84, `[lng, lat]`), with `local_pressure`, `events_30d` and
`sources_30d`. Points are gazetteer locations, not event locations or verified boundaries (1.3.2).

## `data/meta.json`

`generated`, `version`, `seconds` (run time), `counts` (raw items, new events, classifier and AI-pass counts),
`baseline` (V-Dem year), `gazetteer` (places), `sources`: one entry per source with `name`, `ok`, `count`, and when
relevant `not_modified` (feed unchanged since last run), `quarantined` (paused after repeated failures), `error`.

## Example

```python
import json, urllib.request
base = "https://blackfoxbrigade-lang.github.io/fashtrack.161.v1/"
c = json.load(urllib.request.urlopen(base + "data/countries.json"))["countries"]
for iso, x in sorted(c.items(), key=lambda kv: -kv[1]["score"])[:10]:
    print(iso, x["name"], x["score"], x["confidence"])
```

## `data/health.json` (since 1.15.1)

Publication health of the run: `state` (HEALTHY, MINOR DEGRADATION, SIGNIFICANT DEGRADATION, CRITICAL DEGRADATION;
INVALID releases are never published), `level` (0–4), `reasons`, `notes` (optional parts unavailable), `measures`
(countries expected and scored; feeds configured, normally responsive and answering; collection volume against the
recent median; GDELT; languages; regions with stories in 72 hours; silent groups), `thresholds`, `experimental`. Since
1.18.0, `language_mismatches`: feeds whose headlines are in another language than configured (`feed`, `configured`,
`detected`, `share`, `titles`); those feeds are read in the detected language.

## `data/about.json` (since 1.15.1)

Authoritative facts about the release: `application_version`, `commit`, every version identifier of the manifest,
`configured_sources`, `sources_answering`, `sources_normally_responsive`, `collection_languages`, `scoring_languages`,
`countries_scored`, `baseline_countries`, `places_scored`, `legislatures_monitored`, `municipal_coverage`, `network`
(blocs, firms, firms held for review), `observation_period` (first and last archived day, number of days) and
`publication_health`. Since 1.18.0, `office_holders` (`count`, `status`, `source`, `fetched`).

## `data/leaders.json` (since 1.18.0)

Office-holders used to tell which government a headline is about: current heads of state and government of
sovereign states and the offices configured in `config.json` "offices", from Wikidata (CC0), refreshed daily. Each:
`iso3`, `office`, `name`, `qid` (Wikidata item), `since` (start of the term where Wikidata records it). Nobody is
scored; a former holder no longer matches.

## `build.json` and static pages (since 1.15.1)

`build.json` at the site root: the `commit`, `version`, build time and run of the deployment (used by the release
workflow). `country/<ISO3>.html`: a plain HTML page per scored country with its score, band, indicators and latest
headlines, linking into the app; listed in `sitemap.xml`. Same published data, no new computation.
