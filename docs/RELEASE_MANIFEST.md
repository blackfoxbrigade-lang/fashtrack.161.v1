# Release manifest (`data/release.json`)

Each pipeline run writes its data files and then, last, a manifest that describes them. The front end uses the manifest
to make sure it never shows files from two different runs together.

## Fields

| Field | Meaning |
|---|---|
| `release_id` | `YYYYMMDDTHHMMSSZ-<hash>`: run time plus a short hash of the required datasets' checksums. Optional extras (archive index, corrections) do not change it. |
| `generated` | Run time (ISO 8601, UTC) |
| `schema_version` | Version of the data contract (`2.0` from WWAM 1.1) |
| `methodology_version` | Version of the scoring formula (`pipeline/scoring.py: METHODOLOGY_VERSION`) |
| `methodology_fingerprint` | Hash of methodology version, scoring parameters and baseline year. Stored with every daily observation, so trends never compare scores made with different methods. |
| `classifier_version` | Hash of the classification rules, AI-pass configuration and model name |
| `source_config_version` | Hash of the feed list and GDELT/ACLED settings |
| `baseline` | Baseline source and year |
| `collection_window` | Event window used for scores, story window for the news page, retention |
| `datasets` | `{path: {bytes, sha256, required, generation}}` for every data file |
| `validation` | `{status: "valid" or "invalid", errors: [...]}`: missing required files, unreadable JSON, or files from different runs |

Required datasets: `countries.json`, `events.json`, `places.json`, `meta.json`. Optional: `entities.json`,
`activity.json`, `social.json`, `corrections.json`, `coverage.json`, `archive.json`.

## Producer rules

* Files are written to temporary names and renamed, so a file is never half-written.
* The manifest is written after every dataset and lists their exact SHA-256.
* The publish gate (`scripts/healthcheck.py`) re-reads every file and refuses to deploy if any checksum differs or the
  manifest is invalid. The previous deployment then stays live.

## Consumer rules (what the front end does)

1. Fetch `data/release.json?t=<now>` (bypasses CDN caches) in parallel with the plain data URLs.
2. Hash each file (Web Crypto SHA-256) and compare with the manifest.
3. A file that does not match (typically a CDN edge still serving the previous run) is fetched again as
   `<file>?r=<release_id>`, which the CDN has never cached.
4. If a required file still does not match, the release is incomplete: on refresh it is not applied and the last
   complete release stays on screen with a notice and a Retry button. On a first visit, whatever verified is shown with
   the same notice.
5. Optional files that fail are left out; they never block the page.
6. Without Web Crypto (plain `http://` on another host) the files are loaded unverified and the Data page says so.

## Status shown to readers

Live (under 90 minutes old), Delayed (90 minutes to 4 hours), Stale (over 4 hours), Updating, Offline (showing the copy
saved on the device), Incomplete (latest update failed verification), and a note when more than a quarter of sources
failed in the last run. The Data page shows the current release ID, versions and a citation line.
