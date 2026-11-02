"""Build the app icon set from the master wordmark artwork.

Master : static/img/beauty-master.png  (1024x1024, black "Beauty" script on white)

Two flavours are emitted, because a wide wordmark has to survive two very
different contexts:

  natural aspect (tight ink + small margin, transparent)
    logo.png        900 wide  -> in-page header brand mark
    logo-plain.png  1800 wide -> 2x copy for slides / decks / retina

  square, tiled (black glyphs on a white rounded square)
    logo-180.png    180x180   -> iOS add-to-home-screen, native window icon
    logo-64.png      64x64    -> Explorer / taskbar
    favicon.png      64x64    -> browser tab
    favicon.ico               -> 16/24/32/48/64 multi-size app icon

Why not square everywhere: the word is 1.75:1, so a square canvas throws away
~43% of the width. Putting that square in the header box renders the word at
only ~50% of the available width. The header therefore uses the natural-aspect
file and lets `height` drive the size.

Why a tile on the system icons: pure black glyphs vanish against a dark
Windows taskbar. The white rounded square keeps the mark readable everywhere
while the lettering itself stays black.

Glyph alpha is derived from luminance (anti-aliased, no white box), then the
canvas is trimmed to the ink.
"""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "..", "static", "img")
SRC = os.path.join(IMG, "beauty-master.png")

# Ink below this luminance becomes fully transparent (kills paper haze).
NOISE_FLOOR = 24
# Ink above this luminance becomes fully opaque (keeps strokes solid).
INK_CEILING = 150

# Transparent margin, as a fraction of the ink's *height* (keeps the natural
# aspect ratio close to the ink's own 1.75:1 instead of squaring it off).
PLAIN_PAD = 0.06

# Square/tile flavour: how much of the side the word spans.
SQUARE_FILL = 0.90
# Tile geometry: corner radius and glyph width, as fractions of the side.
TILE_RADIUS = 0.20
TILE_GLYPH_FILL = 0.84
# Tile ring so the white square still reads as a tile on a white page.
TILE_RING = (226, 233, 242, 255)


def load_ink():
    """Return the wordmark as pure-black RGBA, cropped tight to the ink."""
    src = Image.open(SRC).convert("RGB")

    # ---- luminance -> alpha (anti-aliased edges preserved) --------------
    gray = src.convert("L")
    alpha = gray.point(
        lambda v: 0 if v >= 255 - NOISE_FLOOR
        else 255 if v <= 255 - INK_CEILING
        else int(255 * (255 - v - NOISE_FLOOR) / (INK_CEILING - NOISE_FLOOR))
    )

    art = Image.new("RGBA", gray.size, (0, 0, 0, 0))
    art.putalpha(alpha)

    bbox = alpha.getbbox()
    print("master", src.size, "content bbox", bbox)
    art = art.crop(bbox)
    print(f"trimmed ink: {art.size[0]}x{art.size[1]} "
          f"(aspect {art.size[0] / art.size[1]:.3f}:1)")
    return art


def natural(art, pad_frac=PLAIN_PAD):
    """Ink on its own aspect ratio with a uniform transparent margin."""
    pad = round(art.size[1] * pad_frac)
    w, h = art.size
    canvas = Image.new("RGBA", (w + pad * 2, h + pad * 2), (0, 0, 0, 0))
    canvas.paste(art, (pad, pad), art)
    return canvas


def scaled_width(art, width):
    ratio = art.size[1] / art.size[0]
    return art.resize((width, round(width * ratio)), Image.LANCZOS)


def on_square(art, side, fill):
    """Centre *art* on a transparent square, scaled to *fill* of its width."""
    w = int(side * fill)
    h = round(w * art.size[1] / art.size[0])
    scaled = art.resize((w, h), Image.LANCZOS)
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(scaled, ((side - w) // 2, (side - h) // 2), scaled)
    return canvas


def tiled(art, side):
    """Black wordmark on a white rounded square."""
    tile = Image.new("RGBA", (side, side), (0, 0, 0, 0))

    # Supersample the mask so the corners stay smooth at 180px+.
    ss = 4
    mask = Image.new("L", (side * ss, side * ss), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, side * ss - 1, side * ss - 1],
        radius=int(side * ss * TILE_RADIUS), fill=255)
    mask = mask.resize((side, side), Image.LANCZOS)

    tile.paste(Image.new("RGBA", (side, side), (255, 255, 255, 255)),
               (0, 0), mask)

    # ~1.5% ring, only worth drawing once the tile is big enough to show it.
    if side >= 48:
        ring = max(1, round(side * 0.015))
        ring_mask = Image.new("L", (side * ss, side * ss), 0)
        ImageDraw.Draw(ring_mask).rounded_rectangle(
            [0, 0, side * ss - 1, side * ss - 1],
            radius=int(side * ss * TILE_RADIUS),
            outline=255, width=ring * ss)
        tile.paste(Image.new("RGBA", (side, side), TILE_RING), (0, 0),
                   ring_mask.resize((side, side), Image.LANCZOS))

    tile.alpha_composite(on_square(art, side, TILE_GLYPH_FILL))
    return tile


def report(*names):
    for n in names:
        p = os.path.join(IMG, n)
        with Image.open(p) as im:
            print(f"  {n:18} {im.size[0]:>4}x{im.size[1]:<4} "
                  f"{os.path.getsize(p) // 1024:>4} KB")


ink = load_ink()
mark = natural(ink)

# ---- natural aspect, transparent (header brand mark) ---------------------
scaled_width(mark, 900).save(os.path.join(IMG, "logo.png"), optimize=True)
scaled_width(mark, 1800).save(os.path.join(IMG, "logo-plain.png"), optimize=True)

# ---- square, tiled (system icons) ---------------------------------------
tiled(ink, 180).save(os.path.join(IMG, "logo-180.png"), optimize=True)
tiled(ink, 64).save(os.path.join(IMG, "logo-64.png"), optimize=True)
tiled(ink, 64).save(os.path.join(IMG, "favicon.png"), optimize=True)

# Windows picks the closest match from the ICO; ship 16 -> 64 so both the
# taskbar and Explorer's large-icon view stay legible.
tiled(ink, 64).save(
    os.path.join(IMG, "favicon.ico"),
    sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64)])

report("logo.png", "logo-plain.png", "logo-180.png", "logo-64.png",
       "favicon.png", "favicon.ico")
