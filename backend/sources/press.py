"""Industry press sources (live RSS tier)."""
from .rss import collect_rss

FEEDS = {
    "Mintel": [
        "https://www.mintel.com/feed",
        "https://www.mintel.com/blogs/beauty-personal-care/feed",
    ],
    "Allure": [
        "https://www.allure.com/feed/rss",
        "https://www.allure.com/feed/makeup/rss",
    ],
    "Vogue Beauty": ["https://www.vogue.com/feed/beauty/rss"],
    "Elle Beauty": ["https://www.elle.com/rss/beauty.xml/"],
    "Fashionista": ["https://fashionista.com/.rss/excerpt/beauty"],
    "Popsugar": ["https://www.popsugar.com/beauty/feed"],
    "Refinery29": ["https://www.refinery29.com/beauty/rss.xml"],
    "WWD": ["https://wwd.com/beauty-industry-news/feed/"],
    "Happi": ["https://www.happi.com/feed/"],
    "Cosmetics Business": ["https://www.cosmeticsbusiness.com/rss"],
    "Manufacturing Chemist": ["https://www.manufacturingchemist.com/rss"],
}

_BEAUTY_VERTICAL = {
    "Allure", "Vogue Beauty", "Elle Beauty", "Fashionista",
    "Popsugar", "Refinery29", "WWD", "Happi",
}


def collect(source_name):
    if source_name not in FEEDS:
        return []
    return collect_rss(source_name, FEEDS[source_name], beauty_feed=(source_name in _BEAUTY_VERTICAL))
