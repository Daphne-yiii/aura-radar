import re
import requests

H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36"}
OG = re.compile(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', re.I)
OG2 = re.compile(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', re.I)

for name, url in {
    "tatcha-vitc": "https://tatcha.com/products/vitamin-c-serum",
    "kiehls-vitc": "https://www.kiehls.com/skincare/serums-and-oils/dermatologist-solutions/strongly-effective-vitamin-c-serum/2880.html",
    "olehenriksen": "https://www.olehenriksen.com/products/truth-serum-vitamin-c-anti-aging-collagen-boosting-face-serum",
}.items():
    try:
        r = requests.get(url, headers=H, timeout=15)
        m = OG.search(r.text) or OG2.search(r.text)
        print(name, r.status_code, "->", m.group(1) if m else "NO-IMAGE")
    except Exception as e:
        print(name, "ERROR", type(e).__name__)
