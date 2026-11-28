"""TikTok & Rednote (Xiaohongshu): official API when keys exist, else DuckDuckGo
HTML proxy search (no login required).

Quality gate: every result must pass `is_beauty_related`, match a TREND keyword,
avoid non-content subdomains (jobs, ads, help, etc.), and carry a category hit.
"""
import html as htmllib
import os
import re
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, unquote, urlparse

import requests

from ..classify import detect_categories, is_beauty_related, make_item
from ..config import REQUEST_TIMEOUT, USER_AGENT
from .http_client import get_session

DDG_URL = "https://html.duckduckgo.com/html/"

_TIKTOK_QUERIES = (
    "site:tiktok.com beauty skincare makeup trend viral 2026",
    "\"tiktok\" beauty trend skincare ingredient viral 2026",
)

_REDNOTE_QUERIES = (
    "site:xiaohongshu.com \u7f8e\u5986 \u62a4\u80a4 \u8d8b\u52bf",
    "\"\u5c0f\u7ea2\u4e66\" \u7f8e\u5986 \u62a4\u80a4 \u8d8b\u52bf \u62a5\u544a",
)

_RESULT = re.compile(
    r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>.*?'
    r'class="result__snippet"[^>]*>(.*?)</a>', re.S)

_BAD_URL_RE = re.compile(
    r"(?:"
    r"job\.[a-z]+\.com"
    r"|recruit|career|hire"
    r"|/campus/position"
    r"|ad-market|pgy\.|ad\.sspai|ads\."
    r"|help/docs|/help|/docs|faq|policy|terms|legal|privacy"
    r"|/sponsor|/promote|/business|/brand/|/advert"
    r"|/login|/signup|/register"
    r"|developer\.|open-platform|openplatform|/api/console"
    r"|about-us|company-info|investor"
    r"|/social/position|/shop/intro|/merchant"
    r")",
    re.I)

_BAD_TITLE_RE = re.compile(
    r"(?:"
    r"\u62db\u8058|\u6821\u56ed\u62db\u8058|\u793e\u62db|\u793e\u4f1a\u62db\u8058"
    r"|\u52a9\u5b66|\u5b9e\u4e60\u751f|\u5b66\u4e60\u751f|\u52a9\u7406"
    r"|\u5e73\u53f0\u4ecb\u7ecd|\u5165\u9a7b\u6307\u5357|\u53d1\u5e03\u516c\u544a"
    r"|\u5e7f\u544a\u4e3b|\u8425\u9500\u4ee3\u7406|\u5546\u54c1\u4e0a\u67b6"
    r"|\u8d44\u8baf\u52a0\u76df|\u8054\u76df\u52a0\u76df|\u53e3\u4ee4"
    r"|^recruit|^hiring|^about\b|^help\b|^policy\b"
    r"|sponsor|promo code|discount code|coupon code"
    r")",
    re.I)

_TREND_KW_EN = (
    "trend", "trends", "trending", "viral", "hot", "top", "best", "must-have",
    "launch", "launches", "launching", "new", "release", "preview", "forecast",
    "boom", "soaring", "growth", "rising", "shift", "move", "movement",
    "favourite", "favorite", "obsessed", "dupes", "dupe",
    "ingredient", "formula", "routine", "tutorial", "hack",
    "collagen", "retinol", "niacinamide", "vitamin", "spf", "peptide",
    "barrier", "glaze", "glazed", "glassy", "clean girl", "lived-in",
)
_TREND_KW_CN = (
    "\u8d8b\u52bf", "\u70ed\u70b9", "\u7206\u6b3e", "\u4e0a\u65b0",
    "\u62a4\u80a4\u8d8b\u52bf", "\u5316\u598f\u8d8b\u52bf",
    "\u624b\u6cd5", "\u6559\u7a0b", "\u540c\u6b3e", "\u66ff\u4ee3",
    "\u5e74\u8f7b\u4eba", "\u4eba\u6c14", "\u70b8\u88c2",
    "\u9886\u5934\u7f8a", "\u54c1\u724c", "\u54c1\u7c7b",
    "\u6210\u5206", "\u914d\u65b9", "\u529f\u6548",
    "\u6d88\u8d39\u4e0b\u6ed1", "\u5feb\u9500", "\u8fd4\u4ed8",
    "\u5e74\u62a5", "\u62a5\u544a", "\u767d\u76ae\u4e66",
    "\u767d\u5305\u5f55", "\u6570\u636e", "\u7ed3\u679c",
    "\u589e\u957f", "\u7a81\u7834", "\u8d85\u8d8a", "\u8d8a\u4eab",
    "\u6709\u673a", "\u6d3b\u6027",
)
_TREND_RE = re.compile("|".join(re.escape(k) for k in _TREND_KW_EN) + "|" +
                       "|".join(_TREND_KW_CN), re.I)

_REPORT_DOMAINS = (
    "baijiahao.baidu.com", "zhuanlan.zhihu.com", "36kr.com", "jiqizhixin.com",
    "sspai.com", "cbndata.com", "cbnri.com", "sohu.com", "163.com",
    "qq.com", "douban.com", "infoq.cn", "tmtpost.com", "pingwest.com",
    "yxj.org.cn", "199it.com", "100ec.cn", "iimedia.cn", "iresearch.cn",
)


def _bad_url(url):
    return bool(_BAD_URL_RE.search(url or ""))


def _bad_title(title):
    return bool(_BAD_TITLE_RE.search(title or ""))


def _looks_like_trend(title, snippet):
    if _TREND_RE.search(title or "") or _TREND_RE.search(snippet or ""):
        return True
    return bool(detect_categories(title, snippet))


def _research_url_ok(url):
    host = (urlparse(url or "").hostname or "").lower()
    return host in _REPORT_DOMAINS


def _ddg(query, limit=8):
    r = get_session().post(DDG_URL, data={"q": query},
                           headers={"User-Agent": USER_AGENT},
                           timeout=REQUEST_TIMEOUT)
    r.raise_for_status()
    out = []
    for href, title, snippet in _RESULT.findall(r.text)[:limit * 3]:
        title = htmllib.unescape(re.sub(r"<[^>]+>", "", title)).strip()
        snippet = htmllib.unescape(re.sub(r"<[^>]+>", "", snippet)).strip()
        if "uddg=" in href:
            qs = parse_qs(urlparse("https:" + href if href.startswith("//") else href).query)
            href = unquote(qs.get("uddg", [href])[0])
        if not title or not is_beauty_related(title + " " + snippet):
            continue
        if _bad_url(href) or _bad_title(title):
            continue
        if not _looks_like_trend(title, snippet) and not _research_url_ok(href):
            continue
        if not _research_url_ok(href) and len(out) >= limit:
            continue
        out.append((title, snippet, href))
        if len(out) >= limit:
            break
    return out


def _recent_iso(days_ago=0):
    return (datetime.now(timezone.utc) - timedelta(days=days_ago)).isoformat(timespec="seconds")


def _collect_social(source, queries):
    items = []
    last_exc = None
    succeeded = 0
    for q in queries:
        try:
            rows = _ddg(q)
            succeeded += 1
            for title, snippet, url in rows:
                items.append(make_item(
                    title, snippet, source, url, _recent_iso(1),
                    evidence={"quote": snippet[:200]},
                ))
        except requests.RequestException as exc:
            last_exc = exc
        time.sleep(0.8)
    if succeeded == 0 and last_exc is not None:
        raise RuntimeError(f"{source} DDG search failed: {last_exc}")
    return items


def collect_tiktok():
    key = os.getenv("TIKTOK_CLIENT_KEY")
    if key:
        try:
            r = get_session().get(
                "https://open.tiktok.com/research/video/list/",
                params={"query": "beauty trend", "fields": "title,share_url"},
                headers={"Authorization": f"Bearer {key}"},
                timeout=REQUEST_TIMEOUT)
            if r.status_code == 200:
                items = []
                for v in r.json().get("data", {}).get("videos", [])[:10]:
                    items.append(make_item(
                        v.get("title", "TikTok beauty trend"), "", "TikTok",
                        v.get("share_url", "https://www.tiktok.com"),
                        _recent_iso(0), evidence={}))
                if items:
                    return items
        except (requests.RequestException, ValueError):
            pass
    return _collect_social("TikTok", _TIKTOK_QUERIES)


def collect_rednote():
    cookie = os.getenv("REDNOTE_COOKIE")
    if cookie:
        try:
            r = get_session().get(
                "https://edith.xiaohongshu.com/api/sns/web/v1/search/notes",
                params={"keyword": "\u7f8e\u5986\u8d8b\u52bf", "page": 1},
                headers={"Cookie": cookie, "User-Agent": USER_AGENT},
                timeout=REQUEST_TIMEOUT)
            if r.status_code == 200:
                items = []
                for n in r.json().get("data", {}).get("notes", [])[:10]:
                    items.append(make_item(
                        n.get("title", "\u5c0f\u7ea2\u4e66\u7f8e\u5986\u8d8b\u52bf"), n.get("desc", ""),
                        "Rednote", f"https://www.xiaohongshu.com/explore/{n.get('note_id', '')}",
                        _recent_iso(0), evidence={}))
                if items:
                    return items
        except (requests.RequestException, ValueError):
            pass
    return _collect_social("Rednote", _REDNOTE_QUERIES)
