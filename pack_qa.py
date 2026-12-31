#!/usr/bin/env python3
"""QA: caption strip previews sheet. Usage: pack_qa.py OUT_JPG"""
import json, os, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import overlay
times = [1.0, 3.6, 7.5, 11.0, 13.2, 18.2, 22.5, 28.5, 31.5, 35.8, 40.0, 43.8, 46.5, 49.5, 55.6, 58.0, 63.2, 67.5, 73.0, 77.6, 81.0, 84.7, 87.2, 90.0, 92.6, 94.6]
tiles = []
for i, t in enumerate(times):
    p = '/tmp/cap_%d.png' % i
    overlay.preview(p, int(t * 60))
    tiles.append(Image.open(p).convert('RGB').crop((0, 1180, 1080, 1540)).resize((540, 180)))
cols = 2; rows = (len(tiles) + 1) // 2
sheet = Image.new('RGB', (cols * 540, rows * 180), (16, 16, 22))
for i, im in enumerate(tiles):
    sheet.paste(im, ((i % cols) * 540, (i // cols) * 180))
sheet.save(sys.argv[1], quality=88)
print('cap sheet ok')
