"""NielsenIQ: paid API when key present, else public insights index, else curated."""
import os
import re

import requests

from ..classify import is_beauty_related, make_item
from ..config import REQUEST_TIMEOUT, USER_AGENT

INDEX = "https://nielseniq.com/global/en/insights/"
_LINK = re.compile(r'href="(https://nielseniq\.com/global/en/insights/[^"]+)"[^>]*>([^<]{10,140})<')


def _paid():
    key = os.getenv("NIELSEN_API_KEY")
    if not key:
        return []
    try:
        r = requests.get(
            "https://api.nielseniq.com/insights/beauty/trends",
            headers={"Authorization": f"Bearer {key}", "User-Agent": USER_AGENT},
            timeout=REQUEST_TIMEOUT)
        if r.status_code != 200:
            return []
        items = []
        for row in r.json().get("trends", [])[:10]:
            items.append(make_item(
                row.get("title", "NielsenIQ beauty trend"),
                row.get("summary", ""), "NielsenIQ",
                row.get("url", "https://www.nielseniq.com/global/en/insights/"),
                row.get("published", ""),
                evidence={"quote": row.get("quote", ""),
                          "product_image": row.get("image", "")},
            ))
        return items
    except (requests.RequestException, ValueError):
        return []


def _live():
    try:
        r = requests.get(INDEX, headers={"User-Agent": USER_AGENT},
                         timeout=REQUEST_TIMEOUT)
        r.raise_for_status()
    except requests.RequestException:
        return []
    items, seen = [], set()
    for url, title in _LINK.findall(r.text):
        title = title.strip()
        if url in seen or not is_beauty_related(title):
            continue
        seen.add(url)
        items.append(make_item(
            title, "NielsenIQ consumer & retail insight on beauty and personal care.",
            "NielsenIQ", url, "", evidence={},
        ))
    return items[:10]


def collect():
    return _paid() or _live()
