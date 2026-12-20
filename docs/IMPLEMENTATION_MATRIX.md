# Implementation matrix: WWAM master directive (V1.2.1 → V2.0)

Status of every section of the external engineering directive (reference commit e101cac, 19 Dec 2026), checked
against the code at software version 1.3.0. Owner decisions that override the directive: no manual headline
labelling (all collection and classification automatic); corrections stay on GitHub Issues.

Status: **Done** (in production, tested), **Partial** (some parts in production; the rest listed), **Infrastructure**
(code ready, waiting for data or time), **Not started**, **Blocked** (needs something outside the project).

| ID | Requirement | Status | Implementation | Remaining | Acceptance / tests |
|---|---|---|---|---|---|
| 2 | Baseline and matrix | Done | This file; baseline in VALIDATION_REPORT.md | Keep current | `scripts/check_docs.py` in CI |
| 3.1 | Event-level multilingual corroboration | Done | `pipeline/languages.py`: anchored one-to-one matching in any other language, same-topic matches never counted, accidental rate by ±17-day date shift | Semantic multilingual similarity (needs a CPU-cheap model; measure first) | `LanguageTest` (6 scenarios: unrelated same-country, one-to-many, syndication, different cities, Cyrillic, accidental) |
| 3.2 | Language eligibility stability and versioning | Done | 7-state machine with logged transitions; `language_eligibility_version`; English-only comparable changes | — | State-machine test; `scripts/sim_language_gate.py` calibration published in LANGUAGES.md |
| 3.2 | Independent version identifiers | Done | Release manifest: methodology + fingerprint, structural baseline, classifier, geography, language eligibility, source config, schema, release id | — | Release tests |
| 3.3 | Confidence redesign | Done | Seven separately measured evidence dimensions (panel, compare, rankings, CSV); "coverage confidence" renamed reporting coverage | Calibrated numeric uncertainty where supported | e2e "evidence dimensions" check |
| 3.4 | Model C validation | Infrastructure | Shadow mode daily; 20 controlled scenarios incl. feed expansion, true-event sensitivity, coups; stricter adoption rule | Interim review 2 Jan 2027; recommendation not before 16 Jan 2027; Freedom House / RSF comparison | `scripts/compare_models.py` (deterministic) |
| 3.5 | Legacy outlet counts | Done | Flag in explanations; lower-bound series in `experimental.json`; originals kept | Expires by 18 Jan 2027 | Fixture run |
| 3.6 | Documentation consistency | Done | `scripts/check_docs.py` in CI; fixed feed counts, version, methodology 1.3 | Extend to more claims as found | CI |
| 4.1 | Article and event separation | Partial | Stable event ids, articles / independent outlets / syndicated copies counted separately, first report and last update, evidence status, scoring contribution | Follow-up developments, related events, primary documents as separate records | Evidence tests |
| 4.2 | Source independence engine | Partial | Source registry with licence, coverage, language, health (`sources.json`); syndication detection | Parent-organisation and wire relationships (documented ownership data needed) | Registry check in CI |
| 4.3 | Clustering benchmarks | Partial | Headline-token clustering plus near-copy detection | Benchmark against TF-IDF / MinHash / embeddings; false-merge and false-split rates | — |
| 4.4 | Lifecycle and contradictions | Partial | Possible follow-up reports linked (reversal, confirmation, dispute, correction; two shared names); never auto-resolved; corrections log | Non-English follow-ups; reviewed evidence states | `test_followups_need_names_and_a_development` |
| 4.5 | Evidence explorer | Done | `#/ev/YYYY-MM/<id>`: reporting, geography, classification basis, weight and approximate share, limitations, JSON, print, citations | Filter news by evidence status: done; selecting a score change to reach its events: from the briefing and country lists | e2e event-page checks |
| 4.6 | Primary-source library | Partial | Canadian federal bills (LEGISinfo) with official links | Court judgments, regulations, reports; broken-link monitoring | Legislation tests |
| 5.1 | Multi-method validation | Partial | Cross-model comparison, geography stress tests, blind holdouts (AI-labelled, stated as such), cross-language agreement with accidental rate | Time-, publisher- and event-separated splits; translation consistency | EVALUATION.md |
| 5.2 | Classifier optimisation | Partial | Rules + zero-shot cascade; classical baselines benchmarked; INT8 rejected by measurement | SetFit / small fine-tuned encoders (needs training data without manual labels) | MODEL_COMPARISON.md |
| 5.3 | CPU optimisation | Partial | Float32 tuned threads, cache, backlog, interleaving by country and outlet, rules-only fallback, degraded status shown | ONNX Runtime benchmark | `bench-nli.yml` |
| 6.1 | Permanent historical archive | Partial | Daily score snapshots (with indicator contributions and coverage counts), event records (sharded), briefings; storage forecast; state guard against loss; daily 30-day backups with a restoration drill | Longer-term off-site copies | Archive tests, `StateGuardTest`, `backup.yml` |
| 6.2 | Historical interface | Partial | Past-dates ranking with day selector and CSV; change-since-a-day and score-on-a-past-day map layers with a timeline slider and playback (never interpolated); compare chart; briefing archive by date | Side-by-side maps | e2e |
| 6.3 | Deterioration and recovery | Infrastructure | Model D shadow; recovery shown separately | Needs 28 days of history (mid-January 2027) | Simulations |
| 6.4 | Early warning | Not started | — | Experimental only, after 6.3 has history; activity notices before warnings | — |
| 6.5 | Recovery tracking | Partial | Recovery tags, announced vs implemented, never offset | Adoption / implementation / reversal stages | Indicator tests |
| 7.1 | Federal Canada legislation | Partial | Bills, stages, categories, Royal Assent | Bill text, votes, coming-into-force, regulations | Legislation tests |
| 7.2 | Provinces and territories | Partial | Ontario (stages, steps, recorded votes, time allocation and closure), Alberta (stages, Royal Assent, coming into force) and British Columbia (readings, Royal Assent, chapters, dissolution) Quebec (stage dates, recorded votes, assent, chapter, coming into force, exceptional procedure), Manitoba and Saskatchewan (PDF status tables), New Brunswick, Nova Scotia (status table plus stage dates from bill pages, 10-second crawl delay respected), Newfoundland and Labrador (progress table: every stage date, amendments, chapter), Nunavut; fast passage from official dates, supply and loan bills excepted | Prince Edward Island (search form only; its webform is not submitted automatically), Yukon (bot challenge, not worked around), Northwest Territories (refuses automated requests with 403) | `OntarioTest`, `AlbertaTest`, `NovaScotiaNewfoundlandTest` |
| 7.3 | Municipal pilot (Waterloo Region) | Not started | — | Council agendas and minutes; privacy filtering of residents' details | — |
| 7.4 | International legislation | Not started | Adapter architecture exists (`legislation.collect`) | UK, US, EU, Germany, France, Australia, NZ | — |
| 8 | Institutional capture monitor | Partial | Institution watch (experimental, descriptive): actions against nine kinds of institution named together in a headline; per-country 30-day counts, event pages, `institution:` search | Non-English headlines; timelines per institution; review of matches by an outside panel | `InstitutionWatchTest`, e2e |
| 9 | Expanded indicators | Partial | 5 scored + 10 descriptive + recovery, never double-weighted | Definitions for the listed new indicators before any weight | INDICATORS.md |
| 10.1 | Source expansion | Partial | 184 feeds, measured coverage gaps | Africa, Latin America, Asia, Pacific by measured gap | Registry check |
| 10.2 | Language expansion | Partial | 10 collection languages | Further languages by source availability and CPU cost | — |
| 10.3 | Geographic quality | Partial | Gazetteer rules, ambiguity fixtures, geography gate; boundary audit; Kenya and DR Congo provinces replaced from geoBoundaries | Boundary versioning; disputed-territory notes | `geo_eval.py --gate` |
| 11.1–11.3 | Explore / Monitor / Research modes | Partial | Map, 2D, table, profiles; briefing, watchlist, since-last-visit; data, archive, evidence, citations | Grouped navigation by mode; regional profiles | e2e |
| 11.4 | Daily briefing | Partial | Deterministic global briefing with seven-day summary, by-region table (UN M49) and watchlist section; archive, Atom, print, JSON, cite | Country and monthly versions | Briefing tests, e2e |
| 11.5 | Since last visit | Done | Local snapshot; mark as read; disable; clear | Preferred indicators | e2e |
| 11.6 | Watchlist and saved research | Partial | Countries; JSON export/import; clear | Saved searches, events, collections | e2e |
| 11.7 | Advanced search | Partial | country, region, indicator, institution, place, after, before, outlets, source, lang, evidence; shareable URLs, saved searches, CSV export | stage: and search across legislation | e2e |
| 11.8–11.9 | Profiles and comparison | Partial | Tabs, explanation, evidence dimensions, 30-day event history, UN sub-region; region filter in rankings; compare 2–5 with CSV and warnings | Regional profiles; printable comparison | e2e |
| 11.10 | Map layers | Partial | Overall, structural, pressure, each indicator, reporting coverage, recovery | Layers only where validated data exists | e2e |
| 11.11 | Mobile and PWA | Partial | Responsive, offline release, reduced motion | Bottom navigation, font size, data-saving mode | e2e mobile checks |
| 11.12 | Accessibility and localisation | Partial | axe on 15 views, keyboard, table mode | Manual WCAG checks (person needed); French interface | a11y.js |
| 12 | Research exports | Partial | CSV, JSON, GeoJSON (places), Atom (global, per country, briefing), citations, release manifest, JSON Schemas checked in CI | Research packages | `validate_schemas.py` |
| 13 | Organisation profiles | Done (workflow) | Owner one-click approval; nothing published automatically | Relationship graph (documented links only) | Approval tests |
| 14 | Frontend modularisation | Done | `modules/evidence.js` (event pages, briefing), `modules/globe3d.js` (3D renderer) and `modules/views.js` (data, corrections, compare, legislation, review) split out as classic scripts sharing one scope, no build step; the last two load on first use with content-hashed URLs and are precached for offline use. Start-up JavaScript down from 118 KB to 88 KB (40 to 29 KB compressed) | — | e2e, resilience (module load failures) |
| 15–24 | Operations, qualification, sequencing | Partial | Pinned actions, timeouts, health checks, live check, release verification, state guard, daily backup and restoration drill | Full scenario list (section 16) | RUNBOOK.md |
