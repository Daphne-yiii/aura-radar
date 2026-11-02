"""Keyword-driven classification: product categories, regions, heat score."""
import hashlib
import re
from datetime import datetime, timezone

from .config import (BEAUTY_KEYWORDS, CATEGORY_KEYWORDS, REGION_KEYWORDS,
                     SOURCES)

_WORD = re.compile(r"[a-z]{3,}|[\u4e00-\u9fff]+")

# word-boundary pattern per ASCII beauty keyword (avoids 'spa' matching 'spain')
_BEAUTY_KW = [k for k in BEAUTY_KEYWORDS if k.isascii()]
_BEAUTY_RE = re.compile(r"(?<![a-z])(?:" + "|".join(
    re.escape(k) for k in _BEAUTY_KW) + r")(?![a-z])")
_BEAUTY_CJK = [k for k in BEAUTY_KEYWORDS if not k.isascii()]


def _norm(text):
    return " " + re.sub(r"\s+", " ", (text or "").lower()).strip() + " "


def is_beauty_related(text):
    low = (text or "").lower()
    if _BEAUTY_RE.search(low):
        return True
    return any(k in low for k in _BEAUTY_CJK)


def detect_categories(title, summary):
    text = _norm((title or "") + " " + (summary or ""))
    cats = []
    for cat, kws in CATEGORY_KEYWORDS.items():
        hits = sum(1 for k in kws if k in text)
        if hits > 0:
            cats.append((hits, cat))
    cats.sort(reverse=True)
    return [c for _, c in cats[:2]] or ["skincare"]


def detect_regions(title, summary, default_region):
    text = _norm((title or "") + " " + (summary or ""))
    regions = set()
    for region, kws in REGION_KEYWORDS.items():
        if any(k in text for k in kws):
            regions.add(region)
    regions.add(default_region)
    return sorted(regions)


def extract_keywords(title, summary, limit=6):
    text = _norm(title + " " + summary)
    words = _WORD.findall(text)
    stop = {"the", "and", "for", "with", "new", "how", "why", "your", "that",
            "this", "from", "are", "was", "has", "will", "into", "best", "top",
            "what", "when", "they", "their", "about", "more", "than", "its"}
    freq = {}
    for w in words:
        if w in stop or len(w) < 4:
            continue
        freq[w] = freq.get(w, 0) + 1
    ranked = sorted(freq.items(), key=lambda x: -x[1])[:limit]
    return [w for w, _ in ranked]


def heat_score(source, published, n_cat_hits, has_image):
    weight = SOURCES.get(source, {}).get("weight", 5)
    score = weight * 5
    try:
        dt = datetime.fromisoformat(published.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        days = max((datetime.now(timezone.utc) - dt).days, 0)
    except (ValueError, AttributeError, TypeError):
        days = 30
    score += max(0, 30 - days)          # recency: up to +30
    score += min(n_cat_hits * 3, 15)    # keyword density: up to +15
    score += 8 if has_image else 0      # visual evidence bonus
    return min(int(score), 100)


def make_item(title, summary, source, url, published, evidence=None):
    """Build a fully classified trend item."""
    src = SOURCES.get(source, {})
    cats = detect_categories(title, summary)
    regions = detect_regions(title, summary, src.get("default_region", "GLOBAL"))
    ev = evidence or {}
    return {
        "id": hashlib.sha1((url or title).encode("utf-8")).hexdigest()[:12],
        "title": (title or "").strip(),
        "summary": (summary or "").strip()[:400],
        "source": source,
        "tier": src.get("tier", "live"),
        "url": url,
        "published": (published or "")[:19],
        "categories": cats,
        "regions": regions,
        "keywords": extract_keywords(title or "", summary or ""),
        "evidence": {
            "quote": ev.get("quote", ""),
            "product": ev.get("product", ""),
            "product_image": ev.get("product_image", ""),
        },
        "heat": heat_score(source, published, len(cats) + len(regions),
                           bool(ev.get("product_image"))),
    }
