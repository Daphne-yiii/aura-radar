"""Scan all user-facing files for Chinese characters."""
import re
from pathlib import Path
from collections import Counter

files = [
    'templates/index.html',
    'data/consumer_insights.json',
    'data/state.json',
    'static/js/app.js',
    'README.md',
    'app.py',
    'backend/sources/*.py',
    'backend/*.py',
]

for pattern in files:
    for p in sorted(Path('.').glob(pattern)):
        try:
            text = p.read_text(encoding='utf-8', errors='ignore')
        except Exception:
            continue
        cjk = re.findall(r'[\u4e00-\u9fff]+', text)
        if not cjk:
            continue
        joined = ''.join(cjk)
        unique = Counter(cjk).most_common(20)
        print(f'== {p} == {len(cjk)} chunks, {len(joined)} chars')
        print('   top chunks:', ' | '.join(f'{w!r}x{n}' for w, n in unique[:8]))