"""Confirm the running server serves the new wordmark assets and that the
rendered HTML references them (no stale bow.png)."""
import re
import urllib.request

BASE = "http://127.0.0.1:5001"

html = urllib.request.urlopen(f"{BASE}/?v=13").read().decode("utf-8")

print("--- icon references in rendered HTML ---")
for m in re.finditer(r'<(?:link|img)[^>]*(?:icon|brand-mark)[^>]*>', html):
    tag = " ".join(m.group(0).split())
    print(" ", tag[:150])

print("\n--- stale bow references ---")
stale = re.findall(r"[^\"']*bow[^\"']*", html)
print("  none" if not stale else "\n".join(f"  {s}" for s in stale))

print("\n--- asset HTTP status ---")
for path in ("/static/img/logo.png?v=13",
             "/static/img/logo-180.png?v=13",
             "/static/img/logo-64.png?v=13",
             "/static/img/favicon.png?v=13",
             "/static/img/favicon.ico?v=13",
             "/favicon.ico"):
    try:
        r = urllib.request.urlopen(BASE + path, timeout=5)
        print(f"  {path:34} HTTP {r.status}  {r.headers['Content-Type']:16} "
              f"{len(r.read()):>7} bytes")
    except Exception as e:
        print(f"  {path:34} ERROR {e}")

print("\n--- removed assets must 404 ---")
for path in ("/static/img/bow.png", "/static/img/bow-180.png"):
    try:
        r = urllib.request.urlopen(BASE + path, timeout=5)
        print(f"  {path:34} HTTP {r.status} (unexpected - still served)")
    except urllib.error.HTTPError as e:
        print(f"  {path:34} HTTP {e.code} (gone, as expected)")
    except Exception as e:
        print(f"  {path:34} ERROR {e}")