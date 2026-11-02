"""Final Trend Catalog cleanup (Sep 2026).
Purges remaining corporate-news items that don't have product images and
aren't real product trends — so every card on the catalog has a real photo.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from backend.config import STATE_FILE

CORP_NEWS = re.compile(
    r"(?:"
    r"reportedly explored|reportedly considered"
    r"|eyes .{1,30} as potential new"
    r"|merger|acquisition deal|chemical sector reshap"
    r")",
    re.I)

with open(STATE_FILE, "r", encoding="utf-8") as f:
    state = json.load(f)

kept = []
purged = []
for t in state["trends"]:
    ev = t.get("evidence") or {}
    if ev.get("product_image"):
        kept.append(t)
        continue
    if CORP_NEWS.search(t.get("title") or ""):
        purged.append(t["title"])
        continue
    kept.append(t)

state["trends"] = kept
# refresh digests
from backend.digest import build_digest
months = sorted({t["published"][:7] for t in kept if len(t.get("published", "")) >= 7}, reverse=True)
state["digests"] = {m: build_digest(m, kept) for m in months if build_digest(m, kept)}

with open(STATE_FILE, "w", encoding="utf-8") as f:
    json.dump(state, f, ensure_ascii=False, indent=1)

print(f"purged: {len(purged)}")
for p in purged:
    print(f"  - {p[:80]}")
print(f"remaining: {len(kept)}")
miss = [t for t in kept if not (t.get("evidence") or {}).get("product_image")]
print(f"without image: {len(miss)}")
for t in miss:
    print(f"  - [{t.get('heat')}] {t.get('source')} | {t['title'][:60]}")