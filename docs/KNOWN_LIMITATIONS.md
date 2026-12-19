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
| L8 | Out-of-date province boundaries (e.g. Kenya) | Places resolve to former provinces | Documented | Newer admin-1 data |
| L9 | Clustering judged by headline similarity only | Some duplicate incidents count twice; some distinct ones merge | Syndication detection; 3-day window | Measured alternatives |
| L10 | Bluesky sample is 90 seconds per hour from one platform | Not representative | Aggregate counts only; never used in scores | Rotating samples, more platforms (low priority) |
| L11 | GitHub scheduler is unreliable; heartbeat keeps one runner mostly idle | Updates sometimes late; runner minutes used | Three crons per hour + heartbeat + gate; Delayed/Stale states shown | A proven replacement |
| L12 | No private corrections channel configured | People must use public GitHub issues | Page says so plainly | Owner configures `corrections_email` or `corrections_form_url` in `web/site.json` |
| L13 | Profiles need the owner's approval | None are published until approved | Organisation drafts are prepared automatically; approval is one GitHub issue submitted by the owner | Owner approvals (people still need a pull request) |
| L14 | Manual accessibility checks not done | WCAG AA conformance not fully verified | Automated axe checks pass on every view | Screen-reader and reflow testing by a person |
| L15 | Real-world 2D/3D rendering tested only in Chromium | Other engines untested | Fallbacks do not depend on WebGL | Cross-browser checks (Firefox, Safari) |
| L16 | Non-English stories are not yet scored | French, Spanish, Portuguese, German and Arabic stories show on the news page but change no score | Automated per-language gate (corroboration by English coverage) opens scoring once evidence exists | Time; per-language accuracy is not measured |
| L17 | Legislative monitor is Canada (federal) only and categorises by title | Bills whose titles do not name the subject are missed; provinces not covered | Stages come from the official status; descriptive only | Adapters for more legislatures; summaries where published |
| L18 | Descriptive indicators and recovery signals use headline patterns | Tags can miss or over-match | Never scored; criteria published in INDICATORS.md | Measured alternatives |
