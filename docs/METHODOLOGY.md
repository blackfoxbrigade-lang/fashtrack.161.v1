# Methodology

Scores run 0 to 100; higher means more risk to democratic governance. They measure **observable actions**, never ideology.

## Country score
Five indicators: political violence, press freedom, courts and law, elections, minority rights.

`indicator = min(100, baseline + 25 × pressure)`  where  `pressure = 1 − exp(−weighted_events / 5)`

* **Baseline** = `100 × (1 − V-Dem index)`, from expert-coded V-Dem indices (via Our World in Data): physical integrity (violence), freedom of expression (press), liberal political institutions (courts), electoral democracy (elections), liberal democracy (minority rights, a proxy). Baselines update once a year. A country with no V-Dem data uses a neutral prior and is only published after at least 2 events from 2 outlets, or 3 outlets on one event.
* **Events** come from classified headlines of the last 30 days. Each event's weight = severity (1–3) × corroboration (0.75 for one outlet up to 1.0 for two or more) × recency (half-life 10 days).
* **Diminishing returns:** within a country and indicator, the k-th heaviest event counts `1/√k`. This stops heavily covered countries from scoring higher just because more is written about them, without singling any country out.
* **Overall** = weighted mean (violence .25, press .20, courts .20, elections .20, minorities .15).
* **Confidence:** high = baseline plus 5+ distinct outlets; medium = baseline; low = no baseline.

Run `python scripts/sensitivity.py` to see how far events can move a score. With the shipped constants: a quiet month +1, a typical month +8, a busy month +14, a crisis +25 points (the hard ceiling), regardless of baseline.

## Province and city "local pressure"
No expert baseline exists below country level, so places get **local pressure** (0–100) from events tagged to them only, shown beside their country's score, and published only with 2+ events from 2+ outlets. Events in a city also count for its province. Places are tagged only when a capitalised name appears in the headline *and* belongs to a country already detected there.

## Group and public-figure profiles
Human-reviewed only (see EDITORIAL_POLICY.md). Each profile shows a **documented-activity index** from linked news events over 90 days, using the same event weights. It reflects what has been reported, not guilt or intent.

## Classifier
Rules match an actor term near an action term ("journalists … arrested") or an unambiguous phrase, with filters for natural hazards and inter-state combat. Ideology words ("far-right", "fascist", "populist") only add display tags. An optional Claude step re-checks matches and rescues misses.

Measured on synthetic wire-style headlines (written by the maintainers, so optimistic):

| Set | n | Accuracy | Macro F1 | Relevant-headline precision / recall |
|---|---|---|---|---|
| Tuning (rules were developed on it) | 131 | 1.00 | 1.00 | 1.00 / 1.00 |
| Blind holdout v1 (scored once, then one hazard-vocabulary fix) | 70 | 0.81 | 0.83 | 1.00 / 0.71 |

Read the holdout line: the rules rarely flag irrelevant headlines but **miss roughly 3 in 10 relevant ones**. Real headlines are messier, so expect lower. Write a new blind holdout from real collected headlines before each tuning round.

## Known limits
English-language sources dominate. Headlines are short and sometimes misleading. Counts reflect coverage as well as events. Violence from armed conflict between states or insurgents is excluded by design. Scores are prompts for investigation, not verdicts.

## How stories are classified and placed

Rules decide most headlines; headlines no rule matched but with political vocabulary or GDELT signal themes are judged
by a local zero-shot model that may only add a story, at ≥ 99 % confidence. Place resolution tries the headline, then a
local outlet's home state/province/city, then GDELT's article dateline. Full pipeline: `ARCHITECTURE.md`. Measured
accuracy on blind real headlines, and what was tried: `EVALUATION.md`.
