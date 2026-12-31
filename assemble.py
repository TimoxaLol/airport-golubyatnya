#!/usr/bin/env python3
"""Concat rendered chunks, mux voice+SFX mix, QA, build contact sheet.
Usage: assemble.py CHUNKS_DIR OUT_MP4"""
import glob, json, os, re, subprocess, sys
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
chunks_dir, out = sys.argv[1], sys.argv[2]
TOTAL = 5739
chunks = sorted(glob.glob(os.path.join(chunks_dir, 'c*.mp4')))
print('chunks', len(chunks), [os.path.basename(c) for c in chunks])
assert len(chunks) == 20, 'expected 20 chunks'
nf = 0
for c in chunks:
    p = subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0', '-show_entries',
                        'stream=nb_read_frames,width,height,r_frame_rate', '-of', 'json', c], capture_output=True, text=True)
    st = json.loads(p.stdout)['streams'][0]
    print(os.path.basename(c), st['nb_read_frames'], st['width'], st['height'], st['r_frame_rate'], round(os.path.getsize(c) / 1e6, 2), 'MB')
    nf += int(st['nb_read_frames'])
    assert int(st['width']) == 1080 and int(st['height']) == 1920 and st['r_frame_rate'] == '60/1'
print('total frames', nf)
assert nf == TOTAL, (nf, TOTAL)
lst = os.path.join(chunks_dir, 'list.txt')
with open(lst, 'w') as f:
    for c in chunks:
        f.write("file '%s'\n" % os.path.abspath(c))
mix = os.path.join(HERE, 'mix.m4a')
p = subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-i', mix, '-map', '0:v:0', '-map', '1:a:0',
                    '-c:v', 'copy', '-c:a', 'copy', '-movflags', '+faststart', '-shortest', out], capture_output=True, text=True)
if p.returncode != 0:
    print(p.stderr[-3000:]); sys.exit(1)
# QA
p = subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-show_entries',
                    'format=duration,size,bit_rate:stream=codec_name,profile,width,height,r_frame_rate,nb_read_frames,pix_fmt,channels,sample_rate',
                    '-of', 'json', out], capture_output=True, text=True)
info = json.loads(p.stdout)
fmt = info['format']; vs = [s for s in info['streams'] if s.get('width')][0]; aud = [s for s in info['streams'] if s.get('channels')][0]
size_mb = float(fmt['size']) / 1e6
print('FINAL', {k: fmt.get(k) for k in ('duration', 'size', 'bit_rate')})
print('VIDEO', vs)
print('AUDIO', aud)
v_mb = size_mb / 1.048576
ok = (10.0 <= v_mb <= 100.0)
print('SIZE_MIB %.2f (%.2f MB) in_range=%s' % (v_mb, size_mb, ok))
assert ok, 'final size out of 10..100 MiB'
assert vs['codec_name'] == 'h264' and abs(float(fmt['duration']) - 95.65) < 0.15
assert int(vs['nb_read_frames']) == TOTAL
# contact sheet from final video
os.makedirs(os.path.join(HERE, 'checks'), exist_ok=True)
times = [1.0, 3.6, 7.5, 11.0, 13.2, 18.2, 22.5, 28.5, 31.5, 35.8, 40.0, 43.8, 46.5, 49.5, 55.6, 58.0, 63.2, 67.5, 73.0, 77.6, 81.0, 84.7, 87.2, 90.0, 92.6, 94.6]
tiles = []
for t in times:
    tmp = '/tmp/cs_%05.2f.jpg' % t
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', '%.2f' % t, '-i', out, '-frames:v', '1', '-q:v', '3', tmp], check=True)
    tiles.append(Image.open(tmp).convert('RGB').resize((270, 480)))
cols = 7; rows = (len(tiles) + cols - 1) // cols
sheet = Image.new('RGB', (cols * 270, rows * 480), (16, 16, 22))
dr = ImageDraw.Draw(sheet)
for i, im in enumerate(tiles):
    x = (i % cols) * 270; y = (i // cols) * 480
    sheet.paste(im, (x, y)); dr.text((x + 6, y + 6), '%.1f' % times[i], fill=(255, 255, 0))
sheet.save(os.path.join(HERE, 'checks', 'final_contact_sheet.jpg'), quality=88)
print('QA OK')
