"""Copies the static front end into dist/ and writes sitemap.xml and robots.txt (set SITE_URL for absolute URLs)."""
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path

root = Path(__file__).resolve().parent.parent
dist = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "dist"
dist.mkdir(parents=True, exist_ok=True)
shutil.copytree(root / "web", dist, dirs_exist_ok=True)
(dist / ".nojekyll").write_text("")
from stamp_assets import stamp  # noqa: E402

stamp(dist)
from research_package import build as research_package  # noqa: E402

research_package(dist)          # data/wwam-release.zip, when the pipeline has written dist/data
# build.json: which commit and version this deployment is (read by the release workflow and the live check)
import json as _json  # noqa: E402
import time as _time  # noqa: E402
import tomllib as _toml  # noqa: E402

(dist / "build.json").write_text(_json.dumps({
    "commit": os.environ.get("GITHUB_SHA", ""), "version": _toml.load(open(root / "pyproject.toml", "rb"))["project"]["version"],
    "built": _time.strftime("%Y-%m-%dT%H:%M:%SZ", _time.gmtime()), "run_id": os.environ.get("GITHUB_RUN_ID", "")}))
site = os.environ.get("SITE_URL", "").rstrip("/")
(dist / "robots.txt").write_text("User-agent: *\nAllow: /\n" + (f"Sitemap: {site}/sitemap.xml\n" if site else ""))
from static_pages import build as static_pages  # noqa: E402

print("static country pages:", static_pages(str(dist), site))     # country/<ISO3>.html and sitemap.xml
# absolute addresses for link previews (og:url, og:image, canonical) when the site address is known
idx = dist / "index.html"
idx.write_text(idx.read_text(encoding="utf-8").replace("__SITE__/", (site + "/") if site else ""), encoding="utf-8")
print("site built in", dist)
