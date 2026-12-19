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

Reference exposure (median headlines, countries with ≥20): 300; pooled event rate per headline: 0.01

| Scenario | A (production) | B exposure | C source-balanced | D anomaly | E pooled [90%] | F hybrid | Flags |
|---|---|---|---|---|---|---|---|
| S1a identical incidents, 2 outlets each | 3.63 | 3.63 | 3.63 | insufficient_history | 19.84 [8.52–23.38] | 3.1 | insufficient_evidence |
| S1b same incidents, 20 outlets each, unmerged | 5.0 | 4.72 | 3.63 | insufficient_history | 16.24 [6.05–20.95] | 1.97 | insufficient_evidence |
| S2 one event copied by 100 outlets | 4.98 | 4.96 | 1.3 | insufficient_history | 23.23 [0.0–24.98] | 0.89 | insufficient_evidence |
| S3 syndicated story, 10 publishers | 3.89 | 3.89 | 1.3 | insufficient_history | 18.86 [0.0–24.39] | 1.01 | insufficient_evidence |
| S4 twenty independent events | 14.16 | 14.16 | 14.16 | insufficient_history | 22.71 [19.48–24.05] | 11.64 | ok |
| S5 single severe event | 2.82 | 2.82 | 2.82 | insufficient_history | 14.84 [0.0–22.69] | 2.26 | insufficient_evidence |
| S6 sparse reporting (5 headlines) | 1.3 | 1.3 | 1.3 | insufficient_history | 14.68 [0.0–22.6] | 1.01 | insufficient_evidence,insufficient_exposure |
| S7 state-controlled media, no reports | 0.0 | 0.0 | 0.0 | insufficient_history | 7.56 [0.0–15.35] | 0.0 | insufficient_evidence |
| S8 = S4 with half the outlets offline | 10.02 | 10.02 | 10.02 | insufficient_history | 21.96 [15.9–23.98] | 7.97 | ok |
| S9 = S4 plus 3 duplicate feeds per story | 21.61 | 15.8 | 14.16 | insufficient_history | 22.0 [18.45–23.62] | 8.54 | ok |
| S10 election week, 8 events | 3.65 | 3.65 | 3.65 | insufficient_history | 15.39 [8.24–19.49] | 3.13 | insufficient_evidence |
| S11 sudden deterioration (vs own history) | 17.86 | 17.86 | 17.86 | deterioration z=49.84 | 24.19 [22.15–24.77] | 15.23 | deterioration |
| S12 recovery (vs own history) | 1.3 | 1.3 | 1.3 | improvement z=-15.85 | 9.06 [0.0–17.4] | 1.01 | improvement,insufficient_evidence |
| S13 new country, no history | 3.1 | 3.1 | 3.1 | insufficient_history | 13.59 [4.68–18.6] | 2.58 | insufficient_evidence |
| S15 persistent repression, little news | 1.3 | 1.3 | 1.3 | insufficient_history | 13.97 [0.0–22.13] | 1.01 | insufficient_evidence |
| S16 free press covering its own government | 21.77 | 9.86 | 19.17 | insufficient_history | 11.46 [8.72–13.74] | 7.5 | ok |

| Model | Duplicate feeds (S9 vs S4) | Half outlets offline (S8 vs S4) | Same incidents, 10x coverage (S1b/S1a) | One story x100 outlets vs one severe event (S2/S5) | Free press, 30 incidents (S16 points) |
|---|---|---|---|---|---|
| A | +53% | -29% | 1.38 | 1.77 | 21.8 |
| B | +12% | -29% | 1.30 | 1.76 | 9.9 |
| C | +0% | -29% | 1.00 | 0.46 | 19.2 |
| E | -3% | -3% | 0.82 | 1.57 | 11.5 |
| F | -27% | -32% | 0.64 | 0.39 | 7.5 |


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
* **No model can recover events that were never reported** (half the outlets offline: -29% for every model except E,
  which only looks stable because it fills in). This is why coverage confidence is published beside every score.

## Decision and next steps

1. Keep A in production. Run C (and D when history allows) in shadow mode on live data; compare daily.
2. C needs a story key that groups unmerged reports of one incident and marks syndicated copies. 1.1 adds that to the
   clustering step (`cluster` and `syndicated` on each event; see GEOGRAPHY_AND_CLUSTERING.md).
3. Switch production to C only if, after at least 14 days of live comparison, it reduces the US share of total
   adjustment without lowering countries whose reports come from many independent outlets, and its rankings agree at
   least as well as A's with external indices that WWAM does not use as inputs (Freedom House, RSF). Switching changes
   the methodology fingerprint, so trends restart honestly.
4. Re-run these simulations whenever a model changes; they are deterministic.
