"""Extract og:image / twitter:image / first large <img> from real product pages."""
import html
import re

import requests

HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"),
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "en-US,en;q=0.9",
}

OG = re.compile(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', re.I)
OG2 = re.compile(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', re.I)
TW = re.compile(r'<meta[^>]+name=["\']twitter:image(?:\?content|)["\'][^>]+content=["\']([^"\']+)["\']', re.I)
IMG = re.compile(r'<img[^>]+src=["\']([^"\']+\.(?:jpg|jpeg|png|webp)[^"\']*)["\']', re.I)
BAD = ("icon", "logo", "sprite", "avatar", "badge", "pixel", "placeholder", "data:")

URLS = {
    "blush-rarebeauty": "https://www.rarebeauty.com/products/soft-pinch-liquid-blush-mini",
    "blush-sephora": "https://www.sephora.com/product/rare-beauty-by-selena-gomez-soft-pinch-liquid-blush-P97989778",
    "hair-olaplex": "https://olaplex.com/products/olaplex-n-3plus-complete-repair-treatment-100ml",
    "lip-ct": "https://www.charlottetilbury.com/us/product/pillow-talk-lip-kit",
    "led-selfridges": "https://www.selfridges.com/GB/en/product/dr-dennis-gross-skincare-drx-spectralitetm-eyecare-max-pro-led-face-mask_R04217817/",
    "mascara-benefit": "https://www.benefitcosmetics.com/us/en/eyes/mascara",
    "nails-superdrug": "https://www.superdrug.com/make-up/nails/false-nails/press-on-nails/kiss-impress-color-fx-levels/p/850829",
    "serum-dermstore": "https://www.dermstore.com/p/skinceuticals-c-e-ferulic-with-15-l-ascorbic-acid-vitamin-c-serum-30ml/11289609/",
    "kbeauty-wwd": "https://wwd.com/shop/shop-beauty/",
    "balm-farmacy": "https://www.farmacybeauty.com/products/green-clean-cleansing-balm",
    "essence-cosrx": "https://www.cosrx.com/products/advanced-snail-96-mucin-power-essence",
    "baijiahao-techskincare": "https://baijiahao.baidu.com/s?id=1866519091364002522",
    "baijiahao-whitepaper": "https://baijiahao.baidu.com/s?id=1866685642487803202",
    "livedin-notjess": "http://www.notjessfashion.com/",
    "ddg-official": "https://www.drdennisgross.com/",
}

for name, url in URLS.items():
    try:
        r = requests.get(url, headers=HEADERS, timeout=15, allow_redirects=True)
        if "html" not in r.headers.get("content-type", ""):
            print(f"{name}: NOT-HTML {r.status_code}")
            continue
        m = OG.search(r.text) or OG2.search(r.text) or TW.search(r.text)
        if not m:
            for img in IMG.findall(r.text):
                low = img.lower()
                if not any(b in low for b in BAD) and len(img) > 30:
                    m = type("M", (), {"group": lambda s, i=img: i})()
                    break
        print(f"{name}: {r.status_code} -> {html.unescape(m.group(1)) if m else 'NO-IMAGE'}")
    except requests.RequestException as e:
        print(f"{name}: ERROR {type(e).__name__}")
