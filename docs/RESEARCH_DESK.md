# Research desk

Open `desk.html` from Data, Documents or the mobile Research menu. This English-language preview loads score snapshots and current reporting independently. A historical selection changes only the WWAM table and hides the current office roster. Country feeds span up to 30 days and 400 records per country. Matching IDs appear once. Publication time may differ from event time. The collection strip describes the previous 24 complete UTC hours in the rolling history, not guaranteed site uptime.

The external table uses the electoral democracy series already used by the baseline importer. On live runs a separate, optional refresh reads the full V-Dem series via Our World in Data, records its original digest, column label and fetch time and writes `data/archive_annual.json`. It uses source values from 0 to 1 without inversion. It omits aggregate codes and does not fill missing years. No effects on scoring. This is a current edition, not a complete archive of prior source vintages. A failed refresh retains the cached edition. Check publisher attribution and rights at https://ourworldindata.org/grapher/electoral-democracy-index before further reuse.

The release manifest covers core tables and annual data. Daily snapshots carry their own identifiers. Country feeds must match the active timestamp. Verify claims against the cited publisher. Source checksums detect mismatch, not publisher authenticity.

Manuscripts remain in memory until export. No intake, accounts, publication, server-side draft storage or automatic AI review. Exported copies are unencrypted local files. Restore a JSON draft under 5 MB with up to 2,000 sources. Check citation numbers after removing items. This tool is unsuitable for confidential material.
