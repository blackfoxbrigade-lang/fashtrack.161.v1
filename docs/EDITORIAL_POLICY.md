# Editorial policy

## Principles
1. **Actions, not labels.** Scores come from documented actions by governments, groups and officials. Ideology is a descriptive tag and never changes a score.
2. **One rubric.** The same indicators and weights apply to every government and movement, left, right or otherwise.
3. **Every claim is sourced.** Stories link to the original publisher. Profile claims carry their own public source.
4. **Allegation is not finding.** Wording must say "alleged", "charged" or "convicted" as the source does.
5. **Be correctable.** Errors are fixed openly; subjects may respond.

## Who gets a profile
* **Organisations:** groups, parties, agencies, networks.
* **People only in public roles:** `office_holder`, `candidate` or `public_figure`, with the public role stated and claims limited to public conduct in that role.
* **Never:** private individuals, family members, or non-public details. The schema has no field for addresses, contact details, ID numbers, health, or family, and validation rejects text that looks like an email, phone number, ID number or street address.
* The pipeline may suggest organisations to a review queue. It never suggests people and never publishes a profile.

## Review
A maintainer must check every claim against its source and fill in `reviewed_by` and `reviewed_on`. For any person-profile, a second reviewer is strongly recommended. Profiles without sources, reviewer and date fail validation and are not published.

## Corrections, right of reply, removal
* Anyone can open a *Correction or right of reply* issue. Acknowledge within 7 days; correct or explain within 30.
* A profile subject's response can be published beside the profile (`response` field, with source).
* Keep a public changelog of corrections (git history serves this purpose).
* Requests concerning a private individual are honoured promptly by removing the item.

## Legal
This project does not give legal advice. Defamation, privacy (e.g. GDPR, PIPEDA) and platform rules differ by country. Get a lawyer's review before publishing profiles of individuals, and before launch in any jurisdiction where you or the host are based.

## Automation
Automated classification is imperfect and its measured accuracy is published (METHODOLOGY.md). Automated output is labelled as such; nothing automated names a person.
