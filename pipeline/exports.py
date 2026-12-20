"""Open-data downloads (CSV) and an Atom feed for journalists and researchers."""
import csv
import os
from datetime import UTC, datetime
from xml.sax.saxutils import escape

from .scoring import IND


def write_csv(path, rows, fields):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)


def _iso(ts):
    return datetime.fromtimestamp(ts, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def countries_rows(scores, gen, regions=None):
    reg = (regions or {}).get("countries") or {}
    return [{"iso3": c, "country": s["name"], "region": (reg.get(c) or ["", ""])[0], "subregion": (reg.get(c) or ["", ""])[1],
             "score": s["score"], "baseline": s["baseline"], "event_adjustment": s["adjustment"],
             **{i: s["components"][i] for i in IND}, "events_30d": s["events30"], "sources_30d": s["sources30"],
             "confidence": s["confidence"],
             **{k: (s.get("explain", {}).get("dimensions") or {}).get(k, "") for k in DIMENSIONS}, "generated": gen} for c, s in sorted(scores.items())]


DIMENSIONS = ["baseline_quality", "reporting_coverage", "source_diversity", "classification_basis", "geographic_basis",
              "historical_completeness", "corroboration"]


def events_rows(events):
    return [{"id": e["id"], "date_utc": _iso(e["ts"]), "iso3": ";".join(e["iso3"]), "places": ";".join(e.get("places", [])),
             "type": e["type"], "severity": e["sev"], "source": e["source"], "n_sources": e["n_src"], "evidence": e.get("evidence", ""),
             "counts_in_score": (e.get("scoring") or {}).get("counts", ""), "title": e["title"], "url": e["url"]}
            for e in events]


def places_rows(places):
    return [{"id": p["id"], "name": p["name"], "kind": p["kind"], "iso3": p["iso3"], "lat": p["lat"], "lng": p["lng"],
             "local_pressure": p["pressure"], "events_30d": p["events"], "sources_30d": p["sources"]} for p in places]


def atom_feed(events, now, site_url, title="World Wide Authoritarianism Monitor", path="feed.xml", days=3, feed_id="feed"):
    """Atom 1.0 feed of the most significant recent stories. Entries link to the ORIGINAL publisher."""
    top = sorted([e for e in events if e["ts"] >= now - days * 86400 and e["type"] != "context"],
                 key=lambda e: (-e["sev"], -e["n_src"], -e["ts"]))[:40]
    top.sort(key=lambda e: -e["ts"])
    base = (site_url or "").rstrip("/")
    out = ['<?xml version="1.0" encoding="utf-8"?>', '<feed xmlns="http://www.w3.org/2005/Atom">',
           f"<title>{escape(title)}</title>", "<subtitle>Recent reports of threats to democratic governance, linked to original publishers.</subtitle>",
           f"<id>urn:wwam:{escape(feed_id)}</id>", f"<updated>{_iso(now)}</updated>"]
    if base:
        out += [f'<link rel="self" href="{escape(base)}/{escape(path)}"/>', f'<link href="{escape(base)}/"/>']
    for e in top:
        out += ["<entry>", f"<title>{escape(e['title'])}</title>", f'<link href="{escape(e["url"])}"/>', f"<id>urn:wwam:event:{escape(e['id'])}</id>",
                f"<updated>{_iso(e['ts'])}</updated>", f"<category term=\"{escape(e['type'])}\"/>",
                f"<summary>{escape(e['type'].title())} · {escape(', '.join(e['iso3']))} · reported by {escape(e['source'])}</summary>", "</entry>"]
    out.append("</feed>")
    return "\n".join(out)


def places_geojson(places, gen):
    """Provinces and cities with local pressure as GeoJSON points (WGS84). Points mark the gazetteer location of the
    place, not a verified boundary or the exact location of any event."""
    return {"type": "FeatureCollection", "generated": gen,
            "note": "Points are gazetteer locations (GeoNames, CC BY), not event locations or boundaries. Local pressure has no expert baseline.",
            "features": [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(p["lng"], 4), round(p["lat"], 4)]},
                          "properties": {"id": p["id"], "name": p["name"], "kind": p["kind"], "iso3": p["iso3"], "local_pressure": p["pressure"],
                                         "events_30d": p["events"], "sources_30d": p["sources"]}}
                         for p in places if p.get("lat") is not None and p.get("lng") is not None]}

