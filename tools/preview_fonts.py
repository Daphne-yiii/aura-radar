"""Render 'Beauty' in every candidate script font so we can pick the best
decorative (花字) look for the app icon."""
import os
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_font_preview.png")

CANDIDATES = [
    ("French Script MT", r"C:\Windows\Fonts\FRSCRIPT.TTF"),
    ("Segoe Script",     r"C:\Windows\Fonts\segoesc.ttf"),
    ("Segoe Script Bold", r"C:\Windows\Fonts\segoescb.ttf"),
    ("Mistral",          r"C:\Windows\Fonts\MISTRAL.TTF"),
    ("Ink Free",         r"C:\Windows\Fonts\Inkfree.ttf"),
    ("Lucida Handwriting", r"C:\Windows\Fonts\LHANDW.TTF"),
    ("Gabriola",         r"C:\Windows\Fonts\Gabriola.ttf"),
]

W, ROW = 1400, 210
canvas = Image.new("RGB", (W, ROW * len(CANDIDATES)), (255, 255, 255))
d = ImageDraw.Draw(canvas)

label_font = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 26)

for i, (name, path) in enumerate(CANDIDATES):
    y = i * ROW
    if not os.path.exists(path):
        d.text((20, y + 80), f"{name}: MISSING", font=label_font, fill=(200, 0, 0))
        continue
    d.line([(0, y), (W, y)], fill=(225, 225, 225), width=1)
    d.text((20, y + 10), name, font=label_font, fill=(150, 150, 150))
    try:
        f = ImageFont.truetype(path, 130)
        d.text((320, y + 30), "Beauty", font=f, fill=(0, 0, 0))
    except Exception as e:
        d.text((320, y + 70), f"render failed: {e}", font=label_font, fill=(200, 0, 0))

canvas.save(OUT, optimize=True)
print("saved", OUT, canvas.size)