"""After a batch is loaded and verified: python3 lumiva_auto/record.py lumiva_auto/plans/<batch>.json"""
import json,sys,os
H=os.path.dirname(os.path.abspath(__file__)); plan=json.load(open(sys.argv[1])); h=json.load(open(f'{H}/history.json'))
have={x['key'] for x in h['posts']+h['pins']}
for po in plan.get('posts',[]):
    if po['key'] not in have: h['posts'].append({'key':po['key'],'p':po['p'],'date':po['date'][:10],'hook':po['hook'],'cover':po['cover']})
for pi in plan.get('pins',[]):
    if pi['key'] not in have: h['pins'].append({'key':pi['key'],'p':pi['p'],'when':pi['when'],'photo':pi['photo'],'style':pi.get('style','A'),'pin_title':pi['pin_title']})
json.dump(h,open(f'{H}/history.json','w'),indent=1); print('recorded',plan['batch'])
