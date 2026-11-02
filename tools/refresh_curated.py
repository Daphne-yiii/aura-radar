"""One-off: drop image-less corporate-news items from state.json, then merge
the latest curated seed trends (so the catalog has plenty of real product
trends right now)."""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.config import STATE_FILE
from backend.sources.curated import collect
from backend.store import upsert_trends

CORP_NEWS_RUPLES = re.compile(
    r"(?:"
    r"reportedly explored|reportedly considered|eyes .{1,30} as potential new"
    r"|merger|acquisition deal|ipo|shares of"
    r"|supplier|manufacturer reshap|chemical sector"
    r")",
    re.I)


def main():
    with open(STATE_FILE, "r", encoding="utf-8") as f:
        state = json.load(f)
    kept = []
    purged = []
    for t in state["trends"]:
        ev = t.get("evidence") or {}
        if ev.get("product_image"):
            kept.append(t)
            continue
        if CORP_NEWS_RUPLES.search(t.get("title") or ""):
            purged.append(t["title"])
            continue
        kept.append(t)  # keep text-only if not obviously corporate news
    state["trends"] = kept

    new_items = collect()  # 27 curated items now
    added = upsert_trends(state, new_items)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
    print("purged:", len(purged))
    for p in purged:
        print(f"  - {p[:70]}")
    print("curated merged: +", added)
    print("total trends now:", len(state["trends"]))
    miss = [t for t in state["trends"] if not (t.get("evidence") or {}).get("product_image")]
    print("without image:", len(miss))


if __name__ == "__main__":
    main()