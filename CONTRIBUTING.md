# Contributing

Thanks for helping. The most valuable contributions, in order:

1. **Labels.** Open `label.html` on the live site, label 50–100 headlines, download the file and open a pull request
   adding it under `tests/` (name it `headlines_labelled_<date>_<you>.txt`). Say whether you labelled before looking at
   the pipeline's verdict (the page hides it until you choose). See `docs/EVALUATION.md` for how labels are used.
2. **Sources.** Propose RSS feeds (especially non-US local outlets and non-English sources with English editions) in an
   issue or a PR to `config/config.json`. Local outlets should carry a `geo` default (`iso3`, and `province`,
   `province_code` or `city`). The `diagnose` workflow probes candidates from GitHub's runners.
3. **Corrections.** Use the *Correction* issue template. Profiles: see `docs/EDITORIAL_POLICY.md` and `docs/ENTITY_SCHEMA.md`.
4. **Code.** Keep the pipeline standard-library-first (ML stays optional); keep the front end build-free.

## Before you open a pull request

```bash
pip install -r requirements-dev.txt
ruff check .
python -m unittest discover -s tests
python scripts/evaluate.py tests/headlines_tuning.txt --gate 0.95
python scripts/evaluate.py tests/headlines_real_tuning.txt --gate 0.90
# front end: python scripts/make_fixture_site.py fixture-site && node tests/e2e/run.js fixture-site shots
```

Classifier changes must not lower any gate in `.github/workflows/ci.yml`. **Never tune rules on a blind set**
(`headlines_real_holdout.txt`, `headlines_real_blind2.txt`): if you look at its errors to change rules, it stops being
blind. Say so in the PR and add a new blind set instead.

## Ground rules

- No private individuals; no addresses, contact details or ID numbers anywhere (`pipeline/entities.py` enforces this).
- One rubric for every government and movement; ideology labels never change scores.
- Headlines and links only; never republish article text or ACLED data.
