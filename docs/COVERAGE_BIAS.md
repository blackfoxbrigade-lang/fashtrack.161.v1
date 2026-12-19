# Coverage bias: measurement and candidate models

**Status: INSUFFICIENT EVIDENCE for a production change.** The production score (model A) is unchanged. Model C is the
leading candidate and now runs in shadow mode on live data (`data/experimental.json`, shown in each country's Explain tab).

## The problem

On 19 December 2026, 49 of WWAM's 81 local feeds were American, the United States had 89 of 271 classified stories, and
it had the largest event adjustment (+14.9). Part of that reflects events, part reflects how much American news WWAM
reads. The same incident reported by 20 outlets, or one wire story copied by 100 sites, should not count as 20 or 100
incidents. But a free press that reports many real abuses by its own government must not be penalised for doing so, and a
country whose media is censored must not look safe because nothing is reported.

## What is now measured (production, `data/coverage.json`)

For every newly collected headline, before relevance is decided: the country it is about (headline, else the outlet's
home country, else GDELT's article location), the outlet, and whether the outlet is based in that country. Per country,
over 30 days: headlines, headlines naming the country, domestic-outlet share, number of outlets, largest single-outlet
share, outlet concentration (HHI), relevant stories, outlets behind them, multi-outlet stories, relevant stories per 100
headlines, and a coverage-confidence label (none, low, medium, high) that describes how much reporting reaches WWAM,
never risk. Globally: totals, resolved share, top-10 country share, a Gini coefficient of coverage, and source health.
Coverage collection began on 19 December 2026, so the 30-day window fills by 18 January 2027.

## Candidate models (`pipeline/models.py`)

All return the event adjustment in score points, comparable to production. None merges structural risk and event pressure.

* **A, production.** Per indicator, the k-th heaviest event counts 1/√k; saturating, capped at 25 points.
* **B, exposure-adjusted.** A divided by (country headlines / median headlines)^0.5, only ever downwards; below 20
  headlines it reports "insufficient exposure" and leaves A unchanged, so silent countries are never pushed down.
* **C, source-balanced.** Copies of one story (syndication, or reports that clustering failed to merge) count once at
  their heaviest weight; a wire service and its syndicates are one source; stories only one outlet reported are grouped
  by outlet and that outlet's contribution is capped; stories several outlets reported stand on their own.
* **D, own-history anomaly.** Robust z-score (median, MAD) of today's raw pressure against the country's last 28+ days.
  A flag (deterioration or improvement), not a level. Needs 28 days of history: available from mid-January 2027.
* **E, empirical-Bayes pooling.** Shrinks each country's event rate per headline toward the cross-country rate.
* **F, hybrid.** C, then single-outlet stories down-weighted, then B's exposure scaling, plus D's flag.

## Deterministic simulations (`python scripts/compare_models.py --markdown`)

Synthetic scenarios: they show how each model reacts to coverage artefacts, not real-world accuracy.

Reference exposure (median headlines, countries with ≥20): 300; pooled event rate per headline: 0.0103

| Scenario | A (production) | B exposure | C source-balanced | D anomaly | E pooled [90%] | F hybrid | Flags |
|---|---|---|---|---|---|---|---|
| S1a identical incidents, 2 outlets each | 3.63 | 3.63 | 3.63 | insufficient_history | 19.92 [8.59–23.42] | 3.1 | insufficient_evidence |
| S1b same incidents, 20 outlets each, unmerged | 5.0 | 4.72 | 3.63 | insufficient_history | 16.26 [6.06–20.96] | 1.97 | insufficient_evidence |
| S2 one event copied by 100 outlets | 4.98 | 4.96 | 1.3 | insufficient_history | 23.24 [0.0–24.98] | 0.89 | insufficient_evidence |
| S3 syndicated story, 10 publishers | 3.89 | 3.89 | 1.3 | insufficient_history | 18.94 [0.0–24.41] | 1.01 | insufficient_evidence |
| S4 twenty independent events | 14.16 | 14.16 | 14.16 | insufficient_history | 22.73 [19.51–24.06] | 11.64 | ok |
| S5 single severe event | 2.82 | 2.82 | 2.82 | insufficient_history | 14.98 [0.0–22.77] | 2.26 | insufficient_evidence |
| S6 sparse reporting (5 headlines) | 1.3 | 1.3 | 1.3 | insufficient_history | 14.87 [0.0–22.71] | 1.01 | insufficient_evidence,insufficient_exposure |
| S7 state-controlled media, no reports | 0.0 | 0.0 | 0.0 | insufficient_history | 7.75 [0.0–15.63] | 0.0 | insufficient_evidence |
| S8 = S4 with half the outlets offline | 10.02 | 10.02 | 10.02 | insufficient_history | 22.0 [15.96–24.0] | 7.97 | ok |
| S9 = S4 plus 3 duplicate feeds per story | 21.61 | 15.8 | 14.16 | insufficient_history | 22.01 [18.47–23.63] | 8.54 | ok |
| S10 election week, 8 events | 3.65 | 3.65 | 3.65 | insufficient_history | 15.48 [8.3–19.57] | 3.13 | insufficient_evidence |
| S11 sudden deterioration (vs own history) | 17.86 | 17.86 | 17.86 | deterioration z=49.84 | 24.2 [22.16–24.77] | 15.23 | deterioration |
| S12 recovery (vs own history) | 1.3 | 1.3 | 1.3 | improvement z=-15.85 | 9.21 [0.0–17.58] | 1.01 | improvement,insufficient_evidence |
| S13 new country, no history | 3.1 | 3.1 | 3.1 | insufficient_history | 13.7 [4.73–18.7] | 2.58 | insufficient_evidence |
| S15 persistent repression, little news | 1.3 | 1.3 | 1.3 | insufficient_history | 14.15 [0.0–22.25] | 1.01 | insufficient_evidence |
| S17 one incident, 100 independent outlets | 5.0 | 4.99 | 1.65 | insufficient_history | 24.21 [0.0–25.0] | 1.46 | insufficient_evidence |
| S18 = S4 after 50 new feeds (5x headlines, same events) | 14.16 | 7.79 | 14.16 | insufficient_history | 13.76 [9.92–16.62] | 6.11 | ok |
| S19 coup: 10 severe events in 3 days | 16.02 | 12.88 | 16.02 | insufficient_history | 21.31 [15.02–23.64] | 10.48 | ok |
| S20 = S4 plus 10 more independent events | 16.61 | 16.61 | 16.61 | insufficient_history | 23.8 [22.02–24.52] | 13.98 | ok |
| S16 free press covering its own government | 21.77 | 9.86 | 19.17 | insufficient_history | 11.48 [8.74–13.76] | 7.5 | ok |

| Model | Duplicate feeds (S9 vs S4) | Half outlets offline (S8 vs S4) | Same incidents, 10x coverage (S1b/S1a) | One story x100 copies vs one severe event (S2/S5) | Free press, 30 incidents (S16 points) | 50 new feeds, same events (S18 vs S4) | 50% more real events (S20 vs S4) | One incident x100 independent outlets (S17/S5) |
|---|---|---|---|---|---|---|---|---|
| A | +53% | -29% | 1.38 | 1.77 | 21.8 | +0% | +17% | 1.77 |
| B | +12% | -29% | 1.30 | 1.76 | 9.9 | -45% | +17% | 1.77 |
| C | +0% | -29% | 1.00 | 0.46 | 19.2 | +0% | +17% | 0.59 |
| E | -3% | -3% | 0.82 | 1.55 | 11.5 | -39% | +5% | 1.62 |
| F | -27% | -32% | 0.64 | 0.39 | 7.5 | -48% | +20% | 0.65 |


## Findings

* **A (production) inflates with duplication**: adding three duplicate feeds per story raises the adjustment by 53%;
  one story copied by 100 outlets weighs 1.8 times a single severe, corroborated event.
* **C removes duplication and syndication artefacts without penalising real volume**: duplicate feeds +0%, the same
  incidents at ten times the coverage give exactly the same points (1.00), a story copied 100 times counts as one
  report, and a free press reporting 30 real incidents still scores above a country with 20 (19.2 vs 14.2).
* **B and F penalise free-press countries**: with 30 real incidents in a large media market they give 9.9 and 7.5,
  below the 20-incident country. Dividing by exposure punishes good journalism, so neither is recommended.
* **E fabricates pressure**: it gives 7.6 points to a country with state-controlled media and no reports at all,
  because sparse countries are pulled toward the average. That violates the rule against inventing observations.
  **Rejected**; kept in the output only for transparency.
* **D detects sudden change** (deterioration z = 50, recovery z = -16 in the scenarios) but needs history; it should
  become a separate "deterioration / recovery" signal, not part of the level.
* **Feed expansion without new events (S18, 1.2.2)**: A and C do not move (+0%); B, E and F fall by 39–48% because
  more headlines dilute the same incidents. Adding sources should never make a country look safer.
* **True event sensitivity (S20, 1.2.2)**: 50% more independent events raise A and C by the same 17%, so C's
  duplication resistance does not cost sensitivity to real change. A coup-like burst of ten severe events (S19) scores
  16.0 under both.
* **Widely corroborated single incident (S17, 1.2.2)**: one incident reported by 100 independent outlets counts as one
  incident under C (0.59 of a single severity-3 event, because this incident is severity 2) and 1.77 under A. C treats
  corroboration as confirmation, not as more events; whether a widely reported incident should weigh more is a
  methodology question recorded for the review, not settled by these simulations.
* **No model can recover events that were never reported** (half the outlets offline: -29% for every model except E,
  which only looks stable because it fills in). This is why coverage confidence is published beside every score.

## Decision and next steps

1. Keep A in production. Run C (and D when history allows) in shadow mode on live data; compare daily.
2. C needs a story key that groups unmerged reports of one incident and marks syndicated copies. 1.1 adds that to the
   clustering step (`cluster` and `syndicated` on each event; see GEOGRAPHY_AND_CLUSTERING.md).
3. After 14 days of live comparison (about 2 January 2027) an **interim engineering review** only: it can find defects
   but cannot adopt C. A production recommendation needs at least 28 days and must show, on live data: no loss of
   sensitivity to independently reported incidents; stability when feeds are added or lost (measured from the daily
   source counts); rank stability day to day at least as good as A's; and agreement with external indices WWAM does
   not use as inputs (Freedom House, RSF) at least as good as A's, without tuning towards them. Reducing the United
   States' share of total adjustment is not by itself a reason to switch: it is expected from removing duplicates and
   must come with the other conditions. Disagreements between A and C are published per country in
   `data/experimental.json`. Switching changes the methodology fingerprint, so trends restart honestly.
4. Re-run these simulations whenever a model changes; they are deterministic.
