#!/usr/bin/env python3
"""Make tall 1000x1500 Pinterest pins for AlluredHomeCanvas Etsy listings.

Layout: room/product photo on top (cover-cropped), a headline band below
with the shop name. Fonts live in assets/fonts so it runs anywhere.

Single pin:
  python3 scripts/make_tall_pin.py --image URL_OR_PATH --headline "Moody Burgundy Rose Wallpaper" \
      --out assets/pins/etsy/pin-4639116960-img2.jpg [--theme dark|light] [--sub "..."]

Batch (JSON list of {"key","image_url","headline","theme"?,"sub"?}):
  python3 scripts/make_tall_pin.py --batch jobs.json --outdir assets/pins/etsy
"""
import argparse, io, json, os, sys, urllib.request
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "assets", "fonts")
W, H = 1000, 1500
PHOTO_H = 1060
DEFAULT_SUB = "PEEL & STICK  ·  REMOVABLE  ·  FREE SHIPPING"
FOOTER = "AlluredHomeCanvas  ·  Etsy"

THEMES = {
    "light": {"bg": (246, 241, 233), "text": (43, 39, 35), "muted": (120, 108, 96), "rule": (190, 160, 110)},
    "dark": {"bg": (30, 29, 31), "text": (241, 234, 222), "muted": (190, 178, 160), "rule": (190, 160, 110)},
}


def font(name, size, variation=None):
    f = ImageFont.truetype(os.path.join(FONTS, name), size)
    if variation:
        f.set_variation_by_name(variation)
    return f


def load_image(src):
    if src.startswith("http"):
        req = urllib.request.Request(src, headers={"User-Agent": "Mozilla/5.0"})
        data = urllib.request.urlopen(req, timeout=60).read()
        return Image.open(io.BytesIO(data)).convert("RGB")
    return Image.open(src).convert("RGB")


def cover(im, w, h):
    scale = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    left = (im.width - w) // 2
    top = (im.height - h) // 2
    return im.crop((left, top, left + w, top + h))


def wrap(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def spaced(draw, xy_center, text, fnt, fill, tracking=2):
    total = sum(draw.textlength(c, font=fnt) for c in text) + tracking * (len(text) - 1)
    x = xy_center[0] - total / 2
    for c in text:
        draw.text((x, xy_center[1]), c, font=fnt, fill=fill)
        x += draw.textlength(c, font=fnt) + tracking


def make_pin(image_src, headline, out, theme="light", sub=DEFAULT_SUB):
    t = THEMES.get(theme, THEMES["light"])
    canvas = Image.new("RGB", (W, H), t["bg"])
    canvas.paste(cover(load_image(image_src), W, PHOTO_H), (0, 0))
    d = ImageDraw.Draw(canvas)

    band_top = PHOTO_H
    max_w = W - 120
    # headline: shrink until it fits in 2 lines
    for size in range(66, 39, -2):
        hf = font("Lora-Variable.ttf", size, "SemiBold")
        lines = wrap(d, headline, hf, max_w)
        if len(lines) <= 2:
            break
    lines = lines[:2]
    line_h = int(size * 1.22)
    block_h = line_h * len(lines)

    sf = font("Inter-SemiBold.otf", 24)
    ff = font("Inter-Medium.otf", 24)
    gap1, rule_gap, gap2 = 34, 30, 26
    total = block_h + rule_gap + 2 + gap1 + 30 + gap2 + 26
    y = band_top + (H - band_top - total) // 2

    for ln in lines:
        lw = d.textlength(ln, font=hf)
        d.text(((W - lw) / 2, y), ln, font=hf, fill=t["text"])
        y += line_h
    y += rule_gap - 10
    d.line([(W / 2 - 40, y), (W / 2 + 40, y)], fill=t["rule"], width=2)
    y += gap1
    spaced(d, (W / 2, y), sub, sf, t["muted"], tracking=2)
    y += 30 + gap2
    fw = d.textlength(FOOTER, font=ff)
    d.text(((W - fw) / 2, y), FOOTER, font=ff, fill=t["text"])

    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    canvas.save(out, "JPEG", quality=88)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image")
    ap.add_argument("--headline")
    ap.add_argument("--out")
    ap.add_argument("--theme", default="light")
    ap.add_argument("--sub", default=DEFAULT_SUB)
    ap.add_argument("--batch")
    ap.add_argument("--outdir", default=os.path.join(ROOT, "assets", "pins", "etsy"))
    a = ap.parse_args()
    if a.batch:
        jobs = json.load(open(a.batch))
        ok, failed = [], []
        for j in jobs:
            out = os.path.join(a.outdir, j["key"] + ".jpg")
            try:
                make_pin(j["image_url"], j["headline"], out, j.get("theme", "light"), j.get("sub", DEFAULT_SUB))
                ok.append(out)
            except Exception as e:  # keep going, report at the end
                failed.append((j.get("key"), str(e)))
        print(json.dumps({"made": ok, "failed": failed}, indent=1))
        sys.exit(1 if failed and not ok else 0)
    if not (a.image and a.headline and a.out):
        ap.error("--image, --headline and --out are required (or use --batch)")
    print(make_pin(a.image, a.headline, a.out, a.theme, a.sub))


if __name__ == "__main__":
    main()
