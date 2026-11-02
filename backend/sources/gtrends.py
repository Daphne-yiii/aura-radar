"""Google Trends daily trending searches (public RSS), filtered for beauty."""
import time

import feedparser
import requests

from ..classify import is_beauty_related, make_item
from ..config import REQUEST_TIMEOUT, USER_AGENT

GEOS = ["US", "GB", "FR", "DE", "JP", "KR", "AU", "IN", "BR"]

GEO_REGION = {"US": "USA", "GB": "EU", "FR": "EU", "DE": "EU", "JP": "APAC",
              "KR": "APAC", "AU": "APAC", "IN": "APAC", "BR": "GLOBAL"}


def collect():
    items = []
    for geo in GEOS:
        try:
            r = requests.get("https://trends.google.com/trending/rss",
                             params={"geo": geo},
                             headers={"User-Agent": USER_AGENT},
                             timeout=REQUEST_TIMEOUT)
            r.raise_for_status()
            parsed = feedparser.parse(r.content)
        except requests.RequestException:
            continue
        for entry in parsed.entries[:20]:
            title = (entry.get("title") or "").strip()
            # only keep queries that are themselves beauty-related (title match),
            # not unrelated virals whose news text happens to mention beauty
            if not title or not is_beauty_related(title):
                continue
            summary = f"Daily top search in {geo}. {entry.get('summary', '')}"[:400]
            item = make_item(
                f"{title} — trending search ({geo})", summary, "Google Trends",
                f"https://trends.google.com/trends/explore?q={requests.utils.quote(title)}&geo={geo}",
                time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()),
                evidence={"quote": entry.get("summary", "")[:200]},
            )
            item["regions"] = sorted(set(item["regions"]) | {GEO_REGION[geo]})
            items.append(item)
        time.sleep(0.3)
    return items
