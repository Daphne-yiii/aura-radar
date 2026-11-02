import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from backend.sources.curated import CURATED
for i, c in enumerate(CURATED):
    print(f"{i}: {c['published'][:10]} | {c['title'][:70]}")