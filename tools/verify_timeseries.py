import ast, json
for f in ['app.py', 'backend/products.py', 'backend/sources/curated.py',
          'backend/digest.py', 'backend/store.py']:
    ast.parse(open(f, encoding='utf-8').read())
print('python syntax OK')
d = json.load(open('data/state.json', encoding='utf-8'))
print('total trends:', len(d['trends']))
from collections import Counter
m = Counter(t['published'][:7] for t in d['trends'])
print('trends by month:')
for k in sorted(m):
    print(f'  {k}: {m[k]}')
print('digests built:', sorted(d['digests'].keys()))
from backend.products import quarters_available, BOARDS
print('quarters_available:', quarters_available())
for q in sorted(BOARDS):
    print(f'  {q}: {len(BOARDS[q])} products')