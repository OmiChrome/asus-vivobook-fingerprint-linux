# /// script
# dependencies = ["numpy", "pillow"]
# ///
"""Convert 16-bit raw sensor PGM dumps into a contrast-stretched contact sheet PNG.
usage: uv run tools/pgm16_to_png.py DUMP_DIR OUT.png [--minus-bg]"""
import sys, glob, os
import numpy as np
from PIL import Image, ImageDraw

def load(p):
    with open(p, "rb") as f:
        data = f.read()
    parts = data.split(b"\n", 3)
    w, h = map(int, parts[1].split())
    return np.frombuffer(parts[3], dtype=">u2").reshape(h, w).astype(np.int32)

d, out = sys.argv[1], sys.argv[2]
minus_bg = "--minus-bg" in sys.argv
bg = load(os.path.join(d, "background.pgm")) if os.path.exists(os.path.join(d, "background.pgm")) else None
files = sorted(glob.glob(os.path.join(d, "frame-*.pgm")))
files = sorted(files, key=lambda p: -int(p.split("-sd")[1].split("-")[0]))[:24]
tiles = []
if bg is not None:
    tiles.append(("background", bg))
for p in files:
    img = load(p)
    if minus_bg and bg is not None:
        img = img - bg
    tiles.append((os.path.basename(p)[6:-4], img))
for name, img in tiles:
    print(f"{name:32s} min={img.min():6d} max={img.max():6d} mean={img.mean():8.1f} std={img.std():7.1f}")
S = 3; cols = 6
W = 80 * S + 10; H = 80 * S + 24
sheet = Image.new("L", (cols * W, ((len(tiles) + cols - 1) // cols) * H), 255)
dr = ImageDraw.Draw(sheet)
for i, (name, img) in enumerate(tiles):
    lo, hi = np.percentile(img, 1), np.percentile(img, 99)
    n = np.clip((img - lo) / max(hi - lo, 1) * 255, 0, 255).astype(np.uint8)
    t = Image.fromarray(n).resize((img.shape[1] * S, img.shape[0] * S), Image.NEAREST)
    x, y = (i % cols) * W, (i // cols) * H
    sheet.paste(t, (x, y + 20))
    dr.text((x + 2, y + 4), name[:34], fill=0)
sheet.save(out)
