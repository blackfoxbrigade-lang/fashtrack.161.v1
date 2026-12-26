# Security

WWAM is a static site on GitHub Pages with no accounts, no server-side code and no stored personal data. Its data is
rebuilt by GitHub Actions from public sources.

## Reporting a vulnerability

Please do not post details of a vulnerability in a public issue. Use GitHub's private vulnerability reporting
(**Security → Report a vulnerability** on the repository page) when it is enabled. If it is not, open an issue titled
"Security report" with no details, and the maintainer will arrange a private channel.

## Design

* **No server, no accounts, no cookies.** The site is static (GitHub Pages). Workflows get `contents: write` only where
  they must commit state, geography or result branches, `pages: write` only for deploy, and `actions: write` only where
  they start another workflow.
* **Untrusted input everywhere.** Headlines, URLs and feed fields are treated as hostile: every value rendered in the
  page is HTML-escaped, and only `http(s)` URLs become links (`javascript:` and others become `#`). Browser tests inject
  hostile headlines and URLs and check they render inert. Output of the optional Claude pass is validated into fixed
  categories, ISO codes and an organisation-name pattern, so text inside a headline cannot change the pipeline's
  behaviour beyond a category label.
* **No secrets in the client.** Optional keys (`ACLED_*`, `ANTHROPIC_API_KEY`) live in GitHub Actions secrets and are
  used only by the pipeline.
* **Privacy:** see `docs/PRIVACY.md`. Profiles are limited to public roles and validated against a field whitelist that
  rejects addresses, phone numbers, emails and ID numbers. Watchlists, saved searches and visit history stay in the
  reader's browser.

## What is checked automatically

`scripts/check_security.py` runs in CI on every push and fails the build if any of these breaks:

* **Content-Security-Policy** (meta tag in `web/index.html`): scripts only from the site itself, no `unsafe-inline` or
  `unsafe-eval` for scripts, `object-src 'none'`, `base-uri 'self'`, `form-action 'none'`.
* **No inline script**: no inline `<script>` blocks or event-handler attributes in the page or in the HTML the scripts
  build; no `eval`, `new Function`, string timers or `document.write`.
* **Links from data**: every link built from published data goes through `safe()` (http and https only) or `esc()`,
  or is an internal `#/` route; every link that opens a new tab has `rel="noopener"`. All text from sources is escaped
  before it is placed in the page.
* **Bundled library**: `web/vendor/*.js` must match `web/vendor/SHA256SUMS` (the 3D library is self-hosted, never
  loaded from a CDN).
* **Workflows**: every action pinned to a full commit SHA; every workflow declares the token permissions it needs;
  no issue, comment, branch-name or dispatch input text written straight into a `run:` script (it is passed through
  `env:` instead). Profile approvals run only for issues opened by the repository owner.
* **Secrets**: no committed GitHub, AWS, Anthropic or OpenAI keys or private keys. The optional ACLED and Anthropic
  credentials live only in repository secrets.
* **Dependencies**: `pip-audit` checks the production Python dependencies (`requirements.txt`) for known
  vulnerabilities on every push; Dependabot proposes updates to actions and packages. The optional machine-learning
  dependencies (`requirements-ml.txt`) run only inside the update workflow on public headlines and are not audited in CI.

## Data integrity

Each release lists the SHA-256 of every dataset (`data/release.json`); the page checks them before switching to a new
release. A state guard stops a run from saving state that would lose archived records, and a daily workflow keeps
30 days of backups and proves they restore (docs/RUNBOOK.md, part G).

## Contributor files

[Local exchange procedure and independent review scope](docs/CONTRIBUTOR_REVIEW.md). Private intake remains closed. Browser and Node interoperability checks are automated engineering evidence only.

[Independent assessment request, proposed access controls and incident exercise](docs/INDEPENDENT_ASSESSMENT.md)
