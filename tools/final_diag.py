import json
from collections import Counter
d = json.load(open('data/state.json', encoding='utf-8'))
trends = d['trends']
print(f'total trends: {len(trends)}')
print('all with image:', all((t.get('evidence') or {}).get('product_image') for t in trends))
print('by source:', dict(Counter(t.get('source') for t in trends).most_common()))