"""Builds web/icons/og.jpg, the 1200x630 preview shown when a WWAM link is shared (run once; the PNG is committed).
Needs Pillow, fontTools and brotli (to read the self-hosted WOFF2 fonts). The globe comes from docs/img/globe.jpg,
a live-check screenshot. Usage: python scripts/make_og_image.py"""
import io
import os

from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def font(name, size):
    f = TTFont(os.path.join(ROOT, "web", "fonts", name))
    f.flavor = None
    b = io.BytesIO()
    f.save(b)
    b.seek(0)
    return ImageFont.truetype(b, size)


W, H = 1200, 630
img = Image.new("RGB", (W, H), (15, 34, 48))
glow = Image.new("L", (W, H), 0)
ImageDraw.Draw(glow).ellipse((700, 80, 1240, 620), fill=120)
img.paste(Image.new("RGB", (W, H), (25, 62, 82)), (0, 0), glow.filter(ImageFilter.GaussianBlur(80)))
g = Image.open(os.path.join(ROOT, "docs", "img", "globe.jpg")).convert("RGB")
cx, cy, r = 440, 412, 226
globe = g.crop((cx - r, cy - r, cx + r, cy + r)).resize((470, 470), Image.LANCZOS)
mask = Image.new("L", globe.size, 0)
ImageDraw.Draw(mask).ellipse((2, 2, 468, 468), fill=255)
img.paste(globe, (705, 80), mask.filter(ImageFilter.GaussianBlur(1)))
d = ImageDraw.Draw(img)
title, sub, body = font("newsreader-latin-700-normal.woff2", 64), font("newsreader-latin-500-normal.woff2", 30), font("public-sans-latin-600-normal.woff2", 20)
d.text((70, 120), "World Wide", font=title, fill=(255, 255, 255))
d.text((70, 190), "Authoritarianism", font=title, fill=(255, 255, 255))
d.text((70, 260), "Monitor", font=title, fill=(255, 255, 255))
d.text((70, 352), "Track power. Examine evidence.", font=sub, fill=(190, 210, 218))
d.text((70, 390), "Understand change.", font=sub, fill=(190, 210, 218))
# the pressure scale: the five score bands, as on every country page
bands = [(0, 25, (111, 179, 160)), (25, 45, (201, 180, 63)), (45, 65, (227, 154, 59)), (65, 82, (217, 83, 79)), (82, 100, (163, 25, 91))]
x0, x1, y = 70, 600, 490
for a, b, c in bands:
    d.rounded_rectangle((x0 + (x1 - x0) * a / 100 + 2, y, x0 + (x1 - x0) * b / 100 - 2, y + 12), radius=3, fill=c)
for lab, at in ([("Low", 12), ("Guarded", 35), ("Elevated", 55), ("High", 73), ("Severe", 91)]):
    tw = d.textlength(lab, font=body)
    d.text((x0 + (x1 - x0) * at / 100 - tw / 2, y + 22), lab, font=body, fill=(157, 178, 187))
d.text((70, 560), "Daily, open data, every source linked", font=body, fill=(157, 178, 187))
out = os.path.join(ROOT, "web", "icons", "og.jpg")
img.save(out, quality=86, optimize=True)
print("wrote", out, os.path.getsize(out) // 1024, "KB")
