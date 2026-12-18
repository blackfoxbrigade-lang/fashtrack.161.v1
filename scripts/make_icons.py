"""Generates PWA icons into web/icons (needs Pillow). Run once; the output is committed."""
import os

from PIL import Image, ImageDraw

out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web", "icons")
os.makedirs(out, exist_ok=True)


def icon(size, maskable=False):
    im = Image.new("RGBA", (size, size), (8, 18, 24, 255))
    d = ImageDraw.Draw(im)
    pad = size * (0.22 if maskable else 0.10)
    box = [pad, pad, size - pad, size - pad]
    d.ellipse(box, fill=(12, 42, 58, 255), outline=(93, 182, 214, 255), width=max(2, size // 48))
    cx, cy, r = size / 2, size / 2, (size - 2 * pad) / 2
    w = max(1, size // 96)
    d.line([cx - r, cy, cx + r, cy], fill=(93, 182, 214, 160), width=w)
    d.ellipse([cx - r * .45, cy - r, cx + r * .45, cy + r], outline=(93, 182, 214, 160), width=w)
    d.arc([cx - r, cy - r * .55, cx + r, cy + r * .55], 200, 340, fill=(93, 182, 214, 160), width=w)
    d.arc([cx - r, cy - r * .55, cx + r, cy + r * .55], 20, 160, fill=(93, 182, 214, 160), width=w)
    dr = r * .17
    px, py = cx + r * .42, cy - r * .42
    d.ellipse([px - dr, py - dr, px + dr, py + dr], fill=(217, 83, 79, 255))
    return im


for s in (192, 512):
    icon(s).save(os.path.join(out, f"icon-{s}.png"))
icon(512, True).save(os.path.join(out, "icon-maskable-512.png"))
icon(180).save(os.path.join(out, "apple-touch-icon.png"))
print("icons written to", out)
