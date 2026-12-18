# Evaluation

How accurate is the classifier, and how do we know? This page lists every labelled set, how it was made, and the
numbers for the deployed configuration. Reproduce with `scripts/evaluate.py`, `scripts/tune_nli.py` and
`scripts/train_relevance.py` (AI scores for every set: the `eval-nli` workflow, branch `nli-scores-base`).

**Bottom line:** on real headlines labelled blind, the system keeps stories with roughly 40–45 % precision and finds
roughly 25–55 % of relevant ones, depending on the sample. The test sets are small (8 and 19 relevant headlines), so these
numbers have wide error bars. Treat scores as prompts for investigation, not verdicts. The fastest way to improve
both accuracy and the measurement of it is more labels: `label.html`.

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

## How to improve it (in order of expected value)

1. **Label more real headlines** with `label.html` (randomly sampled from kept *and* rejected items, so both precision and recall are measured). 300–500 more labels would make the learned combiner trainable and the error bars useful.
2. Add the labels as a new `tests/headlines_*.txt` set; never tune on a set you use for the headline accuracy figure.
3. Re-run `scripts/train_relevance.py`; enable the combiner only if it beats the deployed setup outside the error bars.
4. Enable the paid Claude pass and evaluate it the same way.
