"""Fetches real satellite imagery from NASA GIBS (free, no key): the latest daily VIIRS true-color global
mosaic, with gaps filled from the Blue Marble base map. Writes earth.jpg and meta.json."""
import argparse
import io
import os
from datetime import datetime, timedelta, timezone

from .util import http_get, log, save_json

WMS = ("https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.1.1"
       "&STYLES=&SRS=EPSG:4326&BBOX=-180,-90,180,90&WIDTH={w}&HEIGHT={h}&FORMAT=image/jpeg&LAYERS={layer}")
DAILY = "VIIRS_SNPP_CorrectedReflectance_TrueColor"
BASE = "BlueMarble_ShadedRelief_Bathymetry"


def grab(layer, w, h, day=None):
    url = WMS.format(w=w, h=h, layer=layer) + (f"&TIME={day}" if day else "")
    data = http_get(url, timeout=120, retries=1, binary=True)
    if data[:2] != b"\xff\xd8" or len(data) < 100_000:
        raise ValueError(f"not a usable JPEG for {layer} {day}")
    return data


def build(w=4096, h=2048):
    now = datetime.now(timezone.utc)
    daily, day = None, None
    for back in (1, 2, 3):
        d = (now - timedelta(days=back)).date().isoformat()
        try:
            daily, day = grab(DAILY, w, h, d), d
            break
        except Exception as e:
            log("daily imagery failed", d, e)
    try:
        base = grab(BASE, w, h)
    except Exception as e:
        log("base imagery failed", e)
        base = None
    if daily is None and base is None:
        return None, None
    if daily is None:
        return base, {"layer": BASE, "date": None, "note": "static Blue Marble (daily imagery unavailable)"}
    if base is None:
        return daily, {"layer": DAILY, "date": day, "note": "daily mosaic"}
    try:
        from PIL import Image
        a = Image.open(io.BytesIO(daily)).convert("RGB")
        b = Image.open(io.BytesIO(base)).convert("RGB").resize(a.size)
        mask = a.convert("L").point(lambda p: 255 if p > 4 else 0)  # black = swath gap or polar night
        out = Image.composite(a, b, mask)
        buf = io.BytesIO()
        out.save(buf, "JPEG", quality=85, optimize=True)
        return buf.getvalue(), {"layer": DAILY, "date": day, "note": "daily mosaic, gaps filled from Blue Marble"}
    except Exception as e:
        log("compositing skipped:", e)
        return daily, {"layer": DAILY, "date": day, "note": "daily mosaic"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="dist/imagery")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    img, meta = build()
    if img is None:
        log("no imagery fetched; the site falls back to a generated globe texture")
        return 0
    with open(os.path.join(a.out, "earth.jpg"), "wb") as f:
        f.write(img)
    meta["generated"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    meta["credit"] = "Imagery courtesy of NASA EOSDIS GIBS / Worldview"
    save_json(os.path.join(a.out, "meta.json"), meta)
    log("imagery written", meta)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
