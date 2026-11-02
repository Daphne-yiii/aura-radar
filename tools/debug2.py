import re
text = open('backend/sources/curated.py', 'r', encoding='utf-8').read()
# Dump bytes around the first title
idx = text.find('"title": "Lip stains')
print('found via str.find:', idx)
if idx > 0:
    print(repr(text[idx-30:idx+80]))

# Try direct search
needle = '"title": "Lip stains go mainstream"'
print('needle:', repr(needle))
print('found:', needle in text)

# Use regex
m = re.search('"title": Lip stains', text)
print('regex with literal:', m)

# Maybe the quote is fancy?
for q in ['"', '\u201c', '\u201d']:
    needle = q + 'title' + q + ': ' + q + 'Lip stains'
    print(f'  quote={q!r}: found={needle in text}')