"""Static, indexable pages (1.15.1): one per scored country at country/<ISO3>.html, plus sitemap.xml.

The app lives behind #/ addresses, which search engines and link previews do not read. These pages carry the same
published facts in plain HTML (score, band, indicators, latest headlines with links to their publishers) and link
into the interactive profile. Built from the release's own files at deploy time; nothing here is computed anew."""
import html
import json
import os
from datetime import UTC, datetime

BANDS = [(0, 25, "#6fb3a0", "Low"), (25, 45, "#c9b43f", "Guarded"), (45, 65, "#e39a3b", "Elevated"), (65, 82, "#d9534f", "High"), (82, 101, "#a3195b", "Severe")]
IND = {"violence": "Political violence", "press": "Press freedom", "courts": "Courts and law", "elections": "Elections", "minorities": "Minority rights"}
SITE_NAME = "World Wide Authoritarianism Monitor"
CSS = """@font-face{font-family:'Public Sans';font-weight:400;font-display:swap;src:url(../fonts/public-sans-latin-400-normal.woff2) format('woff2')}
@font-face{font-family:'Public Sans';font-weight:600;font-display:swap;src:url(../fonts/public-sans-latin-600-normal.woff2) format('woff2')}
@font-face{font-family:Newsreader;font-weight:700;font-display:swap;src:url(../fonts/newsreader-latin-700-normal.woff2) format('woff2')}
body{margin:0;font:16px/1.55 'Public Sans',system-ui,sans-serif;background:#eef2f0;color:#132029}
header{background:#0f2230;color:#fff;padding:14px 24px}header a{color:#fff;font-weight:600;text-decoration:none}
main{max-width:760px;margin:0 auto;padding:28px 22px 48px}h1{font:700 40px/1.05 Newsreader,Georgia,serif;margin:0 0 8px}
h2{font:700 21px/1.25 Newsreader,Georgia,serif;margin:30px 0 8px;padding-top:14px;border-top:1px solid #d2dbda}
.score{font:700 58px/1 Newsreader,Georgia,serif}.band{display:inline-block;padding:2px 10px;border-radius:99px;font-weight:600;margin-left:10px;vertical-align:14px}
.scale{display:flex;gap:2px;height:8px;margin:14px 0 4px}.scale i{display:block;border-radius:2px}.meta{color:#53646c;font-size:14px}
table{border-collapse:collapse;width:100%}td{padding:6px 4px;border-bottom:1px solid #d2dbda}td:last-child{text-align:right;font-variant-numeric:tabular-nums}
a{color:#17708f}.cta{display:inline-block;margin:18px 0;background:#17708f;color:#fff;padding:9px 16px;border-radius:6px;text-decoration:none;font-weight:600}
li{margin:6px 0}"""


def band(s):
    return next((c, label) for a, b, c, label in BANDS if a <= s < b)


def page(iso, c, events, gen, site):
    e = html.escape
    name, s = c["name"], c["score"]
    colour, label = band(s)
    fg = "#14232b" if s < 65 else "#fff"
    url = f"{site}/country/{iso}.html" if site else f"{iso}.html"
    app = f"../#/c/{iso}"
    desc = (f"{name}: overall risk {s} of 100 ({label}) on the World Wide Authoritarianism Monitor, from an expert baseline "
            f"and {c.get('events30', 0)} reported developments in 30 days. Indicators, sources and open data.")
    scale = "".join(f'<i style="flex:{min(b, 100) - a};background:{col};opacity:{1 if a <= s < b else .3}"></i>' for a, b, col, _ in BANDS)
    ind = "".join(f"<tr><td>{IND[k]}</td><td>{v}</td></tr>" for k, v in (c.get("components") or {}).items() if k in IND)
    heads = "".join(f'<li><a href="{e(x["url"])}" rel="noopener noreferrer nofollow">{e(x["title"])}</a> <span class="meta">'
                    f'{e(x.get("source") or "")}, {datetime.fromtimestamp(x["ts"], UTC).strftime("%d %b %Y")}</span></li>' for x in events[:8])
    hist = c.get("history") or {}
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(name)}: democracy risk {s}/100 ({label}) · {SITE_NAME}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(url)}">
<meta property="og:type" content="article"><meta property="og:title" content="{e(name)}: risk {s} of 100 ({label})">
<meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{e(url)}">
<meta property="og:image" content="{e(site + '/icons/og.jpg' if site else '../icons/og.jpg')}"><meta name="twitter:card" content="summary_large_image">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; script-src 'none'; object-src 'none'; base-uri 'self'; form-action 'none'">
<style>{CSS}</style></head>
<body><header><a href="../">{SITE_NAME}</a></header>
<main><p class="meta"><a href="../">World</a> › {e(name)}</p>
<h1>{e(name)}</h1>
<p><span class="score">{s}</span><span class="band" style="background:{colour};color:{fg}">{label}</span></p>
<div class="scale" role="img" aria-label="Risk score {s} of 100, {label}">{scale}</div>
<p class="meta">Overall risk from 0 to 100: an expert baseline (V-Dem, {e(str((c.get('explain') or {}).get('baseline_year', '') or 'latest year'))}) adjusted by
recent documented developments ({c.get('events30', 0)} in 30 days, from {c.get('sources30', 0)} independent outlets). Reporting coverage:
{e(str(c.get('confidence', 'unknown')))}. Observed since {e(str(hist.get('first', 'the start of monitoring')))}. Silence is never read as safety.</p>
<a class="cta" href="{app}">Open the interactive profile</a>
<h2>Indicators</h2><table>{ind}</table>
<h2>Latest reported developments</h2>{f"<ul>{heads}</ul>" if heads else '<p class="meta">No developments reported in the current window. That is not evidence that nothing happened.</p>'}
<p class="meta">Headlines link to their original publishers. Classified automatically; see the method and its limits in the app.</p>
<h2>Data and citation</h2><p class="meta">Updated {e(gen)}. Open data (CC BY-SA 4.0): <a href="../data/countries.csv">countries.csv</a>,
<a href="../data/countries.json">countries.json</a>. Cite as: World Wide Authoritarianism Monitor, "{e(name)}", {e(gen[:10])}, {e(url)}.</p>
</main></body></html>
"""


def build(dist, site=""):
    d = os.path.join(dist, "data")
    try:
        cj = json.load(open(os.path.join(d, "countries.json"), encoding="utf-8"))
        ev = json.load(open(os.path.join(d, "events.json"), encoding="utf-8")).get("events", [])
    except (OSError, ValueError):
        return 0
    gen = cj.get("generated", "")
    by = {}
    for x in sorted(ev, key=lambda x: -x["ts"]):
        for iso in x.get("iso3", [])[:1]:
            by.setdefault(iso, []).append(x)
    out = os.path.join(dist, "country")
    os.makedirs(out, exist_ok=True)
    n = 0
    for iso, c in sorted(cj.get("countries", {}).items()):
        if not isinstance(c.get("score"), (int, float)) or not c.get("name"):
            continue
        with open(os.path.join(out, f"{iso}.html"), "w", encoding="utf-8") as f:
            f.write(page(iso, c, by.get(iso, []), gen, site))
        n += 1
    if site:
        day = gen[:10]
        urls = [f"{site}/"] + [f"{site}/country/{iso}.html" for iso in sorted(cj.get("countries", {}))]
        with open(os.path.join(dist, "sitemap.xml"), "w", encoding="utf-8") as f:
            f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                    + "".join(f"<url><loc>{html.escape(u)}</loc><lastmod>{day}</lastmod></url>\n" for u in urls) + "</urlset>\n")
    return n
