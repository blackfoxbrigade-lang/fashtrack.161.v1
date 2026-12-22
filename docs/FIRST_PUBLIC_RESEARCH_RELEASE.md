# WWAM first public research release

Decision record for 22 December 2026. Baseline dea9b6e. This is a release plan. Items below require implementation evidence before being marked shipped. Keep the existing static site and owner-approved deployment. Protect the research database from submissions and test data.

## What a visitor should be able to do

Start with a report of a restriction on assembly. Find the original report and the relevant bill, inspect its clauses and actual commencement, see which public office held responsibility on that date, compare a second jurisdiction at the same legislative stage, and export a cited account. Reopen the exact analysis after a correction. Submit an original essay referencing those records privately and see its editorial disposition.

Treat this as the release demonstration. Pilot with one Canadian federal case, one Ontario case and one contrasting case outside Canada, each with original documentation. Include a rejected proposal and a reversal. Never invent case facts to complete the demonstration.

## Sprint 1 — Restore and hourly reporting

* Re-run the failed 22 December restore drill (51047508880) against a copy of the same archive on the candidate. Verify state, schema, manifest, archive counts and an actual offline country view. Keep the live zero-volume failure test. Ensure offline artifacts cannot be published as live.
* Run `python scripts/audit_cadence.py state/run_history.json --hours 24`. This counts UTC hours with a recorded pipeline run. The longest interval includes completed gaps overlapping the window. Current silence is tracked separately by age. The rolling file cannot prove long-term uptime or explain gaps. Save a daily append-only summary independent of mutable state.
* Persist one record per scheduled slot including start, finish, newest article publication, upstream cursor, counts by feed, rejected release reason, deployment ID, public probe time and retry outcome. Use UTC. Reconcile skipped slots against Actions history. Track collection and public freshness independently. Distinguish 304/no changes from upstream failure.
* Backfill missing permitted GDELT slices using stored cursors and bounded retries. Deduplicate by source ID, URL and event. Record unrecoverable RSS gaps explicitly. Add overlap tests and delayed-publication tests. Run the monitor independently of deploy success so failures remain visible.
* Proposed service objective over 14 days: 99% of UTC slots with a verified fresh public release or verified unchanged check, no unexplained gap over 120 minutes. Show last successful collection and public verification separately. Display delay at 90 minutes and stale at 120. Do not advertise guaranteed real-time coverage.
* Close uncovered regression cases for publication vs event date, agency renames, ownership changes, reversed recovery, inconsistent model outputs and documented state control. Verify current dependency exception, ensure expiry review, and replace any development Congress key before enabling US coverage. Never print credentials.

## Sprint 2 — A historical research database

Keep the live observation archive from 18 December 2026 separate from imported history. Start with annual country indicators from an identified V-Dem release and source-dated constitutional, treaty, legislative and institutional records. Pilot 1900 onward where supported. Catalogue actual coverage by country, period and indicator. Expand earlier dates only with compatible evidence. Never synthesize hourly historical news.

1. Register source edition, rights, retrieval date, source URL, file digest, transformation version, missing values, uncertainty and scale. Validate sample country-years against source tables. Preserve each vintage. Publish permitted extracts only.
2. Maintain stable jurisdiction IDs, successor states, aliases and historical boundaries. Show an explicit warning on modern-boundary projections. Allow unknown and approximate dates without inventing a day.
3. Every factual assertion needs a claim ID, subject, predicate, object, effective interval, precision, recorded time, source locator, review state and supersession link. Separate occurrence, publication, ingestion and correction times. Keep corrections append-only with redaction support for restricted material.
4. Provide two modes: what the evidence now indicates happened on a date, and what WWAM had actually published by then. Missing observations remain gaps. Treat annual values as annual. Exclude incomparable periods from trend calculations.
5. Partition by region, country and year. Keep the map index small. Cache immutable data by release ID. Test restore from a second independent permitted backup and reproduce ten sampled citations exactly.

## Sprint 3 — People, institutions and cross-analysis

* Model people through public roles with an office ID, jurisdiction, appointing authority, mandate, start/end precision and public sources. Require editorial approval before public narrative profiles or contested links. Resolve namesakes and acting appointments. Do not attach a country's score to a person.
* Use dated, typed relationships. A role, a vote, a filing, a contract and an allegation are different claims. Each needs its own source. Distinguish an organisation from its predecessor, parent or affiliate. Verify relationship gaps and partial dates. Exclude private relationships, contact details, movement histories and inferred beliefs.
* Add a synchronized map, timeline, table and graph. Link from any edge to its evidence and dissenting evidence. Let users pin two cases, filter by common timeframe, compare before/after a law, and inspect the common-source subset. Explain changes caused by feeds, model versions and expired events. Never label association as causation.
* Export a reproducible query bundle with filters, as-of date, data versions, claim IDs, citations, missingness, assumptions and correction notices. Redact restricted inputs. Prove that replay produces the same eligible rows on the same edition.
* Keep AI agreement distinct from accuracy. Evaluate multilingual matching against equal-exposure controls. Preserve A as reference until C passes evidence criteria. Keep deterioration flags experimental until observation depth and backtests support them.

## Sprint 4 — Research journal and private submissions

Keep reading, searching and local collections available without accounts. Public Pages contains only reviewed publication files. A private intake service is a separate trust boundary. Do not submit manuscripts through public Issues, pull requests, analytics, query strings or the public data branch.

* Ship a local manuscript composer with an explicit local-only state, Markdown/plain text, title, abstract, language, citations, chosen byline or pseudonym, disclosure, licence choice, revision history, clear/export and preview. No automatic upload or third-party scripts. Support screen readers, keyboard navigation and mobile drafting. Separate unpublished drafts from public PWA caches.
* Before enabling transmission, approve a provider, jurisdiction, free-tier limits, retention, abuse handling, incident contacts and recovery costs. Require private access controls, encrypted transport and storage, least-privilege roles, reviewer MFA, engagement logs without manuscript bodies, rate limits, session expiry, deletion and tested restore. Never claim anonymous or whistleblower-safe intake. Warn against confidential information. No attachments or remote embeds in the first release.
* Suggested flow: private draft → explicit submit → moderation → evidence and rights review → revisions → author proof approval → editorial approval → sanitized static publication → corrections or withdrawal. Offer receipt, status and appeal. Restrict reviewer access by assignment. Keep identity data separate from the publication record. Require conflict-of-interest disclosure, anti-plagiarism policy, right of reply and documented review for allegations.
* Proposed retention subject to owner review: delete abandoned and rejected manuscripts after 30 days, record backup expiry, and separate public publication rights from private draft retention. No model training or external AI review without specific consent. Treat submissions as untrusted text. Disallow raw HTML, executable links and external image loads. No publication credentials in the intake service.
* Release tests with two synthetic author accounts and two reviewers: no cross-author access, no reviewer access after revocation, no exposure in static exports, logs or caches, withdrawal before publication, safe rendering, deletion and restore expiry. Independent defensive review before public intake. No automatic scoring from essays. If private intake cannot be operated responsibly at zero cost, keep it closed and label the release a research preview.

## Sprint 5 — Public launch

Lead with Today, Explore, Research and Journal. Keep methodology and corrections one click away. Separate news, analysis, commentary and primary records visually. Every view should show observation date, coverage, sources and a stable citation. Provide French UI parity, fast text mode, keyboard navigation, reduced motion and manual screen-reader tests. Test cold and warm loads on a low-end laptop and phone. Publish plain-language ownership, funding, corrections, licensing by dataset and known gaps.

Require CI and a production-equivalent restore, deployment and public probe for the same revision. Keep a rollback release. Obtain evidence for every criterion from each sprint. Publish coverage and exceptions alongside the release. A working website alone does not establish research validity, private submission safety or historical completeness.
