# Historical archive

WWAM began collecting on 18 December 2026. The archive preserves what it computed from then on, one snapshot per day,
in a compact form that is cheap to keep for decades on free GitHub infrastructure.

## What is stored

`state/archive/YYYY-MM.json` on the `data` branch, copied to the site as `data/archive/YYYY-MM.json`:

```
{"month": "2026-12", "days": {"2026-12-19": {
  "date", "generated", "release_id", "kind": "computed",
  "methodology_version", "methodology_fingerprint", "classifier_version", "source_config_version", "baseline_year",
  "columns": ["score", "baseline", "adjustment", "violence", "press", "courts", "elections", "minorities", "events30", "sources30"],
  "countries": {"AFG": [97, 88, 9.1, ...]},
  "places": {"a:USA.TX": [41, 6, 4]},
  "coverage": {}}}}
```

Each run replaces the current day's snapshot, so a day holds its last run. `data/archive.json` lists the months, the
days present, the first and last day and the number of observed days.

## Rules

* **Never fabricated.** A day with no successful run has no snapshot. Gaps are shown as gaps.
* **Never recalculated in place.** If the method changes, old snapshots keep their old fingerprint. A retrospective
  recalculation, if ever made, goes in a separate file marked `"kind": "recalculated"`.
* **Corrections** are logged in `config/corrections.json` and published beside the snapshot; the original value stays.
* **External history** (for example V-Dem's yearly values) is never presented as a WWAM observation.
* `"kind": "computed"` means the run produced it. Normally that run was also deployed; a run that failed the publish
  gate is still archived, because state is saved before the gate.

## Storage forecast

Measured with a realistic synthetic snapshot (180 countries, 150 scored places): about 11 KB per day uncompressed,
roughly a quarter of that when served with gzip.

| Horizon | Uncompressed | gzip (as served, approx.) |
|---|---|---|
| 1 month | 0.33 MB | 0.08 MB |
| 1 year | 4 MB | 1 MB |
| 5 years | 20 MB | 5 MB |
| 10 years | 40 MB | 10 MB |

**Event records and briefings (1.3.0).** About 120 published events a day at about 530 bytes each (measured on live
data, 19 Dec 2026) make the event archive about 1.9 MB a month, 23 MB a year and 230 MB in ten years uncompressed
(roughly a quarter as served with gzip). Each month is split into up to 36 files by the first character of the event
id, so an event page loads about 60 KB. Briefings add 3–10 KB a day (under 4 MB a year). If the event archive passes
300 MB, months older than two years move to yearly gzip release assets, keeping the same record format.

The `data` branch is one force-pushed commit, so the repository does not grow with history; only the current files count.
GitHub Pages allows 1 GB per site. If the archive ever approaches 100 MB, older years move to yearly gzip files
(`archive/2027.json.gz`) published as release assets.

## Backup and restore

* Backup: the archive lives on the `data` branch. `git fetch origin data && git archive origin/data archive > archive.tar`
  makes an offline copy. The deployed site also serves every month file, so any copy of the site is a backup.
* Restore: copy the month files back into `state/archive/` on the `data` branch (or into a fresh `state/` before a run)
  and push. The next run continues from them. See RUNBOOK.md, "Recovery".
