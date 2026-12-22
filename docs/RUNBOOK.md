# Runbook: launching and testing by hand

Live site: https://blackfoxbrigade-lang.github.io/fashtrack.161.v1/
Repository: https://github.com/blackfoxbrigade-lang/fashtrack.161.v1

## Part A. Check the live site (2 minutes, browser only)

1. Open the live site. The grey bar under the header should read **"Live · updated N min ago · 177 countries · … places · … recent stories"** with a green dot. A yellow bar saying "Data is N hours old" means updates have stopped (go to Part B).
2. **Globe:** drag to rotate, scroll to zoom, click a country. The right panel should show its score, five indicator bars and "How this score is built".
3. **Layers** (top left): untick and tick each box. Colours, borders, labels, day/night shading and city dots should switch off and on.
4. **Zoom levels:** scroll into a country. The chip at the top changes from *World* to *Country*, then *State / province* (state borders appear, coloured where there are local reports), then *City* (town dots and names, sharper satellite imagery). Click a state or a town: its panel opens even if it has no reports yet.
5. **Search:** type `turk`, press Down then Enter. Turkey should open.
6. **Rankings:** check the three tabs (Countries, Provinces and cities, Groups and public figures). Click a column header to sort. Click a row to open it on the map.
7. **News:** click a category chip, pick a country, switch to "Most reported", type in "Filter headlines". Every headline should open the original publisher in a new tab.
8. **Data:** every download link should open or download a file. The **Pipeline status** table lists each source as ok or failed.
9. **Share link:** open any country, click **Copy link**, paste the link into a new tab. The same view should open.
10. **Phone:** open the site on your phone, then use Share → Add to Home Screen (iPhone) or the menu → Install app (Android). Open it from the home screen.

## Part B. Run an update by hand (GitHub website)

1. Go to the repository → **Actions** → **update-and-deploy** → **Run workflow** → branch `main` → **Run workflow**.
2. Click the run. It takes about 4 minutes. Green ticks on **build** and **deploy** mean the site was republished.
3. Open the **build** job → step **Collect, classify, score**. The last lines show:
   - `classified N raw items`
   - `nli: judged N headlines … kept N` (the local AI pass)
   - `done: N raw, N new events, 177 countries, N places, 0 profiles`
4. If the step **Publish gate** fails, the site was *not* changed (the last good version stays live). Its log says why (too few countries, stale data, too few working sources).
5. Reload the live site after about a minute. An already open tab updates by itself within 2 minutes.

### Automatic updates
- See also: Part C for running it all on your own computer.
- **heartbeat** starts an update every hour. Check: Actions → heartbeat should show one run "in progress". If none is running: Actions → heartbeat → Run workflow.
- To stop all automatic updates: Actions → heartbeat → "…" → **Disable workflow** (and the same for update-and-deploy if you also want to stop its backup schedule).

### After each deploy
- **live-check** runs by itself: it opens the real site in Chromium on GitHub's servers and checks it. Its screenshots are on the `screenshots` branch: Code → branch selector → `screenshots`.

## Part C. Run everything on your own computer

Needs: Git, Python 3.12+, and (for browser tests) Node.js 20+.

### 1. Get the code
```
git clone https://github.com/blackfoxbrigade-lang/fashtrack.161.v1
cd fashtrack.161.v1
```

### 2. Python environment
macOS / Linux:
```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
Windows (PowerShell):
```
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
Optional local AI pass (about 1 GB download the first time): `pip install -r requirements-ml.txt`

### 3. Offline tests (no internet needed)
```
python -m unittest discover -s tests
python scripts/evaluate.py tests/headlines_tuning.txt --gate 0.95
python scripts/evaluate.py tests/headlines_holdout.txt --gate 0.75
python scripts/evaluate.py tests/headlines_real_tuning.txt --gate 0.90
python scripts/evaluate.py tests/headlines_real_holdout.txt --gate 0.45
python scripts/validate_entities.py config/entities.json
```
Expected: `OK` from the unit tests; each evaluate line prints accuracy and does not print "FAIL: macro F1 … below gate". Add `--errors` to any evaluate command to list misclassified headlines.

### 4. Build the site from test data (offline)
```
python scripts/make_fixture_site.py fixture-site
python -m http.server -d fixture-site 8000
```
Open http://localhost:8000. You will see a handful of invented test stories (Pakistan, Hungary…). This checks the front end without touching any live source. Stop the server with Ctrl+C.

### 5. Build the real site locally (uses the internet)
```
python scripts/build_gazetteer.py --out state/gazetteer.json
python -m pipeline.run --state state --out dist/data
python -m pipeline.imagery --out dist/imagery --cache state/imagery
python scripts/healthcheck.py dist/data
python scripts/build_site.py dist
python -m http.server -d dist 8000
```
Open http://localhost:8000. `healthcheck` printing `healthcheck ok` means this build would be allowed to publish. The first run takes 2–4 minutes (Bluesky is sampled for 90 seconds). If a page looks stale after changes, hard-refresh (Ctrl+Shift+R): the site uses a service worker on localhost.

### 6. Browser tests (optional)
```
npm install --no-save playwright
npx playwright install chromium
python scripts/make_fixture_site.py fixture-site
node tests/e2e/run.js fixture-site shots
node tests/e2e/live.js https://blackfoxbrigade-lang.github.io/fashtrack.161.v1/ shots
```
The first command set prints about 50 PASS lines and "ALL PASSED". The live test prints load timings (`perf:`) and saves screenshots in `shots/`.

## Part D. Change something and launch it

1. Edit (for example `config/config.json` to add a feed, or `config/entities.json` to add a reviewed profile; see `docs/ENTITY_SCHEMA.md`).
2. Run Part C step 3.
3. `git add -A`, `git commit -m "describe the change"`, `git push`.
4. The push runs **ci** (tests and gates) and **update-and-deploy** (publishes). Watch both in Actions; both must be green.

## Part D2. Rebuild the geography (rarely needed)

Actions → **build-geo** → Run workflow. It rebuilds the gazetteer, state/province boundaries and place lists from GeoNames and Natural Earth and commits them (about 3 minutes). The next update publishes them.

## Part E. Optional settings (repository → Settings → Secrets and variables → Actions)

| What | Where | Effect |
|---|---|---|
| `ACLED_EMAIL`, `ACLED_PASSWORD` | Secrets | Adds ACLED political-violence data to scores (free researcher account at acleddata.com) |
| `ANTHROPIC_API_KEY` | Secret | With `WWAM_LLM` = `1` (Variable): paid Claude second pass for much better accuracy |
| `SITE_URL` | Variable | Only if you move the site to your own domain |
| `CONGRESS_API_KEY` | Secret | US Congress bills in the legislation monitor (free api.data.gov key, api.data.gov/signup). Without it the US is simply not listed. Replace it with a fresh key before the public launch: sign up again, paste the new key over the old secret; nothing else changes |

## Part F. When something is wrong

| Symptom | Where to look | Usual fix |
|---|---|---|
| Yellow "Data is N hours old" bar | Actions → update-and-deploy: any recent runs? | Run it by hand (Part B); check heartbeat is running |
| Run fails at **Publish gate** | Its log | A source outage: wait an hour, or remove the failing feed from `config/config.json` |
| A feed shows "failed" on the Data page | Data → Pipeline status | Remove or replace its URL in `config/config.json` |
| A story is in the wrong category | Note the headline | Add it with the right label to `tests/headlines_real_tuning.txt`, adjust `pipeline/classify.py`, rerun Part C step 3 |
| Globe is plain blue/green | Data page / imagery note under Layers | NASA imagery failed; the site falls back automatically and retries within 6 hours |

## Part F2. Releases, health states and held registrants

* **Publication health** (`data/health.json`, the status line, the Data page): HEALTHY, MINOR, SIGNIFICANT or CRITICAL
  DEGRADATION, or INVALID. CRITICAL and INVALID keep the last good release live (the deploy is skipped); the reasons
  are printed in the update run's log ("publication health: …"). A silent region or language is a coverage problem to
  investigate (a blackout, or a blocked group of feeds), never a sign of calm.
* **Releases** are published by `release.yml` after a successful live check, only for the commit the live site reports
  in `build.json`, after CI passed on it, with a CHANGELOG section for its version. To release: move `## Unreleased` to
  `## X.Y.Z — date`, bump `pyproject.toml`, push. Pre-releases: `X.Y.Z-rc.N` (or -beta.N, -alpha.N); `-dev.N` is never
  published. To label a release as deprecated or withdrawn, add it to `config/release_status.json`.
* **Held FARA registrants:** the network state on the `data` branch lists them in `fara_audit.review` by registration
  number and reason, never by name. Look each up at https://efile.fara.gov/ ; if it is an organisation, add the number
  to `config/fara_organisations.json`. Never add an individual.

* **Before pushing:** run the unit tests in a virtual environment built from `requirements.txt` only (optional
  libraries such as scipy absent), because the update workflow runs the same tests before every build: a failing
  test pauses data updates until it is fixed (see docs/INCIDENTS.md, 21 Dec 2026).

## Part G. Recovery and rollback

**The live site shows old data (Delayed or Stale).** The publish gate kept the last good release because a build looked
broken. Open the latest `update-and-deploy` run: the "Publish gate" step prints the reason. Fix it, or re-run the
workflow once the cause (for example a source outage) has passed. Nothing needs restoring: the previous deployment
stays live until a valid one replaces it.

**Releases.** Bump `version` in `pyproject.toml` and add a `## X.Y.Z — date` section at the top of `CHANGELOG.md`
(CI checks they match). When CI passes on `main`, the `release` workflow tags that commit `vX.Y.Z` and publishes a
GitHub release with that changelog section as its notes; a version that is already tagged is skipped. It can also be
run by hand (Actions → release → Run workflow).

**Roll back the code.** `git revert <commit>` on `main` and push; the push triggers a new build and deploy within about
7 minutes. Never force-push `main`.

**State guard.** Before each run saves its state, `scripts/check_state.py` compares it with the state it started from:
every JSON file must parse, no archived day, briefing or event record may disappear, no country's score history may
get shorter, and the event store may not collapse. If any check fails the "Save state" step fails, the previous state
stays on the `data` branch and nothing is deployed; the step's log lists the problems.

**Daily backups and restoration drill.** The `backup-and-restore-drill` workflow (04:17 UTC daily, or run it by hand)
keeps a copy of the `data` branch as a workflow artifact for 30 days (`wwam-state-<run id>`, a `.tar.gz`), then proves
the copy works: it unpacks it into an empty directory, rebuilds the site offline from it, and checks the result with
the publish gate, the JSON Schemas and the state guard. To restore from it, download the artifact, unpack it into
`state/` and push it to `data` with the commands of the "Save state" step.

**Roll back the data.** State lives on the `data` branch as one commit. GitHub keeps the previous force-pushed commits
reachable for a while (`git reflog` is not available remotely); the daily artifacts above cover 30 days. For a longer
copy of your own:
`git fetch origin data && git bundle create wwam-data-$(date +%F).bundle origin/data`. To restore, check the bundle out
into `state/`, then push it to `data` with the same commands the "Save state" step uses.

**Archive.** The daily archive is on the `data` branch (`archive/YYYY-MM.json`) and also served at
`data/archive/YYYY-MM.json`, so any copy of the site is a backup. To restore, copy the month files into
`archive/` on the `data` branch.

**Release verification failed in browsers** ("The latest update could not be verified"). The page keeps the last
complete release. Check `data/release.json` against the files: `python scripts/healthcheck.py dist/data` reproduces
the gate's checksum check on a local build.

**Readers' offline copies.** The Data page has a "Delete offline copy" button. Bumping `VERSION` in `web/sw.js` makes
every reader's browser replace the cached app shell on its next visit; data caches are refreshed on every online visit.

**Maintenance mode.** Disable the `update-and-deploy` workflow (Actions → workflow → "Disable workflow"). The site stays
up with its last release and shows Delayed, then Stale, so readers can see that updates have stopped.
