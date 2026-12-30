#!/usr/bin/env python3
"""The spoken sentences once more for the app, as Opus: about half as big as the mp3 files of the web page and just as clear.
Every sentence is a file of its own (WebM); they lie one after the other in <language>_<person>.webm, and index.json knows where each begins, as in game/assets/voice.
timing.json (when is which word spoken) goes by these places too, so it is written anew with them.
Needed when game/assets/voice changes: python3 android/voice/make.py      (needs ffmpeg with libopus)"""
import json, os, subprocess
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); FROM = os.path.join(HERE, '..', '..', 'game', 'assets', 'voice'); RATE = '28k'


def recordings(x, found):
    """All [first byte, bytes, seconds] in the index, wherever they stand."""
    if isinstance(x, list) and len(x) == 3 and all(isinstance(n, (int, float)) for n in x): found.append(x)
    elif isinstance(x, list): [recordings(y, found) for y in x]
    elif isinstance(x, dict): [recordings(y, found) for y in x.values()]
    return found


def opus(mp3):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'mp3', '-i', '-', '-map_metadata', '-1', '-fflags', '+bitexact', '-ac', '1', '-ar', '48000', '-c:a', 'libopus', '-b:a', RATE, '-application', 'voip', '-frame_duration', '60', '-f', 'webm', '-'], input=mp3, capture_output=True, check=True)
    return r.stdout


index = json.load(open(os.path.join(FROM, 'index.json'), encoding='utf8')); all_old = all_new = 0; TIMES = os.path.join(FROM, 'timing.json'); times = json.load(open(TIMES, encoding='utf8')) if os.path.exists(TIMES) else {}
for lang, people in index.items():
    for who, book in people.items():
        data = open(os.path.join(FROM, f'{lang}_{who}.mp3'), 'rb').read()
        while data[:3] == b'ID3': data = data[10 + (data[6] << 21 | data[7] << 14 | data[8] << 7 | data[9]):]
        found = recordings(book, []); places = sorted({(r[0], r[1]) for r in found})
        with ThreadPoolExecutor(4) as pool: parts = list(pool.map(lambda p: opus(data[p[0]:p[0] + p[1]]), places))
        at, new = 0, {}
        for p, b in zip(places, parts): new[p] = (at, len(b)); at += len(b)
        for r in found: r[0], r[1] = new[r[0], r[1]]
        if who in times.get(lang, {}): times[lang][who] = {str(new[p][0]): times[lang][who][str(p[0])] for p in places if str(p[0]) in times[lang][who]}
        open(os.path.join(HERE, f'{lang}_{who}.webm'), 'wb').write(b''.join(parts)); all_old += len(data); all_new += at
        print(f'{lang}_{who}: {len(places)} sentences, {len(data) / 1e6:.2f} -> {at / 1e6:.2f} MB', flush=True)
for name, book in (('index.json', index), ('timing.json', times)):
    if book: json.dump(book, open(os.path.join(HERE, name), 'w', encoding='utf8'), ensure_ascii=False, separators=(',', ':'))
print(f'{all_old / 1e6:.1f} -> {all_new / 1e6:.1f} MB')
