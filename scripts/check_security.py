"""Static security checks for the site and the workflows (runs in CI; exits 1 with a list of problems).

Site (web/):
  * the Content-Security-Policy stays strict: scripts only from the site itself, no 'unsafe-inline' or 'unsafe-eval'
    for scripts, no plugins, no <base> changes, no form posts;
  * no inline <script> blocks and no inline event-handler attributes (onclick=...) in index.html or in the HTML the
    scripts build (the CSP would block them, so they are bugs as well as risks);
  * no eval, new Function, string timers or document.write in the site's own scripts;
  * every link that opens a new tab has rel="noopener";
  * every link built from data goes through safe() (http/https only), esc(), placeHref() or is an internal #/ route;
  * the bundled library files match the checksums in web/vendor/SHA256SUMS.
Workflows (.github/workflows/):
  * every action is pinned to a full commit SHA, and every workflow declares its token permissions;
  * no `${{ github.event... }}` or `${{ github.head_ref }}` written straight into a run: script (pass such values
    through env: instead, so text in an issue or branch name cannot become a command).
Repository: no committed secrets (GitHub, AWS, Anthropic or OpenAI key patterns, API keys written into URLs or
headers, private keys).
Accepted vulnerabilities (ci.yml `--ignore-vuln`) stay justified: the affected feature is never used.
"""
import hashlib
import os
import re
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(ROOT, "web")
SITE_JS = ["app.js", "early.js", "sw.js"] + [os.path.join("modules", f) for f in sorted(os.listdir(os.path.join(WEB, "modules"))) if f.endswith(".js")]
SECRET = re.compile(r"(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|AKIA[0-9A-Z]{16}|sk-ant-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{40,}"
                    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----|api_key=[A-Za-z0-9]{32,}|X-Api-Key['\"]?\s*[:,]\s*['\"][A-Za-z0-9]{32,})")
# vulnerabilities accepted in ci.yml, each with the feature whose use would make it reachable
ACCEPTED = {"CVE-2026-137940": re.compile(r"\bImageMath\b")}
SKIP_DIRS = {".git", "node_modules", "__pycache__", "dist", "state", "vendor", ".ruff_cache"}


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return f.read()


def check_csp(html):
    errs = []
    m = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)"', html)
    if not m:
        return ["index.html: no Content-Security-Policy meta tag"]
    pol = {d.split()[0]: d.split()[1:] for d in (x.strip() for x in m.group(1).split(";")) if d}
    if pol.get("script-src") != ["'self'"]:
        errs.append(f"CSP script-src must be exactly 'self' (is {pol.get('script-src')})")
    for k, want in (("object-src", ["'none'"]), ("base-uri", ["'self'"]), ("form-action", ["'none'"])):
        if pol.get(k) != want:
            errs.append(f"CSP {k} must be {want} (is {pol.get(k)})")
    if any("unsafe-eval" in v for vals in pol.values() for v in vals):
        errs.append("CSP allows 'unsafe-eval'")
    if "default-src" not in pol:
        errs.append("CSP has no default-src")
    return errs


def check_html(html):
    errs = []
    if re.search(r"<script(?![^>]*\bsrc=)[^>]*>", html, re.I):
        errs.append("index.html: inline <script> block (the CSP blocks it)")
    if re.search(r"<[a-z][^>]*\son[a-z]+\s*=", html, re.I):
        errs.append("index.html: inline event-handler attribute")
    return errs


def check_js(name, src):
    errs = []
    for pat, what in ((r"\beval\s*\(", "eval()"), (r"\bnew\s+Function\s*\(", "new Function()"), (r"\bdocument\.write\s*\(", "document.write()"),
                      (r"\bset(?:Timeout|Interval)\s*\(\s*[\"'`]", "a string passed to a timer"),
                      (r"<[a-z][^<>`]*\son[a-z]+=[\"']", "an inline event-handler attribute in generated HTML")):
        for m in re.finditer(pat, src):
            errs.append(f"{name}:{src.count(chr(10), 0, m.start()) + 1}: {what}")
    for m in re.finditer(r"<a\b[^<>]*target=\"_blank\"[^<>]*>", src):
        if "noopener" not in m.group(0):
            errs.append(f"{name}:{src.count(chr(10), 0, m.start()) + 1}: target=_blank without rel=noopener")
    for m in re.finditer(r'href="\$\{\s*([^}]*)\}', src):
        if not re.match(r"(safe|esc|placeHref)\(", m.group(1)):
            errs.append(f"{name}:{src.count(chr(10), 0, m.start()) + 1}: link built from data without safe()/esc(): {m.group(1)[:60]}")
    return errs


def check_vendor():
    sums = os.path.join(WEB, "vendor", "SHA256SUMS")
    if not os.path.exists(sums):
        return ["web/vendor/SHA256SUMS missing"]
    want = dict(reversed(line.split(None, 1)) for line in read(sums).splitlines() if line.strip())
    want = {k.strip().lstrip("*"): v for k, v in want.items()}
    errs, files = [], sorted(f for f in os.listdir(os.path.join(WEB, "vendor")) if f.endswith(".js"))
    for f in files:
        with open(os.path.join(WEB, "vendor", f), "rb") as fh:
            h = hashlib.sha256(fh.read()).hexdigest()
        if want.get(f) != h:
            errs.append(f"web/vendor/{f}: checksum does not match SHA256SUMS")
    for f in want:
        if f not in files:
            errs.append(f"web/vendor/SHA256SUMS lists a missing file: {f}")
    return errs


def check_workflows():
    errs, d = [], os.path.join(ROOT, ".github", "workflows")
    for fn in sorted(os.listdir(d)):
        if not fn.endswith((".yml", ".yaml")):
            continue
        text = read(d, fn)
        wf = yaml.safe_load(text) or {}
        if "permissions" not in wf:
            errs.append(f"{fn}: no top-level permissions: block (the token would get the repository default)")
        for m in re.finditer(r"uses:\s*([^\s#]+)", text):
            ref = m.group(1)
            if ref.startswith("./") or ref.startswith("docker://"):
                continue
            if not re.search(r"@[0-9a-f]{40}$", ref):
                errs.append(f"{fn}: action not pinned to a commit SHA: {ref}")
        for job, spec in (wf.get("jobs") or {}).items():
            for i, step in enumerate((spec or {}).get("steps") or []):
                run = step.get("run") or ""
                if re.search(r"\$\{\{\s*github\.(event\.|head_ref)", run):
                    errs.append(f"{fn}: job {job} step {i + 1} puts github.event/head_ref straight into run: (pass it through env:)")
    return errs


def check_secrets():
    errs = []
    for d, dirs, files in os.walk(ROOT):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
        for fn in files:
            if fn.endswith((".png", ".jpg", ".pdf", ".woff2", ".gz", ".zip", ".onnx", ".bin")):
                continue
            p = os.path.join(d, fn)
            try:
                with open(p, encoding="utf-8") as f:
                    txt = f.read()
            except (UnicodeDecodeError, OSError):
                continue
            if SECRET.search(txt) and not p.endswith("check_security.py"):
                errs.append(f"{os.path.relpath(p, ROOT)}: looks like a committed secret")
    return errs


def check_accepted():
    errs = []
    for d in ("pipeline", "scripts"):
        for fn in sorted(os.listdir(os.path.join(ROOT, d))):
            if fn.endswith(".py") and fn != "check_security.py":
                txt = read(ROOT, d, fn)
                errs += [f"{d}/{fn}: uses the feature behind accepted {cve}; upgrade Pillow or stop using it"
                         for cve, rx in ACCEPTED.items() if rx.search(txt)]
    ci = read(ROOT, ".github", "workflows", "ci.yml")
    errs += [f"ci.yml ignores {cve}, which check_security.py does not justify" for cve in re.findall(r"--ignore-vuln (\S+)", ci) if cve not in ACCEPTED]
    return errs


def main():
    html = read(WEB, "index.html")
    errs = check_csp(html) + check_html(html)
    for name in SITE_JS:
        errs += check_js(name, read(WEB, name))
    errs += check_vendor() + check_workflows() + check_secrets() + check_accepted()
    for e in errs:
        print("security:", e)
    print("security checks: ok" if not errs else f"security checks: {len(errs)} problem(s)")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
