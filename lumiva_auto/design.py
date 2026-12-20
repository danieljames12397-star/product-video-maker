"""Lumiva visual style: square 1080 carousel slides and tall 1000x1500 Pinterest pins."""
import os
from PIL import Image, ImageDraw, ImageFont
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
LO = os.path.join(HERE, 'fonts', 'Lora-Variable.ttf')
DM = os.path.join(HERE, 'fonts', 'DMSans.ttf')
CR = (246, 239, 229); DK = (42, 32, 27); GD = (168, 131, 79); TN = (128, 94, 48); WH = (255, 255, 255)
W = 1080


def F(p, s, w):
    f = ImageFont.truetype(p, s)
    a = f.get_variation_axes()
    f.set_variation_by_axes([w if 'eight' in str(x['name']) else min(max(s, x['minimum']), x['maximum']) for x in a])
    return f


def wrap(d, t, f, mw):
    out = []
    for para in t.split('\n'):
        l = ''
        for w in para.split():
            if d.textlength((l + ' ' + w).strip(), font=f) > mw:
                out.append(l); l = w
            else:
                l = (l + ' ' + w).strip()
        out.append(l)
    return out


def bal(d, t, f, mw):
    ls = wrap(d, t, f, mw)
    if '\n' in t or len(ls) < 2:
        return ls
    m = mw
    while m > 200 and len(wrap(d, t, f, m - 20)) == len(ls):
        m -= 20
    return wrap(d, t, f, m)


def photo_path(p, ref):
    """ref 'c3' = assets/lumiva/pNN/carousel_03.jpg ; 's5' = assets/lumiva/src/pNN_05.jpg"""
    k, i = ref[0], int(ref[1:])
    if k == 'c':
        return f'{REPO}/assets/lumiva/p{p}/carousel_{i:02d}.jpg'
    return f'{REPO}/assets/lumiva/src/p{p}_{i:02d}.jpg'


def ph(p, ref, fix=None, zoom=None):
    """fix: [x0,y0,x1,y1] box (on 1080 square) painted white to hide marks. zoom: [cx,cy,k] (0-1 centre, k>=1)."""
    im = Image.open(photo_path(p, ref)).convert('RGB').resize((W, W), Image.LANCZOS)
    if fix:
        ImageDraw.Draw(im).rectangle(fix, fill='white')
    if zoom:
        cx, cy, k = zoom; w = W / k
        x = min(max(cx * W - w / 2, 0), W - w); y = min(max(cy * W - w / 2, 0), W - w)
        im = im.resize((W, W), Image.LANCZOS, box=(x, y, x + w, y + w))
    return im


def shade(im, y0, a=215):
    g = np.zeros((im.height, im.width), np.uint8); n = im.height - y0
    g[y0:] = ((lambda t: t * t * (3 - 2 * t))(np.minimum(np.linspace(0, 1.45, n), 1)) * a).astype(np.uint8)[:, None]
    return Image.composite(Image.new('RGB', im.size, (28, 20, 16)), im, Image.fromarray(g))


def cover(im, hook, up=170):
    c = Image.new('RGB', (W, W), (28, 20, 16)); c.paste(im, (0, -up)); im = shade(c, 400, 250); d = ImageDraw.Draw(im); s = 92
    while True:
        f = F(LO, s, 600); ls = bal(d, hook, f, 920)
        if len(ls) <= 3 and max(d.textlength(l, font=f) for l in ls) <= 930:
            break
        s -= 2
    lh = int(s * 1.16); y = 985 - len(ls) * lh
    d.rectangle((75, y - 34, 155, y - 28), fill=GD)
    for l in ls:
        d.text((72, y), l, font=f, fill=WH); y += lh
    d.text((75, 1012), 'L U M I V A', font=F(DM, 26, 600), fill=(232, 212, 180))
    d.text((1005, 1012), 'swipe  \u2192', font=F(DM, 30, 600), fill=WH, anchor='ra')
    return im


def label(im, t, top=False):
    if not t:
        return im
    im = im.copy(); d = ImageDraw.Draw(im); f = F(DM, 42, 600); w = d.textlength(t, font=f)
    y = 54 if top else 930
    d.rounded_rectangle((54, y, 54 + w + 64, y + 90), 45, fill=DK); d.text((86, y + 45), t, font=f, fill=CR, anchor='lm')
    return im


import sys as _s, os as _o
_s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
import promo


def end(im, name, sub, price):
    c = Image.new('RGB', (W, W), DK); c.paste(im.crop((270, 0, 810, 1080)), (0, 0)); d = ImageDraw.Draw(c)
    d.line((540, 0, 540, W), fill=GD, width=6); x = 594; y = 250
    d.text((x, y), 'L U M I V A', font=F(DM, 26, 600), fill=(214, 184, 138)); y += 64; s = 60
    while len(wrap(d, name, F(LO, s, 600), 440)) > 4 or max(d.textlength(l, font=F(LO, s, 600)) for l in wrap(d, name, F(LO, s, 600), 440)) > 440:
        s -= 2
    for l in wrap(d, name, F(LO, s, 600), 440):
        d.text((x, y), l, font=F(LO, s, 600), fill=CR); y += int(s * 1.18)
    y += 22
    for l in wrap(d, sub, F(DM, 32, 400), 430):
        d.text((x, y), l, font=F(DM, 32, 400), fill=(222, 208, 192)); y += 44
    y += 26; d.text((x, y), price, font=F(DM, 54, 700), fill=WH); y += 78
    d.text((x, y), 'Free tracked shipping', font=F(DM, 32, 400), fill=(222, 208, 192)); y += 50
    if promo.card():
        for l in wrap(d, promo.card(), F(DM, 28, 700), 440):
            d.text((x, y), l, font=F(DM, 28, 700), fill=(214, 184, 138)); y += 38
    y += 30
    d.rounded_rectangle((x, y, x + 300, y + 86), 43, fill=GD); d.text((x + 150, y + 43), 'SHOP NOW', font=F(DM, 34, 700), fill=WH, anchor='mm')
    return c


def _txt(d, cx, y, t, s, fill, w=880, wt=600, mx=2):
    while len(bal(d, t, F(LO, s, wt), w)) > mx:
        s -= 2
    for l in bal(d, t, F(LO, s, wt), w):
        d.text((cx, y), l, font=F(LO, s, wt), fill=fill, anchor='ma'); y += int(s * 1.17)
    return y


def pin_a(a, b, t, s, p, top=None, offset=200):
    """Big photo, cream panel."""
    c = Image.new('RGB', (1000, 1500), CR); c.paste(a.resize((1000, 1000), Image.LANCZOS), (0, 0)); d = ImageDraw.Draw(c)
    d.rectangle((0, 1000, 1000, 1005), fill=GD)
    y = _txt(d, 500, 1062, t, 80, DK, mx=1)
    d.text((500, y + 18), s, font=F(DM, 36, 400), fill=DK, anchor='ma'); d.text((500, y + 78), p, font=F(DM, 46, 700), fill=DK, anchor='ma')
    d.text((500, 1424), 'L U M I V A', font=F(DM, 28, 600), fill=TN, anchor='ma')
    return c


def pin_b(a, b, t, s, p, top=None, offset=200):
    """Two photos (b on top, a below), dark band between. Needs a second photo b."""
    c = Image.new('RGB', (1000, 1500), DK)
    c.paste(b.resize((1000, 1000), Image.LANCZOS).crop((0, 200, 1000, 790)), (0, 0))
    c.paste(a.resize((1000, 1000), Image.LANCZOS).crop((0, offset, 1000, offset + 590)), (0, 910)); d = ImageDraw.Draw(c)
    d.rectangle((0, 590, 1000, 595), fill=GD); d.rectangle((0, 905, 1000, 910), fill=GD)
    y = _txt(d, 500, 622, t, 72, CR, mx=1)
    d.text((500, y + 10), s, font=F(DM, 34, 400), fill=(222, 208, 192), anchor='ma'); d.text((500, y + 62), p, font=F(DM, 40, 700), fill=WH, anchor='ma')
    return c


def pin_c(a, b, t, s, p, top='GIFT IDEA', offset=200):
    """Dark top line (e.g. 'Gift idea under $20'), photo, cream panel."""
    c = Image.new('RGB', (1000, 1500), DK); d = ImageDraw.Draw(c)
    d.text((500, 70), top.upper(), font=F(DM, 40, 700), fill=(232, 212, 180), anchor='ma'); d.rectangle((460, 135, 540, 140), fill=GD)
    c.paste(a.resize((1000, 1000), Image.LANCZOS), (0, 180)); d.rectangle((0, 1180, 1000, 1500), fill=CR); d.rectangle((0, 1180, 1000, 1185), fill=GD)
    y = _txt(d, 500, 1215, t, 64, DK, mx=1)
    d.text((500, y + 10), s, font=F(DM, 32, 400), fill=DK, anchor='ma'); d.text((500, y + 56), p, font=F(DM, 40, 700), fill=DK, anchor='ma')
    d.text((500, 1450), 'L U M I V A', font=F(DM, 24, 600), fill=TN, anchor='ma')
    return c


PINS = {'A': pin_a, 'B': pin_b, 'C': pin_c}
