#!/usr/bin/env python3
"""Align the exact narration script to whisper word segments; snap each word to real speech runs."""
import json, re, sys, os

SCRIPT = """Дедовы голуби носят записки быстрее почты. <short pause> Только летают они до своей голубятни. <sigh>
Поэтому Стёпа развешивает голубятни на каждом столбе. Теперь письма летают по всей деревне. <short pause> <whispering> Даже те, что передавали по секрету. <chuckle>
Он вешает колокольчик: звенит — взлёт, <short pause> молчит — клюём. <chuckles>
Соседняя деревня обижается, что ей писем не достаётся. <tsk> На крыше появляется флаг и носок на палке — ветроуказатель. <snicker>
Письма летают, а людей — нет. <short pause> Стёпа приделывает к тачке крылья. <short pause> Чтобы возила. <chuckle>
Начинается метель, и пассажиров заметает прямо на взлёте. <gasp> Поэтому вокруг голубятни вырастают стены и крыша. <short pause> Получается терминал.
Внутри холодно. Стёпа ставит печку — жарко, как в бане. <phew> Он ставит вентилятор — теперь не жарко, <short pause> но всё табло сдувает в сугроб. <pff>
Все пассажиры кричат разом — ничего не понять. <groan> Поэтому у каждого рейса своё табло: <short pause> «Баня», <short pause> «Сельпо», <short pause> «Райцентр». <chuckles>
Пока идёшь до аэропорта пешком, рейс уже улетает. <sigh> Стёпа собирает из мотоблока автобус-трансфер.
Летать хочет уже весь район. <short pause> За домом вырастает вышка с рупором.
Добавляем дьюти-фри из сельпо, багажную ленту из бельевой верёвки и вывеску «Аэропорт». <cheer> Поздравляем: Стёпа построил аэропорт из дедовой голубятни! <laugh>
<long pause> <sigh> Только первый рейс отменили: <short pause> голуби улетели на юг. <long pause> До весны. <pff>"""

def load_runs(path='silences.txt', dur=95.65):
    sil = []
    for line in open(path):
        line = line.strip()
        if line.startswith('silence_start:'):
            cur = float(line.split(':')[1])
        elif line.startswith('silence_end:'):
            sil.append((cur, float(line.split(':')[1])))
    runs = []
    t = 0.0
    for a, b in sil:
        if a - t > 0.03:
            runs.append((t, a))
        t = b
    if dur - t > 0.05:
        runs.append((t, dur))
    return runs

def norm(s):
    s = s.lower().replace('ё', 'е').replace('й', 'и')
    return ''.join(c for c in s if c.isalpha() or c.isdigit())

def main():
    d = json.load(open('whisper_out.json'))
    RUNS = load_runs()
    chars, times = [], []
    for seg in d['transcription']:
        toks = seg.get('tokens') or []
        if not toks:
            t = seg['text'].strip()
            if not t or t.startswith('[_') or t.endswith('_]'):
                continue
            toks = [{'text': t, 'offsets': seg['offsets']}]
        for tok in toks:
            t = tok['text'].strip()
            if not t or t.startswith('[_') or t.endswith('_]'):
                continue
            a, b = tok['offsets']['from'] / 1000.0, tok['offsets']['to'] / 1000.0
            ct = norm(t)
            for i, ch in enumerate(ct):
                chars.append(ch)
                times.append(a + (b - a) * ((i + 0.5) / max(1, len(ct))))
    clean = re.sub(r'<[^>]+>', ' ', SCRIPT)
    words, cs = [], 0
    for m in re.finditer(r'[^\s]+', clean):
        if m.group() in ('—', '–'):
            continue
        n = norm(m.group())
        words.append((m.group(), cs, cs + len(n)))
        cs += len(n)
    T = ''.join(norm(w[0]) for w in words)
    N, M = len(T), len(chars)
    print('target chars', N, 'whisper chars', M, 'words', len(words))
    match, mismatch, gap = 2.0, -1.0, -1.2
    prev = [(-1e9, 0) for _ in range(M + 1)]
    prev[0] = (0.0, -1)
    back = []
    for i in range(1, N + 1):
        cur = [(-1e9, 0) for _ in range(M + 1)]
        row = [0] * (M + 1)
        cur[0] = (prev[0][0] + gap, -1)
        row[0] = 1
        tc = T[i - 1]
        for j in range(1, M + 1):
            best, src = prev[j][0] + gap, -1
            if cur[j - 1][0] + gap > best:
                best, src = cur[j - 1][0] + gap, -2
            s = prev[j - 1][0] + (match if tc == chars[j - 1] else mismatch)
            if s > best:
                best, src = s, j - 1
            cur[j] = (best, src)
            row[j] = 1 if src == -1 else (2 if src == -2 else 3)
        back.append(row)
        prev = cur
    i, j = N, M
    align = {}
    while i > 0 or j > 0:
        if i == 0: j -= 1; continue
        op = back[i - 1][j]
        if op == 3:
            align[i - 1] = j - 1; i -= 1; j -= 1
        elif op == 1: i -= 1
        else: j -= 1
    raw = []
    for wd, a, b in words:
        idx = [align[k] for k in range(a, b) if k in align]
        if idx:
            raw.append([wd, times[min(idx)], times[max(idx)] + 0.05])
        else:
            raw.append([wd, None, None])
    for k in range(len(raw)):
        if raw[k][1] is None:
            lo = next((raw[q][1] for q in range(k - 1, -1, -1) if raw[q][1] is not None), 0.0)
            raw[k][1] = raw[k][2] = lo + 0.05
    def best_run(s, e):
        best, bo = RUNS[0], -1
        for r in RUNS:
            o = min(e, r[1]) - max(s, r[0])
            if o > bo: bo, best = o, r
        return best
    out = []
    for k, (wd, s, e) in enumerate(raw):
        r0, r1 = best_run(s, e)
        s2 = max(r0, min(r1 - 0.04, s))
        e2 = max(s2 + 0.05, min(r1, e))
        out.append({'w': wd, 's': round(s2, 3), 'e': round(e2, 3)})
    for k in range(1, len(out)):
        if out[k]['s'] < out[k - 1]['e']:
            out[k]['s'] = round(out[k - 1]['e'], 3)
        if out[k]['e'] < out[k]['s'] + 0.04:
            out[k]['e'] = round(out[k]['s'] + 0.04, 3)
    json.dump(out, open('words_refined.json', 'w'), ensure_ascii=False, indent=0)
    print('nwords', len(out), 'span', out[0]['s'], out[-1]['e'])
    # print sentences
    k = 0
    for m in re.finditer(r'[^.!?]+[.!?]+', clean):
        toks = [x for x in re.finditer(r'[^\s]+', m.group()) if x.group() not in ('—', '–')]
        n = len(toks)
        if k + n <= len(out):
            print('S %6.2f - %6.2f (%4.1f) %s' % (out[k]['s'], out[k + n - 1]['e'], out[k + n - 1]['e'] - out[k]['s'], m.group().strip()[:70]))
        k += n
    print('--- all words ---')
    print(' '.join('%d:%s@%.2f' % (i, w['w'], w['s']) for i, w in enumerate(out)))

if __name__ == '__main__':
    main()
