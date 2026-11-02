import re
import requests

H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36"}
OG = re.compile(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', re.I)
OG2 = re.compile(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', re.I)

for name, url in {
    "clarins-glow": "https://www.clarinsusa.com/en/multi-active-glow-serum-vitamin-c-aha-smoothing--radiance-boosting-glow/CS01510921.html",
    "revolve-goop": "https://www.revolve.com/goopglow-20-vitamin-c-hyaluronic-acid-glow-serum/dp/GOPR-WU18/",
}.items():
    try:
        r = requests.get(url, headers=H, timeout=15)
        m = OG.search(r.text) or OG2.search(r.text)
        print(name, r.status_code, "->", m.group(1) if m else "NO-IMAGE")
    except Exception as e:
        print(name, "ERROR", type(e).__name__)
