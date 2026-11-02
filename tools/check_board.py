import json
import urllib.request

raw = urllib.request.urlopen('http://127.0.0.1:5001/api/products/top').read()
data = json.loads(raw)
print('top-level type:', type(data).__name__)
if isinstance(data, dict):
    print('keys:', list(data.keys()))
    for k, v in data.items():
        if isinstance(v, list):
            print(f'  {k}: list of {len(v)}')
            if v:
                first = v[0]
                if isinstance(first, dict):
                    print('    first item keys:', list(first.keys())[:12])
                    print('    name       :', first.get('name'))
                    print('    brand      :', first.get('brand'))
                    print('    highlights :', first.get('highlights', [])[:3])
                    print('    review_src :', first.get('review_source'))
                    rl = first.get('retailer_links', [])
                    print('    retailers  :', [r.get('label') for r in rl])
        else:
            print(f'  {k}: {str(v)[:80]}')
elif isinstance(data, list):
    print('list of', len(data))
    if data:
        print('first keys:', list(data[0].keys())[:12])
