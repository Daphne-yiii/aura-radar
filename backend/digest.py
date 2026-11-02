"""Monthly rollup: group one month's trend signals by category and by region."""
from collections import Counter
from datetime import datetime, timezone


def _month_items(trends, month):
    return [t for t in trends if (t.get("published") or "")[:7] == month]


def _top(trends, n=3):
    """Heat-sorted top-N. Quality gate (Sep 2026): only items that carry a
    real product photo surface in the brief and region cards so we never fall
    back to an emoji placeholder."""
    pool = [t for t in trends if (t.get("evidence") or {}).get("product_image")]
    return sorted(pool, key=lambda t: -t.get("heat", 0))[:n]


def _slim(t):
    return {
        "id": t["id"], "title": t["title"], "source": t["source"], "url": t["url"],
        "heat": t.get("heat", 0), "summary": t.get("summary", "")[:180],
        "product": (t.get("evidence") or {}).get("product", ""),
        "product_image": (t.get("evidence") or {}).get("product_image", ""),
        "quote": (t.get("evidence") or {}).get("quote", ""),
        "categories": t.get("categories", []),
        "regions": t.get("regions", []),
    }


def build_digest(month, trends):
    items = _month_items(trends, month)
    if not items:
        return None

    by_cat, by_region = {}, {}
    for t in items:
        for c in t.get("categories", []):
            by_cat.setdefault(c, []).append(t)
        for r in t.get("regions", []):
            by_region.setdefault(r, []).append(t)

    cat_block = {}
    for cat, lst in by_cat.items():
        kw = Counter(k for t in lst for k in t.get("keywords", []))
        cat_block[cat] = {
            "count": len(lst),
            "top_trends": [_slim(t) for t in _top(lst)],
            "keywords": [k for k, _ in kw.most_common(5)],
        }

    region_block = {}
    for region, lst in by_region.items():
        kw = Counter(k for t in lst for k in t.get("keywords", []))
        region_block[region] = {
            "count": len(lst),
            "sources": sorted({t["source"] for t in lst}),
            "top_trends": [_slim(t) for t in _top(lst)],
            "keywords": [k for k, _ in kw.most_common(5)],
        }

    top_overall = _top(items, 5)
    cat_counts = {c: b["count"] for c, b in cat_block.items()}

    return {
        "month": month,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "total_signals": len(items),
        "total_sources": sorted({t["source"] for t in items}),
        "top_category": max(cat_counts, key=cat_counts.get) if cat_counts else None,
        "headline_trends": [_slim(t) for t in top_overall],
        "categories": cat_block,
        "regions": region_block,
    }


def previous_month(month):
    y, m = int(month[:4]), int(month[5:7])
    m -= 1
    if m == 0:
        y, m = y - 1, 12
    return f"{y:04d}-{m:02d}"
