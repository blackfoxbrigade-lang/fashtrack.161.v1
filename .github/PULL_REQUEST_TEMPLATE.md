## What changed
<!-- code, a profile (config/entities.json), or config -->

## Checklist
- [ ] `python -m unittest discover -s tests` passes
- [ ] Profile changes: every claim has a public source, reviewer and date are filled in, no private details (see docs/EDITORIAL_POLICY.md)
- [ ] Classifier changes: `python scripts/evaluate.py tests/headlines_tuning.txt` and a NEW blind holdout were run; numbers pasted below
