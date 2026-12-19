# Decision log

Newest first. Each entry: decision, why, alternatives considered, how to reverse.

## 2026-12-19 · Owner direction: fully automated, changes go live immediately
The owner approved deploying every tested change straight to production and asked that nothing depend on human
labelling. Consequences: evaluation uses existing labelled sets plus automated signals (agreement between independent
classifiers, GDELT themes, stability checks) and never presents them as human judgement. Profiles of organisations and
public figures still require the documented human review in EDITORIAL_POLICY.md, because publishing allegations about
people automatically is excluded by the project's constraints; with no reviewer, no new profiles are published.

## 2026-12-19 · Legacy history is tagged "legacy", not the current fingerprint
Observations made before fingerprints existed may have used earlier parameters (scoring was tuned on 18 Dec). Tagging
them with today's fingerprint would let a method change pass as a political change. Cost: the first 7-day change
appears on 26 Dec instead of 25 Dec. Reverse: re-tag in `state/history.json`.

## 2026-12-19 · Self-host globe.gl, fonts and borders; drop d3 and datamaps
datamaps was only used for its embedded world topology, which is now decoded once into `geo/world.json` (52 KB gzip).
globe.gl is served from `vendor/` and loaded only when the 3D view is used. Fonts (OFL) are served from `fonts/`.
Effects: no third-party requests except NASA imagery tiles, a strict `script-src 'self'` CSP, and a 2D/table first view
that needs no library at all. SRI is no longer needed for same-origin files. Alternative kept in reserve: jsDelivr with SRI.

## 2026-12-19 · 2D fallback is plain SVG, not a mapping library
An equirectangular SVG map with pan, zoom, pinch and keyboard control fits in about 100 lines and adds no dependency.
Leaflet or MapLibre would add 40 to 200 KB and, for MapLibre, need WebGL, which is the thing that failed.

## 2026-12-19 · Release ID covers required datasets only
Optional files (archive index, corrections) are written after the archive snapshot records the release ID; hashing only
the required datasets keeps the ID stable across that step.

## 2026-12-19 · Trends: 3-day tolerance, 13 samples, explicit nulls
A weekly sample uses the observation on that date or up to 3 days before (hourly runs occasionally miss a day). Longer
gaps are `null`. Changes are offered for 7, 30, 84 and 365 days only when both ends exist with the same methodology.

## 2026-12-18 · Learned combiner not enabled
Blind 5x5 CV F1 0.44 ± 0.15 vs 0.42 ± 0.15 for the deployed rules + AI pass: not a significant gain.
