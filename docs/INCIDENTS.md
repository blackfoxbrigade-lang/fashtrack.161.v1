# Incidents

## 2026-12-21 · Data updates paused for about six hours (14:52–20:48 UTC)

**What happened.** A unit test added in 1.16.0 imported scipy, an optional library used only by a benchmark script.
It was installed on the development machine but not on GitHub's runners, so the test failed in CI and in the update
workflow, which runs the unit tests before building. Every update from 14:52 to 20:48 UTC stopped at that step.

**Effect.** The publish gate worked as designed: nothing broken was published, and the last good release (1.15.1,
data from 14:40 UTC) stayed live. The site showed its data as delayed, then stale. No data was lost: collection
resumed with the next successful run, and stories from the gap were collected from feeds and GDELT files still
available. 1.16.0 was never published as a GitHub release because its CI run had failed.

**Fix.** The test skips its scipy step when scipy is absent (056f693). **Prevention:** run the unit tests without
optional libraries before pushing (`python -I -m unittest discover -s tests` in a virtual environment built from
`requirements.txt` only), and check the CI result of every push before starting further work.
