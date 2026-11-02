import re
text = open('backend/sources/curated.py', 'r', encoding='utf-8').read()
print('first 200:', repr(text[:200]))
print()
for q in ['Lip stains go mainstream', 'K-Beauty', 'Allure', 'Hair scent', 'NielsenIQ']:
    m = re.search('"title": ' + re.escape(q), text)
    print(f'  {q!r}: {"FOUND @"+str(m.start()) if m else "NOT FOUND"}')
# Show actual title lines
print()
print('all title lines:')
for m in re.finditer(r'"title": "([^"]+)"', text):
    print(' ', repr(m.group(1)))