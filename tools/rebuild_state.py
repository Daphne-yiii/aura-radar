"""One-off: rebuild state.json with the newly-dated curated entries.

Drops any existing curated entries from state (matched by URL) and re-merges
the freshly-dated list from backend.sources.curated.collect() so the trends
distribute across 2025-11 → 2026-10 in line with the new published fields.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from backend.config import STATE_FILE
from backend.sources.curated import collect
from backend.store import upsert_trends

with open(STATE_FILE, "r", encoding="utf-8") as f:
    state = json.load(f)

# Drop every curated entry currently in state (we'll re-add them with the new dates).
curated = collect()
curated_urls = {c["url"] for c in curated}
curated_ids = {c["id"] for c in curated}
state["trends"] = [
    t for t in state["trends"]
    if t.get("url") not in curated_urls and t.get("id") not in curated_ids
]

added = upsert_trends(state, curated)
# Recompute digests so the brief is in sync.
from backend.digest import build_digest
months = sorted({t["published"][:7] for t in state["trends"] if len(t.get("published", "")) >= 7}, reverse=True)
state["digests"] = {m: build_digest(m, state["trends"]) for m in months if build_digest(m, state["trends"])}

with open(STATE_FILE, "w", encoding="utf-8") as f:
    json.dump(state, f, ensure_ascii=False, indent=1)

from collections import Counter
m = Counter(t["published"][:7] for t in state["trends"])
print(f"curated merged: {added} | total trends: {len(state['trends'])}")
print("trends by month:")
for k in sorted(m): print(f"  {k}: {m[k]}")
print(f"digests rebuilt: {sorted(state['digests'].keys())}")