import re
import requests

H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/126.0 Safari/537.36"}
OG = re.compile(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', re.I)
OG2 = re.compile(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', re.I)

for name, url in {
    "glamnetic": "https://glamnetic.com/collections/press-on-nails",
    "dashingdiva": "https://dashingdiva.com/collections/press-on-nails",
    "staticnails": "https://staticnails.com/products/pop-on-nails",
    "olivejune": "https://www.oliveandjune.com/collections/press-on",
}.items():
    try:
        r = requests.get(url, headers=H, timeout=15)
        m = OG.search(r.text) or OG2.search(r.text)
        print(name, r.status_code, "->", m.group(1) if m else "NO-IMAGE")
    except Exception as e:
        print(name, "ERROR", type(e).__name__)
