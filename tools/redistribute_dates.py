"""One-off historical redistribution (Sep 2026).
Spreads curated entries across 2025-Q4 → 2026-Q4 so the month switcher
genuinely reflects different periods.
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "backend", "sources", "curated.py")

# Realistic reporting month per existing entry, matched by title prefix.
REDIST = [
    ("Lip stains go mainstream", "2026-07-15"),
    ("Eye architecture: maximalist", "2026-08-12"),
    ("Blush 2.0: rosy flush", "2026-08-22"),
    ("Ombré lips anchor Fall", "2026-08-28"),
    ("Tech skincare 2.0", "2026-09-12"),
    ("Mintel 2026 prediction: beauty converges", "2026-02-10"),
    ("Multi-sensory beauty", "2026-03-15"),
    ("K-Beauty's second wave", "2026-04-08"),
    ("APAC beauty intersects with health", "2026-02-25"),
    ("Rednote H1 2026: ingredient rationality", "2026-07-22"),
    ("Brightening, hydration & anti-aging", "2026-06-18"),
    ("Hair care and home fragrance accelerate", "2026-08-05"),
    ("#thickhair and #rhode", "2026-07-08"),
    ("Embellished eyes & saturated", "2026-08-15"),
    ("Lived-in makeup makes Fall", "2026-09-11"),
    ("Glazed nails carry", "2026-08-25"),
    ("NielsenIQ: value-seeking", "2026-05-12"),
    ("Global wellness economy", "2026-04-22"),
    ("Allure Best of Beauty 2026: scent-of-the-year", "2026-09-22"),
    ("WWD: 'skin cycling'", "2026-09-21"),
    ("Nail art's pearlescent 'milky glaze'", "2026-09-23"),
    ("Hair scent is the breakout", "2026-09-22"),
    ("Mascara 'tubing' technology", "2026-09-21"),
    ("Cleansing balms overtake foaming cleansers", "2026-09-20"),
]


def main():
    text = open(SRC, "r", encoding="utf-8").read()
    n = 0
    for title_prefix, new_date in REDIST:
        # Anchor: "title": "<prefix>...   (no closing quote after prefix)
        needle = '"title": "' + title_prefix
        idx = text.find(needle)
        if idx < 0:
            print(f"!! MISSING: {title_prefix}")
            continue
        # Find the next "published" line within this block (next ~1200 chars)
        block = text[idx:idx + 1500]
        m2 = re.search(r'"published":\s*"2026-09-\d{2}T\d{2}:\d{2}:\d{2}"', block)
        if not m2:
            print(f"!! no published line after: {title_prefix}")
            continue
        old = m2.group(0)
        new = f'"published": "{new_date}T09:00:00"'
        if old == new:
            continue
        # Replace globally only the literal substring within this block segment.
        # Use full-text replace with count=1 (assumes only one match per prefix).
        text = text.replace(old, new, 1)
        n += 1
    open(SRC, "w", encoding="utf-8").write(text)
    print(f"redistributed: {n}/{len(REDIST)} entries")


if __name__ == "__main__":
    main()