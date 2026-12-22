# Non-English stories

**Status: collecting and classifying French, Spanish, Portuguese, German, Arabic, Russian, Turkish, Persian and Chinese; scoring is gated per language.**

* **Sources:** 31 feeds: 17 verified by the automated probe on 19 Dec 2026 (Le Monde, RFI Afrique, Radio-Canada, Jeune
  Afrique, France 24 Afrique, BBC Mundo, El País América, Confidencial, La Silla Vacía, BBC News Brasil, Agência
  Pública, Folha, DW Deutsch, tagesschau, BBC Arabic, France 24 Arabic, DW Arabic), plus 14 added the same day: Meduza, BBC Russian, DW Russian, Mediazona, Novaya Gazeta Europe, BBC Türkçe, DW Türkçe, Medyascope, Bianet, BBC Persian, DW Persian, BBC Chinese, DW Chinese and RFI Chinese. Each feed records its language.
* **Countries:** names in each language from the Debian iso-codes translations (via pycountry, LGPL data) plus common
  short forms (`config/country_names_i18n.json`), matched without accents and case (Russian names by stem, so inflected forms such as "в Белоруссии" match; Chinese names without word boundaries); else the outlet's home country.
* **Classification:** English rules never run on other languages. A headline that names a country and uses political
  vocabulary in its language (a prefilter only) goes to a multilingual zero-shot model
  (`MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7`, MIT, CPU) with its own time budget (150 s, 250
  headlines per run) and threshold (0.97). Because the English filters for ordinary crime, accidents and wars between states do not apply
  to other languages, each language has its own crime, corruption and inter-state fighting stems; such headlines are
  skipped unless they also name a clearly political subject (journalist, opposition, activist, "foreign agent", ...).
  A model-based veto statement was tried first and measured ineffective on the live run (39 of 44 still kept), so it is
  off. Stories kept before these filters are filtered and judged again. Kept stories show their language and "machine-classified" on the news page.
* **Event-level corroboration (automated, no human labels; since 1.2.2):** a kept non-English story counts as
  corroborated only when a story **in another language** (English or any other) reports the same incident: same
  country, within 3 days, from an outlet that is not the same outlet or a syndicated copy, and sharing concrete anchors
  — the same city (2 points), province (1), a distinctive number (1) or proper names (1 each, compared by their first
  five letters, Cyrillic transliterated, country names and common titles ignored); a pair needs 2 points. Matching is
  one-to-one, so one English article can corroborate only one foreign story. A story with only a same-country,
  same-indicator story in another language is listed as "same topic only" and **never counted** (before 1.2.2 that was
  enough, and one English article could vouch for many unrelated stories). Arabic, Persian and Chinese headlines have
  no name anchors, so they can be corroborated only by places or numbers and will qualify slowly or not at all.
* **Accidental agreement:** the matching is repeated with the other-language stories' dates shifted by 10, 14, 17, 21
  and 24 days in both directions (ten controls); matches that still appear are coincidences (a name that is in the
  news every week). Their share is the *accidental rate* and is subtracted: *net rate = corroborated share −
  accidental rate*. A story enters a control only if the whole shifted window lies inside the collected period, so a
  short history cannot make the accidental rate look low. With fewer than 30 story-control pairs, or under half of the
  possible pairs, the control is **incomplete**: no net rate is given, and the language neither qualifies nor loses
  its state (since 1.16.0). The matching is one-to-one, strongest matches first, with ties broken by story id, so the
  result does not depend on input order. Published per language in
  `data/languages.json` with kept, corroborated, same-topic-only, accidental and net figures, and on the Data page.
* **Eligibility states (`state/languages_state.json`, evaluated once per UTC day):** collecting → under evaluation
  (enough stories, not enough corroboration) → eligible → **active** → degraded → suspended → recovering → active.
  A language becomes eligible with at least 40 kept stories in 30 days and a net rate of at least 40 %, and becomes
  active (scored) only after 14 consecutive days of meeting that. An active language turns degraded when its net rate
  falls below 25 %, its 30-day count below 30 stories, or its net rate over the last 10 days (at least 10 stories)
  below 25 %; it stays scored while degraded and is suspended after 7 consecutive days of that. A suspended language
  must requalify (recovering, again 14 consecutive days). Only active and degraded languages are scored. Every
  transition is logged with date, states, counts, net rate and reason (last 50 in `data/languages.json`).
* **Calibration (`python scripts/sim_language_gate.py`, synthetic, 300 runs of 365 days each):** the stability
  parameters were chosen by simulation, not by hand. Results:

| Policy | State flips/year, borderline language (true rate 40 %) | Flips/year, low volume (≈42 stories/30 days) | Chance a poor language (25 %) is ever scored | Days until a good language (55 %) is scored | Days still scored after precision collapses (55 % → 10 %) |
|---|---|---|---|---|---|
| single threshold (old behaviour) | 28 (max 52) | 26 (max 50) | 10.7 % | 13 | 9 (max 20) |
| state machine (production) | 1 (max 5) | 1 (max 5) | 0.3 % | 27 | 13 (max 28) |
| state machine, no sustain (1 day) | 5 (max 13) | 3 (max 11) | 6.3 % | 14 | 7 (max 17) |
| state machine, sustain 28 days | 1 (max 5) | 1 (max 4) | 0.0 % | 41 | 13 (max 28) |
| state machine, no recent window, no count hysteresis | 1 (max 3) | 5 (max 12) | 0.3 % | 27 | 27 (max 33) |

  The state machine removes almost all flapping (1 flip a year instead of 28 for a borderline language, 1 instead of
  26 at low volume) and makes it very unlikely that a poor language is ever scored (0.3 % instead of 10.7 %), at the
  cost of starting about two weeks later. The 10-day window halves the time a collapsed language keeps being scored
  (13 days instead of 27). The *levels* (40 % to activate, 25 % to suspend) are a conservative policy choice: without
  human labels no measurement can say what corroboration rate a given precision implies; they are stated here so they
  can be challenged.
* **History stays comparable:** which languages are scored is versioned separately from the core methodology
  fingerprint (`language_eligibility_version` in the release manifest), so a language starting or stopping does not
  break trends; when the scored languages differ between two dates, the change is measured on English-only scores at
  both dates and labelled as such. Published observations are never rewritten.
* **Not done:** accuracy per language is not measured; there is no machine translation (headlines stay in their
  original language); interface text is English only.


Additional collection targets include Hindi (`hi`), Polish (`pl`), Ukrainian (`uk`) and Italian (`it`). Feed configuration does not guarantee availability. The existing evidence gate still controls scoring. Cross-language links in the desk are automated leads requiring source review.
