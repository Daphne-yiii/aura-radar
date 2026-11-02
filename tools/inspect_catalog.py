import json
d = json.load(open('data/state.json', encoding='utf-8'))
trends = d.get('trends', [])
print('total trends:', len(trends))
from collections import Counter
print('by source:', Counter(t.get('source') for t in trends).most_common())
print()
print('--- ALL Rednote/XHS items ---')
for t in trends:
    s = (t.get('source','') + ' ' + str(t.get('url',''))).lower()
    if 'rednote' in s or 'xiaohongshu' in s:
        print(f'  [{t.get("heat"):>3}] {t["title"][:70]}')
        print(f'    url: {t.get("url","")[:120]}')
        ev = t.get('evidence', {})
        print(f'    img: {bool(ev.get("product_image"))} · prod: {ev.get("product","-")}')
print()
miss = [t for t in trends if not t.get('evidence', {}).get('product_image')]
print(f'--- no product_image: {len(miss)}/{len(trends)} ---')
src_no_img = Counter(t.get('source') for t in miss)
print('no-img by source:', src_no_img)