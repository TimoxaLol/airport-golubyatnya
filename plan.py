#!/usr/bin/env python3
"""Cost-balanced split of frames into N chunks. Usage: plan.py CHUNK N [mode]"""
import re, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, 'bl', 'shots.py'), encoding='utf-8').read()
shots = []
for m in re.finditer(r"^shot\('([^']+)',\s*'([A-Z])',\s*([\d.]+),\s*([\d.]+),", src, re.M):
    name, st, t0, t1 = m.group(1), m.group(2), float(m.group(3)), float(m.group(4))
    w = 1.0
    if st == 'E':
        w = 1.28
    if name.startswith('s12') or name.startswith('s13'):
        w = 1.12
    if name.startswith('s24'):
        w = 1.12
    if name.startswith('s7'):
        w = 1.08
    if name.startswith('s3') or name.startswith('s1_') or name.startswith('s2'):
        w = 0.95
    shots.append((t0, t1, w, name))
FPS = 60
TOTAL = 5739
# per-frame weights
wts = [1.0] * TOTAL
for t0, t1, w, name in shots:
    a = max(0, int(round(t0 * FPS))); b = min(TOTAL, int(round(t1 * FPS)))
    for i in range(a, b):
        wts[i] = w
cs = [0.0]
for w in wts:
    cs.append(cs[-1] + w)
chunk = int(sys.argv[1]); n = int(sys.argv[2]); mode = sys.argv[3] if len(sys.argv) > 3 else 'frames'
total = cs[-1]
if mode == 'frames':
    bounds = [0]
    for k in range(1, n):
        target = total * k / n
        # binary search
        lo, hi = 0, TOTAL
        while lo < hi:
            mid = (lo + hi) // 2
            if cs[mid] < target:
                lo = mid + 1
            else:
                hi = mid
        bounds.append(lo)
    bounds.append(TOTAL)
    a, b = bounds[chunk], bounds[chunk + 1]
    print(a, b)
elif mode == 'info':
    for k in range(n):
        bounds = [0]
        for j in range(1, n):
            target = total * j / n
            lo, hi = 0, TOTAL
            while lo < hi:
                mid = (lo + hi) // 2
                if cs[mid] < target: lo = mid + 1
                else: hi = mid
            bounds.append(lo)
        bounds.append(TOTAL)
        print(k, bounds[k], bounds[k + 1], round((cs[bounds[k + 1]] - cs[bounds[k]]) / ((bounds[k + 1] - bounds[k]) or 1), 2))
elif mode == 'range':
    # print START END for whole n (no cost balancing)
    a, b = int(sys.argv[1]), int(sys.argv[2])
    print(a, b)
