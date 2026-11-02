"""Generic RSS collector with image extraction, used by the press/industry feeds."""
import re
import time
from email.utils import parsedate_to_datetime

import feedparser
import requests

from ..classify import is_beauty_related, make_item
from ..config import REQUEST_TIMEOUT, USER_AGENT

_IMG = re.compile(r'<img[^>]+src=["\']([^"\']+)["\']', re.I)

# pure corporate/finance news — not trend signals, rarely carry product photos
_CORPORATE = re.compile(
    r"\b(appoints?|appointment|ceo|cfo|coo|chief\s+\w+\s+officer|earnings|"
    r"revenue\s+report|acquisition|acquires|files\s+for|lawsuit|stock|"
    r"shares|dividend|quarterly\s+results?)\b", re.I)


def _iso(entry):
    for key in ("published", "updated"):
        raw = entry.get(key)
        if not raw:
            continue
        try:
            dt = parsedate_to_datetime(raw)
            return dt.isoformat(timespec="seconds")
        except (TypeError, ValueError):
            pass
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime())


def _image(entry):
    for m in entry.get("media_content", []) + entry.get("media_thumbnail", []):
        if m.get("url"):
            return m["url"]
    for enc in entry.get("enclosures", []) or []:
        if str(enc.get("type", "")).startswith("image") and enc.get("href"):
            return enc["href"]
    for link in entry.get("links", []) or []:
        if str(link.get("type", "")).startswith("image") and link.get("href"):
            return link["href"]
    match = _IMG.search(entry.get("summary", "") or "")
    if match:
        return match.group(1)
    return ""


def _strip(html):
    return re.sub(r"<[^>]+>", " ", html or "").replace("&amp;", "&").strip()


def collect_rss(source_name, feeds, limit=12):
    """Fetch one or more RSS feeds, keep only beauty-related entries."""
    items = []
    for feed_url in feeds:
        try:
            resp = requests.get(feed_url, headers={"User-Agent": USER_AGENT},
                                timeout=REQUEST_TIMEOUT)
            resp.raise_for_status()
            parsed = feedparser.parse(resp.content)
        except requests.RequestException:
            continue
        for entry in parsed.entries[:limit]:
            title = _strip(entry.get("title", ""))
            summary = _strip(entry.get("summary", ""))[:400]
            if not title or not is_beauty_related(title + " " + summary):
                continue
            if _CORPORATE.search(title):
                continue  # executive/finance news is not a trend signal
            url = entry.get("link", "")
            image = _image(entry)
            items.append(make_item(
                title, summary, source_name, url, _iso(entry),
                evidence={"product_image": image},
            ))
    return items
