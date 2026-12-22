# Data sources and terms

| Source | Used for | Terms to respect |
|---|---|---|
| V-Dem via Our World in Data | Baselines | CC BY-SA 4.0. Derived scores are therefore offered CC BY-SA 4.0. Credit V-Dem and OWID. |
| News RSS feeds (`config/config.json`) | Headlines and links | Only headline, link and time are stored. Check each publisher's terms; remove any feed that objects. |
| GDELT GKG 15-minute files (and DOC 2.0, off by default) | Headline discovery, article locations | Free and unrestricted; credit the GDELT Project. Headlines and links only. |
| ACLED (optional) | Violence events | Free research account. ACLED's terms restrict republishing event data: it is used in scores only, never listed as stories. |
| Bluesky Jetstream (optional) | Aggregate topic counts | Public stream; counts only, nothing stored per post or account. |
| GeoNames | Cities and provinces | CC BY 4.0. Credit GeoNames. |
| NASA GIBS (VIIRS, Blue Marble) | Globe imagery | Free to use with credit to NASA EOSDIS GIBS / Worldview. |
| Wikidata | Bloc memberships with dates (network map); current heads of state and government and configured offices (telling which government a headline is about) | CC0. Each bloc links to its Wikidata item; the office-holder list is published as `data/leaders.json`. |
| US Department of Justice, FARA bulk data | Firms registered to act for foreign governments (network map) | US government work, public domain. Organisations only: registrants without organisational evidence are held out (pipeline/network.py). |
| Freedom House, Freedom in the World (via Our World in Data) | Weekly rank comparison, statistics only | Used only to compute agreement statistics; never an input to any score; the scores themselves are not republished. |
| UN M49 regions (UN Statistics Division), tabulated by lukes/ISO-3166-Countries-with-Regional-Codes | Regional grouping | CC BY-SA 4.0 (the tabulation). Grouping only, never scored. |
| geoBoundaries (Kenya, DR Congo provinces) | Province boundaries | Kenya public domain; DR Congo © OpenStreetMap contributors, ODbL. |
| Natural Earth | Country and province boundaries | Public domain. |
| UK Parliament Bills API (bills-api.parliament.uk) | UK bill titles, stages and dates | Open Parliament Licence v3.0: "Contains Parliamentary information licensed under the Open Parliament Licence v3.0." |
| Congress.gov API (Library of Congress, api.congress.gov) | US bill and joint resolution titles, latest actions and dates | Congress.gov data are public-domain US government works; free api.data.gov key (repository secret `CONGRESS_API_KEY`, sent in a header, never published); rate limit 5,000 requests an hour, WWAM uses at most 4 a run |
| Official legislature websites (Canada, 11 legislatures) | Bill titles, stages and dates | Public records; links to the official pages; each site's crawl delay respected; no access restriction bypassed. |
| Region of Waterloo and City of Kitchener agendas (eSCRIBE meeting portals; municipal pilot) | Council and committee agenda item titles and links | Public records; titles and links only; robots.txt checked (it excludes one unrelated crawler); at most 6 agenda pages per municipality per run, 6 seconds apart, stopping at any refusal or "too many requests" answer; past agendas read once. |
| globe.gl (self-hosted, `web/vendor`) | 3D globe | MIT. |
| Public Sans, Newsreader (self-hosted, `web/fonts`) | Typography | SIL Open Font Licence 1.1. |

Datasets published by this project (`data/*.csv`, `data/*.json`, `feed.xml`, static country pages) are CC BY-SA 4.0
with attribution to the monitor and the sources above ([LICENSE-DATA.md](../LICENSE-DATA.md), [DATA_LICENSING.md](DATA_LICENSING.md)).
