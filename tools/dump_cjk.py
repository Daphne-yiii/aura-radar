"""Dump Chinese-bearing lines from files for inspection (UTF-8)."""
import sys
import re
from pathlib import Path

if len(sys.argv) > 1:
    files = sys.argv[1:]
else:
    files = ['data/consumer_insights.json']

for f in files:
    print(f'\n========== {f} ==========')
    text = Path(f).read_text(encoding='utf-8')
    for i, line in enumerate(text.splitlines(), 1):
        if re.search(r'[\u4e00-\u9fff]', line):
            print(f'L{i}: {line.strip()[:240]}')