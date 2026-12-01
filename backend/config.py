"""Aura Radar - central configuration: sources, categories, regions, weights."""
import os
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))

# ---------------------------------------------------------------- refresh ---
REFRESH_INTERVAL_HOURS = int(os.getenv("REFRESH_INTERVAL_HOURS", "6"))
MONTHLY_DIGEST_DAY = int(os.getenv("MONTHLY_DIGEST_DAY", "1"))
USD_TO_CNY_RATE = float(os.getenv("USD_TO_CNY_RATE", "7.2"))

# ---------------------------------------------------------------- regions ---
REGIONS = ["USA", "EU", "APAC", "GLOBAL"]
REGION_LABELS = {
    "USA": "United States",
    "EU": "Europe",
    "APAC": "Asia-Pacific",
    "GLOBAL": "Global",
}

REGION_KEYWORDS = {
    "USA": [
        "usa", "u.s.", "us ", " america", "american", "new york", "los angeles",
        "sephora", "ulta", "target beauty", "us market",
    ],
    "EU": [
        "europe", " european", " france", "french", "paris", " germany", "german",
        " uk ", "britain", "british", "london", " italy", "italian", "milan",
        " spain", "sweden", "nordic", "eu market", "l'oreal", "loreal",
    ],
    "APAC": [
        "asia", "asian", "china", "chinese", "japan", "japanese", "korea", "korean",
        "k-beauty", "c-beauty", "j-beauty", "australia", "southeast asia",
        "india", "singapore", "seoul", "tokyo", "apac",
    ],
}

# ------------------------------------------------------------- categories ---
CATEGORIES = {
    "skincare": "Skin Care",
    "suncare": "Sun Care & SPF",
    "face": "Face & Base",
    "lips": "Lip Color & Care",
    "eyes": "Eyes & Brows",
    "nails": "Nail Care",
    "hair": "Hair & Scalp",
    "fragrance": "Fragrance",
    "body": "Body & Bath",
    "beauty-tech": "Beauty Tech",
}

CATEGORY_KEYWORDS = {
    "skincare": [
        "skincare", "skin care", "serum", "moisturizer", "moisturiser", "cleanser",
        "retinol", "niacinamide", "peptide", "hyaluronic",
        "anti-aging", "antiageing", "anti-ageing", "barrier", "exosome", "collagen",
        "brightening", "hyperpigmentation", "acne", "derm", "glazed", "glass skin",
        "essence", "toner", "lotion", "cream", "facial",
    ],
    "suncare": [
        "sunscreen", "sunscreens", "spf", "uv", "uva", "uvb", "pa++++",
        "broad spectrum", "sunblock", "sun fluid", "sun stick", "after sun",
        "after-sun", "fotoprotector",
    ],
    "lips": [
        "lip", "lips", "lipstick", "lip gloss", "lipgloss", "lip liner", "lipliner",
        "lip balm", "lipbalm", "lip stain", "lipstain", "lip oil", "lipoil",
        "peel-off lip", "peel off lip", "ombré lip", "ombre lip",
    ],
    "eyes": [
        "eye", "eyes", "mascara", "eyeliner", "eye liner", "eyeshadow", "eye shadow",
        "palette", "lash", "lashes", "brow", "brows", "eyebrow", "liner", "smokey",
    ],
    "face": [
        "foundation", "blush", "cheek", "contour", "bronzer", "highlighter",
        "concealer", "primer", "base makeup", "complexion", "flush", "sunburnt",
        "draping", "blusher", "tinted",
    ],
    "hair": [
        "hair", "shampoo", "conditioner", "haircare", "hair care", "hair oil",
        "scalp", "haircolor", "hair color", "hair colour", "blonde", "curl", "balayage",
        "bonding", "hair spray", "texturizing", "thick hair",
    ],
    "fragrance": [
        "fragrance", "perfume", "cologne", "scent", "eau de", "aromatic", "olfactive",
        "niche fragrance", "gourmand",
    ],
    "body": [
        "body care", "bodycream", "body cream", "body lotion", "body wash", "shower",
        "deodorant", "wellness", "longevity", "supplement", "beauty from within",
        "ingestible", "bath", "hand cream", "soap", "sunscreen body",
    ],
    "nails": [
        "nail", "nails", "manicure", "gel", "nail polish", "nailpolish", "press-on",
        "press on", "nail art",
    ],
    "beauty-tech": [
        "beauty tech", "beautytech", "ai ", "led mask", "led ", "microcurrent",
        "device", "app-driven", "diagnostic", "personalization engine", "smart mirror",
        "tech skincare", "科技护肤",  # zh: tech skincare
    ],
}

# ------------------------------------------------------------ relevance -----
# NOTE: the CJK terms below are *matching patterns*, never displayed to users.
# They let the classifier recognise Chinese-language APAC source text (Rednote
# articles syndicated via baijiahao / zhihu) so those items still get scored.
# Every entry has an English counterpart above it for English-language feeds.
BEAUTY_KEYWORDS = [
    # generic umbrella
    "beauty", "makeup", "make up", "make-up", "cosmetic", "cosmetics",
    "skincare", "skin care", "skin-care", "skin",  # 'skin' alone kept wide — false positives later filtered by category gate
    "hair", "haircare", "hair care", "fragrance", "perfume", "lipstick",
    "serum", "serums", "k-beauty", "personal care",
    "nails", "mascara", "spa", "aesthetic",
    # hero ingredients (Sep 2026 trend signal)
    "retinol", "niacinamide", "peptide", "peptides", "hyaluronic",
    "spf", "sunscreen", "collagen", "exosome", "exosomes",
    "essence", "toner", "moisturizer", "moisturiser", "cleanser",
    "lashes", "lash", "eyelash", "manicure", "pedicure", "polish",
    "salon", "stylist", "barber", "manuka",
    # classic brand anchors used by TH / Allure / WWD
    "sephora", "ulta", "glossier",
    "彩妆", "护肤", "美妆", "香水",  # zh: color cosmetics / skincare / beauty / fragrance
]

# ---------------------------------------------------------------- sources ---
# tier: paid (official API w/ key) -> live (public web) -> curated (researched seed)
SOURCES = {
    "Mintel":         {"tier": "paid", "weight": 10, "default_region": "GLOBAL"},
    "NielsenIQ":      {"tier": "paid", "weight": 10, "default_region": "USA"},
    "TikTok":         {"tier": "live", "weight": 8,  "default_region": "GLOBAL"},
    "Allure":         {"tier": "live", "weight": 7,  "default_region": "USA"},
    "WWD":            {"tier": "live", "weight": 7,  "default_region": "USA"},
    "TrendHunter":    {"tier": "live", "weight": 7,  "default_region": "GLOBAL"},
    "Google Trends":  {"tier": "live", "weight": 6,  "default_region": "GLOBAL"},
    "Cosmetics Business":    {"tier": "live", "weight": 6, "default_region": "EU"},
    "Global Cosmetics News": {"tier": "live", "weight": 6, "default_region": "GLOBAL"},
    "Manufacturing Chemist": {"tier": "live", "weight": 6, "default_region": "EU"},
    "Vogue Beauty":          {"tier": "live", "weight": 7, "default_region": "GLOBAL"},
    "Elle Beauty":           {"tier": "live", "weight": 7, "default_region": "USA"},
    "Fashionista":           {"tier": "live", "weight": 7, "default_region": "USA"},
    "Popsugar":              {"tier": "live", "weight": 6, "default_region": "USA"},
    "Beauty Independent":    {"tier": "live", "weight": 7, "default_region": "USA"},
    "Premium Beauty News":   {"tier": "live", "weight": 6, "default_region": "EU"},
    "Happi":                 {"tier": "live", "weight": 6, "default_region": "USA"},
    "Refinery29":            {"tier": "live", "weight": 7, "default_region": "USA"},
    "Open Beauty Facts":     {"tier": "live", "weight": 6, "default_region": "GLOBAL"},
    "Makeup Catalog":        {"tier": "live", "weight": 6, "default_region": "USA"},
}

TIER_COLORS = {"paid": "#933B59", "live": "#BD5678", "curated": "#DF9FB7"}

# ------------------------------------------------------------------ files ---
DATA_DIR = os.path.join(BASE_DIR, "data")
STATE_FILE = os.path.join(DATA_DIR, "state.json")

REQUEST_TIMEOUT = 15
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
