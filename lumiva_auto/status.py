"""Summarise saved Post Queue pages: python3 lumiva_auto/status.py page1.json page2.json ...   (ALL pages, offset 0 to total)
Prints: Lumiva posts per day for each network on its own over the next 10 days (JST), the days each network is missing,
and every record with status 'error'. Pins are shown on their own line and never count for another network.
If pages are missing it says INCOMPLETE and gives no coverage: updated or moved posts keep their old place in the
store, so the newest pages alone make a full week look empty."""
import json, sys, datetime as D
NETS = {'fb_photos': 'Facebook', 'fb_reel': 'Facebook', 'ig_carousel': 'Instagram', 'ig_reel': 'Instagram', 'tiktok': 'TikTok', 'threads': 'Threads'}
THREADS_CHANNEL = '6af010d662b70b94b0ba28ff'  # other Buffer channels (TikTok @success_fuel_drive) also use network "threads"
DAYS = 10
JST = D.timedelta(hours=9)


def when(s):
    return D.datetime.fromisoformat(s.replace('Z', '').split('.')[0])


def coverage(recs, today):
    """{network: {date: number of Lumiva posts waiting}} for the DAYS days after today (JST dates)."""
    days = [today + D.timedelta(days=i) for i in range(1, DAYS + 1)]
    out = {n: {d: 0 for d in days} for n in ('Facebook', 'Instagram', 'TikTok', 'Threads')}
    for v in recs.values():
        net = NETS.get(v.get('network')); media = v.get('media_json') or ''
        if not net or v.get('status') != 'pending' or 'lumiva-jewelry' not in json.dumps(v): continue
        if v['network'] == 'threads' and THREADS_CHANNEL not in media: continue
        t = v['publish_at']
        if net == 'TikTok': t = json.loads(media).get('scheduledFor') or t
        d = (when(t) + JST).date()
        if d in out[net]: out[net][d] += 1
    return out


def main(files):
    recs = {}; total = 0
    for f in files:
        page = json.load(open(f)); total = max(total, page.get('total', 0))
        for r in page['records']: recs[r['key']] = r['data']
    print('records', len(recs), 'of', total)
    if len(recs) < total:
        print(f'INCOMPLETE: {total - len(recs)} records not loaded. Load every page (offset 0, 50, 100 ...) and run again. Do not build a batch from this.')
    else:
        today = (D.datetime.now(D.timezone.utc).replace(tzinfo=None) + JST).date()
        for net, days in coverage(recs, today).items():
            miss = [d.isoformat() for d, n in days.items() if not n]
            print(f'{net:10}', ' '.join(f'{d:%m-%d}:{n}' for d, n in days.items()), '| MISSING ' + ', '.join(miss) if miss else '| OK')
        pins = [v['publish_at'] for k, v in recs.items() if k.startswith('lumiva-') and v.get('network') == 'pin']
        print('Pins (never count for the networks above): last Lumiva pin', max(pins) if pins else None)
    for k, v in sorted(recs.items(), key=lambda x: x[1].get('publish_at', '')):
        if v.get('status') in ('error', 'error_alerted'): print('ERROR', k, v.get('network'), v.get('publish_at'), (v.get('result') or '')[:200])


if __name__ == '__main__':
    main(sys.argv[1:])
