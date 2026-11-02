import json
import re
from pathlib import Path

p = Path('data/consumer_personas.json')
text = p.read_text(encoding='utf-8')
json.loads(text)
lines = [(i, l) for i, l in enumerate(text.splitlines(), 1) if re.search(r'[\u4e00-\u9fff]', l)]
print('valid JSON, CJK lines:', len(lines))
out = []
for i, l in lines:
    out.append(f'L{i}: {l.strip()[:200]}')
Path('_personas_cjk.log').write_text('\n'.join(out), encoding='utf-8')
print('CJK chars:', sum(1 for ch in text if '\u4e00' <= ch <= '\u9fff'))