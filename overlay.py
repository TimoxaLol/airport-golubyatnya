#!/usr/bin/env python3
"""Stamp word-synced captions (Montserrat Black, white + black outline, active word yellow)
onto rendered JPEG frames f_%06d.jpg inside a directory.
Usage: overlay.py FRAMES_DIR START END   (frame indices [START, END))"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont

FPS = 60
W, H = 1080, 1920
SIZE = 92
MAXW = 990
BOTTOM = 1470
FONT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'fonts', 'Montserrat-Black.ttf')
HERE = os.path.dirname(os.path.abspath(__file__))
WHITE = (255, 255, 255, 255)
YELLOW = (255, 222, 60, 255)
BLACK = (8, 8, 14, 255)

font = ImageFont.truetype(FONT_PATH, SIZE)
try:
    font.set_variation_by_name('Black')
except Exception as e:
    print('font variation fallback', e)

CAPS = json.load(open(os.path.join(HERE, 'captions.json'), encoding='utf-8'))
# frame ranges
for c in CAPS:
    c['fs'] = int(round(c['s'] * FPS)); c['fe'] = max(c['fs'] + 4, int(round(c['e'] * FPS)) + 2)


def measure(txt):
    bb = font.getbbox(txt, stroke_width=10)
    return bb[2] - bb[0], bb[3] - bb[1]


def render_caption(cap, active_idx):
    lines = cap['lines']
    # map each word to its line and index in line
    words = [w['w'] for w in cap['words']]
    lw = []
    wi = 0
    for ln in lines:
        n = len(ln.split(' '))
        lw.append(words[wi:wi + n]); wi += n
    # width with stroke
    space = font.getlength(' ') * 1.0
    line_w = []
    for ws in lw:
        wsum = sum(font.getlength(t) for t in ws) + space * (len(ws) - 1)
        line_w.append(wsum)
    mw = max(line_w)
    lh = int(SIZE * 1.18)
    th = lh * len(lines) + 40
    img = Image.new('RGBA', (W, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    gidx = 0
    for li, ws in enumerate(lw):
        x = (W - line_w[li]) / 2.0
        y = 12 + li * lh
        for t in ws:
            col = YELLOW if gidx == active_idx else WHITE
            d.text((x, y), t, font=font, fill=col, stroke_width=10, stroke_fill=BLACK)
            x += font.getlength(t) + space
            gidx += 1
    return img, BOTTOM - th


_cache = {}


def get_overlay(ci, active):
    key = (ci, active)
    if key not in _cache:
        _cache.clear()
        img, y0 = render_caption(CAPS[ci], active)
        _cache[key] = (img, y0)
    return _cache[key]


def cap_at(idx):
    for ci, c in enumerate(CAPS):
        if c['fs'] <= idx < c['fe']:
            return ci, c
    return None, None


def active_word(c, t):
    ai = 0
    for i, w in enumerate(c['words']):
        if t >= w['s'] - 0.03:
            ai = i
    return ai


def process_dir(frames_dir, start, end):
    for idx in range(start, end):
        path = None
        for ext in ('.jpg', '.jpeg', '.png'):
            p = os.path.join(frames_dir, 'f_%06d%s' % (idx, ext))
            if os.path.exists(p):
                path = p; break
        if path is None:
            continue
        ci, c = cap_at(idx)
        if ci is None:
            continue
        t = idx / FPS
        ai = active_word(c, t)
        ov, y0 = get_overlay(ci, ai)
        im = Image.open(path).convert('RGB')
        if im.size != (W, H):
            im = im.resize((W, H), Image.LANCZOS)
        im.paste(ov, (0, y0), ov)
        if path.lower().endswith(('.jpg', '.jpeg')):
            im.save(path, quality=95, subsampling=0)
        else:
            im.save(path)


def preview(out_path, idx):
    """render black frame with caption for caption QA"""
    im = Image.new('RGB', (W, H), (30, 34, 48))
    ci, c = cap_at(idx)
    if ci is not None:
        ov, y0 = get_overlay(ci, active_word(c, idx / FPS))
        im.paste(ov, (0, y0), ov)
    im.save(out_path)


if __name__ == '__main__':
    if len(sys.argv) >= 4 and sys.argv[1] == 'dir':
        process_dir(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    elif len(sys.argv) >= 4 and sys.argv[1] == 'one':
        process_dir(os.path.dirname(sys.argv[2]), int(sys.argv[3]), int(sys.argv[3]) + 1)
