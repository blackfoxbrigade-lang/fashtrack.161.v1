# Evaluation

How accurate is the classifier, and how do we know? This page lists every labelled set, how it was made, and the
numbers for the deployed configuration. Reproduce with `scripts/evaluate.py`, `scripts/tune_nli.py` and
`scripts/train_relevance.py` (AI scores for every set: the `eval-nli` workflow, branch `nli-scores-base`).

**Who labelled the sets.** No set was labelled by a person. The synthetic sets were written by the developer (an AI
coding assistant). The `headlines_real_*` sets are real GDELT headlines whose labels were assigned by an AI model
(Claude) before the classifier was run on them. They measure agreement with those labels, not human judgement. The
owner has decided that WWAM will not rely on human labelling (decision log, 19 Dec 2026), so future measurement uses
the automated signals listed at the end of this page.

**Consumed sets.** Both real "blind" sets have now been inspected while diagnosing errors. They are reported as
historical reference figures, not as untouched holdouts, and no threshold may be tuned on them again.

**Bottom line:** on these real headlines the system keeps stories with roughly 40 to 70 % precision and finds roughly
40 to 60 % of relevant ones, depending on the sample. The samples are tiny (8 and 19 relevant headlines), so the 95 %
intervals below are wide. Treat scores as prompts for investigation, not verdicts.

| Measure (deployed configuration) | Count | Rate | 95 % Wilson interval |
|---|---|---|---|
| Real holdout, precision | 4 of 6 kept | 0.67 | 0.30 to 0.90 |
| Real holdout, recall | 4 of 7 relevant | 0.57 | 0.25 to 0.84 |
| Real blind #2, headline only, precision | 1 of 2 kept | 0.50 | 0.09 to 0.91 |
| Real blind #2, headline only, recall | 1 of 19 relevant | 0.05 | 0.01 to 0.25 |
| Real blind #2, country resolved, precision | about 7 of 16 kept | 0.44 | about 0.23 to 0.67 |
| Real blind #2, country resolved, recall | about 7 of 19 relevant | 0.37 | about 0.19 to 0.59 |

(The country-resolved counts are reconstructed from the published rates of 18 December; the run that produced them
used production GDELT country fields that the title-only sets do not contain. Rule-only and end-to-end figures are
different settings and are never averaged together.)

## Labelled sets (`tests/`)

| Set | n | Relevant | Source | Labelled | Use |
|---|---|---|---|---|---|
| `headlines_tuning.txt` | 131 | 106 | Synthetic wire-style headlines | by the developer | Rules were written on it (regression gate ≥ 0.95) |
| `headlines_holdout.txt` | 70 | 45 | Synthetic | before scoring; scored once, then one vocabulary fix | Regression gate ≥ 0.75; now "used up" |
| `headlines_real_tuning.txt` | 77 | 43 | Real (RSS + GDELT, 18 Dec 2026) | by the developer while adjusting rules | Regression set (gate ≥ 0.90), **not** an accuracy estimate |
| `headlines_real_holdout.txt` | 100 | 8 | Real GDELT, window ~30 h before tuning | blind, before scoring | Scored once; regression floor (macro-F1 ≥ 0.45) |
| `headlines_real_blind2.txt` | 150 | 19 | Real GDELT, overnight window the pipeline never saw | blind, before any rule or model scored them | Evaluation only |

Real sets are stratified: about 70 % of headlines match broad political keywords and 30 % are random, so they contain
far more "none" than relevant items, as real traffic does. Labels follow one question: *does the headline report an
observable action by a government, party, movement or armed group that threatens democratic governance?* Opinion,
ordinary crime and routine politics are "none".

## Results, deployed configuration (rules + add-only AI pass at 0.99)

| Set | Precision | Recall | F1 | Note |
|---|---|---|---|---|
| Synthetic holdout | 1.00 | 0.73 | 0.84 | optimistic: same author as the rules |
| Real holdout (blind) | 0.67 | 0.57 | 0.62 | 4 of 6 kept correct, 4 of 7 found; full pipeline incl. country requirement |
| Real blind #2, full pipeline | 0.50 | 0.05 | 0.10 | headline must name a country; most misses named none |
| Real blind #2, country resolved | 0.44 | 0.37 | 0.40 | as in production for GDELT stories, whose article location now supplies the country |

Relevance = kept vs not kept, regardless of category. Category agreement among correctly kept stories is lower
(macro-F1 0.2–0.5 on the real sets): the five categories overlap (e.g. an opposition leader's arrest is both
"courts" and "elections").

## What was tried

| Experiment | Result | Decision |
|---|---|---|
| AI model as a veto on rule hits | removed more correct stories than wrong ones on tuning sets | off |
| AI model add-only, threshold chosen on tuning sets | blind #2 F1 0.33 → 0.40 at equal precision | **deployed** |
| Larger models (DeBERTa-v3-large, ModernBERT-large) | ModernBERT: AUC 0.86 vs 0.74 on blind #1, 0.66 vs 0.71 on blind #2; < 1 headline/s on free CPUs | not adopted (no consistent gain, too slow) |
| Learned logistic combiner (`train_relevance.py`), 5×5 CV on 250 blind headlines | F1 0.44 ± 0.15 vs 0.42 ± 0.15 for the deployed setup | not enabled: not significantly better |
| Learned combiner, 5×5 CV on all 327 real headlines | F1 0.77 ± 0.07 vs 0.76 ± 0.06 | same conclusion; inflated by the tuning set |
| Country from GDELT article location | the largest single cause of blind misses was a headline naming no country | deployed (cannot be measured on the title-only sets) |
| Paid Claude second pass (`WWAM_LLM=1`) | built, not evaluated (costs money) | off by default |

## Known failure modes

- **Missed:** relevant headlines with unusual wording ("deregistration", "discharge plea… remarks on PM Modi") or no place name.
- **False keeps:** ordinary court news worded like repression; humanitarian stories; foreign-policy stories.
- **Wrong place:** a nationality adjective naming the person rather than the location is handled ("Chinese immigrant killed in New York" → US), but datelines and multi-country stories still go wrong sometimes.
- **Coverage bias:** English-language sources dominate; volume reflects media attention as well as events.

## Automated measurement (no human labels)

* **Run statistics** in `data/meta.json` every hour: how each story's country was found (headline, place name, outlet,
  article location), how much is syndicated, the share of collected headlines that could be placed, and the AI pass's
  considered, evaluated, cached, accepted and carried-over counts. Sudden shifts flag drift.
* **Coverage** in `data/coverage.json`: relevant stories per 100 collected headlines by country; outliers point at
  classifier problems as well as real events.
* **Model benchmark** (`bench-nli` workflow): AI-pass throughput, memory, FP32 vs INT8 score drift and decision
  agreement, and agreement with the existing labelled sets, on the real free runner.
* **Regression gates**: synthetic sets must stay at their floors in CI; geographic disambiguation cases in
  `tests/test_geography.py` must all pass (developer-written cases, not a sample of real headlines).
* **Shadow models**: the experimental coverage-balanced score runs beside production (`data/experimental.json`).

## How to improve it (in order of expected value)

1. Raise recall where it is lost: headlines that name no country (now partly fixed by province names and qualified
   places) and politically worded headlines no rule matches (the AI pass now carries unjudged candidates over instead
   of dropping them).
2. Make the AI pass faster (float32 loading, optional INT8; see MODEL_COMPARISON.md) so more candidates are judged.
3. Compare candidate classifiers on the existing sets with confidence intervals; adopt one only if it beats the deployed
   setup outside the error bars.
4. Optionally enable the paid Claude pass (off by default) and evaluate it the same way.

## Independent relevance review

In the Research Desk, open Headline review and load the current sample. The coordinator saves the original with predictions and distributes only the blind batch. Each reviewer opens that same blind file in a separate tab, assigns a unique pseudonymous code, labels every item independently and saves decisions before closing. The files are local and unencrypted. Keep decisions out of the public repository.

Run `python scripts/score_reviews.py original.json first.json second.json` with the actual filenames. The script checks release and item identifiers. Pseudonyms cannot establish independence. Keep original files for audit and verify reviewer separation separately.

The two reviewers assess relevance to the monitored categories, excluding general context. Agreement includes matching unclear decisions. Precision and recall use only paired, decisive agreements. Null means the denominator is zero. Report the total, paired, consensus, disputed and unpaired counts alongside metrics. Resolve disputed items with a third blinded reviewer before reporting a final benchmark. Partial or consensus-only results may be biased. The rolling sample can overlap across releases and is drawn from judged headlines, so do not sum results across releases or infer coverage of all news.
