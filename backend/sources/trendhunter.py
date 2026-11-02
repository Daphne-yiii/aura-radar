"""Trend Hunter collector (live tier, Sep 2026).

Trend Hunter (https://www.trendhunter.com/trends) is a curated trend platform
that publishes trend reports across 80+ categories. TH's WAF blocks plain
`requests` (JA3 fingerprint mismatch), so we use `curl_cffi` with a browser
TLS impersonation that mimics real Chrome — this passes the bot check.

The /trends page is rendered server-side and contains:
  1. JSON-LD `ItemList` blocks (~42 items: Emerging + Trending, deduped to ~30)
  2. `kmag__cardLink` anchors (~54 cards in HTML markup)

Both sources carry:
  • title (h2/h3 or Article.name)
  • article URL (/trends/<slug>)
  • real CDN image (cdn.trendhunterstatic.com/phpthumbnails/...)
  • description (Article.description or <p>)
  • datePublished (Article.datePublished, when present)

Quality gate: `is_beauty_related` filters down to the trends that actually
match Aura Radar's beauty taxonomy, just like the press/industry feeds.
"""
import html as htmllib
import json
import logging
import re
from datetime import datetime, timezone

from bs4 import BeautifulSoup

from ..classify import is_beauty_related, make_item
from ..config import REQUEST_TIMEOUT

log = logging.getLogger("aura.trendhunter")

# curl_cffi is heavy (libcurl binding). Lazily imported so the rest of the
# backend stays usable when this dep is missing (e.g. CI smoke tests).
_creq = None


def _get_session():
    """Return a cached curl_cffi Session impersonating a real Chrome."""
    global _creq
    if _creq is not None:
        return _creq
    try:
        from curl_cffi import requests as creq
    except ImportError:
        log.warning("curl_cffi not installed — Trend Hunter source disabled")
        return None
    _creq = creq
    return creq


_TRENDS_URL = "https://www.trendhunter.com/trends"

# corporate / non-trend slugs the editorial team sometimes links to (about
# pages, magazine archive, jobs etc.) — must NEVER be treated as a trend.
_NON_TREND_HREF = re.compile(
    r"(?:"
    r"/about|/contact|/jobs|/careers|/advertise|/submit|/register"
    r"|/trends\?|/category/"
    r"|/magazine|/newsletter|/login"
    r")",
    re.I,
)

# Icon/logo/sprite paths from the TH CDN — never use as a product photo.
_BAD_IMAGE = re.compile(
    r"(?:icon|logo|sprite|avatar|favicon|pixel|symbol)",
    re.I,
)


def _category_hits(title, desc):
    """Return (top_categories, any_real_hit).

    Two-tier category detection for TH filter matching:
    1. Per-category keyword counter (lipstick, serum, mascara, etc.). Most
       specific wins. We use word-boundary regex so 'led ' doesn't match
       'shielded' / 'concealed'.
    2. If no category keyword matched but the title contains a generic beauty
       word (beauty / makeup / cosmetic / spa / aesthetic / etc.), treat it
       as skincare so a clear headline like 'Beauty Horror Campaigns' still
       makes the cut. TH's editorial titles are usually strong enough on
       their own — if neither the title nor description mentions beauty
       vocabulary, the item is genuinely off-topic.

    Note: the global `CATEGORY_KEYWORDS` uses bare substring matching which
    trips on false positives like `'led '` matching `'shielded '`. For the TH
    filter we use word-boundary regex on any keyword that doesn't already
    carry its own separator (whitespace, dot, hyphen, etc.).
    """
    from ..config import BEAUTY_KEYWORDS, CATEGORY_KEYWORDS
    from ..classify import _norm
    text = _norm((title or "") + " " + (desc or ""))
    hits = []
    for cat, kws in CATEGORY_KEYWORDS.items():
        score = 0
        for kw in kws:
            if _kw_present(kw, text):
                score += 1
        if score > 0:
            hits.append((score, cat))
    if hits:
        hits.sort(reverse=True)
        cats = [c for _, c in hits[:2]]
        return cats, True
    # Fallback: title-level beauty vocabulary (BEAUTY_KEYWORDS) — these are
    # word-boundary checked in classify.is_beauty_related so we mirror that.
    title_norm = _norm(title or "")
    if any(_kw_present(k.strip(), title_norm) for k in BEAUTY_KEYWORDS
           if k.strip()):
        return ["skincare"], True
    return [], False


# Whole-word match for short tokens; phrase match for multi-word keywords.
def _kw_present(kw, text):
    stripped = kw.strip()
    has_internal_space = " " in stripped
    # Multi-word phrases ("beauty tech", "led mask", "tech skincare") need
    # substring matching so they stay attached to each other. Single-word
    # keywords — even those with trailing/leading whitespace like 'led ' —
    # use word boundaries to avoid matching 'led' inside 'shielded' or
    # 'concealed'.
    if has_internal_space:
        return stripped in text
    return re.search(rf"(?<![a-z0-9]){re.escape(stripped)}(?![a-z0-9])",
                     text) is not None

_SKIP_ITEM_LIST_NAMES = (
    "Precision Serums",          # editorial widget, not an article
    "Insights in 60 Seconds",    # same
)


def _parse_iso(raw):
    """Best-effort ISO date parse for `datePublished`; falls back to now()."""
    if not raw:
        return ""
    try:
        # TH uses "2026-09-26T08:00:00-04:00" — drop the offset, keep the iso
        # body so make_item / heat_score can read it.
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc).isoformat(timespec="seconds")
    except (ValueError, TypeError, AttributeError):
        return ""


def _clean_image(url, page_url):
    """Return absolute CDN image URL, or '' if the URL is a logo/icon."""
    if not url:
        return ""
    if url.startswith("//"):
        url = "https:" + url
    if url.startswith("/"):
        from urllib.parse import urljoin
        url = urljoin(page_url, url)
    if _BAD_IMAGE.search(url):
        return ""
    return url


def _looks_like_trend_url(href):
    """Keep only /trends/<slug> article links — skip category/about pages."""
    if not href:
        return False
    return "/trends/" in href and not _NON_TREND_HREF.search(href)


def _strip_html(text):
    return htmllib.unescape(re.sub(r"<[^>]+>", " ", text or "")).strip()


def _extract_from_jsonld(soup):
    """Pull trend entries from <script type='application/ld+json'> blocks."""
    out = []
    for raw in soup.find_all("script", attrs={"type": "application/ld+json"}):
        try:
            data = json.loads(raw.string or "")
        except (json.JSONDecodeError, TypeError):
            continue
        nodes = data if isinstance(data, list) else [data]
        for node in nodes:
            if node.get("@type") != "ItemList":
                continue
            if node.get("name") in _SKIP_ITEM_LIST_NAMES:
                continue
            for entry in node.get("itemListElement", []):
                item = entry.get("item", entry) if isinstance(entry, dict) else entry
                if not isinstance(item, dict):
                    continue
                url = item.get("url") or ""
                title = item.get("name") or item.get("headline") or ""
                image = _clean_image(item.get("image", ""), _TRENDS_URL)
                desc = _strip_html(item.get("description", ""))
                date = _parse_iso(item.get("datePublished", ""))
                out.append({
                    "title": title.strip(),
                    "url": url.strip(),
                    "image": image,
                    "description": desc,
                    "published": date,
                })
    return out


def _extract_from_cards(soup):
    """Pull trend entries from <a class='kmag__cardLink' ...> anchors."""
    out = []
    for a in soup.select("a.kmag__cardLink"):
        href = a.get("href", "")
        if not _looks_like_trend_url(href):
            continue
        h = a.select_one("h3")
        img = a.select_one("img.kmag__cardImg")
        p = a.select_one("p")
        title = h.get_text(strip=True) if h else ""
        image = _clean_image(img.get("src", "") if img else "", href)
        desc = p.get_text(strip=True) if p else ""
        if not title:
            continue
        out.append({
            "title": title,
            "url": href,
            "image": image,
            "description": desc,
            "published": "",  # card markup doesn't carry datePublished
        })
    return out


def collect():
    """Fetch https://www.trendhunter.com/trends and return beauty trends."""
    creq = _get_session()
    if creq is None:
        return []

    try:
        # TH's WAF enforces a coarse per-IP rate limit and reacts differently
        # to each Chrome version's JA3 fingerprint. We try the fastest,
        # most stable impersonates first and fall back if the WAF slams the
        # connection. Empirically (Sep 2026): chrome124/chrome116 are the
        # most reliable, chrome131 sometimes hits a tighter rule.
        last_exc = None
        html = None
        for impersonate in ("chrome124", "chrome116", "chrome119", "chrome131"):
            try:
                resp = creq.get(
                    _TRENDS_URL,
                    impersonate=impersonate,
                    timeout=REQUEST_TIMEOUT + 10,
                )
                if resp.status_code == 200:
                    html = resp.text
                    break
                last_exc = RuntimeError(f"HTTP {resp.status_code}")
            except Exception as exc:
                last_exc = exc
                continue
        if html is None:
            log.warning("Trend Hunter fetch failed: %s", last_exc)
            return []
    except Exception as exc:
        log.warning("Trend Hunter fetch failed: %s", exc)
        return []

    try:
        soup = BeautifulSoup(html, "html.parser")
    except Exception:
        return []

    # JSON-LD and HTML markup both carry trends; merge + dedupe by URL slug.
    seen, items = set(), []
    for src in (_extract_from_jsonld(soup), _extract_from_cards(soup)):
        for it in src:
            url = it["url"]
            if not url or "/trends/" not in url:
                continue
            slug = url.rsplit("/trends/", 1)[-1].rstrip("/")
            if not slug or slug in seen:
                continue
            seen.add(slug)
            items.append(it)

    # Beauty quality gate. Items without a thumbnail fall back to whatever
    # the source markup gave us (the /trends page embeds real CDN photos for
    # every card — none of the items should reach here image-less).
    out = []
    for it in items:
        title = it["title"].strip()
        desc = it["description"].strip()
        text = (title + " " + desc)
        # Two-step filter:
        #  1. is_beauty_related — quick keyword match (must mention the
        #     beauty/category vocabulary somewhere).
        #  2. detect_categories — at least one real category hit. This drops
        #     lifestyle items that only mention "aesthetic" or "spa" in
        #     passing (otherwise "Textural Furniture Ranges" sneaks in).
        if not is_beauty_related(text):
            continue
        cats, any_hit = _category_hits(title, desc)
        if not any_hit:
            continue
        published = it["published"] or datetime.now(timezone.utc).isoformat(
            timespec="seconds")
        evidence = {
            "quote": desc[:280],
            "product": "",
            "product_image": it["image"],
        }
        out.append(make_item(
            title,
            it["description"][:400],
            "TrendHunter",
            it["url"],
            published,
            evidence=evidence,
        ))
    return out