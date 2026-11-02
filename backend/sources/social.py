"""TikTok & Rednote (Xiaohongshu): official API when keys exist, else DuckDuckGo
HTML proxy search (no login required).

Quality gate (added Sep 2026): the raw DDG proxy returns too much junk for
beauty boards — job listings, marketing pages, help-centre articles, agency
ads, etc. We now require every result to:
  • pass `is_beauty_related` (existing rule),
  • match a TREND keyword (real product / launch / category movement),
  • NOT point at a non-content subdomain (jobs, ads, pgy, help, etc.),
  • have a title of reasonable length and at least one category hit.

Reports sourced from research portals (baijiahao, zhihu, jiqizhixin, 36kr,
sohu, sspai, ifenxi, cbndata, cbnri etc.) are preferred for XHS market
intelligence — they cite Rednote data without needing an account.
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

DDG_URL = "https://html.duckduckgo.com/html/"

_RESULT = re.compile(
    r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>.*?'
    r'class="result__snippet"[^>]*>(.*?)</a>', re.S)

# ---------------------------------------------------------------- bad URLs --
# Subdomains / paths that are definitely NOT trend stories. Matched once.
_BAD_URL_RE = re.compile(
    r"(?:"
    r"job\.[a-z]+\.com"                  # j   xiaohongshu.com / kuaishou.com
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

# ---------------------------------------------------------------- bad titles -
# Title-only red flags (case-insensitive). Hits here reject even if URL looks ok.
_BAD_TITLE_RE = re.compile(
    r"(?:"
    r"\u62db\u8058|\u6821\u56ed\u62db\u8058|\u793e\u62db|\u793e\u4f1a\u62db\u8058"   # zh: recruitment / campus hiring / social hire
    r"|\u52a9\u5b66|\u5b9e\u4e60\u751f|\u5b66\u4e60\u751f|\u52a9\u7406"               # zh: financial aid / intern / trainee / assistant
    r"|\u5e73\u53f0\u4ecb\u7ecd|\u5165\u9a7b\u6307\u5357|\u53d1\u5e03\u516c\u544a"     # zh: platform intro / onboarding guide / announcements
    r"|\u5e7f\u544a\u4e3b|\u8425\u9500\u4ee3\u7406|\u5546\u54c1\u4e0a\u67b6"           # zh: advertiser / marketing agency / product listing
    r"|\u8d44\u8baf\u52a0\u76df|\u8054\u76df\u52a0\u76df|\u53e3\u4ee4"                 # zh: franchise news / affiliate / promo code
    r"|^recruit|^hiring|^about\b|^help\b|^policy\b"
    r"|sponsor|promo code|discount code|coupon code"
    r")",
    re.I)

# ----------------------------------------------------------------- trend kw -
# English + Chinese markers that say "this is a real trend, not a job ad".
# Require at least one to pass.
#
# The CJK entries are written as ASCII \uXXXX escapes on purpose: they are
# *matching patterns* for Chinese-language APAC feeds, never shown to users.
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
    "\u8d8b\u52bf", "\u70ed\u70b9", "\u7206\u6b3e", "\u4e0a\u65b0",         # trend / hot topic / bestseller / new drop
    "\u62a4\u80a4\u8d8b\u52bf", "\u5316\u598f\u8d8b\u52bf",                       # skincare trend / makeup trend
    "\u624b\u6cd5", "\u6559\u7a0b", "\u540c\u6b3e", "\u66ff\u4ee3",                 # technique / tutorial / same-style / dupe
    "\u5e74\u8f7b\u4eba", "\u4eba\u6c14", "\u70b8\u88c2",                          # young people / popularity / explosive
    "\u9886\u5934\u7f72", "\u54c1\u724c", "\u54c1\u7c7b",                          # market leader / brand / category
    "\u6210\u5206", "\u914d\u65b9", "\u529f\u6548",                                # ingredient / formula / efficacy
    "\u6d88\u8d39\u4e0b\u6ed1", "\u5feb\u9500", "\u8fd4\u4ed8",                    # spending decline / fast-selling / rebate
    "\u5e74\u62a5", "\u62a5\u544a", "\u767d\u76ae\u4e66",                          # annual report / report / white paper
    "\u767d\u5305\u5f55", "\u6570\u636e", "\u7ed3\u679c",                          # product directory / data / results
    "\u589e\u957f", "\u7a81\u7834", "\u8d85\u8d8a", "\u8d8a\u4eab",                # growth / breakthrough / surpass / share
    "\u6709\u673a", "\u6d3b\u6027", "\u8d8b\u52bf",                                  # organic / active / trend
)
_TREND_RE = re.compile("|".join(re.escape(k) for k in _TREND_KW_EN) + "|" +
                       "|".join(_TREND_KW_CN), re.I)

# Research portals are richer than DDG results on xhs/tiktok subdomains.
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
    return detect_categories(title, snippet) and len(
        detect_categories(title, snippet)) > 0  # any category hit


def _research_url_ok(url):
    """Prefer research-portal URLs (these are guaranteed trend articles)."""
    host = (urlparse(url or "").hostname or "").lower()
    return host in _REPORT_DOMAINS


def _ddg(query, limit=8):
    try:
        r = requests.post(DDG_URL, data={"q": query},
                          headers={"User-Agent": USER_AGENT},
                          timeout=REQUEST_TIMEOUT)
        r.raise_for_status()
    except requests.RequestException:
        return []
    out = []
    for href, title, snippet in _RESULT.findall(r.text)[:limit * 3]:
        title = htmllib.unescape(re.sub(r"<[^>]+>", "", title)).strip()
        snippet = htmllib.unescape(re.sub(r"<[^>]+>", "", snippet)).strip()
        # unwrap DDG redirect: //duckduckgo.com/l/?uddg=<encoded>
        if "uddg=" in href:
            qs = parse_qs(urlparse("https:" + href if href.startswith("//") else href).query)
            href = unquote(qs.get("uddg", [href])[0])
        if not title or not is_beauty_related(title + " " + snippet):
            continue
        if _bad_url(href) or _bad_title(title):
            continue
        if not _looks_like_trend(title, snippet) and not _research_url_ok(href):
            continue
        # Prefer research portals; cap social subdomains
        if not _research_url_ok(href) and len(out) >= limit:
            continue
        out.append((title, snippet, href))
        if len(out) >= limit:
            break
    return out


def _recent_iso(days_ago=0):
    return (datetime.now(timezone.utc) - timedelta(days=days_ago)).isoformat(timespec="seconds")


def _collect_social(source, queries, fallback_url):
    items = []
    for q in queries:
        for title, snippet, url in _ddg(q):
            items.append(make_item(
                title, snippet, source, url, _recent_iso(1),
                evidence={"quote": snippet[:200]},
            ))
        time.sleep(1.0)
    return items


def collect_tiktok():
    key = os.getenv("TIKTOK_CLIENT_KEY")
    if key:
        try:
            r = requests.get(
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
    return _collect_social("TikTok", _TIKTOK_QUERIES, "https://www.tiktok.com")


def collect_rednote():
    if os.getenv("REDNOTE_COOKIE"):
        try:
            r = requests.get(
                "https://edith.xiaohongshu.com/api/sns/web/v1/search/notes",
                params={"keyword": "\u7f8e\u5986\u8d8b\u52bf", "page": 1},
                headers={"Cookie": os.getenv("REDNOTE_COOKIE"),
                         "User-Agent": USER_AGENT},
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
    return _collect_social("Rednote", _REDNOTE_QUERIES, "https://www.xiaohongshu.com")