#!/usr/bin/env python3
"""Contact sheet from preview frames (+ caption strip test). Usage: qa_sheet.py PREVIEW_DIR OUT_JPG"""
import glob, os, sys
from PIL import Image, ImageDraw
d, out = sys.argv[1], sys.argv[2]
fs = sorted(glob.glob(os.path.join(d, 'p_*.jpg')) + glob.glob(os.path.join(d, 'p_*.png')))
ims = [Image.open(f).convert('RGB') for f in fs]
if not ims:
    print('no previews'); sys.exit(0)
w, h = ims[0].size
cols = 6; rows = (len(ims) + cols - 1) // cols
sheet = Image.new('RGB', (cols * w, rows * h), (16, 16, 22))
dr = ImageDraw.Draw(sheet)
for i, im in enumerate(ims):
    x = (i % cols) * w; y = (i // cols) * h
    sheet.paste(im.resize((w, h)), (x, y))
    dr.text((x + 8, y + 8), os.path.basename(fs[i])[2:-4], fill=(255, 255, 0))
sheet.save(out, quality=88)
print('sheet', sheet.size, len(ims))
