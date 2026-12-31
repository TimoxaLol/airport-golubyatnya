#!/usr/bin/env python3
"""Voice (boosted, front) + SFX track → mix.m4a (no music)."""
import os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
VOICE = os.path.join(HERE, 'voice_src.wav')
SFX = os.path.join(HERE, 'sfx_track.wav')
RAW = os.path.join(HERE, 'mix_raw.wav')
OUT = os.path.join(HERE, 'mix.m4a')


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        print(p.stderr[-2000:]); sys.exit(1)
    return p.stderr


def measure(path):
    err = run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-af', 'ebur128=peak=true', '-f', 'null', '-'])
    tail = err[err.rfind('Summary:'):]
    I = float(re.search(r'I:\s*(-?[\d.]+) LUFS', tail).group(1))
    peak = float(re.search(r'Peak:\s*(-?[\d.]+) dBFS', tail).group(1))
    return I, peak


# 1) voice: boost clarity + compress + normalise to -14 LUFS, 48k stereo
run(['ffmpeg', '-y', '-v', 'error', '-i', VOICE, '-af',
     'aresample=48000,highpass=f=85,equalizer=f=220:t=q:w=1.0:g=1.8,equalizer=f=3100:t=q:w=1.1:g=2.6,'
     'acompressor=threshold=-20dB:ratio=3.2:attack=6:release=140:makeup=2,'
     'loudnorm=I=-14:TP=-1.0:LRA=6,aresample=48000',
     '-ac', '2', '-ar', '48000', os.path.join(HERE, 'voice_loud.wav')])

# 2) mix: voice on top, sfx under (voice 1.0, sfx gain 0.62)
err = run(['ffmpeg', '-y', '-v', 'error', '-i', os.path.join(HERE, 'voice_loud.wav'), '-i', SFX, '-filter_complex',
           '[1:a]volume=0.62[s];[0:a][s]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.89:level=false[m]',
           '-map', '[m]', '-ac', '2', '-ar', '48000', '-c:a', 'pcm_s16le', RAW])
I, peak = measure(RAW)
gain = -13.4 - I
run(['ffmpeg', '-y', '-v', 'error', '-i', RAW, '-af', f'volume={gain:.2f}dB,alimiter=limit=0.9:level=false',
     '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-movflags', '+faststart', OUT])
I2, peak2 = measure(OUT)
print(f'raw I={I:.2f} LUFS peak={peak:.2f}; gain {gain:+.2f} dB → mix I={I2:.2f} LUFS peak={peak2:.2f} dBFS')
