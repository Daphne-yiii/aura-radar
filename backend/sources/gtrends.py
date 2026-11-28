"""Google Trends daily trending searches (public RSS), filtered for beauty."""
import time
from urllib.parse import quote

import feedparser
import requests

from ..classify import is_beauty_related, make_item
from ..config import REQUEST_TIMEOUT
from .http_client import fetch_cached

GEOS = ["US", "GB", "FR", "DE", "JP", "KR", "AU", "IN", "BR"]

GEO_REGION = {"US": "USA", "GB": "EU", "FR": "EU", "DE": "EU", "JP": "APAC",
              "KR": "APAC", "AU": "APAC", "IN": "APAC", "BR": "GLOBAL"}


def collect():
    items = []
    succeeded = 0
    last_exc = None
    for geo in GEOS:
        try:
            content = fetch_cached(f"https://trends.google.com/trending/rss?geo={geo}",
                                   timeout=REQUEST_TIMEOUT)
            parsed = feedparser.parse(content)
            succeeded += 1
        except requests.RequestException as exc:
            last_exc = exc
            continue
        for entry in parsed.entries[:20]:
            title = (entry.get("title") or "").strip()
            if not title or not is_beauty_related(title):
                continue
            summary = f"Daily top search in {geo}. {entry.get('summary', '')}"[:400]
            picture = (entry.get("ht_picture") or "").strip()
            item = make_item(
                f"{title} — trending search ({geo})", summary, "Google Trends",
                f"https://trends.google.com/trends/explore?q={quote(title)}&geo={geo}",
                time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()),
                evidence={
                    "quote": entry.get("summary", "")[:200],
                    "product_image": picture,
                },
            )
            item["regions"] = sorted(set(item["regions"]) | {GEO_REGION[geo]})
            items.append(item)
        time.sleep(0.2)
    if succeeded == 0 and last_exc is not None:
        raise RuntimeError(f"Google Trends RSS failed: {last_exc}")
    return items
