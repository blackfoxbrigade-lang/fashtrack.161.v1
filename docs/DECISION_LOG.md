# Decision log

Newest first. Each entry: decision, why, alternatives considered, how to reverse.

## 2026-12-21 · US Congress through the official API, key as a secret
The owner obtained a free api.data.gov key. It is stored only as the repository secret `CONGRESS_API_KEY`, passed to
the pipeline step's environment and sent in the `X-Api-Key` header (not the URL, so it cannot reach logs, caches or
published data). The owner will replace it with a fresh key at the public launch. Only bills and joint resolutions
are read (simple and concurrent resolutions cannot become law); the stage comes from the latest action because the
list endpoint carries no history, and the action text is shown as the status. Without the key the jurisdiction is
left out, not reported as a failure. Alternatives: GovTrack (refused automated requests with 403); ProPublica's
Congress API (discontinued). Reverse: remove `US` from the legislation jurisdictions.

## 2026-12-21 · Office-holders from Wikidata instead of hand-kept names
Hand-kept names (Trump, Rubio, Hegseth, Noem, Vance) went stale the day an office changed hands and broke the rule
that nothing is maintained by hand. Heads of state and government come from Wikidata's P35 and P6 statements without
an end date (holder alive; most recently started wins; more than three undated holders means the office is left out),
and named offices from the holders' own "position held" statements. A family name alone matches only if no other
office-holder shares it, it is not very common and it is not a place; a person heading several states is matched by
citizenship. Names now also place a headline that names no country, before the outlet's home country is used,
because the acting government is the more specific fact. Alternatives: news-based leader extraction (unreliable);
keeping the list by hand (stale). Reverse: `set_leaders([])` restores institution-only attribution.

## 2026-12-21 · Municipal pilot reads agenda titles only
Region of Waterloo and Kitchener publish agendas through eSCRIBE, whose robots.txt excludes only one unrelated
crawler. Only item titles and links are read, so no resident's name, address or delegation text is stored; procedural
items are dropped; past agendas are read once and upcoming ones again only when the meeting is within two days, at
most 6 pages per municipality per run, 6 seconds apart, stopping at the first refusal or "too many requests" answer
(Kitchener answered 429 to the first, faster run). Agenda items get their own stage ("on a municipal agenda") because a subject
listed for discussion is not a decision. Alternatives: minutes (later, needs decision parsing); the municipal open-data
portals (no agenda feed). Reverse: remove `CA-ON-WR` and `CA-ON-KIT` from the legislation jurisdictions.

## 2026-12-21 · FARA registrants published only with positive organisational evidence
An independent test showed "Alex Example" accepted as a firm, and the live map carried at least one personal name.
Negative patterns cannot prove a name is an organisation, so the rule is now positive: an organisational word, a
partnership form with named partners, several named partners, or a coined company name. A legal suffix alone does not
count. Everything else is held out of every public file and listed for the owner by registration number only. The
cost is coverage: some genuine firms named like people are held (for example single-surname LLCs) until the owner
confirms them in `config/fara_organisations.json`. Alternatives: a first-name dictionary (culturally narrow, still
guesswork); FARA's registrant file (it has no entity-type field). Reverse: none intended; adjust `org_evidence`.

## 2026-12-21 · Relationship periods: merge only across gaps shorter than 31 days
Filings of one firm for one government are merged into periods; a gap of 31 days or more starts a new period, so an
interruption is never shown as continuous activity. 31 days absorbs re-filings and renewals. Reverse: `GAP_DAYS`.

## 2026-12-21 · Clustering v2: shared distinctive names, applied to the stored window
One US deportation order produced about 50 separate events, all attributed to Somalia, because headlines worded
differently never reached the token-overlap threshold and the only country named was the refugees' nationality.
Reports now merge (same country and type, within 3 days) when they share at least three words of which two are
distinctive names, or one name with substantial overlap; institution words ("Supreme Court", "Police") never count as
names, so separate rulings or protests involving one institution stay separate. Stories naming only a nationality
and an acting government's institutions go to that government. Both rules are re-applied to the stored 30-day window
each run, so current scores reflect them; archived daily scores are kept as published. Measured on the live store:
201 merges, 27 re-attributions, no change on the evaluation sets. Reverse: `CLUSTER_V` and `same_story` in
`pipeline/store.py`; `recheck_countries` in `pipeline/classify.py`.

## 2026-12-21 · Publication health states and release qualification
The publish gate used fixed floors (80 countries, 3 sources). It now uses five states from separately measured
signals (pipeline/health.py); only CRITICAL and INVALID block publication. Releases are cut only for the commit that
is deployed and live-checked. Thresholds are initial experimental values; the run history kept in state allows
recalibration. Reverse: restore the floors in `scripts/healthcheck.py`; trigger `release.yml` from CI again.

## 2026-12-21 · 3D network map on a plain canvas, with positions from the pipeline
The owner asked for the network map in 3D. Drawn with the canvas 2D API and a small perspective camera (no WebGL, no
library): about 1,000 nodes at most and about 3 ms a frame for the overview, so a GPU pipeline would add weight and
failure modes for nothing; three.js was already avoided for the globe's size. Positions come from the pipeline
(numpy, 3D Fruchterman-Reingold on governments, blocs and organisations; firms on a shell around their government),
cached in state by a hash of the graph and warm-started from the last layout, so every visitor sees the same stable
map without computing it. Alternatives: computing the layout in each browser (slower on phones, and the map would
change shape with every filter), a WebGL library (larger, harder to keep accessible). Reverse: "Flat" in the map, or
remove `xyz` from the published nodes (the browser then places nodes itself).

## 2026-12-21 · Bloc memberships merged into spells
Wikidata answers with duplicate and cross-product rows (two statements of one membership; every combination of
several start and end qualifiers). Overlapping spells of one country in one bloc are merged, a spell with an end date
beats an undated duplicate with the same start, and impossible spells (ending before they start) are dropped. Reverse:
remove `merge_memberships` from `parse_blocs` and `publish`.

## 2026-12-20 · AI pass on ONNX Runtime (float32)
bench-nli measured ONNX Runtime float32 at 1.32x torch's throughput with identical decisions on every labelled set
(largest probability difference 0.0001). Adopted for the English model (`nli.backend: "onnx"`), with a self-check on
load and an automatic fall-back to torch. ONNX INT8 was 2.8x faster but, like torch INT8, found nothing (recall 0):
rejected. The multilingual model stays on torch until measured (`nli.ml_backend`). Reverse: set `nli.backend` to
"torch".

## 2026-12-20 · Network map: documented connections only; no individuals; one rubric for every movement
The owner asked for a network map of connected and historically connected governments and groups, with funding and
connection types, and for ingesting information on right-wing groups and individuals across social and new media.
Built: a network of governments, blocs, registered firms and approved organisation profiles, where every connection
comes from a public record with its dates and source (Wikidata bloc memberships, US FARA registrations of firms acting
for foreign governments, and sourced `links` in owner-approved profiles, which can record funding). Not built:
(1) connections inferred from news co-mentions or by a model, because a co-mention is not a connection and an
inferred "funded by" about a named group is an allegation; (2) nodes for private individuals, or collection of
individuals' social-media activity, because WWAM's constraints exclude private individuals and automated allegations
about people, and social data stays aggregate; (3) collection aimed at one side of politics, because WWAM applies one
rubric to every government and movement: groups enter through what they do (the indicators: violence, attacks on the
press, courts, elections or minorities), and far-right groups that meet those criteria are covered like any other,
with ideology as a descriptive tag. Reverse: remove `pipeline/network.py` and the Network view; widening the scope to
individuals or to one ideology would need a new owner decision against these constraints and legal review.

## 2026-12-19 · AI pass: float32, one thread per core, INT8 rejected
Benchmark on a free runner: transformers 5 loaded the model in float16 (slow and erratic on CPUs); 2 threads beat 4 on
4-vCPU runners; dynamic INT8 was 1.6x faster but recall fell to 0 on every labelled set. Decision: float32, threads =
physical cores, INT8 off. Reverse: `nli.threads`, `nli.quantize` in config.json.

## 2026-12-19 · Coverage-bias model C runs in shadow mode only
Simulations favour C (duplicates and syndication counted once, real volume kept); exposure normalisation (B, F)
penalised free-press countries and pooling (E) invented pressure for silent countries. Switching needs at least 14 days
of live comparison and external agreement (COVERAGE_BIAS.md). Reverse: delete the shadow block in run.py.

## 2026-12-19 · Syndication is not corroboration (methodology 1.2)
A near-identical copy of a headline in the same cluster no longer counts as another independent outlet. This is a
correction of a counting defect, so it was applied to production with a methodology version bump (trends restart).

## 2026-12-19 · Human labelling page removed
Owner decision: no human labelling. `label.html` and its links were removed; the audit sample is kept for automated
monitoring. Existing labelled sets are kept and their AI-assigned labels are stated wherever they are quoted.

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
