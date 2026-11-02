"""Verify: every trend carries a real product/source photo that actually loads
through the app's image proxy."""
import json
import sys

sys.path.insert(0, ".")

import requests

from backend.sources import refresh

r = refresh()
print(f"refresh: added={r['added']} total={r['total']} enriched={r['enriched']}")
for name, s in r["status"].items():
    if not s.get("ok", True):
        print(f"  source FAIL: {name}: {s.get('error')}")

from backend import store
state = store.load_state()
trends = state["trends"]
no_img = [t for t in trends if not (t.get("evidence") or {}).get("product_image")]
print(f"trends without photo: {len(no_img)}/{len(trends)}")
for t in no_img[:10]:
    print(f"  - [{t['source']}] {t['title'][:60]}")

# check the curated items now use real (non-unsplash) photos
curated = [t for t in trends if t["source"] in ("TikTok", "Rednote", "Mintel", "NielsenIQ", "WWD", "Allure")
           and t.get("evidence", {}).get("product_image")]
unsplash = [t for t in curated if "unsplash" in t["evidence"]["product_image"]]
print(f"curated-type items still on unsplash stock: {len(unsplash)}")

# proxy-load every distinct image
imgs = sorted({t["evidence"]["product_image"] for t in trends
               if (t.get("evidence") or {}).get("product_image")})
ok, fail = 0, []
for u in imgs:
    try:
        resp = requests.get("http://127.0.0.1:5001/api/img",
                            params={"url": u}, timeout=20)
        if resp.status_code == 200 and resp.headers.get("content-type", "").startswith("image"):
            ok += 1
        else:
            fail.append((resp.status_code, u[:100]))
    except requests.RequestException as e:
        fail.append((type(e).__name__, u[:100]))
print(f"proxy image check: {ok}/{len(imgs)} load OK")
for code, u in fail:
    print(f"  FAIL {code}: {u}")
