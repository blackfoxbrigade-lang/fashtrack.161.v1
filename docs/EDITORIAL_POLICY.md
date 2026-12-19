# Editorial policy

**Evidence status of events (1.3.0).** Every published event carries a deterministic reporting status:
*independently corroborated* (two or more independent outlets), *one report, reproduced by others* (syndicated copies
are never corroboration) or *single report (unconfirmed)*. The status describes reporting, not truth, and is shown
beside every headline and on each event's evidence page. All events are machine-classified and no person reviews them;
the evidence page says so. Disputes, retractions and corrections are not detected automatically: they enter through
the GitHub corrections process and the public corrections log.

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


## One-click approval of organisation profiles (since 1.1)

1. Every run, the pipeline lists organisations whose names recur in recent headlines (3+ reports from 2+ outlets in
   14 days) and drafts a profile with facts only: name, country, type guess and the headlines that mention it. No
   ideology tag, summary or claim is written automatically. People are never drafted. The queue is at `#/review`.
2. The repository owner reads the sources and, if the organisation belongs on the monitor, clicks "Review and approve
   on GitHub". That opens a prefilled issue labelled `profile-approval` whose JSON can be edited (summary, aliases,
   descriptive ideology tags, claims with their own sources) before submitting.
3. The `approve-profile` workflow acts only on issues opened by the owner. It reads the JSON as data, validates it
   against the strict schema (no private fields, cited sources, no people), records the owner as reviewer with the date
   and a link to the issue, commits it to `config/entities.json`, redeploys, and closes the issue with a note. Invalid
   drafts get a comment explaining what to fix.
4. Profiles of people (office holders, candidates, public figures) still need a pull request stating the public role.
5. To retire or dispute a profile, edit its `status` in `config/entities.json`; corrections follow the policy above.
