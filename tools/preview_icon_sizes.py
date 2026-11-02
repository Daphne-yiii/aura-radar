"""Render each icon flavour at the real sizes Windows/browsers use, magnified
with NEAREST so legibility can be judged before shipping."""
import os
from PIL import Image

IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "static", "img")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_icon_sizes.png")

SIZES = [16, 24, 32, 48, 64, 180]
SCALE = {16: 7, 24: 6, 32: 5, 48: 4, 64: 3, 180: 1}
PAD = 24

variants = [
    ("tiled", "logo-64.png"),        # same artwork as favicon.png / favicon.ico
    ("transparent", "logo.png"),
]

bands = [(245, 248, 252), (26, 32, 44)]  # light page bg, dark taskbar bg

cell_w = max(s * SCALE[s] for s in SIZES) + PAD * 2
row_h = max(s * SCALE[s] for s in SIZES) + PAD * 2
row_count = len(variants) * len(bands)
canvas = Image.new("RGB", (cell_w * len(SIZES), row_h * row_count), (255, 255, 255))

row = 0
for vname, vfile in variants:
    src = Image.open(os.path.join(IMG, vfile)).convert("RGBA")
    for bg in bands:
        y0 = row * row_h
        canvas.paste(Image.new("RGB", (cell_w * len(SIZES), row_h), bg), (0, y0))
        for i, s in enumerate(SIZES):
            thumb = src.resize((s, s), Image.LANCZOS)
            k = SCALE[s]
            big = thumb.resize((s * k, s * k), Image.NEAREST)
            x = i * cell_w + (cell_w - s * k) // 2
            y = y0 + (row_h - s * k) // 2
            canvas.paste(big, (x, y), big)
        row += 1

canvas.save(OUT, optimize=True)
print("saved", OUT, canvas.size)
print("rows: tiled-on-light, tiled-on-dark, transparent-on-light, transparent-on-dark")
print("cols:", SIZES)