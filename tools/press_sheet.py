# /// script
# dependencies = ["numpy", "pillow"]
# ///
"""Contact sheet of 8-bit press images with their labels. usage: uv run tools/press_sheet.py DIR OUT.png"""
import sys, os
from PIL import Image, ImageDraw
d, out = sys.argv[1], sys.argv[2]
rows = [l.split() for l in open(os.path.join(d, "manifest.txt")) if l.strip()]
S, cols = 3, 8
W, H = 80 * S + 8, 80 * S + 22
sheet = Image.new("L", (cols * W, ((len(rows) + cols - 1) // cols) * H), 255)
dr = ImageDraw.Draw(sheet)
for i, (f, lab) in enumerate(rows):
    im = Image.open(os.path.join(d, f)).resize((80 * S, 80 * S), Image.NEAREST)
    x, y = (i % cols) * W, (i // cols) * H
    sheet.paste(im, (x, y + 18)); dr.text((x + 2, y + 3), f"{f[6:10]} {lab}", fill=0)
sheet.save(out)
