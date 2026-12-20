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
site = os.environ.get("SITE_URL", "").rstrip("/")
(dist / "robots.txt").write_text("User-agent: *\nAllow: /\n" + (f"Sitemap: {site}/sitemap.xml\n" if site else ""))
if site:
    urls = ["", "#/rankings", "#/news", "#/method"]
    (dist / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                      + "".join(f"<url><loc>{site}/{u}</loc></url>\n" for u in urls[:1]) + "</urlset>\n")
print("site built in", dist)
