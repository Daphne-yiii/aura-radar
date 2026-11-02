import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from backend.sources.curated import CURATED
print("entries still dated 2026-09:")
for c in CURATED:
    if c['published'].startswith('2026-09'):
        print(f"  {c['published'][:10]} | {c['title'][:70]}")