"""Best-effort og:image backfill — attach the REAL photo from each trend's
source article page when the feed itself did not provide an image."""
import html as htmllib
import re
import threading
from urllib.parse import urljoin

import requests

from ..config import REQUEST_TIMEOUT, USER_AGENT

_OG = re.compile(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', re.I)
_OG2 = re.compile(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', re.I)
_TW = re.compile(r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']', re.I)


def og_image(url):
    """Return the og:image URL of a page, or ''. Never raises."""
    if not url or not url.startswith(("http://", "https://")):
        return ""
    try:
        r = requests.get(url, headers={"User-Agent": USER_AGENT,
                                       "Accept": "text/html,application/xhtml+xml"},
                         timeout=REQUEST_TIMEOUT, allow_redirects=True)
        if r.status_code != 200 or "html" not in r.headers.get("content-type", ""):
            return ""
        m = _OG.search(r.text) or _OG2.search(r.text) or _TW.search(r.text)
        if not m:
            return ""
        # resolve relative paths (e.g. "/article-image-alias/x.jpg") against the page
        img = urljoin(url, htmllib.unescape(m.group(1)).strip())
        if not img.startswith(("http://", "https://")):
            return ""
        # skip icons / logos / 1px trackers
        low = img.lower()
        if any(b in low for b in ("icon", "logo", "sprite", "avatar", "pixel", "default")):
            return ""
        return img
    except requests.RequestException:
        return ""


def enrich_missing(trends, limit=25):
    """Fill evidence.product_image for trends lacking photos. Returns count fixed."""
    targets = [t for t in trends
               if not (t.get("evidence") or {}).get("product_image")
               and (t.get("url") or "").startswith("http")][:limit]
    if not targets:
        return 0
    lock = threading.Lock()
    fixed = [0]

    def work(t):
        img = og_image(t["url"])
        if img:
            with lock:
                t.setdefault("evidence", {})["product_image"] = img
                t["heat"] = min(t.get("heat", 50) + 8, 100)
                fixed[0] += 1

    threads = [threading.Thread(target=work, args=(t,), daemon=True) for t in targets]
    for th in threads:
        th.start()
    for th in threads:
        th.join(timeout=40)
    return fixed[0]
