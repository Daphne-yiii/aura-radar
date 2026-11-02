"""Industry press sources (live RSS tier)."""
from .rss import collect_rss

FEEDS = {
    "Mintel": [
        "https://www.mintel.com/feed",
        "https://www.mintel.com/blogs/beauty-personal-care/feed",
    ],
    "Allure": ["https://www.allure.com/feed/rss"],
    "WWD": ["https://wwd.com/beauty-industry-news/feed/"],
    "Cosmetics Business": ["https://www.cosmeticsbusiness.com/rss"],
    "Global Cosmetics News": ["https://www.globalcosmeticsnews.com/feed/"],
    "Manufacturing Chemist": ["https://www.manufacturingchemist.com/rss"],
}


def collect(source_name):
    if source_name not in FEEDS:
        return []
    return collect_rss(source_name, FEEDS[source_name])
