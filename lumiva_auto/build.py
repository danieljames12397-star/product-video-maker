"""Build one Lumiva batch from a plan file.

python3 lumiva_auto/build.py lumiva_auto/plans/<batch>.json

Writes:
  assets/lumiva/<postkey>/carousel_01..10.jpg   (square slides)
  assets/pins/lumiva-<pinkey>.jpg                (tall pins)
  queue/lumiva-auto-<batch>-posts.json           (for Make "Post Queue Loader" 7485373)
  queue/lumiva-auto-<batch>-pins.json            (for Make "Lumiva Pin Loader")
  lumiva_auto/review/<batch>.jpg                 (contact sheet: LOOK AT IT before pushing)
Stops with an error if any rule is broken.
"""
import json, sys, os, re, datetime as D, copy
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from design import *
import slideshow

RAW = 'https://raw.githubusercontent.com/danieljames12397-star/product-video-maker/main/'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import promo
SH = 'Free tracked shipping to the US, UK, Canada, Australia & Europe ✨'
BANNED = ['never fade', 'no fading', "won't fade", 'will not fade', 'tarnish-free', 'tarnish free', 'real gold', 'solid gold',
          'hypoallergenic', 'reviews', 'sold out', 'limited stock', 'only a few left', '% off', 'discount', 'sale ends']
HERE = os.path.dirname(os.path.abspath(__file__))
CAT = json.load(open(f'{HERE}/catalog.json'))
TPL = json.load(open(f'{HERE}/templates.json'))
Z = lambda t: t.strftime('%Y-%m-%dT%H:%M:%S.000Z')


def fail(msg):
    sys.exit('PLAN ERROR: ' + msg)


def check_text(where, t):
    low = t.lower()
    for b in BANNED:
        if b in low:
            fail(f'{where}: banned phrase "{b}" (not a verified fact)')
    if 'valentine' in low and D.date.today() > D.date(D.date.today().year, 2, 14) and D.date.today().month < 12:
        fail(f'{where}: Valentine wording after Feb 14')


def main(path):
    plan = json.load(open(path)); batch = plan['batch']
    now = D.datetime.now(D.timezone.utc).replace(tzinfo=None)
    hist = json.load(open(f'{HERE}/history.json'))
    used = {h['key'] for h in hist['posts']} | {h['key'] for h in hist['pins']}
    posts, pins, sheet = [], [], []
    for po in plan.get('posts', []):
        k, p = po['key'], po['p']
        if p not in CAT: fail(f'{k}: unknown product {p}')
        if k in used: fail(f'{k}: key already used')
        if len(po['slides']) != 8: fail(f'{k}: needs exactly 8 middle slides')
        if len(po['bullets']) != 3: fail(f'{k}: needs 3 bullets')
        c = CAT[p]
        t = D.datetime.fromisoformat(po['date']).replace(hour=1, minute=0)  # 10:00 JST
        evening = po.get('slot') == 'evening'  # extra post on a day that already has its 10:00 one
        if evening: t = t.replace(hour=9, minute=30)  # 18:30 JST, sent by the 10:05Z check
        promo.OFF = bool(po.get('no_promo'))  # e.g. product below the code's minimum order
        if t - D.timedelta(hours=4) < now + D.timedelta(hours=1): fail(f'{k}: date too soon / in the past')
        for f in ('hook', 'desc', 'name', 'sub', 'price'): check_text(f'{k}.{f}', po[f])
        for b in po['bullets']: check_text(f'{k}.bullet', b)
        ims = [cover(ph(p, po['cover']), po['hook'])]
        for s in po['slides']:
            ref, lab = s[0], s[1]; o = s[2] if len(s) > 2 else {}
            check_text(f'{k}.slide', lab)
            ims.append(label(ph(p, ref, o.get('fix'), o.get('zoom')), lab, o.get('top', False)))
        ims.append(end(ph(p, po['end']), po['name'], po['sub'], po['price']))
        os.makedirs(f'{REPO}/assets/lumiva/{k}', exist_ok=True)
        U = []
        for i, im in enumerate(ims):
            im.save(f'{REPO}/assets/lumiva/{k}/carousel_{i+1:02d}.jpg', quality=93); U.append(f'{RAW}assets/lumiva/{k}/carousel_{i+1:02d}.jpg')
        sheet.append(('post', k, ims))
        L = lambda s: f"{c['link']}?utm_source={s}&utm_medium=social&utm_campaign=lumiva_auto&utm_content={k}"
        shop = lambda s: 'Shop it here 👉 ' + L(s)
        body = f"{po['hook']}\n\n{po['desc']}\n\n" + '\n'.join('✓ ' + x for x in po['bullets']) + f"\n\n{po['price']} · {SH}\n" + (promo.caption() + '\n' if promo.caption() else '') + '\n'
        tags = po.get('tags') or c['tags']
        mk = lambda net, cap, fc, m, at: dict(network=net, publish_at=Z(at), status='pending', product=c['product'], caption=cap, first_comment=fc, media_json=json.dumps(m, ensure_ascii=False))
        posts.append(dict(key=f'lumiva-{k}-ig', **mk('ig_carousel', body + 'Shop link in the comments 👇\n\n' + tags, shop('instagram'), {'files': [{'media_type': 'IMAGE', 'image_url': u} for u in U]}, t)))
        posts.append(dict(key=f'lumiva-{k}-fb', **mk('fb_photos', body + shop('facebook') + '\n\n' + tags, shop('facebook'), {'files': [{'type': 'url', 'url': u} for u in U]}, t)))
        th = copy.deepcopy(TPL['threads']); i = th['variables']['i']
        i['text'] = f"{po['hook']}\n\n{po['desc']}\n\n{po['price']} · free tracked shipping\n{shop('threads')}"; i['assets'] = [{'image': {'url': u}} for u in U]
        if len(i['text']) >= 500: fail(f'{k}: Threads text {len(i["text"])} chars, must be under 500 (shorten desc)')
        posts.append(dict(key=f'lumiva-{k}-threads', **mk('threads', '', '', th, t)))
        tk = copy.deepcopy(TPL['tiktok']); cap = body + 'Shop: ' + L('tiktok') + '\n\n' + tags
        if len(cap) > 2000: fail(f'{k}: TikTok caption too long')
        tk['content'] = cap; tk['tiktokSettings']['description'] = cap
        if plan.get('tiktok_mode', 'video') == 'video':  # TikTok rejected public photo posts from Dec 2026; video always works
            os.makedirs(f'{REPO}/assets/videos/lumiva', exist_ok=True)
            slideshow.make(f'{REPO}/assets/lumiva/{k}', f'{REPO}/assets/videos/lumiva/{k}.mp4', len(posts))
            tk['mediaItems'] = [{'type': 'video', 'url': f'{RAW}assets/videos/lumiva/{k}.mp4'}]
            ts = tk['tiktokSettings']; ts.pop('autoAddMusic', None); ts.pop('photoCoverIndex', None); ts['allowDuet'] = True; ts['allowStitch'] = True
        else:
            tk['mediaItems'] = [{'type': 'image', 'url': u} for u in U]
        tt = t + D.timedelta(hours=2, minutes=30) if evening else t - D.timedelta(hours=2)  # 21:00 or 08:00 JST
        tk['scheduledFor'] = Z(tt)
        posts.append(dict(key=f'lumiva-{k}-tiktok', **mk('tiktok', '', '', tk, tt - D.timedelta(hours=2))))
    for pi in plan.get('pins', []):
        k, p = pi['key'], pi['p']
        if p not in CAT: fail(f'{k}: unknown product {p}')
        if k in used: fail(f'{k}: key already used')
        c = CAT[p]; w = D.datetime.fromisoformat(pi['when'].replace('Z', ''))
        if w < now + D.timedelta(minutes=30): fail(f'{k}: pin time in the past')
        if len(pi['pin_title']) > 100: fail(f'{k}: pin_title over 100 chars')
        for f in ('title', 'sub', 'price', 'pin_title', 'keywords', 'top'): check_text(f'{k}.{f}', pi.get(f, ''))
        st = pi.get('style', 'A')
        a = ph(p, pi['photo'], pi.get('fix'), pi.get('zoom')); b = ph(p, pi['photo2']) if st == 'B' else None
        im = PINS[st](a, b, pi['title'], pi['sub'], pi['price'], pi.get('top', 'Gift idea'), pi.get('offset', 200))
        im.save(f'{REPO}/assets/pins/lumiva-{k}.jpg', quality=92); sheet.append(('pin', k, [im]))
        link = f"{c['link']}?utm_source=pinterest&utm_medium=social&utm_campaign=lumiva_auto&utm_content={k}"
        desc = f"{pi['pin_title']}. {pi['sub']}. {pi['price']} with free tracked shipping to the US, UK, Canada, Australia and Europe. Ideas: {pi['keywords']}."
        if len(desc) > 800: fail(f'{k}: pin description too long')
        img = f'{RAW}assets/pins/lumiva-{k}.jpg'; ws = w.strftime('%Y-%m-%dT%H:%M:%SZ')
        body = json.dumps({'content': desc, 'mediaItems': [{'type': 'image', 'url': img}], 'platforms': [{'platform': 'pinterest', 'accountId': '6af3c0514cfc629f31becf4f',
                           'platformSpecificData': {'title': pi['pin_title'], 'boardId': '873065146453252547', 'link': link}}], 'scheduledFor': ws}, ensure_ascii=False)
        pins.append(dict(key=f'lumiva-{k}', isnew=1, when=ws, body=body, product=c['product'], caption=desc, title=pi['pin_title'], link=link, image_url=img))
    # same product never twice on one day per channel type
    for kind, items, f in (('post', plan.get('posts', []), lambda x: x['date'][:10]), ('pin', plan.get('pins', []), lambda x: x['when'][:10])):
        seen = set()
        for x in items:
            if (x['p'], f(x)) in seen: fail(f'{kind}: product {x["p"]} twice on {f(x)}')
            seen.add((x['p'], f(x)))
    json.dump(posts, open(f'{REPO}/queue/lumiva-auto-{batch}-posts.json', 'w'), ensure_ascii=False, indent=1)
    json.dump({'items': pins}, open(f'{REPO}/queue/lumiva-auto-{batch}-pins.json', 'w'), ensure_ascii=False, indent=1)
    # contact sheet
    rows = len([s for s in sheet if s[0] == 'post']) + (len([s for s in sheet if s[0] == 'pin']) + 9) // 10
    S = Image.new('RGB', (2000, max(rows, 1) * 300), 'white'); r = 0; pc = 0
    for kind, k, ims in sheet:
        if kind == 'post':
            for i, im in enumerate(ims): S.paste(im.resize((196, 196), Image.LANCZOS), (i * 200, r * 300))
            r += 1
    for kind, k, ims in sheet:
        if kind == 'pin':
            S.paste(ims[0].resize((196, 294), Image.LANCZOS), ((pc % 10) * 200, (r + pc // 10) * 300)); pc += 1
    os.makedirs(f'{HERE}/review', exist_ok=True); S.save(f'{HERE}/review/{batch}.jpg', quality=85)
    print(f'OK: {len(posts)} post records, {len(pins)} pins. Review sheet: lumiva_auto/review/{batch}.jpg')


if __name__ == '__main__':
    main(sys.argv[1])
