# Expanded indicators and recovery signals

**Status: experimental, descriptive only.** These tags describe stories; they are not part of any score and have no
weights. A story can carry several tags; tags never multiply its weight. Accuracy has not been measured (INSUFFICIENT
EVIDENCE); the patterns are written criteria that anyone can read and challenge.

The five scored indicators are unchanged: political violence, press freedom, courts and law, elections, minority rights.

## Descriptive indicators (`pipeline/indicators.py`)

A story is tagged when its headline matches the pattern (case-insensitive, whole words). Observable conduct only.

| Tag | Name | Inclusion pattern (abridged) |
|---|---|---|
| `surveillance` | Surveillance and digital repression | `pyware · pegasus · surveil\w* · facial recognition · wiretap\w* · phone[- ]tapping · internet (?:shutdown · blackout · cut) · (?:blocks? · blocked · bans? · banned) (?:access…` |
| `assembly` | Freedom of assembly | `rotests? (?:banned · ban) · bans? (?:\S+ ){0,2}?(?:march · parade · rally · protest · vigil)s? · bans? (?:on )?(?:protests? · rally · rallies · marches · demonstrations? · ga…` |
| `labour` | Labour and union rights | `rade unions? · union (?:leaders? · activists? · organi[sz]ers?) · union[- ]busting · strikes? (?:banned · ban · outlawed · declared illegal) · (?:bans? · outlaws?) strike…` |
| `emergency_powers` | Emergency powers | `tate of emergency · martial law · emergency (?:decree · powers · rule · law) · rule by decree · suspend\w* (?:the )?constitution · notwithstanding clause · emergencies …` |
| `academic` | Academic freedom | `cademic freedom · universit(?:y · ies) · professors? · academics? · scholars? · students? (?:expelled · arrested · detained · suspended) · campus…` |
| `civil_society` | Civil society restrictions | `gos? · non-?governmental organi[sz]ations? · civil society · foreign agents?(?: law ·  bill ·  register)? · undesirable organi[sz]ations? · charit(?:y · ies) (?:banne…` |
| `judicial_independence` | Judicial independence | `udges? (?:dismissed · removed · fired · sacked · purged · suspended · impeached) · court[- ]packing · judicial (?:reform · overhaul · independence · purge) · (?:attack · assaul…` |
| `information_control` | Censorship and information control | `ensor\w* · (?:blocks? · blocked) (?:news )?websites? · media law · fake news law · foreign media (?:ban · banned) · (?:broadcaster · newspaper · tv station · radio statio…` |
| `security_forces` | Politicised police and military | `oup · junta · troops (?:deployed · sent) (?:against · to) (?:protesters · cities · the streets) · military (?:takeover · deployed against) · army (?:seizes · takes) (?:po…` |
| `institutional_capture` | Institutional capture and oversight | `tate capture · institutional capture · (?:ombudsman · auditor[- ]general · electoral commission(?:er)? · anti-?corruption (?:agency · chief · body) · inspector genera…` |

Exclusion: tags apply only to stories the classifier has already kept as relevant; ordinary crime, natural hazards and
inter-state war are filtered out before tagging. Possible confounders: university or union stories that are not about
repression (the tag only says the subject came up). Relationship to the scored indicators: overlapping by design (for
example "assembly" stories are usually also "violence" or "courts"); the scored indicator decides the score, the tag
only describes.

## Democratic recovery signals

Counted separately and shown separately; recovery never cancels out abuses. Implemented changes (prisoners freed,
pardons or acquittals of journalists, activists or opposition figures, bans or emergency rule lifted, laws struck down
by courts, internet restored, peaceful transfers of power, reinstatements) are kept apart from announcements ("plans
to", "pledges", "will release").

**Methodology 1.3:** a story recognised as recovery news no longer adds to a country's deterioration pressure. Before,
"Court strikes down protest ban" could be counted as a courts event against the country.
