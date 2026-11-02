import json, urllib.request

def cjk(obj):
    return sum(1 for ch in json.dumps(obj, ensure_ascii=False) if '一' <= ch <= '鿿')

checks = [
    ('/api/consumer-insights', 'consumer insights'),
    ('/api/consumer-personas', 'consumer personas'),
    ('/api/trends', 'trends feed'),
    ('/api/products/top', 'quarterly product board'),
    ('/api/status', 'status'),
]

total = 0
for path, label in checks:
    try:
        raw = urllib.request.urlopen('http://127.0.0.1:5001' + path).read()
        data = json.loads(raw)
        n = cjk(data)
        total += n
        print(f'{path:30s} ({label:26s}) CJK: {n}')
    except Exception as e:
        print(f'{path:30s} ERROR: {e}')

print()
ci = json.loads(urllib.request.urlopen('http://127.0.0.1:5001/api/consumer-insights').read())
print('insights section title:', ci.get('section_title'))
print('insights hero stat 1  :', ci['hero_stats'][0]['label'])
print('insights theme 1      :', ci['demand_themes'][0]['theme'])

tr = json.loads(urllib.request.urlopen('http://127.0.0.1:5001/api/trends').read())
trends = tr if isinstance(tr, list) else tr.get('trends', [])
print()
print('trends count:', len(trends))

pb = json.loads(urllib.request.urlopen('http://127.0.0.1:5001/api/products/top').read())
items = pb.get('rows') or pb.get('items') or (pb if isinstance(pb, list) else [])
print('board rows:', len(items))
if items:
    print('board[0].name:', items[0].get('name'))
    print('board[0].highlights:', items[0].get('highlights', [])[:3])
    print('board[0].review_source:', items[0].get('review_source'))
    print('board[0].retailer labels:', [r['label'] for r in items[0].get('retailer_links', [])])

print()
print('TOTAL CJK ACROSS ALL APIS:', total)
