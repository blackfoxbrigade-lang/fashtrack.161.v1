"""Give each script URL in index.html a hash of the script's content (app.js?v=<hash>).

GitHub Pages lets browsers reuse files for up to 10 minutes, so without this a visitor could run an old app.js with a
new index.html and new data. Used by build_site.py (deploy) and make_fixture_site.py (tests)."""
import hashlib
import json
import re
from pathlib import Path

SCRIPTS = ("early.js", "modules/evidence.js", "app.js")
LAZY = ("globe3d", "views", "network", "research")          # modules/<name>.js, loaded by app.js on first use; hashes go in <meta name="wwam-modules">


def stamp(dist):
    dist = Path(dist)
    idx = (dist / "index.html").read_text(encoding="utf-8")
    mods = {m: hashlib.sha256((dist / "modules" / f"{m}.js").read_bytes()).hexdigest()[:10] for m in LAZY}
    idx, n = re.subn(r'<meta name="wwam-modules" content="[^"]*">', '<meta name="wwam-modules" content="' + json.dumps(mods, separators=(",", ":")).replace('"', "&quot;") + '">', idx)
    if n != 1:
        raise SystemExit("stamp_assets: expected one <meta name=\"wwam-modules\"> in index.html")
    for name in SCRIPTS:
        h = hashlib.sha256((dist / name).read_bytes()).hexdigest()[:10]
        idx, n = re.subn(r'src="' + re.escape(name) + r'(?:\?v=[0-9a-f]+)?"', f'src="{name}?v={h}"', idx)
        if n != 1:
            raise SystemExit(f'stamp_assets: expected one <script src="{name}"> in index.html, found {n}')
    (dist / "index.html").write_text(idx, encoding="utf-8")
