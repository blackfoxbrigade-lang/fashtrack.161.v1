"""Fetches real satellite imagery from NASA GIBS (free, no key): the latest daily VIIRS true-color global
mosaic, with gaps filled from the Blue Marble base map. Writes earth.jpg and meta.json."""
import argparse
import io
import os
from datetime import UTC, datetime, timedelta

from .util import http_get, load_json, log, save_json

WMS = ("https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.1.1"
       "&STYLES=&SRS=EPSG:4326&BBOX=-180,-90,180,90&WIDTH={w}&HEIGHT={h}&FORMAT=image/jpeg&LAYERS={layer}")
# SNPP VIIRS and MODIS Terra returned blank mosaics in Dec 2026; NOAA-21/NOAA-20 VIIRS work. Tried in order.
DAILY_LAYERS = ["VIIRS_NOAA21_CorrectedReflectance_TrueColor", "VIIRS_NOAA20_CorrectedReflectance_TrueColor",
                "VIIRS_SNPP_CorrectedReflectance_TrueColor"]
DAILY = DAILY_LAYERS[0]
BASE = "BlueMarble_ShadedRelief_Bathymetry"


def grab(layer, w, h, day=None):
    url = WMS.format(w=w, h=h, layer=layer) + (f"&TIME={day}" if day else "")
    data = http_get(url, timeout=120, retries=1, binary=True)
    if data[:2] != b"\xff\xd8" or len(data) < 100_000:
        raise ValueError(f"not a usable JPEG for {layer} {day}")
    return data


def build(w=4096, h=2048):
    now = datetime.now(UTC)
    daily, day, layer = None, None, DAILY
    for back in (1, 2, 3):
        d = (now - timedelta(days=back)).date().isoformat()
        for lyr in DAILY_LAYERS:
            try:
                daily, day, layer = grab(lyr, w, h, d), d, lyr
                break
            except Exception as e:
                log("daily imagery failed", lyr, d, e)
        if daily:
            break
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
        return daily, {"layer": layer, "date": day, "note": "daily mosaic"}
    try:
        from PIL import Image
        a = Image.open(io.BytesIO(daily)).convert("RGB")
        b = Image.open(io.BytesIO(base)).convert("RGB").resize(a.size)
        mask = a.convert("L").point(lambda p: 255 if p > 4 else 0)  # black = swath gap or polar night
        out = Image.composite(a, b, mask)
        buf = io.BytesIO()
        out.save(buf, "JPEG", quality=80, optimize=True, progressive=True)
        return buf.getvalue(), {"layer": layer, "date": day, "note": "daily mosaic, gaps filled from Blue Marble"}
    except Exception as e:
        log("compositing skipped:", e)
        return daily, {"layer": layer, "date": day, "note": "daily mosaic"}


FILES = ("earth.jpg", "earth-2k.jpg", "earth.webp", "earth-2k.webp", "meta.json")


def webp_copies(out):
    """WebP versions of both sizes (about a fifth to a quarter smaller at the same visual quality); the JPEGs stay as
    the fallback. Returns True when both were written."""
    try:
        from PIL import Image
        for src, dst, q in (("earth.jpg", "earth.webp", 76), ("earth-2k.jpg", "earth-2k.webp", 78)):
            Image.open(os.path.join(out, src)).convert("RGB").save(os.path.join(out, dst), "WEBP", quality=q, method=4)
        return True
    except Exception as e:
        log("webp copies skipped:", e)
        for dst in ("earth.webp", "earth-2k.webp"):
            if os.path.exists(os.path.join(out, dst)):
                os.remove(os.path.join(out, dst))
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="dist/imagery")
    ap.add_argument("--cache", help="directory kept between runs; NASA is asked at most every few hours")
    ap.add_argument("--max-age-hours", type=float, default=6)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    import shutil
    if a.cache:
        cm = load_json(os.path.join(a.cache, "meta.json"), None)
        if cm and os.path.exists(os.path.join(a.cache, "earth.jpg")):
            age = (datetime.now(UTC) - datetime.fromisoformat(cm["generated"])).total_seconds() / 3600
            if age < a.max_age_hours:
                for fn in FILES:
                    if os.path.exists(os.path.join(a.cache, fn)):
                        shutil.copy(os.path.join(a.cache, fn), os.path.join(a.out, fn))
                log(f"imagery from cache ({age:.1f} h old)")
                return 0
    img, meta = build()
    if img is None:
        log("no imagery fetched; the site falls back to a generated globe texture")
        return 0
    with open(os.path.join(a.out, "earth.jpg"), "wb") as f:
        f.write(img)
    try:  # half-size copy for phones: a quarter of the bytes
        from PIL import Image
        im = Image.open(io.BytesIO(img)).convert("RGB")
        im.resize((im.width // 2, im.height // 2), Image.LANCZOS).save(os.path.join(a.out, "earth-2k.jpg"), "JPEG", quality=84, optimize=True, progressive=True)
    except Exception as e:
        log("2k copy skipped:", e)
        shutil.copy(os.path.join(a.out, "earth.jpg"), os.path.join(a.out, "earth-2k.jpg"))
    meta["webp"] = webp_copies(a.out)
    meta["generated"] = datetime.now(UTC).isoformat(timespec="seconds")
    meta["credit"] = "Imagery courtesy of NASA EOSDIS GIBS / Worldview"
    save_json(os.path.join(a.out, "meta.json"), meta)
    if a.cache:
        os.makedirs(a.cache, exist_ok=True)
        for fn in FILES:
            if os.path.exists(os.path.join(a.out, fn)):
                shutil.copy(os.path.join(a.out, fn), os.path.join(a.cache, fn))
    log("imagery written", meta)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
