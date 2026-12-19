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

## Methodology versions

* **1.0** (18 Dec 2026): first release.
* **1.1** (19 Dec 2026): no formula change. Trends now use dated daily observations: 13 weekly samples over 12 weeks
  with gaps left empty, and changes over 7, 30, 84 and 365 days only when the history covers them. Every daily
  observation carries a fingerprint of the methodology version, the scoring parameters and the baseline year;
  observations with different fingerprints are never compared, so a method change is never reported as a change in
  conditions. Observations from before fingerprints existed are tagged `legacy`.
* **1.2** (19 Dec 2026): a near-identical copy of a headline already in a story cluster (a wire or syndicated copy)
  is recorded as syndicated and no longer counts as another independent outlet when weighting the event
  (`min(1, 0.5 + 0.25 × independent outlets)`). Events published before this change keep their earlier outlet counts
  until they leave the 30-day window.
* **1.3** (19 Dec 2026): stories tagged as democratic recovery are excluded from the deterioration adjustment and shown
  separately (docs/INDICATORS.md). Non-English stories count only for languages that pass the automated eligibility
  process (docs/LANGUAGES.md). Amended in software 1.2.2 without a formula change: which languages are scored is now
  versioned separately from the core fingerprint, so a language starting or stopping does not break trends; when the
  scored languages differ between two dates, the change is measured on English-only scores at both dates
  (`change_basis: english_only`). Events merged before 1.2 are flagged in the score explanation, and a lower-bound
  series counting each of them as one outlet is published in `data/experimental.json`. Published observations are
  never rewritten.

## Score explanations

Every country in `data/countries.json` carries `explain`: the baseline source and year, each indicator's baseline,
number of events, weighted events (after recency decay and diminishing returns), event points and resulting score,
how many events were reported by more than one independent outlet, the recency settings, the methodology version,
the calculation time, the limitations that apply (no baseline, thin coverage, no qualifying reports), and the reasons
the score differs from the previous day's archived snapshot: new events, events ageing out of the window, a baseline
update or a methodology change. The Explain tab shows the same, with the coverage behind the score and the
experimental coverage-balanced estimate (not used in the score).
