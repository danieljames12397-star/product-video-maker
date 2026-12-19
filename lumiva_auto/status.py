"""Summarise saved Post Queue pages: python3 lumiva_auto/status.py page1.json page2.json ...
Prints: last scheduled Lumiva carousel date and pin time, and every record with status 'error'."""
import json,sys
recs={}
for f in sys.argv[1:]:
    for r in json.load(open(f))['records']: recs[r['key']]=r['data']
lum={k:v for k,v in recs.items() if k.startswith('lumiva-')}
posts=[v['publish_at'] for k,v in lum.items() if k.endswith('-ig')]; pins=[v['publish_at'] for k,v in lum.items() if v.get('network')=='pin']
print('records',len(recs),'| last Lumiva carousel (ig) publish_at:',max(posts) if posts else None,'| last Lumiva pin:',max(pins) if pins else None)
for k,v in sorted(recs.items(),key=lambda x:x[1].get('publish_at','')):
    if v.get('status') in ('error','error_alerted'): print('ERROR',k,v.get('network'),v.get('publish_at'),(v.get('result') or '')[:200])
