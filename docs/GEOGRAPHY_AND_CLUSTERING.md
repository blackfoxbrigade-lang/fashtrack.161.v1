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
* **Real-world geographic accuracy has not been measured** (status: INSUFFICIENT EVIDENCE). Without human labelling,
  the available proxy is consistency: `meta.json` reports how countries were found each run, so a sudden shift (for
  example far more article-location placements) shows up.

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
