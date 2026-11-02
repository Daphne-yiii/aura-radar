import json
from collections import Counter
d = json.load(open('data/state.json', encoding='utf-8'))
print('total:', len(d['trends']))
print('--- remaining without image ---')
for t in d['trends']:
    if not (t.get('evidence') or {}).get('product_image'):
        title = t.get('title', '')
        url = t.get('url', '')
        print(f"  src={t.get('source')} | {title[:70]}")
        print(f"    url: {url[:120]}")
print('--- by source ---')
print(Counter(t.get('source') for t in d['trends']).most_common())