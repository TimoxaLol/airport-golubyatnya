#!/usr/bin/env python3
"""Build captions.json (groups of 1..3 words, <=18 chars) from words_refined.json."""
import json, math, os, re
FPS = 60
MAX_WORDS = 3
MAX_CHARS = 18
HERE = os.path.dirname(os.path.abspath(__file__))
words = json.load(open(os.path.join(HERE, 'words_refined.json'), encoding='utf-8'))
END = re.compile(r'[.!?…:»]$')

caps, cur = [], []
def txt(ws): return ' '.join(w['w'] for w in ws)
for w in words:
    if cur:
        prev = cur[-1]['w']; first = w['w']
        brk = bool(re.search(r'[.!?…:]$', prev)) or first.startswith('«') or prev.endswith('»')
        if brk or len(cur) >= MAX_WORDS or len(txt(cur + [w])) > MAX_CHARS:
            caps.append(cur); cur = []
    cur.append(w)
    if len(cur) >= MAX_WORDS or len(txt(cur)) >= MAX_CHARS - 1 or END.search(w['w']):
        caps.append(cur); cur = []
if cur:
    caps.append(cur)

out = []
for c in caps:
    text = txt(c)
    # split into lines
    lines = [text]
    if len(text) > 11 and len(c) >= 2:
        # nearest split to middle
        best, bs = None, 1e9
        for k in range(1, len(c)):
            a = txt(c[:k]); b = txt(c[k:])
            if len(a) > 16 or len(b) > 16:
                continue
            sc = abs(len(a) - len(b))
            if sc < bs:
                bs = sc; best = (a, b)
        if best:
            lines = list(best)
    out.append({
        'text': text, 'lines': lines,
        's': round(c[0]['s'], 3), 'e': round(c[-1]['e'], 3),
        'words': [{'w': x['w'], 's': round(x['s'], 3), 'e': round(x['e'], 3)} for x in c],
    })
json.dump(out, open(os.path.join(HERE, 'captions.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
print('captions', len(out), 'max_len', max(len(c['text']) for c in out), 'max_words', max(len(c['words']) for c in out))
for c in out[:5]:
    print(c['s'], c['e'], c['lines'])
