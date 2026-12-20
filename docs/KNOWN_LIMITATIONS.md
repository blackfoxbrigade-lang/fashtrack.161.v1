# Known limitations register

Each entry: what is limited, how it shows, what mitigates it, and what would remove it. Updated 19 Dec 2026.

| # | Limitation | Effect | Mitigation now | What would remove it |
|---|---|---|---|---|
| L1 | Classifier accuracy is modest and measured on tiny AI-labelled sets | Roughly 4–7 in 10 kept stories relevant; about half of relevant stories missed; wide intervals | Scores are bounded (25 points per indicator), the baseline anchors them, every story links to its source | A larger independent evaluation set (owner has ruled out human labelling) |
| L2 | No human-labelled ground truth | Accuracy figures measure agreement with an AI model's labels | Stated wherever accuracy is quoted | Out of scope by owner decision |
| L3 | English-language, US-heavy sources | Coverage and event adjustments track media attention | Coverage confidence per country; syndication no longer counts as corroboration; 32 regional feeds added; model C in shadow | Model C in production; non-English coverage |
| L4 | Missing reports are not evidence of safety | Censored or under-covered countries can look calm | Expert baseline anchors every score; coverage-confidence label; never lowered for silence | External structural data for more countries |
| L5 | Short history (since 18 Dec 2026) | No 30-day, 12-week or yearly changes yet | Changes shown only when the history covers them | Time |
| L6 | AI pass is CPU-bound and adds few stories at its 0.99 threshold | Little recall gain | Carry-over queue, cache, float32 loading | Faster inference (INT8) and evidence for a lower threshold |
| L7 | Geographic accuracy on real headlines measured only by proxy | Some stories mis-placed or unplaced | Every run: agreement with GDELT's full-text geocoder; generated-headline stress test (CI gate, ≤ 5 % wrong); abstains on ambiguous names | Ground truth (out of scope without labels) |
| L8 | Province boundaries come from generalised Natural Earth shapes | Small offsets at coastlines and borders | Kenya and DR Congo, whose Natural Earth provinces were obsolete, are replaced from geoBoundaries (1.9.0); a boundary-versus-gazetteer audit found no other outdated country | Boundary versioning |
| L9 | Clustering judged by headline similarity only | Some duplicate incidents count twice; some distinct ones merge | Syndication detection; 3-day window | Measured alternatives |
| L10 | Bluesky sample is 90 seconds per hour from one platform | Not representative | Aggregate counts only; never used in scores | Rotating samples, more platforms (low priority) |
| L11 | GitHub scheduler is unreliable; heartbeat keeps one runner mostly idle | Updates sometimes late; runner minutes used | Three crons per hour + heartbeat + gate; Delayed/Stale states shown | A proven replacement |
| L12 | No private corrections channel configured | People must use public GitHub issues | Page says so plainly | Owner configures `corrections_email` or `corrections_form_url` in `web/site.json` |
| L13 | Profiles need the owner's approval | None are published until approved | Organisation drafts are prepared automatically; approval is one GitHub issue submitted by the owner | Owner approvals (people still need a pull request) |
| L14 | Manual accessibility checks not done | WCAG AA conformance not fully verified | Automated axe checks pass on every view | Screen-reader and reflow testing by a person |
| L15 | Real-world 2D/3D rendering tested only in Chromium | Other engines untested | Fallbacks do not depend on WebGL | Cross-browser checks (Firefox, Safari) |
| L16 | Non-English stories are not yet scored | Stories in nine languages show on the news page but change no score | Event-level cross-language corroboration with accidental-rate subtraction and a calibrated eligibility state machine (LANGUAGES.md) | Time; per-language accuracy is not measured; Arabic, Persian and Chinese can be corroborated only by places or numbers |
| L17 | Legislative monitor covers Canada (federal), nine provinces and Nunavut; not Prince Edward Island (search form only), Yukon (bot challenge) or the Northwest Territories (refuses automated requests), and categorises by title | Bills whose titles do not name the subject are missed unless they passed within 3 days or (Ontario) had time allocation or closure; other provinces not covered | Stages come from the official records; descriptive only | Adapters for more legislatures; summaries where published |
| L18 | Descriptive indicators and recovery signals use headline patterns | Tags can miss or over-match | Never scored; criteria published in INDICATORS.md | Measured alternatives |
| L19 | Evidence status describes reporting only | "Corroborated" means two independent outlets, not verified truth; disputes and retractions are not detected automatically | Stated on every event page; corrections through GitHub issues and the public log | Automated follow-up and retraction detection (directive 4.4) |
| L20 | Score contribution of one event is approximate | The adjustment is capped and non-linear, so a single event's share is a proportional attribution | Labelled as approximate on the event page | Exact marginal effects (recompute without the event) if worth the cost |
| L21 | Language eligibility levels are a policy choice | 40 % to activate and 25 % to suspend cannot be derived from precision without labels | Stability parameters calibrated by simulation; levels published | Independent evidence on what corroboration rate implies |
| L22 | Daily briefing compares with the previous archived day only | Weekly and monthly summaries are not built yet | Every daily briefing is archived and linkable | Weekly and monthly roll-ups from the archive |

