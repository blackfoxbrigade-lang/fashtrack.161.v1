# Geography and event clustering

## Geographic resolution (in order)

1. **Countries named in the headline** (names, demonyms, aliases), with nationality-only mentions yielding to places
   ("Chinese immigrant killed in New York" is about the US) and organisations named after a country ignored
   ("Palestine Action" is a British group). Georgia the US state is recognised from context (governor, Atlanta, ...).
2. **Places in the headline that identify a country**: explicitly qualified places ("London, Ontario", "Victoria,
   B.C.", "Washington, D.C."), very large cities whose name is unique worldwide, and province or state names that
   belong to one country only (2,749 usable names). Names shared by several countries or used as ordinary words are
   left out ("Punjab", "Victoria", "Rivers" on its own, "Central"), so ambiguous stories abstain rather than guess.
3. **The outlet's home** for local outlets, when the headline names no place.
4. **GDELT's article location** (usually the dateline), nearest gazetteer city within 60 km.

Each story records which step placed it: `country_from` = headline, headline_place, outlet or article_location, and
`place_from` for the province or city. These are different things and are never mixed: the event location, the outlet's
location and the dateline are kept apart. Cities are points with coordinates, never presented as boundaries.

## Accuracy

* **Regression cases** (`tests/test_geography.py`): 22 developer-written headlines covering Georgia/Georgia,
  Washington DC/state, London and Cambridge (Ontario vs England), Waterloo (Ontario vs Belgium), Victoria (B.C. vs
  Australia), the two Congos, Punjab (abstain), province names and foreign-named organisations. All pass. They show the
  rules behave as intended on these patterns, not real-world accuracy.
* **Generated-headline stress test** (`python scripts/geo_eval.py --markdown`, CI gate: at most 5 % wrong answers per
  template). Headlines are generated from the gazetteer so the right answer is known by construction: qualified places
  ("{city}, {province}"), province names, unique big cities, and city names shared between countries (where the resolver
  should abstain unless one namesake is at least three times larger). Results on 19 Dec 2026 (3,000 headlines):

  | Template | Cases | Answered | Correct when answered | Wrong answers (of all cases) | City found when country right |
  |---|---|---|---|---|---|
  | ambiguous | 367 | 0.18 | 0.75 | 0.04 |  |
  | big_city | 546 | 0.99 | 1.00 | 0.00 |  |
  | province | 750 | 0.91 | 0.99 | 0.01 |  |
  | qualified | 750 | 0.98 | 1.00 | 0.00 | 0.82 |

  Fixes made from this test: place names the gazetteer recognises are masked before country detection ("British
  Columbia" is not Britain, "Inner Mongolia" not Mongolia, "Benin City" not Benin); a big city implies its country only
  if no namesake abroad has 30 % of its population ("Valencia" now abstains); "Town, Province" with an unknown town falls
  back to the province. Wrong answers fell from 19 % to 4 % (ambiguous names), 6 % to 1 % (province names) and 2 % to 0 %
  (qualified places). This measures the resolver on these patterns, not on real headlines.
* **Real headlines, automated agreement** (every run, `data/coverage.json` → `global.geo_agreement`): for headlines whose
  country WWAM took from the headline and for which GDELT's full-text geocoder also found a location in the article, the
  share where both agree, at country and province level, with the most frequent disagreements. Agreement is a proxy,
  not ground truth: the dateline can differ from the event location, and GDELT's geocoder makes its own errors.

## Known boundary gaps

Natural Earth admin-1 is out of date for some countries. Kenya is the clearest case: 8 former provinces, not the 47
counties created in 2013, so Kenyan places resolve to the old provinces. Boundary data is versioned by the build-geo
workflow run that produced it; a dataset version field is planned (roadmap G3).

## Event clustering

* **Merging** (production, `Store.add`): same first country and indicator, within 3 days, headline token Jaccard >= 0.5.
  Stable event IDs (the first article's ID); `articles` counts every merged article.
* **Syndication** (new in methodology 1.2): a merged headline that is a near-identical copy (character-trigram
  similarity >= 0.85 after removing the publisher suffix) of one already in the cluster is recorded under `syndicated`,
  not as another independent outlet. Published as `n_src` (independent outlets), `n_articles` and `n_syndicated`.
* **Story keys** (experimental, `story_keys`): a looser grouping (any indicator, Jaccard >= 0.35, 3 days) that links
  reports clustering did not merge. Used only by the shadow source-balanced model.
* Distinct incidents with similar headlines (two protests in one city on different days) are kept apart by the 3-day
  window and the indicator; this has not been measured against labelled pairs. Alternatives (TF-IDF cosine, MinHash,
  small sentence embeddings) are not adopted until a measurable benefit exists.
