import html
import re

import requests

HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"),
    "Accept": "text/html,application/xhtml+xml",
}
OG = re.compile(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', re.I)
OG2 = re.compile(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', re.I)

URLS = {
    "mascara-loreal": "https://www.lorealparisusa.com/makeup/eye/mascara/telescopic-lift-mascara-washable",
    "cream-shiseido": "https://www.shiseido.com/us/en/benefiance-wrinkle-smoothing-cream-9990000000204.html",
    "serum-ordinary": "https://theordinary.com/en-nl/multi-peptide-ha-serum-100613.html",
    "serum-ulta-ordinary": "https://www.ulta.com/niacinamide-10-zinc-1?productId=pimprod2007111",
    "nails-kiss": "https://www.kissusa.com/collections/no-glue-nails",
    "nails-impress": "https://www.impressbeauty.com/pages/nails",
}

for name, url in URLS.items():
    try:
        r = requests.get(url, headers=HEADERS, timeout=15, allow_redirects=True)
        if "html" not in r.headers.get("content-type", ""):
            print(f"{name}: NOT-HTML {r.status_code}")
            continue
        m = OG.search(r.text) or OG2.search(r.text)
        print(f"{name}: {r.status_code} -> {html.unescape(m.group(1)) if m else 'NO-IMAGE'}")
    except requests.RequestException as e:
        print(f"{name}: ERROR {type(e).__name__}")
