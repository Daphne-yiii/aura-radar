"""Verify the shipped icon set: sizes, transparency, ink colour, and that the
.ico actually carries every embedded resolution."""
import os
from PIL import Image

IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "static", "img")

EXPECTED = {
    "logo.png":        "natural-aspect transparent (header mark)",
    "logo-plain.png":  "2x natural-aspect transparent (decks)",
    "logo-180.png":    "tiled square (iOS / native window)",
    "logo-64.png":     "tiled square (Explorer / taskbar)",
    "favicon.png":     "tiled square (browser tab)",
    "favicon.ico":     "multi-size tiled app icon",
}

for name, purpose in EXPECTED.items():
    p = os.path.join(IMG, name)
    if not os.path.exists(p):
        print(f"MISSING  {name}")
        continue
    with Image.open(p) as im:
        has_alpha = im.mode in ("RGBA", "LA") or "transparency" in im.info
        alpha = im.getchannel("A") if has_alpha else None
        opaque = alpha.getextrema()[0] if alpha else None
        extras = f"alpha={has_alpha}"
        if alpha is not None:
            lo, hi = alpha.getextrema()
            extras += f" (A {lo}-{hi})"
        print(f"{name:16} {im.size[0]:>4}x{im.size[1]:<4} {im.mode:5} {extras}")
        print(f"{'':16} -> {purpose}")

        if name == "favicon.ico":
            sizes = sorted(im.ico.sizes()) if hasattr(im, "ico") else []
            print(f"{'':16} -> embedded sizes: {sizes}")

# Ink must be pure black where fully opaque.
with Image.open(os.path.join(IMG, "logo-180.png")) as t:
    px = t.load()
    # sample the densest ink: centre of a stroke is hard to guess, so scan.
    darkest = min(
        ((r, g, b) for r, g, b, a in (px[x, y] for x in range(t.width) for y in range(t.height)) if a > 250),
        default=None)
    print(f"\ndarkest opaque pixel in logo-180: {darkest}")

# The header mark must be transparent (no white paper box).
with Image.open(os.path.join(IMG, "logo.png")) as m:
    a = m.getchannel("A")
    print(f"logo.png corner alpha (0 = transparent): {a.getpixel((0, 0))}")
    hist = a.histogram()
    print(f"logo.png opaque pixel share: "
          f"{sum(hist[201:]) / (m.width * m.height):.1%}")