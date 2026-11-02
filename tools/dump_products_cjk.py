"""UTF-8-safe dump of Chinese lines in products.py."""
import re
from pathlib import Path
text = Path('backend/products.py').read_text(encoding='utf-8')
out = []
for i, line in enumerate(text.splitlines(), 1):
    if re.search(r'[\u4e00-\u9fff]', line):
        out.append(f'L{i}: {line.rstrip()[:280]}')
Path('_pr2.log').write_text('\n'.join(out), encoding='utf-8')
print(f'wrote {len(out)} lines')