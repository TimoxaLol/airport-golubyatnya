#!/usr/bin/env python3
"""Build a side-by-side style comparison photo: reference frame | our frame, with labels."""
import sys
from PIL import Image, ImageDraw, ImageFont

FONT = 'assets/fonts/Montserrat-Black.ttf'

def label(img, text, color=(255, 255, 255)):
    W, H = img.size
    f = ImageFont.truetype(FONT, int(H * 0.042))
    d = ImageDraw.Draw(img)
    bb = d.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x = (W - tw) // 2
    y = int(H * 0.045)
    pad = int(H * 0.014)
    d.rounded_rectangle([x - pad * 2, y - pad, x + tw + pad * 2, y + th + pad * 1.6], radius=int(H * 0.03),
                        fill=(20, 16, 48, 190))
    d.text((x, y - bb[1] + pad * 0.2), text, font=f, fill=color)

def main(ref, new, out):
    a = Image.open(ref).convert('RGB'); b = Image.open(new).convert('RGB')
    H = 1024
    a = a.resize((int(a.width * H / a.height), H), Image.LANCZOS)
    b = b.resize((int(b.width * H / b.height), H), Image.LANCZOS)
    gap = 24
    canvas = Image.new('RGB', (a.width + b.width + gap * 3, H + gap * 2), (18, 14, 40))
    label(a, 'РЕФЕРЕНС'); label(b, 'НАШ СТИЛЬ', (255, 232, 120))
    canvas.paste(a, (gap, gap)); canvas.paste(b, (gap * 2 + a.width, gap))
    canvas.save(out, quality=93)
    print('saved', out, canvas.size)

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3])
