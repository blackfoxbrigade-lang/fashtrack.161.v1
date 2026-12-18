# Security

## Reporting

Please report vulnerabilities privately through GitHub: **Security → Report a vulnerability** on this repository.
Do not open a public issue for anything exploitable. Expect an acknowledgement within a week.

## Design

- **No server, no accounts, no cookies.** The site is static (GitHub Pages). The pipeline runs in GitHub Actions with
  `contents: write` only where it must commit state, geography or result branches (screenshots, samples, model scores), `pages: write` only for deploy, and `actions: write`
  only for the heartbeat.
- **Untrusted input everywhere.** Headlines, URLs and feed fields are treated as hostile: every value rendered in the
  page is HTML-escaped, and only `http(s)` URLs become links (`javascript:` and others become `#`). Browser tests inject
  hostile headlines and URLs and check they render inert. Model output (optional Claude pass) is validated into fixed
  enums, ISO codes and an organisation-name pattern, so prompt injection inside a headline cannot change the pipeline's
  behaviour beyond a category label.
- **Content-Security-Policy** limits scripts to this site and jsDelivr, images to this site, data URLs and NASA GIBS, and
  disables objects, base-URI changes and form submission. **Subresource Integrity** hashes pin the exact CDN library files.
- **No secrets in the client.** Optional API keys (`ACLED_*`, `ANTHROPIC_API_KEY`) live in GitHub Actions secrets and are
  used only by the pipeline.
- **Privacy:** see `docs/PRIVACY.md`. Profiles are limited to public roles and validated against a field whitelist that
  rejects addresses, phone numbers, emails and ID numbers. The labelling page stores labels only in your browser.
- **Supply chain:** dependencies are version-ranged in `requirements*.txt`, and Dependabot proposes updates to pip and
  GitHub Actions monthly.
