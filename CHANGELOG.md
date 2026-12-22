# Changelog

## Unreleased

* **US Congress in the legislation monitor.** Bills and joint resolutions whose titles touch civil liberties, from the
  official Congress.gov API, with their latest action and a link to Congress.gov. The stage is read from the latest
  action (for example "passed one chamber"). It switches on once the `CONGRESS_API_KEY` repository secret exists;
  without it the US is left out rather than shown as failing. The key travels only in a request header.
* Stage names now fit both Westminster and US procedure ("Enacted: Royal Assent or signed into law").
* **Dependency audit.** A Pillow vulnerability published today (CVE-2026-137940, in a feature WWAM never uses; no fix
  released yet) is accepted with a guard: the security check fails if that feature is ever used. The secret scan now
  also catches API keys written into URLs or request headers.

## 1.18.0 — 21 Dec 2026

* **Leadership changes followed automatically.** Current heads of state and government of every country, and a few
  configured offices (such as the US Secretary of State), now come from Wikidata each day and identify the acting
  government in a headline ("Milei decrees...", "Orbán government bans..."), including headlines that name no
  country. The previous hand-kept names are gone: when an office changes hands, the new holder starts counting and the
  former holder stops. A family name shared with another office-holder or very common matches only as a full name; a
  person heading several states is matched by citizenship. The list is published (`data/leaders.json`).
* **Bans on protests, marches and gatherings are now recognised** (they were missed entirely), and bans on Pride
  marches count as minority-rights events. A protest that calls for some other ban is not an event.
* **Municipal pilot: Region of Waterloo and City of Kitchener.** Council and committee agenda items whose titles touch
  civil liberties (policing, public order, surveillance and so on) appear in the legislation monitor and the document
  library, linked to the official agenda. An agenda item is a subject for discussion, not a decision; never scored.
* **Feed language check.** A feed whose headlines are clearly in a different language from its configuration is read
  in the language its headlines are in (so its stories are not silently missed) and listed on the Data page.
* **Save the network map as a picture.** "Save image" writes the current view (3D as PNG, flat as SVG) with its
  caption, the date and the sources printed on it, ready to print or cite.
* **French interface** (Français, in the header, in More and on the Data page): navigation, page titles, headings,
  labels, buttons and settings in French, remembered in this browser; the page's language is set for screen readers.
  Headlines, sources, names and longer explanations stay in their original language, and classification never depends
  on the interface language. Other languages can be added as one file (`web/i18n/<code>.json`).
* **High-contrast setting** (light and dark), with underlined links.
* **Document library** (Research → Documents): every bill in the legislation monitor and every reported development
  published on an official site, searchable by title and publisher, with a permanent identifier, the history of each
  bill's stage (a timeline that grows each run), and a regular check that the link still works (a few documents per
  run, oldest check first). Documents are linked, never copied.
* **Official sources recognised more widely:** government domains ending in gov.uk, gouv.fr, gob.mx, govt.nz, go.jp and
  canada.ca now count, as well as .gov, .mil and gc.ca. This affects the "official source" lifecycle state, the
  sensitivity explorer's official-only option and the document library; no score uses it.
* **Sources checked and not used:** the GovTrack API (403), Australia's Parliament (blocked by its firewall), the EU
  Legislative Observatory feed (not found) and EUR-Lex (challenge page) refused or failed automated requests from
  GitHub's runners; none was worked around. The Region of Waterloo's and Kitchener's council portals answered: the
  municipal pilot is being assessed.

## 1.17.0 — 21 Dec 2026

* **Navigation by purpose:** the menu is grouped into Explore (map, rankings, compare, network), Monitor (briefing,
  news, laws) and Research (data, method); every existing address still works. On phones a bottom bar (Map, Monitor,
  Search, Research, More) replaces the top menu, and More lists every page and the display settings.
* **Display settings:** text size (standard, large, larger) and a data-saving mode (flat map and flat network drawing,
  no satellite imagery), stored in this browser only; on the Data page and in More.
* **Network map over time:** an "As of" year slider and Play button show the connections active in each year from
  their recorded periods (an interrupted relationship disappears during its gap); filters for ended connections only
  and for a region.
* **Citations** now include the WWAM application version.
* **Transparency page** (Research → Transparency): the latest release and its integrity checks, every version
  identifier, publication health with run-by-run charts of items collected and feeds answering, reporting by region
  (with the high-risk countries that have no reports), languages and their corroboration, how stories were classified
  and how many are corroborated, corrections, the observation period, network and legislature coverage. Built only
  from the release's own files.
* **UK Parliament in the legislation monitor:** bills from the official Bills API (public, no key), with their stage
  in either House, withdrawn and defeated bills, and Royal Assent; the first legislature outside Canada. Title patterns
  now also recognise "public order", "investigatory powers" and "policing".

## 1.16.0 — 21 Dec 2026

Deployed and live, but not published as a GitHub release: the release workflow refused it because CI failed on a
test that needed an optional benchmark library (scipy) the CI runner does not install. The test now skips that
step when scipy is absent. The qualification worked as designed: no release without passing CI.

* **Score sensitivity explorer** (new Sensitivity tab on every country): recomputes the score in the browser under
  documented alternative conditions (without syndicated-only reports, rules-classified reports only, corroborated
  reports only, official sources only, English only, a 7- or 14-day window), showing the published score, the
  recalculation, the difference, the reports used, the event points per indicator and the countries that change most
  worldwide. It uses the exact published scoring inputs (`data/sensitivity.json`, loaded on demand) and states how
  many published scores it reproduces with no condition set (all 177 on the live data). Shareable addresses
  (`#/c/IND/Sensitivity/corr,w14`). Experimental: nothing here changes a published score.
* **Accidental-agreement controls for language corroboration:** ten temporal controls (dates shifted 10, 14, 17, 21
  and 24 days either way) instead of two, counting only shifts that the collected period allows. With too little
  history the control is "incomplete": no net rate is given and a language neither qualifies nor loses its state, so
  the short history since 18 December can no longer make the accidental rate look low. Matching is now independent of
  input order (ties broken by story id).
* **Event lifecycle:** every story carries a lifecycle state derived each run from recorded facts: retracted, corrected
  or superseded (corrections log), disputed or possibly reversed (a later related report; never resolved
  automatically), supported by an official source, independently corroborated or unconfirmed.
* **Firefox and Safari's engine in CI:** a cross-engine smoke test (`tests/e2e/engines.js`) of the core views in
  Gecko and WebKit runs on every push, reported while the first results come in.
* **Matching benchmark** (`scripts/bench_matching.py`): the production greedy matching against an exact
  maximum-weight matching. On the live data both find the same 5 cross-language matches with the same partners, and
  the result does not depend on input order. Greedy stays in production: where they differ it can only find fewer
  matches, which is the conservative direction.

## 1.15.1 — 21 Dec 2026

Critical repairs (directive section 3) and the fixes from the 21 December release-readiness audit.

* **Network privacy: organisations only, by positive evidence.** A FARA registrant is published only when its name shows
  it is an organisation (an organisational word, a partnership form with named partners, several named partners, or a
  coined company name). A legal suffix alone is not enough: "Alex Example LLC" is held. Held registrants never reach
  the map, the JSON or CSV files, the research package or search; they are listed for the owner by registration number
  only (never by name) and counted by reason in `fara_audit`. On the current FARA file: 647 firms published, 258
  registrations held (142 personal "Last, First" names, 80 person-named companies, 33 with no organisational evidence,
  2 sole practitioners, 1 with a personal title). The owner can confirm organisations in `config/fara_organisations.json`.
* **Network periods kept separate.** A firm that represented a government in 2011–2012 and again from 2024 now shows
  "2011–2012, 2024–present", not "2011–present". Filings closer than 31 days are one period; longer gaps are kept. Each
  relationship and each period has a stable identifier, each government principal keeps its own dates, and every
  relationship states its evidence, date precision and last verification. 71 FARA relationships on the current file
  had a gap that the old merge hid. CSV downloads now have one row per period.
* **Strict release manifests.** `release.verify` rejected nothing when given `{}`; it now requires a known schema, a
  well-formed release ID that matches the generation time and the required files, every version identifier, every
  required dataset, valid sizes and checksums, one generation, an explicit valid state, and no leftover temporary file.
  Duplicate keys are rejected. 9 negative regression tests.
* **Publication health states.** Each run is HEALTHY, MINOR, SIGNIFICANT or CRITICAL DEGRADATION, or INVALID, from
  separately measured signals: baseline countries scored, normally responsive feeds that answered, collection volume
  against the median of recent runs, GDELT, languages, regions with recent stories, and failures concentrated in one
  region or language (shown as a possible blackout, never as calm). CRITICAL and INVALID keep the last good release
  live; other states publish with their reasons in the status line and on the Data page (`data/health.json`).
  Thresholds are experimental and checked by controlled simulations.
* **Releases only after a successful deployment.** The release workflow now runs after the live check and publishes
  only if the deployed commit (the new `build.json`) is the candidate, CI passed on it, the live version and the
  changelog agree, publication health is acceptable and a rollback point exists. Pre-release versions (-alpha, -beta,
  -rc) are published as pre-releases; -dev never. Deprecated or withdrawn versions are labelled from
  `config/release_status.json`.
* **Fewer duplicate and misplaced stories.** Reports of one development are now merged when they share distinctive
  names (for example "Rubio … Somali refugees" in differently worded headlines), not only near-identical wording; the
  rule is applied to the stored 30-day window too. On the live data this merged 201 duplicate reports (one deportation
  order had been counted about 50 times). Stories that name only a nationality ("Somali refugees") and an acting
  government's institutions ("Rubio", "ICE", "Home Office") are attributed to that government (27 stored stories
  moved). A data-processing change, not a political one: archived scores are unchanged.
* **Classification fixes:** lifestyle and celebrity headlines excluded ("a pixie cut that broke the internet" was filed
  under Media); internet cuts recognised by phrase, not by any "cut" near "internet"; a junta named in a combat report
  is not a rule-of-law event; a court dismissing a case is ordinary judicial work. No change on any evaluation set.
* **Country names:** six scored countries (São Tomé and Príncipe, Vanuatu, Barbados, Vatican City, Solomon Islands,
  Seychelles) and 30 governments on the network map showed ISO codes; former states are named as such.
* **Coverage of silent high-risk countries:** 15 new feeds checked from GitHub's runners: Enab Baladi, Syria Direct, The
  Syrian Observer and North Press Agency (Syria), Daily NK and NK News (North Korea), Libya Herald and Libya Review,
  SOS Médias Burundi, Human Village (Djibouti), Lefaso.net (Burkina Faso), Turkmen.news, 14ymedio and Diario de Cuba,
  Corbeau News (Central African Republic). 220 feeds in all. Two candidates refused automated requests (403) and were
  not added.
* **Faster start:** the network data (393 KB, a third of the start-up data) now loads only when the Network tab opens.
* **Findable and shareable:** every page sets its own title; links show a preview image; a static, indexable page per
  scored country (`country/<ISO3>.html`) with its score, indicators and latest headlines; a sitemap of all of them.
* **Authoritative facts:** `data/about.json` each run (version, commit, every version identifier, sources configured and
  answering, languages, countries scored, legislatures, network coverage, observation period, health); the README facts
  table is generated from the repository and checked in CI. The MIT licence and the data licence are now separate files
  (`LICENSE`, `LICENSE-DATA.md`), so GitHub recognises the code licence; sources and reuse terms completed
  (`docs/DATA_SOURCES.md`, `docs/DATA_LICENSING.md`).

## 1.15.0 — 21 Dec 2026

* **3D network map.** The network map is now drawn in 3D: governments, blocs and registered firms float in space,
  joined by their documented connections, with depth shading so near nodes read first. Drag to turn it, scroll or
  pinch to zoom, hover for a name, select any node to fly to it: its connections then gather on a shell around it,
  grouped from the top by kind (blocs, governments, organisations, firms) and labelled. Arrow keys turn it and plus and
  minus zoom; the map turns slowly on its own until touched, never when the system asks for reduced motion, and stops
  drawing whenever it is off screen. Positions are computed once in the pipeline (a 3D force layout of governments and
  blocs, with each government's registered firms on a small shell around it) and only recomputed when the graph
  changes, starting from the last layout so the map keeps its shape from week to week. No WebGL and no library: a
  canvas of about 3 ms a frame for the full overview. The flat drawing stays one tap away ("Flat"), and the list
  beside the map remains the complete, accessible record.
* **More accurate bloc memberships.** Wikidata often states one membership twice (on the country and on the bloc, or
  with dates of different precision), and several start and end dates on one statement came back as every
  combination. Spells are now merged: NATO shows its 32 members once each (it listed 42 rows), and impossible spells
  such as "joined 2006, left 2002" are dropped. Left-and-rejoined spells stay separate. 537 rows became 459.
* **A calmer, clearer front end.** A compact dark header with the live status beneath it; wider pages with serif
  titles and standfirsts; a pressure scale under every country score (the five bands from Low to Severe, with a mark
  at the score) on the map panel and in country briefs; news story kinds marked in the same colours as the activity
  chart; filter syntax folded behind "How to filter"; firmer table headings; day headings in the serif instead of
  spaced capitals. Dark theme and mobile layouts tuned to match.

## 1.14.0 — 20 Dec 2026

* **Network map** (new tab): documented connections between governments, blocs and organisations, current and
  historical. Sources: country memberships of 27 security, political and economic blocs with their start and end
  dates (Wikidata, for example the CSTO, the SCO, BRICS, the Alliance of Sahel States, NATO and ECOWAS); about 800
  firms registered in the United States to act for foreign governments, ministries or embassies since 2010 (US Justice
  Department FARA records: paid lobbying, public relations or legal work, with the principals and dates as filed); and
  sourced links in owner-approved organisation profiles (funded by, affiliated with, allied with, owned by, split
  from). Overview of blocs and member governments coloured by WWAM score, or focus on any government, bloc or firm to
  see its connections with dates and sources; ended connections on request; CSV download; shareable addresses
  (`#/network/<id>`). Nothing is inferred from news reports, no private individual is shown, and nothing here
  affects a score (DECISION_LOG, 20 Dec 2026).

* **AI pass 32% faster**: the English classifier now runs on ONNX Runtime (float32), measured on the runner at 1.32x
  the throughput of torch with identical decisions on every labelled set, so about a third more headlines are judged
  in the same time budget. It checks itself against torch when it loads and falls back to torch on any problem. INT8
  was measured again through ONNX Runtime: 2.8x faster but it found nothing (recall 0), so it stays off.
* **Faster legislation refresh**: the eleven legislatures are now read several at a time instead of one after another
  (each site still gets its own pauses, such as Nova Scotia's 10-second crawl delay). On the runs that refresh
  legislation, that part took about 8 minutes; it is now bounded by the slowest single legislature.
* **21 new sources for under-covered, high-risk countries**, chosen from the coverage gaps WWAM measures and checked
  by the diagnose workflow: Zerkalo (Belarus, Russian), Asia-Plus (Tajikistan), Kun.uz and Gazeta.uz (Uzbekistan),
  Kloop (Kyrgyzstan, Russian), Eurasianet and JAMnews (Central Asia and the Caucasus), Laotian Times, The Vietnamese
  Magazine, Ethiopia Insight, Radio Tamazuj (South Sudan), Iwacu (Burundi), The Chronicles (Rwanda), Mimi Mefo Info
  (Cameroon), Egyptian Streets, Doha News (Qatar), Tchadinfos (Chad, French), Guinéenews (Guinea, French), Burkina24
  (Burkina Faso, French), Divergentes (Nicaragua, Spanish) and Diario Rombe (Equatorial Guinea, Spanish). 205 feeds
  in all. Nineteen other candidates were not added: eight refused automated requests (403), which WWAM never works
  around, and the rest had no feed or an unreadable one.

## 1.13.0 — 20 Dec 2026

* **Country briefs**: every country page has a Brief tab, a printable and citable one-page summary assembled in the
  browser from published records only: the score and its parts, the reasons for the latest change, reported
  developments over 7 and 30 days by indicator (with how many were independently corroborated), the most significant
  reports linked to their evidence pages, the institution watch and other descriptive indicators, and the limits that
  apply. Print, download (JSON) and citation formats included; shareable at `#/c/<ISO3>/Brief`.
* **Research package**: the Data page offers the whole release as one ZIP (`data/wwam-release.zip`: all datasets, the
  daily archives, schemas, and a README with release id, licence, citation and SHA-256 checksums); `CITATION.cff`
  added to the repository.
* Fixed: opening a data file in the browser (CSV, JSON, feed) could replace the copy of the page kept for offline use,
  so the app might not open offline afterwards. The service worker now stores only the page itself. A resilience test
  reproduces the old behaviour and checks the fix.
* Fixed: Kosovo is scored but its map shape carried no country code, so it was drawn grey and could not be opened
  from the map; it now shows its score. The Method page and KNOWN_LIMITATIONS (L23) state how disputed territories are
  drawn and scored.
* **Sturdier feed reading**: a feed with stray control characters, bare ampersands or HTML-only entities (such as
  `&nbsp;`) is repaired and read instead of being dropped for the run (France 24's feed was failing this way).
* **Search finds bills**: the search box also lists tracked bills (number, title, legislature, stage); choosing one
  opens the legislation page filtered to it.
* **Releases are automatic** (owner-approved): when CI passes on a new version, the `release` workflow tags it and
  publishes a GitHub release with the changelog section as notes.
* **Lighter globe imagery**: the satellite image is also published as WebP (about a quarter smaller, JPEG kept as the
  fallback), and the 4K version loads only when someone zooms in; most first visits download about 2.2 MB less.
  The live check now enforces a first-visit budget (1.8 MB including the 3D library, data ready within 3 s).
* **Phones**: every section of the menu is visible (it wraps onto a second line instead of scrolling sideways out of
  view), and the map's zoom hint moved to the top so it no longer covers the legend.
* The country page's tabs wrap onto a second line instead of running off the edge of the panel.

## 1.12.0 — 20 Dec 2026

* **Map playback**: a new map layer, "Score on a past day, as published", and a timeline above the map for it and
  for "Change since a past day": a slider over the archived days and a Play button that steps through them in order
  (slower with reduced motion). Each day shows exactly what was published that day; days without a snapshot are
  skipped, never filled in, and a day scored with an earlier methodology is labelled as such.
* **Security checks in CI** (`scripts/check_security.py`, see SECURITY.md): strict CSP, no inline scripts or
  handlers, links from data sanitised, new-tab links with `noopener`, the bundled 3D library checked against a pinned
  SHA-256, actions pinned to commit SHAs, token permissions declared, no event text written straight into workflow
  scripts, no committed secrets; plus `pip-audit` of the production dependencies (no known vulnerabilities today).
  It found one issue, now fixed: a manual-run input of the diagnose workflow was written into a shell command instead
  of being passed through the environment (only people with write access could set it).
* **Monthly briefing**: the briefing has a "This month so far" section (developments, corroboration, recovery, by
  indicator, most reported countries, and score changes since the month's first archived day when the methodology is
  the same).
* **Legislation search**: `stage:` (e.g. `stage:enacted`), `in:` (a legislature, e.g. `in:ontario`, `in:NS`), `after:`
  and `before:` (date of the latest step), and the search is kept in the address (`#/legislation/<search>`) so it can
  be shared.
* Fixed: the briefing's seven-day summary counted only the 600 newest published stories (about two days); it now
  counts every stored event of the week.
* **External comparison with Freedom House** (validity check, never an input): once a week WWAM ranks its country
  scores against Freedom House's latest Freedom in the World scores (political rights plus civil liberties, read from
  Our World in Data's copy and kept only in memory) and publishes only the statistics, on the Data page and in
  `data/validation_external.json`. First result on live scores (170 countries, Freedom House 2025): rank correlation
  0.944 for the overall score, 0.956 for the V-Dem baseline, and 0.09 for the recent event adjustment, which measures
  something different by design. The countries ranked most differently are listed as prompts to look, not as errors.
  RSF is not compared yet: the only machine-readable copy found ends in 2021.
* **Institution watch map layer** (experimental, descriptive): colours countries by the number of reported actions
  against institutions in 30 days; tooltips name the institutions.
* **Faster start-up**: the 3D globe renderer and the pages opened less often (data, corrections, compare,
  legislation, profile review) moved into two modules that load on first use, so the script every visit downloads
  fell from 118 KB to 88 KB (40 KB to 29 KB compressed); phones on the 2D map never download the 3D code. Module URLs
  carry content hashes, both modules are kept for offline use, and a failed module download shows a retry button
  (or, for 3D, falls back to the 2D map).

## 1.11.0 — 20 Dec 2026

* **Institution watch** (experimental, descriptive, never scored): headlines that report an action against a named
  institution (courts and judges, electoral bodies, prosecutors, auditors and anti-corruption bodies, the central bank,
  the public broadcaster, the statistics office, the civil service, the legislature), such as a dismissal, purge,
  suspension, takeover, raid or court packing, are marked; the action and the institution must appear together.
  Shown per country (30 days) on the country page, on event pages, and searchable with `institution:`. Dissolving a
  parliament before an election and removal from a case are not counted. Matched 3 of about 2,700 sampled real
  headlines, all correctly.
* **Safer state** (operations): a state guard runs before every save and refuses to replace the stored state if
  archived days, briefings or event records, or any country's score history, would be lost, or if a file is
  unreadable; the previous state is then kept and nothing is deployed. A new daily workflow keeps a 30-day backup of
  the state and runs a restoration drill (offline rebuild from the backup alone, checked by the publish gate, the
  schemas and the guard).
* **Nova Scotia and Newfoundland and Labrador legislatures** (tenth and eleventh). Nova Scotia: the session's
  status table (type, status, last activity, sponsor's party), with stage dates from each bill's status page,
  fetched only when its status changes, at most 8 per run and 10 seconds apart as the site's robots.txt asks;
  non-commercial reproduction permitted. Newfoundland and Labrador: the current session's Progress of Bills table
  (every stage date, whether amended, statute chapter), found from the Bills index; excerpts may be cited for research
  and review with credit, and the printed version remains the official one. The Northwest Territories' site refused
  automated requests (403) and is left alone; Prince Edward Island offers only a search webform, which WWAM does not
  submit automatically.
* Subject rules made stricter where they matched the wrong thing: "House of Assembly" is not protest and assembly;
  emergency departments, emergency care, emergency health and ambulance services and "911" are not emergency powers;
  "accessible child care" is not an equality subject (accessibility and disability laws still are); "cross-border"
  is not border security. Added 2SLGBTQ+/LGBT and sexual orientation to equality and minority rights. None of the 176
  bills already tracked changed category. Loan acts (borrowing authority) join supply bills as money bills excluded
  from "fast passage".
* **Regions** (UN M49, five regions and their sub-regions): the daily briefing has a by-region table (developments,
  corroborated, countries, score moves, most reported); rankings can be filtered by region; news search takes
  `region:Africa` or `region:"Western Asia"`; each country page names its sub-region; `countries.csv` gains `region`
  and `subregion` as its last two columns. Regions group and filter only and are never part of a score. Taiwan and
  Kosovo, which M49 does not list, are placed geographically, as `geo/regions.json` states.
* **Country event history**: a country's Events tab, and News when one country is selected, now list its stories of
  the last 30 days (from a small
  per-country file, `data/events/countries/<ISO3>.json`, loaded when needed) instead of only those in the
  latest 600 events overall, which at current volume reach back about two days.
* Fixed: a language first reported after the day's eligibility check was missing from the language report until the
  next day; it is now listed as "collecting" straight away.

## 1.10.0 — 20 Dec 2026

* **Faster start-up** (optimisation): `countries.json`, which every visit downloads, no longer carries the full score
  breakdown; it keeps scores, trends, evidence dimensions and things to watch (about half the size). The breakdown
  (indicators, recency, limits, reasons for changes) moved to `data/explain.json`, loaded the first time someone opens
  a country's Explain tab or an event page. Same field names; documented in docs/API.md, with a new schema.
* **New Brunswick and Nunavut legislatures** (eighth and ninth): New Brunswick's bill list is read page by page until
  the session changes (introduction date, type, sponsor, status; reuse permitted for research and reporting, not as
  an official version). Nunavut's table gives every stage date; no reuse terms are published, so only factual
  metadata is used, with credit.
* Fixed: links that name a country tab (`#/c/RUS/Explain`, used by the "evidence" link and citations) opened the map
  instead of the country's Explain tab.
* Fixed: after a deploy, browsers could keep running the previous app.js for up to 10 minutes (GitHub Pages caching)
  alongside new data. Script URLs now carry a hash of their content (`app.js?v=…`), stamped at deploy and in the test
  build, so a page always loads the scripts that match it.
* Probed and not added: Yukon's site answers automated requests with a bot challenge (not worked around); the
  Northwest Territories' page failed to load from GitHub's runners; Nova Scotia's bill page moved; Prince Edward
  Island offers only a search form; Newfoundland and Labrador's progress table is not in the page. Each needs another
  route first.

## 1.9.0 — 20 Dec 2026

* **Manitoba and Saskatchewan legislatures** (sixth and seventh): both publish bill status only as PDF tables, now
  read by word position with a small PDF library (`pdfplumber`, MIT, pure Python; if it is missing those two keep
  their previous records). Columns are located from each page's header row; page footers, section headings and
  formal bills are handled; bilingual Manitoba titles are cut to the English part. Saskatchewan's PDF changes name
  with each update, so the current link is found on the bills page every time; its coming-into-force codes (assent,
  Order in Council, specific date or event) are spelled out. Manitoba's copyright statement permits non-commercial,
  unaltered, acknowledged reuse; Saskatchewan publishes no reuse terms that WWAM could find, so only factual metadata
  is used, with credit. Tests use extracted word positions rather than copies of the PDFs.
* **Out-of-date province boundaries fixed** (directive 10.3, known limitation L8): an audit of boundary files
  against the gazetteer found two countries whose Natural Earth provinces are obsolete: Kenya (8 provinces abolished
  in 2013; 47 counties now) and the DR Congo (11 provinces; 26 since 2015). A new workflow replaces them with current
  geoBoundaries shapes, matched to the gazetteer's provinces by name and then by location, only when the licence is
  clearly open and at least 90 % of provinces match. The other mismatches found (Malta, Hong Kong, Singapore,
  Kuwait) are small territories where the difference is one of granularity, not an outdated map.

## 1.8.1 — 20 Dec 2026

* **Quebec stage dates**: each bill's stages page is read (at most once a day, never again once assented) for the
  dates of introduction, adoption in principle, committee, report and passage, recorded votes ("Vote: Pour 122,
  Contre 0"), assent, statute chapter and coming into force. Bills adopted under the exceptional legislative
  procedure (closure) are listed from that record whatever their title, and fast passage applies as elsewhere.

## 1.8.0 — 20 Dec 2026

* **History from the daily archive** (directive 6.2, first views): a "Past dates" tab in Rankings shows every
  country's score as published on any archived day beside today's, with the change only where the methodology was
  the same on both days, and a CSV download of that day. A new map layer colours countries by their change since a
  chosen archived day (fell 5+, fell 1–4, no change, rose 1–4, rose 5+, not comparable). Nothing is recalculated or
  filled in; the views grow as days are archived (two so far).
* **Quebec National Assembly** (fourth province): the session's bills with the Assembly's own "last stage completed"
  (in French), under the Assembly's terms (non-commercial, unaltered, credited). Stage dates are not collected yet.
  Quebec's 44th legislature began after the October 2026 election, so few bills exist so far.
* Fixed: titles naming the "National Assembly" or "Legislative Assembly" were classed as protest and assembly bills.
* Manitoba and Saskatchewan publish bill status mainly as PDF files, which WWAM cannot read without new
  dependencies; recorded as not covered.

## 1.7.0 — 20 Dec 2026

* **British Columbia legislature** (third province), from the data service the Assembly's own website uses (two
  requests every 6 hours). BC's 43rd Parliament was dissolved on 22 September 2026 and the 44th has no session yet, so
  the last session is shown and bills that did not receive Royal Assent are marked "not proceeded with" (they died
  on the order paper). Statute chapters are recorded for enacted bills. The service is undocumented: a change raises
  an error and the previous records are kept.
* **Legislature fetches retry sensibly**: a timeout or server error is retried on the next hourly run; a refusal
  (4xx, such as the 403 Ontario's site returned once on 20 Dec) waits for the normal 6-hour schedule and is never
  worked around. Previous records stay published meanwhile.
* **Fast passage no longer flags supply and appropriation bills**, which routinely pass in a day in every
  legislature (found on BC's Supply Act, 0 days).

## 1.6.0 — 20 Dec 2026

* **Alberta legislature** (directive 7.2, second province): the current session's bill list and each bill's page,
  with stages, Royal Assent and **coming into force** (with the statute chapter), which LEGISinfo does not give for
  federal bills. Bill pages are refetched at most once a day (at most 40 per run, 0.3 s apart) and never once the bill
  is in force. Use follows the Assembly's disclaimer: non-commercial, acknowledged, unaltered, not an official version.
* **Fast passage, all legislatures**: bills that went from first reading to Royal Assent within 3 days are listed
  from the official dates whatever their title, with the number of days shown for every enacted bill. On the
  sampled Alberta pages this surfaces the Back to School Act (first reading to Royal Assent in 1 day), which no
  title search finds. Described as an ordinary parliamentary tool recorded for transparency; never scored.
* **JSON Schemas** for events, countries, places, release, briefing, legislation and languages, published at
  `schemas/` and checked against every CI build (directive 12).
* British Columbia: the Assembly's site is now an app backed by a data service (`api.lims.leg.bc.ca`); its session
  lookup is being probed before an adapter is written.

## 1.5.0 — 20 Dec 2026

* **Possible follow-up reports** (directive 4.4): a later report on the same country that shares at least two proper
  names with an earlier event and whose headline signals a development (release or reversal, confirmation such as a
  conviction, a denial, or a correction) is linked on both events' evidence pages and flagged in the news list.
  Ordinary words in Title Case headlines are told apart from names by checking whether the word also appears in lower
  case anywhere in the corpus; names that dominate a country's coverage (more than 8 events and 5 %) are ignored.
  These are candidates to check: nothing is marked resolved and no score changes. None yet on live data (five days
  of history); near misses on live data were correctly rejected.
* **Lighter start-up** (optimisation): `events.json` now carries only what lists and filters need, with empty fields
  left out (422 KB → about 230 KB uncompressed); each event's full evidence record loads from its monthly archive
  shard when its page opens. Data-contract change documented in docs/API.md (same field names, now in the archive
  record).
* Probes for the British Columbia and Alberta legislatures added to the diagnose workflow (next adapters).

## 1.4.0 — 20 Dec 2026

* **Ontario legislature** (directive 7.2, first province): the Legislative Assembly of Ontario's current-bills page,
  every 6 hours, with Ontario's own stages (no Senate; "passed, awaiting Royal Assent" added). Each bill keeps its
  official steps with links to recorded votes. Bills whose debate was limited by time allocation or closure are
  listed from the Assembly's procedural record whatever their title, labelled as ordinary parliamentary tools recorded
  for transparency. On the sampled page: 49 of 234 bills tracked, 34 of them listed for time allocation or closure.
  Excerpts used under the Assembly's permission for fair, non-commercial use with credit; robots.txt allows the bill
  pages. Descriptive only, never scored. Both legislatures are now in the source registry with their terms.
* **News searches can be shared and saved**: the address keeps the filter (`#/news/<filter>`), searches can be saved
  in the browser (exported with the settings), and the filtered list downloads as CSV with links to each event's
  evidence page.
* **Rankings show the evidence behind each score**: reporting coverage, corroboration and missing expert baselines.
* **Briefing**: a seven-day summary (developments by indicator, most reported countries with a coverage caution,
  comparable 7-day score changes once a week of history exists) and a section for the reader's watchlist.
* **Open data**: `data/places.geojson` (provinces and cities as GeoJSON points).
* **Front end split begins** (directive 14): the evidence explorer, briefing, citations and local settings moved to
  `web/modules/evidence.js`, loaded as a classic script with no build step; service worker v11 caches it.
* Fixed: a news filter typed just before opening an event could overwrite the event's address.

## 1.3.1 — 20 Dec 2026

Dependency and infrastructure upgrades (owner-approved).

* GitHub Actions, all pinned to commit SHAs: checkout 4 → 7.0.1, setup-python 5 → 7.1.0, setup-node 4 → 7.2.0,
  cache 4 → 6.1.0, upload-artifact 4 → 7.0.2, upload-pages-artifact 3 → 5.0.1, deploy-pages 4 → 5.0.1 (all now run on
  Node 24). The site has no dotfiles, so upload-pages-artifact's exclusion of hidden files changes nothing.
* Node.js for browser tests and geography builds: 20 (end of life since April 2026) and 22 → 24 LTS.
* Python packages: Pillow < 14 (tested with 13.0), websockets < 18 (tested with 17.4; the synchronous client WWAM uses
  is unchanged), numpy ≥ 2.4.6 for development tools. The model evaluation workflow now installs the same pinned
  AI requirements as production.

## 1.3.0 — 19 Dec 2026

Evidence layer and monitoring tools (WWAM master directive, sections 4.1, 4.5, 11.4–11.6 and 12, first parts).

* **Evidence explorer with permanent event URLs** (`#/ev/YYYY-MM/<id>`): for each event, first report and last
  update, independent outlets and syndicated copies, articles collected, how the country and places were assigned,
  what classified it (rules, English model or multilingual model), severity, whether it counts toward a score and
  why not, and its weight (severity × corroboration × recency) with an approximate share of the indicator's event
  points. States plainly that no person reviewed it. Download as JSON, print, or cite.
* **Evidence status** on every published event: independently corroborated, one report reproduced by others, or
  single report (unconfirmed). Shown on the news page with an `evidence:` filter, in `events.json` and `events.csv`.
* **Monthly event archive**: the last published record of every event (headline, link and evidence metadata only) is
  kept after it leaves the 14-day window, split by id so an event page loads one small file. Storage forecast in
  docs/HISTORICAL_ARCHIVE.md (about 23 MB a year uncompressed).
* **Daily briefing** (`#/briefing`, `#/briefing/YYYY-MM-DD`, `data/briefing.json`, Atom `feeds/briefing.xml`), built
  only from structured records: new developments (corroborated first), score changes with their recorded reasons
  (never across a methodology change), recovery, legislative steps, corrections, reporting gaps and source health.
  No sentence is written by a model.
* **Since your last visit**: the home panel lists new stories, corrections and score changes since the previous
  visit (watchlist countries first), from a snapshot kept only in the browser; mark as read, switch off, export or
  import settings, or clear everything on the Data page.
* **Citations** (APA, MLA, Chicago, BibTeX, plain text) on country explanations, events and briefings, with release
  id, methodology version and retrieval date.
* Accessibility suite now covers 15 views (briefing and event pages added); inline buttons enlarged to meet the
  WCAG 2.2 target size.

## 1.2.2 — 19 Dec 2026

Methodological repairs requested by the external review (WWAM master directive, section 3).

* **Event-level cross-language corroboration.** A non-English story now counts as corroborated only when an
  independent story in another language reports the same incident (same country within 3 days, sharing a city,
  province, distinctive number or proper names; one-to-one, so one English article can no longer vouch for several
  unrelated stories; English is not required). Same-topic matches are listed but never counted. The accidental match
  rate is estimated by shifting dates ±17 days and subtracted. On live data the Russian stories that the old rule would
  have counted as corroborated (6 of 6) now count 0.
* **Language eligibility state machine** (collecting, under evaluation, eligible, active, degraded, suspended,
  recovering) with every transition logged. Parameters calibrated by simulation (`scripts/sim_language_gate.py`):
  a borderline language flips 1 time a year instead of 28; a poor language is ever scored in 0.3 % of runs instead of
  10.7 %; a collapsed language stops being scored after a median 13 days.
* **Stable trends across language changes.** The core methodology fingerprint no longer includes which languages are
  scored (unchanged value for English-only scoring, so no history was broken); the scored languages and an English-only
  score are stored with each daily observation, and changes across a language change are measured on English-only
  scores and labelled. New version identifiers in the release manifest: `structural_baseline_version`,
  `language_eligibility_version`, `geography_version`.
* **Evidence dimensions replace the blended confidence label** in the country panel, compare tool and CSV export:
  baseline quality, reporting coverage, source diversity, classification basis, geographic basis, historical
  completeness and corroboration, each measured separately with its counts. "Coverage confidence" is renamed
  "Reporting coverage". The old `confidence` field stays in the JSON and CSV for compatibility (deprecated).
* **Legacy outlet counts.** Events merged wholly or partly before 1.2 (60 of 494 live events in the window) may count syndicated copies as outlets;
  their provenance cannot be rebuilt, so they are flagged in each affected score explanation, and a lower-bound
  series (each counted as one outlet) is published in `data/experimental.json`. Published scores are not rewritten.
* **Model scenarios extended**: feed expansion without new events, a coup-like burst, 50 % more real events, one
  incident reported by 100 independent outlets. A and C ignore feed expansion (+0 %) and respond equally to real
  events (+17 %); B, E and F fall 39–48 % when feeds are added. Model C adoption criteria tightened: 14 days allow
  an interim engineering review only; adoption needs at least 28 days and several stability and sensitivity tests.
* **Documentation consistency check** (`scripts/check_docs.py`, in CI): version, feed counts, languages,
  methodology version and gate parameters. It found and fixed: README and architecture said 121 feeds (184), the
  package said 1.2.0, methodology 1.3 was undocumented.
* Data page: a languages table (state, kept, corroborated, same topic only, accidental, net).

## 1.2.1 — 19 Dec 2026

* **Map overlays:** colour countries by overall risk, structural risk (expert baseline, with a distinct "no expert
  baseline" state), recent event pressure, each indicator, coverage confidence or recovery signals. Every overlay has
  its own legend and text tooltips, so no state relies on colour alone.
* **Watchlist:** star countries to keep them on the overview; stored only in your browser.
* **Four more languages:** Russian, Turkish, Persian and Chinese (14 verified feeds, 184 feeds in total), through the
  same multilingual model and automated scoring gate.
* **Multilingual precision:** the first live run kept 55 % of non-English candidates, including a US murder sentence
  and drone strikes on ships (the gate kept them out of scores). A model veto statement was tried and measured
  ineffective (39 of 44 still kept), so per-language crime, corruption and inter-state fighting filters now apply
  unless a political subject is named; stored stories are re-filtered.
* **Feed encoding:** feeds declaring ISO-8859-1 (e.g. Folha) are decoded correctly instead of showing replacement
  characters.

## 1.2.0 — 19 Dec 2026

**Profiles with one-click approval.** The pipeline drafts organisation profiles (name, country, the headlines that
mention it; never people, never ideology or claims) into a review queue (`#/review`). The repository owner approves a
draft by submitting a prefilled GitHub issue; the `approve-profile` workflow accepts only the owner's issues, validates
the JSON against the strict schema, records the reviewer, date and issue link, publishes and redeploys.

**Geography measured automatically.** Every run compares the country taken from each headline with the location
GDELT's full-text geocoder found in the article (`data/coverage.json`, `geo_agreement`). A generated-headline stress
test (3,000 cases, CI gate) led to fixes: recognised place names are masked before country detection ("British
Columbia" is not Britain), big cities imply a country only without a sizeable namesake abroad ("Valencia" abstains),
and unknown towns fall back to their stated province. Wrong answers: 19 % → 4 % for shared names, 6 % → 1 % for
province names, 2 % → 0 % for qualified places.

**Legislative monitor (pilot: Canada).** Federal bills whose titles touch civil liberties, from LEGISinfo every 6
hours, with official status, WWAM stage, subjects, dates, sponsor and links (`#/legislation`, `data/legislation.json`).
Descriptive only, never scored; proposed bills are never treated as law.

**Non-English stories.** 17 French, Spanish, Portuguese, German and Arabic feeds; multilingual country names; a
multilingual zero-shot model; an automated per-language evidence gate before any language affects scores
(`docs/LANGUAGES.md`). 170 feeds in total.

**Expanded indicators and recovery.** Ten descriptive tags with written criteria (surveillance, assembly, labour,
emergency powers, academic freedom, civil society, judicial independence, censorship, politicised security forces,
institutional capture) and democratic-recovery signals split into implemented and announced (`docs/INDICATORS.md`).
Never scored. **Methodology 1.3:** recovery news ("court strikes down protest ban") no longer counts as deterioration.

## 1.1.0 — 19 Dec 2026

Reliability repairs after external review (ChatGPT, 19 Dec), plus the first pieces of the scientific-validity work.
Details and evidence: `docs/ENGINEERING_AUDIT.md`.

**Start-up never depends on the globe.** Data, routing, panels, rankings, news, search and downloads start first. The
map is drawn by whichever renderer works: the 3D globe (only if WebGL works and the library loads within 20 s), a new
dependency-free 2D SVG map, or an accessible table. Lost WebGL contexts switch to 2D. The choice is remembered.
Lightweight mode (no satellite imagery), reduced-motion support, zoom, reset and full-screen buttons, keyboard pan and zoom.

**Honest trends.** 13 weekly samples over 12 weeks with real dates and `null` gaps (never back-filled). Changes over 7,
30, 84 and 365 days only when the history covers them, and never across a methodology change (each daily observation
now carries a methodology fingerprint). `delta` is now the 84-day change and `null` until it exists.

**Atomic data releases.** `data/release.json` lists every file's SHA-256, versions and collection window. The page
verifies each file, refetches mismatches for the current release and never replaces a complete release with a partial
one. Status bar: Live, Delayed, Stale, Updating, Offline, Incomplete, source degradation, with Retry.

**Offline mode rebuilt.** Namespaced caches that never touch other apps on the same origin, no caching of error
responses, offline start from the installed app, bounded cache sizes, and a "Delete offline copy" button.

**Score explanations.** Every country has a machine-readable `explain` breakdown and an Explain tab: baseline source,
per-indicator baseline, events, event points, corroboration, recency settings, limitations and why the score changed
since the previous day (new events, ageing events, baseline or methodology changes).

**Daily archive.** One compact snapshot per day (`data/archive/YYYY-MM.json`), never back-filled or recalculated.

**Corrections.** Public corrections page and log (`data/corrections.json`), with a configurable private channel that is
only shown once configured.

**Privacy and speed.** No third-party requests except NASA imagery tiles: globe.gl, fonts and borders are self-hosted and
d3/datamaps are gone. CSP is now `script-src 'self'`.

**Coverage measurement.** `data/coverage.json`: per country, headlines collected (before relevance is decided),
outlets, single-outlet share, concentration, domestic-outlet share, relevant stories and a coverage-confidence label.
Six candidate normalisation models with deterministic simulations (`docs/COVERAGE_BIAS.md`); the source-balanced
model C runs in shadow mode (`data/experimental.json`, Explain tab). Production scoring unchanged except below.

**Syndication is not corroboration (methodology 1.2).** A near-identical copy of a headline already in a story cluster
counts as a syndicated copy, not as another independent outlet. Events now publish `n_articles` and `n_syndicated`
beside `n_src` (independent outlets).

**AI pass.** The model is now loaded in float32 (transformers 5 had been loading it in half precision, which is slow and
erratic on CPUs: the cause of 0.35 to 4.7 headlines per second swings) with one thread per physical core. INT8 was
benchmarked and rejected (recall fell to 0). Result cache keyed by normalised headline, model, hypotheses, precision and input length; candidates not
reached in the time budget carry over to the next run instead of being dropped; candidates are interleaved by
country and outlet so the budget is not spent on one country; optional INT8 quantization; per-run metrics in
`meta.json` (considered, evaluated, cache hits, accepted, carried over, throughput). Benchmark workflow `bench-nli`.

**Geography.** Province and state names that belong to one country now identify it ("Texas governor", "Kerala
government", "Bavaria bans"); names shared by countries are left unresolved ("Punjab"). Explicitly qualified places
resolve correctly ("London, Ontario", "Cambridge, Ontario", "Victoria, B.C.", "Washington, D.C.", "Washington state").
Georgia the US state is no longer dropped. Organisations named after a country ("Palestine Action") no longer place
a story in that country. Each story records how its country and place were found (`country_from`, `place_from`).

**Sources.** 32 new feeds verified by an automated probe (35 of 51 candidates delivered fresh items): Pakistan,
Afghanistan (2), Myanmar (2), Malaysia, Vietnam, Cambodia, Central Asia, Poland, the Caucasus, Georgia, Ukraine, Iran,
Sudan, Ghana, Costa Rica, Haiti, Venezuela, Cuba, Colombia, Jamaica, Papua New Guinea, the Pacific, South Asia, the
Middle East, pan-African headlines, ReliefWeb, Citizen Lab, OONI and Global Voices Advox. 153 feeds in total.
A machine-readable source registry (`config/source_registry.json`, live health in `data/sources.json`) records each
source's coverage, language, access method, licence, redistribution terms, attribution, rate limits and failure behaviour.

**Front end.** Compare view (two to five countries, measure by measure, with coverage, warnings when a comparison is
weak, the daily archive as a chart and CSV download). News filters: `country:`, `indicator:`, `place:`, `after:`,
`before:`, `outlets:`, `source:`. Accessibility: automated WCAG 2.2 A/AA checks (axe-core) on every view and map mode
now pass; text on risk colours meets contrast, scores in lists no longer rely on colour, darker link colour.

**Tests.** 71 unit tests (36 new: trends, releases, archive, coverage, models, AI-pass scheduling, geography), 75 offline
browser checks, an accessibility suite (11 views and modes) and a new resilience suite of 45 checks: WebGL missing, globe exception, lost context, missing library, failed imagery, slow data, missing
optional files, mixed generations, corrupted data, offline restart, cache ownership and low memory.

## 1.0.0 — 18 Dec 2026

First public release: live at https://blackfoxbrigade-lang.github.io/fashtrack.161.v1/

**Ingestion.** 121 RSS feeds (81 local or regional, each with a default geography). GDELT GKG 15-minute files are
processed once each, using GDELT themes and article locations. Bluesky aggregate counts. Optional ACLED. All sources run
concurrently. Conditional GET (ETag / Last-Modified) cache. Retries with jittered exponential backoff that honour
`Retry-After`, with no retries on other 4xx. Canonical URLs and cross-feed de-duplication. Feed quarantine with
exponential back-off, reported on the Data page.

**Classification.** Per-category proximity rules with filters for hazards, inter-state war, crime and nationality.
An add-only local zero-shot model (DeBERTa-v3-base, CPU, at most 500 headlines and 4 minutes per run). Blind evaluation
on real headlines (`docs/EVALUATION.md`), a labelling page, and learned-combiner tooling.

**Geography.** GeoNames gazetteer (36,790 places). Natural Earth state and province boundaries reconciled to GeoNames.
Places resolved from the headline, then the outlet's home, then the article's dateline.

**Scoring.** V-Dem baseline plus a bounded event adjustment (at most 25 points per indicator, with diminishing returns).
Local pressure for provinces and cities. Minimum-evidence rules. Weekly trends.

**Front end.** 3D globe with world, country, state/province and city levels, lazy-loaded boundaries and cities, NASA
GIBS tiles when zoomed in, and live day and night. Shareable routes. Rankings, news, open data and the method page.
Reviewed profiles. Pages refresh in place every 2 minutes. PWA. CSP, SRI, and data fetched in parallel with the libraries.

**Operations.** Hourly heartbeat, publish gate, post-deploy browser check with screenshots, CI with lint, unit tests,
classifier gates and browser tests, and a runbook.
