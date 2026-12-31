#!/usr/bin/env python3
"""Procedural SFX + ambience for «Аэропорт из голубятни» (no music, voice stays on top)."""
import os, math
import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000
DUR = 95.65
N = int(DUR * SR)
R = np.random.default_rng(31415)
HERE = os.path.dirname(os.path.abspath(__file__))
L = np.zeros(N, dtype=np.float32)
Rt = np.zeros(N, dtype=np.float32)


def noise(n):
    return R.standard_normal(n).astype(np.float32)


def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo / (SR / 2), min(0.99, hi / (SR / 2))], btype='band', output='sos')
    return signal.sosfilt(sos, x).astype(np.float32)


def lp(x, hz, order=2):
    return signal.sosfilt(signal.butter(order, min(0.99, hz / (SR / 2)), btype='low', output='sos'), x).astype(np.float32)


def hp(x, hz, order=2):
    return signal.sosfilt(signal.butter(order, min(0.99, hz / (SR / 2)), btype='high', output='sos'), x).astype(np.float32)


def tt(n):
    return np.arange(n, dtype=np.float32) / SR


def add(t0, sig, gain=1.0, pan=0.0):
    i0 = int(round(t0 * SR))
    if i0 >= N or i0 + len(sig) <= 0:
        return
    a = max(0, -i0); i0 = max(0, i0)
    b = min(len(sig), N - i0)
    if b <= a:
        return
    s = sig[a:b] * gain
    L[i0:i0 + b - a] += s * math.sqrt(max(0.0, 0.5 * (1 - pan)))
    Rt[i0:i0 + b - a] += s * math.sqrt(max(0.0, 0.5 * (1 + pan)))


def fade(sig, fi=0.01, fo=0.02):
    n = len(sig); fi = min(n // 2, int(fi * SR)); fo = min(n // 2, int(fo * SR))
    y = sig.copy().astype(np.float32)
    if fi > 0:
        y[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    if fo > 0:
        y[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)
    return y


# ------------------------------------------------------------ sound primitives
def s_pop(f0=320.0, f1=980.0, dur=0.16, bright=1.0):
    n = int(dur * SR); t = tt(n)
    f = f0 + (f1 - f0) * (t / dur) ** 0.55
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(ph) * np.exp(-t * (6.0 / dur))
    y += 0.35 * bright * bp(noise(n), 1800, 5200) * np.exp(-t * 90)
    return fade(y, 0.003, 0.02)


def s_boing(f=260.0, dur=0.45):
    n = int(dur * SR); t = tt(n)
    fv = f * (1 + 0.45 * np.exp(-t * 14) * np.sin(2 * np.pi * 17 * t))
    ph = 2 * np.pi * np.cumsum(fv) / SR
    y = (np.sin(ph) + 0.3 * np.sin(2 * ph)) * np.exp(-t * 7.5)
    return fade(y, 0.004, 0.05)


def s_ding(f=1320.0, dur=1.4, bright=1.0):
    n = int(dur * SR); t = tt(n)
    y = np.zeros(n, dtype=np.float32)
    for k, (m, a, d) in enumerate([(1.0, 1.0, 3.2), (2.02, 0.55, 4.4), (2.74, 0.42, 5.2), (4.07, 0.25 * bright, 7.0), (5.41, 0.16 * bright, 8.5)]):
        y += a * np.sin(2 * np.pi * f * m * t + k) * np.exp(-t * d)
    y += 0.5 * bp(noise(n), 2500, 8000) * np.exp(-t * 140)
    return fade(y, 0.002, 0.1)


def s_flap(amp=1.0, low=False):
    n = int(0.09 * SR); t = tt(n)
    f = 900 if low else 1400
    y = bp(noise(n), f * 0.5, f * 2.2) * (np.exp(-t * 38) * (1 - np.exp(-t * 500)))
    y += 0.4 * np.sin(2 * np.pi * (95 if low else 140) * t) * np.exp(-t * 40)
    return fade(y * amp, 0.004, 0.03)


def s_flaps(t0, n, rate=7.0, amp=1.0, pan=0.0, low=False, jitter=0.0):
    for i in range(n):
        tk = t0 + i / rate + (R.uniform(-jitter, jitter) if jitter else 0)
        add(tk, s_flap(amp * (0.75 + 0.25 * R.random()), low), 1.0, pan + 0.15 * math.sin(i * 1.7))


def s_whoosh(dur=0.9, f0=400.0, f1=2400.0, f2=500.0, amp=1.0):
    n = int(dur * SR); t = tt(n); u = t / dur
    env = np.sin(np.pi * u) ** 1.6
    y = bp(noise(n), 200, 9000, 2)
    # spectral sweep by crossfading 3 bandpasses
    a = bp(y, f0 * 0.6, f0 * 1.6) * np.clip(1 - 2 * u, 0, 1)
    b = bp(y, f1 * 0.6, f1 * 1.8) * np.clip(1 - np.abs(2 * u - 1) * 2, 0, 1)
    c = bp(y, f2 * 0.5, f2 * 1.8) * np.clip(2 * u - 1, 0, 1)
    return fade((a + b + c) * env * amp, 0.01, 0.05)


def s_clatter(dur=0.6, n_hits=5, f=520.0):
    n = int((dur + 0.25) * SR); y = np.zeros(n, dtype=np.float32)
    for i in range(n_hits):
        t0 = R.uniform(0, dur * 0.8); m = int(0.09 * SR); t = tt(m)
        h = bp(noise(m), f * (0.7 + 0.6 * R.random()), f * (1.8 + R.random())) * np.exp(-t * 55) + 0.5 * np.sin(2 * np.pi * f * (0.9 + 0.4 * R.random()) * t) * np.exp(-t * 48)
        i0 = int(t0 * SR); y[i0:i0 + m] += h * (0.6 + 0.4 * R.random()) * (1 - 0.6 * i / n_hits)
    return fade(y, 0.002, 0.05)


def s_crunch(n=3, dur=0.09):
    m = int(dur * SR); t = tt(m)
    return fade(bp(noise(m), 700, 4200) * np.exp(-t * 36) * (1 - np.exp(-t * 900)), 0.003, 0.02)


def s_fire(dur, amp=1.0):
    n = int(dur * SR); t = tt(n)
    y = lp(noise(n), 220, 2) * 1.2 + 0.6 * bp(noise(n), 300, 1200)
    y *= 0.65 + 0.35 * np.sin(2 * np.pi * 0.9 * t + 1.3) * np.sin(2 * np.pi * 0.37 * t)
    y *= 0.5 + 0.5 * np.clip(t / 0.5, 0, 1)
    y = fade(y, 0.05, 0.3)
    # crackles
    for i in range(int(dur * 14)):
        t0 = R.uniform(0.05, dur - 0.12); m = int(0.03 * SR); tc = tt(m)
        c = bp(noise(m), 1800, 7000) * np.exp(-tc * 220) * R.uniform(0.3, 1.0)
        i0 = int(t0 * SR); k = min(m, len(y) - i0); y[i0:i0 + k] += c[:k] * 1.4
    return y * amp


def s_fan(dur, amp=1.0):
    n = int(dur * SR); t = tt(n)
    hum = sum(a * np.sin(2 * np.pi * 100 * k * t + k) for k, a in [(1, 0.5), (2, 0.32), (3, 0.16), (4, 0.09), (5, 0.05)])
    hum *= 1 + 0.06 * np.sin(2 * np.pi * 6.2 * t)
    air = bp(noise(n), 500, 4800, 2) * (0.75 + 0.25 * np.sin(2 * np.pi * 12.4 * t))
    air2 = bp(noise(n), 1800, 6500, 2) * 0.35
    return fade(hum * 0.42 + air * 0.5 + air2, 0.25, 0.25) * amp


def s_crowd(dur, amp=1.0, loud=False, seed=0):
    r = np.random.default_rng(seed + 77)
    n = int(dur * SR); t = tt(n)
    yL = np.zeros(n, dtype=np.float32); yR = np.zeros(n, dtype=np.float32)
    for v in range(9):
        f0 = r.uniform(160, 420) if not loud else r.uniform(280, 640)
        base = bp(noise(n), f0 * 0.7, f0 * 2.2, 2)
        lfo = 0.55 + 0.45 * np.sin(2 * np.pi * r.uniform(1.6, 4.2) * t + r.uniform(0, 6)) * np.sin(2 * np.pi * r.uniform(0.4, 1.1) * t + r.uniform(0, 6))
        y = base * lfo * r.uniform(0.6, 1.0)
        yL += y * r.uniform(0.3, 0.9); yR += y * r.uniform(0.3, 0.9)
    if loud:
        for v in range(5):
            f0 = r.uniform(700, 1500)
            base = bp(noise(n), f0 * 0.75, f0 * 1.6, 2)
            y = base * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * r.uniform(4.0, 6.5) * t + r.uniform(0, 6))))
            yL += y * 0.7; yR += y * 0.55
    env = fade(np.ones(n, dtype=np.float32), 0.25, 0.4)
    return np.stack([yL * env, yR * env]) * amp


def add_st(t0, st, gain=1.0):
    i0 = int(round(t0 * SR)); b = min(st.shape[1], N - i0)
    if b <= 0:
        return
    L[i0:i0 + b] += st[0, :b] * gain
    Rt[i0:i0 + b] += st[1, :b] * gain


def s_horn(dur=0.95, amp=1.0):
    n = int(dur * SR); t = tt(n)
    y = np.zeros(n, dtype=np.float32)
    for f, a in [(392.0, 0.55), (523.25, 0.5), (784.0, 0.18), (196.0, 0.35)]:
        fv = f * (1 + 0.012 * np.sin(2 * np.pi * 5.2 * t))
        ph = 2 * np.pi * np.cumsum(fv) / SR
        for k in range(1, 6):
            y += a / k * np.sin(k * ph)
    y = bp(y, 220, 3200, 2)
    # horn-speaker band-limit + mild distortion
    y = np.tanh(y * 1.6)
    env = np.clip(t / 0.08, 0, 1) * np.clip((dur - t) / 0.25, 0, 1)
    return y * env * amp * 0.5


def s_engine(t0, dur=4.2, amp=1.0):
    n = int(dur * SR); t = tt(n)
    rate = 21.0 + 3.0 * np.sin(2 * np.pi * 0.4 * t)
    ph = np.cumsum(rate) / SR
    pulses = (np.mod(ph, 1.0) < 0.16).astype(np.float32)
    y = lp(pulses * 1.0, 700, 2) * 1.4 + bp(noise(n), 90, 420) * 0.5 * (0.6 + 0.4 * pulses) + 0.3 * np.sin(2 * np.pi * 52 * t)
    env = np.clip(t / 0.4, 0, 1) * np.clip((dur - t) / 0.6, 0, 1) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.9 * t))
    return y * env * amp


def s_firework(t0, pan=0.0, seed=0, gain=1.0):
    r = np.random.default_rng(seed + 5)
    # launch whistle
    m = int(0.45 * SR); tm = tt(m)
    fw = 700 + 1500 * (tm / 0.45) ** 2
    w = np.sin(2 * np.pi * np.cumsum(fw) / SR) * np.linspace(0, 1, m) ** 2 * 0.35
    add(t0, fade(w, 0.02, 0.05), gain, pan)
    tb = t0 + 0.42
    # boom
    n = int(0.7 * SR); tc = tt(n)
    boom = np.sin(2 * np.pi * (110 * np.exp(-tc * 9) + 38) * tc) * np.exp(-tc * 9) + lp(noise(n), 900, 2) * np.exp(-tc * 16) * 0.9
    add(tb, fade(boom, 0.002, 0.2), 1.2 * gain, pan)
    # crackle
    n = int(1.25 * SR); cr = np.zeros(n, dtype=np.float32)
    for i in range(26):
        i0 = int(r.uniform(0.04, 1.0) * SR); m2 = int(0.025 * SR); t2 = tt(m2)
        c = bp(noise(m2), 1500, 6500) * np.exp(-t2 * 170) * r.uniform(0.25, 0.9) * np.exp(-(i0 / SR) * 2.2)
        k = min(m2, n - i0); cr[i0:i0 + k] += c[:k]
    add(tb + 0.02, cr, 1.1 * gain, pan * 0.8)


def ramps(points):
    """piecewise-linear envelope from [(t, v), ...]"""
    xs = np.array([p[0] for p in points], dtype=np.float32); ys = np.array([p[1] for p in points], dtype=np.float32)
    return np.interp(np.arange(N, dtype=np.float32) / SR, xs, ys).astype(np.float32)


# ============================================================ BEDS
def wind_bed(env, lo=70.0, hi=900.0, seed=1, whistle=0.0):
    r = np.random.default_rng(seed)
    t = np.arange(N + 2048, dtype=np.float32) / SR
    out = []
    for ch in range(2):
        n = r.standard_normal(N + 2048).astype(np.float32)
        low = lp(n, lo * 2.4, 2) * 1.4
        mid = bp(r.standard_normal(N + 2048).astype(np.float32), 180, hi, 2) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.13 * t + ch * 1.3) * np.sin(2 * np.pi * 0.071 * t + 0.4))
        high = bp(r.standard_normal(N + 2048).astype(np.float32), 1200, 5200, 2) * (0.35 + 0.65 * np.maximum(0, np.sin(2 * np.pi * 0.19 * t + ch * 0.8)) ** 2)
        y = low * 0.75 + mid * 0.6 + high * 0.32
        if whistle > 0:
            fw = 520 + 160 * np.sin(2 * np.pi * 0.11 * t + ch)
            y += whistle * bp(np.sin(2 * np.pi * np.cumsum(fw) / SR) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.3 * t)), 380, 1400) * 0.45
        out.append(y[1024: 1024 + N])
    st = np.stack(out) * env
    return st


# wind envelope through the whole film
wenv = ramps([(0, 0.22), (4.5, 0.24), (9.5, 0.22), (14.0, 0.2), (24.0, 0.24), (32.5, 0.26), (36.9, 0.30),
              (37.3, 1.0), (41.6, 0.95), (42.2, 0.72), (45.9, 0.62), (46.0, 0.22), (47.6, 0.2), (51.2, 0.18), (57.0, 0.15),
              (57.1, 0.2), (59.8, 0.2), (64.95, 0.22), (65.0, 0.75), (70.7, 0.68), (75.3, 0.62), (78.4, 0.6), (83.2, 0.55),
              (85.2, 0.5), (89.0, 0.36), (91.1, 0.26), (95.6, 0.2)])
add_st(0.0, wind_bed(wenv, seed=3, whistle=0.25), 0.34)

# ============================================================ CUES
# S1 dusk doves cooing (soft) + takeoff
for (tc, pan) in [(0.45, -0.4), (0.95, 0.3), (1.5, 0.1), (1.95, -0.2)]:
    m = int(0.34 * SR); t = tt(m)
    f = 310 + 40 * np.sin(np.pi * t / 0.34)
    y = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.5 + 0.5 * np.sin(np.pi * t / 0.34)) * (0.6 + 0.4 * np.sin(2 * np.pi * 26 * t))
    add(tc, fade(y, 0.04, 0.08), 0.09, pan)
s_flaps(2.15, 9, rate=12, amp=0.5, pan=-0.2, low=True, jitter=0.006)
# S2 landing flutter
s_flaps(2.95, 8, rate=10, amp=0.45, pan=0.0, low=True, jitter=0.008)
s_flaps(4.2, 5, rate=8, amp=0.3, pan=0.3, low=True, jitter=0.01)
# S3 poles grow at 6.4, 6.95, 7.45, 7.95, 8.4, 8.75 + claps
for i, tpop in enumerate([6.40, 6.95, 7.45, 7.95, 8.40, 8.75]):
    add(tpop, s_boing(230 + 38 * i, 0.42), 0.28, -0.5 + 0.2 * i)
    add(tpop + 0.02, s_pop(320 + 40 * i, 900 + 80 * i, 0.15), 0.32, -0.5 + 0.2 * i)
for tc in [7.25, 7.55, 7.9, 8.2, 8.55, 8.9, 9.2]:
    for k in range(3):
        add(tc + k * 0.09 + R.uniform(-0.01, 0.01), bp(s_crunch(1, 0.05), 900, 3600), 0.38, 0.35)
# S4 letters fly — paper flutter + flaps
for k in range(5):
    add(9.75 + k * 0.44, s_whoosh(0.5, 700, 2600, 900, 0.35), 0.14, -0.4 + 0.2 * k)
s_flaps(9.8, 22, rate=9, amp=0.35, pan=0.0, jitter=0.02)
# S5 whisper + pigeon steal
wh = bp(noise(int(1.9 * SR)), 2200, 6500, 2) * (0.25 + 0.75 * np.abs(np.sin(2 * np.pi * 3.4 * tt(int(1.9 * SR)))) ** 2)
add(12.15, fade(wh, 0.1, 0.2), 0.12, -0.15)
add(12.95, s_whoosh(0.42, 900, 3200, 1200, 0.5), 0.22, 0.2)
s_flaps(12.98, 5, rate=13, amp=0.45, pan=0.25, jitter=0.006)
# S6 Styopa hangs the bell: grow pop at 15.62, clank at 16.75
add(15.60, s_boing(300, 0.4), 0.25, 0.0)
add(15.62, s_pop(340, 980, 0.15), 0.3, 0.0)
add(16.70, s_ding(880.0, 0.7, 0.6), 0.28, 0.15)
add(16.72, s_clatter(0.18, 2, 720), 0.3, 0.15)
# S7 bell rings (17.85–18.62, 19.02–19.92) + takeoff + pecking
for (a, b) in [(17.85, 18.62), (19.02, 19.92)]:
    for k in range(6):
        tk = a + k * 0.115 + (0.0 if k else 0.0)
        if tk > b - 0.05:
            break
        add(tk, s_ding(1320.0 + 6 * (k % 2), 0.75, 0.9), 0.36 * (0.85 + 0.15 * R.random()), 0.18)
s_flaps(19.12, 13, rate=12, amp=0.55, pan=0.1, jitter=0.008)
for k in range(6):
    add(20.18 + k * 0.27 + 0.06, bp(s_crunch(1, 0.035), 1600, 5200), 0.42, 0.35)
# S8 offended grannies: huff + mitten shake
add_st(21.55, s_crowd(1.7, 0.55, seed=8), 0.26)
for k in range(4):
    add(21.6 + k * 0.42, s_whoosh(0.28, 300, 900, 400, 0.35), 0.12, -0.3 + 0.2 * k)
# S9 flag & sock grow
for tp, p in [(25.68, 0.1), (27.40, -0.1)]:
    add(tp, s_boing(260, 0.42), 0.26, p); add(tp + 0.02, s_pop(360, 1020, 0.16), 0.32, p)
# sock flapping in the wind (soft cloth flaps 27.9–32.8)
for k in range(30):
    add(27.9 + k * 0.165 + R.uniform(-0.02, 0.02), s_flap(0.16, low=True), 1.0, -0.15)
# S11 wings pop + flap
for tp, p in [(34.98, -0.1), (35.15, 0.1)]:
    add(tp, s_boing(300, 0.45), 0.3, p); add(tp + 0.02, s_pop(380, 1100, 0.16), 0.34, p)
s_flaps(35.55, 16, rate=8.6, amp=0.5, pan=0.0, jitter=0.01, low=True)
# S12 blizzard gust + snowy bury
add(36.96, s_whoosh(1.4, 300, 1800, 600, 1.1), 0.5, 0.0)
add(38.6, s_whoosh(2.2, 250, 900, 400, 0.8), 0.34, -0.15)
# S13 walls & roof grow: staggered booms/pops (18 walls)
n_w = 18
for i in range(n_w):
    tk = 41.72 + 0.10 + 2.25 * i / (n_w - 1)
    add(tk, s_pop(240 + 14 * i, 760 + 40 * i, 0.15), 0.26, -0.6 + 1.2 * (i / (n_w - 1)))
    add(tk + 0.01, s_boing(170 + 10 * i, 0.35), 0.2, -0.6 + 1.2 * (i / (n_w - 1)))
add(44.57, s_boing(150, 0.5), 0.36, 0.0); add(44.6, s_pop(200, 640, 0.2), 0.42, 0.0)
add(44.97, s_ding(988.0, 1.0, 0.8), 0.32, 0.0); add(44.99, s_pop(420, 1300, 0.18), 0.42, 0.0)
s_flaps(44.6, 8, rate=10, amp=0.3, pan=0.3, jitter=0.01)
# S14 cold interior: muffled howl + chatter
for t0 in np.arange(46.1, 47.5, 0.13):
    add(t0, lp(bp(noise(int(0.05 * SR)), 800, 2200), 1800) * np.hanning(int(0.05 * SR)), 0.16, R.uniform(-0.5, 0.5))
# S15 stove pop + ignition + fire crackle + banya hiss
add(48.12, s_boing(210, 0.45), 0.32, -0.35); add(48.14, s_pop(280, 820, 0.18), 0.38, -0.35)
add(49.40, s_whoosh(0.6, 400, 2400, 700, 0.8), 0.4, -0.3)
add(49.45, s_fire(1.9, 0.36), 0.5, -0.3)
add(50.1, s_whoosh(0.7, 1500, 4200, 2000, 0.3), 0.12, 0.0)
# S16 fan pop, spin & board fly + clatter
add(51.72, s_boing(280, 0.42), 0.3, 0.3); add(51.74, s_pop(360, 1080, 0.16), 0.34, 0.3)
add(51.45, s_fire(5.5, 0.16), 0.5, -0.3)
fan = s_fan(5.85, 0.42)
add(51.2 + 0.0, fan, 0.0)
# fan starts quiet then ramps at 52.75
nf = len(fan); tv = np.arange(nf, dtype=np.float32) / SR + 51.2
fgain = np.clip((tv - 51.85) / 0.9, 0, 1) * 0.42
add(0.0, np.zeros(1), 0)
i0 = int(51.2 * SR)
L[i0:i0 + nf] += fan[0:nf] * fgain
Rt[i0:i0 + nf] += np.roll(fan, 37)[0:nf] * fgain
add(55.0, s_whoosh(0.8, 500, 3000, 900, 1.0), 0.42, 0.2)
add(55.05, s_whoosh(0.5, 1200, 4500, 1500, 0.5), 0.24, -0.3)
add(55.98, s_clatter(0.22, 3, 420), 0.42, -0.25)
add(56.02, lp(s_pop(180, 420, 0.18), 1200), 0.42, -0.25)
# S17 all passengers shouting + fan
add_st(57.04, s_crowd(2.74, 1.0, loud=True, seed=17), 0.62)
add(57.04, s_fan(2.74, 0.18), 0.5, 0.3)
# S18 boards pop + highlight dings
for i, tp in enumerate([60.15, 61.48, 62.15]):
    p = [-0.45, 0.0, 0.45][i]
    add(tp, s_pop(300 + 40 * i, 900 + 120 * i, 0.16), 0.4, p); add(tp + 0.01, s_boing(240 + 30 * i, 0.4), 0.28, p)
for i, tp in enumerate([62.93, 63.66, 64.66]):
    p = [-0.45, 0.0, 0.45][i]
    add(tp, s_ding(1046.5 * (1.0 + 0.12 * i), 0.8, 0.8), 0.34, p)
add(59.8, s_fan(5.0, 0.12), 0.5, 0.3)
# S19 walking granny: snow footsteps + suitcase + flap takeoff
for k in range(30):
    tk = 65.05 + k * 0.114
    if tk > 68.35:
        break
    add(tk, s_crunch(1, 0.1), 0.48 if k % 2 == 0 else 0.36, -0.35 + 0.04 * k)
    if k % 2 == 0:
        add(tk + 0.02, bp(s_crunch(1, 0.05), 500, 1800), 0.22, -0.5)
s_flaps(68.35, 14, rate=13, amp=0.55, pan=0.25, jitter=0.01)
s_flaps(69.0, 10, rate=12, amp=0.3, pan=0.4, jitter=0.01)
# S20 motoblock: pops for parts + engine + bus bounce + cheers
for i in range(22):
    tk = 70.75 + 0.42 + i * 0.07
    add(tk, s_pop(260 + 25 * (i % 5), 780 + 90 * (i % 4), 0.13), 0.22, -0.3 + 0.6 * (i % 3) / 2)
    add(tk + 0.01, s_boing(200 + 18 * (i % 4), 0.3), 0.16, 0.0)
add(70.95, s_engine(4.1, 0.5), 0.42, -0.2)
add_st(73.6, s_crowd(1.65, 0.9, loud=True, seed=20), 0.36)
# S21 tower grows (metal clanks & ratchet) + horn blasts
for i in range(14):
    tk = 75.8 + i * 0.105
    add(tk, s_clatter(0.08, 2, 700 + 30 * (i % 4)), 0.2, -0.3 + 0.05 * i)
    add(tk + 0.02, s_boing(210 + 12 * i, 0.25), 0.14, -0.3)
for tp, p in [(77.18, -0.2), (77.40, -0.1)]:
    add(tp, s_pop(340, 1000, 0.16), 0.32, p); add(tp, s_boing(300, 0.35), 0.2, p)
add(77.5, s_horn(0.95, 1.0), 0.5, -0.15)
add(77.52, lp(s_horn(0.95, 0.5), 700), 0.3, 0.3)
# S22 duty-free pops, belt start & hum, luggage thumps
for i in range(20):
    tk = 78.43 + 0.12 + i * 0.052
    add(tk, s_pop(280 + 18 * (i % 5), 880 + 80 * (i % 4), 0.12), 0.22, -0.4 + 0.4 * (i % 3) / 2)
    add(tk, s_boing(190 + 14 * (i % 5), 0.3), 0.15, -0.3)
for i in range(17):
    tk = 78.43 + 1.82 + i * 0.062
    add(tk, s_pop(260 + 16 * (i % 4), 820 + 60 * (i % 3), 0.12), 0.22, 0.1 + 0.5 * (i / 16))
    add(tk, s_clatter(0.05, 1, 620), 0.16, 0.1 + 0.5 * (i / 16))
# belt conveyor hum from 81.4 to 83.27
nb = int(1.9 * SR); tb = tt(nb)
belt = (np.sin(2 * np.pi * 55 * tb) * 0.4 + bp(noise(nb), 120, 620, 2) * 0.5) * (0.75 + 0.25 * np.sin(2 * np.pi * 3.3 * tb))
add(81.37, fade(belt, 0.15, 0.25), 0.3, 0.2)
for k, tk in enumerate([81.55, 81.95, 82.35, 82.75]):
    add(tk, lp(s_pop(160, 420, 0.16), 900), 0.38, 0.1 + 0.15 * k)
add_st(79.0, s_crowd(4.1, 0.5, seed=22), 0.14)
# S23 sign flips: whoosh out, thunk, sparkle ding in
add(83.72, s_whoosh(0.45, 500, 2600, 800, 0.8), 0.32, 0.0)
add(83.74, s_clatter(0.35, 4, 540), 0.2, 0.0)
add(84.17, lp(s_pop(140, 380, 0.2), 900), 0.5, 0.0)
add(84.19, s_ding(1568.0, 1.0, 1.0), 0.34, 0.0)
add(84.22, s_ding(1046.5, 1.2, 0.8), 0.26, 0.0)
# S24 fireworks + crowd cheer + horn + flaps
add_st(85.35, s_crowd(4.6, 1.0, loud=True, seed=24), 0.42)
for i, tf in enumerate([85.50, 86.02, 86.55, 87.10, 87.65, 88.20, 88.75]):
    s_firework(tf, pan=-0.6 + 0.2 * i, seed=i, gain=0.42)
add(86.6, s_horn(0.8, 0.6), 0.22, -0.2)
for k in range(3):
    add(85.9 + k * 1.35, s_horn(0.6, 0.4), 0.14, -0.25)
# S25 cancel sign: thunk + sad descending bloop
add(92.02, s_pop(500, 220, 0.22, 0.4), 0.42, 0.0)
add(92.03, lp(s_pop(160, 200, 0.22), 700), 0.42, 0.0)
# S26 pigeons flying south, getting quieter
s_flaps(93.25, 22, rate=10, amp=0.42, pan=0.1, jitter=0.015)
s_flaps(94.1, 10, rate=9, amp=0.22, pan=0.25, jitter=0.02)

# ============================================================ OUTPUT
peak = max(np.abs(L).max(), np.abs(Rt).max())
print('raw sfx peak', round(float(peak), 3))
g = 0.82 / max(peak, 1e-6)
L = np.tanh(L * g * 1.15) / 1.15
Rt = np.tanh(Rt * g * 1.15) / 1.15
st = np.stack([L, Rt], axis=1)
wavfile.write(os.path.join(HERE, 'sfx_track.wav'), SR, (np.clip(st, -0.99, 0.99) * 32767).astype(np.int16))
print('sfx_track.wav written', st.shape, DUR)
