"""Generic RSS collector with conditional caching and image extraction."""
import re
import time
from email.utils import parsedate_to_datetime

import feedparser
import requests

from ..classify import detect_categories, is_beauty_related, kw_present, make_item
from ..config import CATEGORY_KEYWORDS, REQUEST_TIMEOUT
from .http_client import fetch_cached

_IMG = re.compile(r'<img[^>]+src=["\']([^"\']+)["\']', re.I)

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


def _has_category_hit(text: str) -> bool:
    low = " " + re.sub(r"\s+", " ", (text or "").lower()).strip() + " "
    return any(kw_present(kw, low) for kws in CATEGORY_KEYWORDS.values() for kw in kws)


def collect_rss(source_name, feeds, limit=45, beauty_feed=False):
    """Fetch one or more RSS feeds, keep beauty/personal-care entries."""
    items = []
    succeeded = 0
    last_exc = None
    seen_urls = set()
    for feed_url in feeds:
        try:
            content = fetch_cached(feed_url, timeout=REQUEST_TIMEOUT)
            parsed = feedparser.parse(content)
            succeeded += 1
        except requests.RequestException as exc:
            last_exc = exc
            continue
        for entry in parsed.entries[:limit]:
            title = _strip(entry.get("title", ""))
            summary = _strip(entry.get("summary", ""))[:400]
            blob = title + " " + summary
            if not title:
                continue
            if beauty_feed:
                if not (is_beauty_related(blob) or _has_category_hit(blob)):
                    continue
            elif not is_beauty_related(blob):
                continue
            if _CORPORATE.search(title):
                continue
            url = entry.get("link", "")
            if url in seen_urls:
                continue
            seen_urls.add(url)
            image = _image(entry)
            items.append(make_item(
                title, summary, source_name, url, _iso(entry),
                evidence={"product_image": image},
            ))
    if succeeded == 0 and last_exc is not None:
        raise RuntimeError(f"{source_name} feed fetch failed: {last_exc}")
    return items
