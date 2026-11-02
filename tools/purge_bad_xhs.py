"""One-off purge + re-enrich helper (Sep 2026).

Removes junk Rednote scraper entries that point at job postings / ad-market /
help-centre pages and re-runs og:image backfill on remaining legit items that
still lack a product photo.
"""
import json
import os
import re
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.config import STATE_FILE
from backend.sources.ogimage import enrich_missing

_BAD_URL_RE = re.compile(
    r"(?:"
    r"job\.[a-z]+\.com|/campus/position|/social/position"
    r"|ad-market|pgy\.|/help/docs|/help$|/docs$|faq|terms|legal|privacy"
    r"|/sponsor|/promote|/business|/brand/|/advert|/merchant"
    r"|developer\.|open-platform|openplatform|/api/console"
    r")",
    re.I)

_BAD_TITLE_RE = re.compile(
    r"(?:"
    r"\u62db\u8058|\u6821\u56ed\u62db\u8058|\u793e\u4f1a\u62db\u8058|\u793e\u62db"
    r"|\u52a9\u5b66|\u5b9e\u4e60\u751f|\u5b66\u4e60\u751f"
    r"|\u5e73\u53f0\u4ecb\u7ecd|\u5165\u9a7b\u6307\u5357|\u53d1\u5e03\u516c\u544a"
    r"|\u5e7f\u544a\u4e3b|\u8425\u9500\u4ee3\u7406|\u5546\u54c1\u4e0a\u67b6"
    r")",
    re.I)


def main():
    with open(STATE_FILE, "r", encoding="utf-8") as f:
        state = json.load(f)
    trends = state["trends"]
    before = len(trends)
    kept = []
    purged = []
    for t in trends:
        url = (t.get("url") or "").lower()
        title = t.get("title") or ""
        # Always purge obvious garbage regardless of source
        if _BAD_URL_RE.search(url) or _BAD_TITLE_RE.search(title):
            purged.append({"title": title, "url": url, "src": t.get("source")})
            continue
        # Social scraper entries without any image will be filtered by the
        # server-side gate anyway, but drop them now to keep state clean.
        if t.get("source") in ("TikTok", "Rednote") and t.get("tier") == "live":
            ev = t.get("evidence") or {}
            if not ev.get("product_image"):
                purged.append({"title": title, "url": url, "src": t.get("source"),
                               "reason": "live social w/o image"})
                continue
        kept.append(t)
    state["trends"] = kept
    fixed = enrich_missing(kept, limit=60)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
    print(f"purged: {len(purged)}/{before}")
    for p in purged:
        print(f"  - [{p.get('src')}] {p['title'][:60]}")
    print(f"og:image backfill added: {fixed}")
    print(f"remaining trends: {len(kept)}")
    miss = [t for t in kept if not (t.get("evidence") or {}).get("product_image")]
    print(f"remaining without image: {len(miss)}")


if __name__ == "__main__":
    main()