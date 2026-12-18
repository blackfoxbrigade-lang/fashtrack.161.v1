# Launch checklist

**Before the first public announcement**
- [ ] Create the repo, set Pages source to **GitHub Actions**, run *update-and-deploy* once.
- [ ] Open **Method → Pipeline status**. Fix or remove any failing feed in `config/config.json`. Confirm `countries scored` is above ~150 and the gazetteer count is in the thousands (not 187, the seed).
- [ ] Set repository variable `SITE_URL`, and fill in `web/site.json` (`repo_url`, `corrections_email`).
- [ ] Spot-check 30 published stories by hand: is each classified sensibly, with the right country and place? Record the error rate in METHODOLOGY.md.
- [ ] Write a **new blind holdout** (60+ real headlines from the first week, labelled by someone who has not seen the rules) and report its score.
- [ ] Compare country scores with V-Dem and Freedom House for ~20 countries you know well. Adjust `config/config.json` if the ordering looks wrong.
- [ ] Self-host jsDelivr libraries and Google Fonts (PRIVACY.md) if you do not want third-party requests.
- [ ] Get a lawyer to review EDITORIAL_POLICY.md and any person-profile before publishing it.
- [ ] Add 5–10 reviewed organisation profiles with a second reviewer. Add people last, if at all.
- [ ] Test on a real phone (install as app) and with a screen reader and keyboard only.

**Ongoing**
- [ ] Watch for failed workflow emails. GitHub pauses scheduled workflows after 60 days without repository activity.
- [ ] Review `review_queue.json` on the `data` branch weekly.
- [ ] Re-baseline each spring after V-Dem releases (automatic; confirm `baseline.year` in meta.json).
- [ ] Triage correction issues within 7 days.

**Mobile app stores (optional)** The site is an installable PWA. To list it in app stores, wrap it with PWABuilder or Capacitor; this needs developer accounts (Apple $99/yr, Google $25 once).
