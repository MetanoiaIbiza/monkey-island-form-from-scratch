# timing.py [seconds] [filter] [--again] : when is which word spoken, and what does the mouth do meanwhile? Writes timing.json for the recordings that index.json lists.
#   seconds   stop after about this time; call it again and it goes on. timing.json is only written when every recording has been listened to
#   filter    only recordings whose name fits this pattern, for example  es_pepa  or  en_tomeu_D.t1r
#   --again   listen to them once more. Without it only recordings that have no times yet are listened to: new lines, and lines whose number of words has changed
#   --part    write timing.json although some recordings are missing; their texts then appear at an even pace
#   --check   listens to nothing, but compares the finished timing.json with the loudness of the recordings: words have to begin where the voice begins behind a pause, and silence has to fall on a closed mouth
# The files are looked for in $VOICE (default: the game), timing.json goes into $OUT (default: the same folder).
# How: every line is spoken again with the same settings, and this time the model also tells how long every single sound is (timed() in lib.py). If that gives the recording once more, these times are exact.
# The recordings of the earlier scripts sound a little different: there the times are carried over by laying the two sounds on each other (warp).
# What comes out, for every recording under the number of its first byte:   w  start of every word on the screen, in hundredths of a second     m  the mouth, one letter every 40 ms
#   . closed   m lips pressed   f teeth on the lip   a wide open   e half open   i wide and narrow   o round and open   u round and narrow;  a capital letter is a stressed vowel.
#   A letter says how the mouth looks at that moment (number of the letter x 40 ms); between two of them the game blends
#   n  only for texts with typed names: which of the words are the name of the dog and of the player. A name of two words takes two places on the screen
import sys, os, re, json, time, hashlib, subprocess, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from scipy import signal; from numba import njit
from lib import V, SR, timed; import make; from kokoro_onnx.tokenizer import Tokenizer
class K: tokenizer = Tokenizer()
GAME = os.environ.get('GAME', '/tmp/vedra/game'); VOICE = os.environ.get('VOICE', GAME + '/assets/voice').rstrip('/') + '/'; OUT = os.environ.get('OUT', VOICE).rstrip('/') + '/'; KEEP = V + '/tmp/times'
STEP = .04      # seconds between two letters of the mouth
# The sound runs a little ahead of the lengths that the model tells, by so many seconds. Measured with all recordings of a person: with this shift the sounds explain best how loud the voice is at every moment
LEAD = {'en_tomeu': .047, 'en_pepa': .047, 'en_bruno': .043, 'en_keeper': .048, 'es_tomeu': .06, 'es_pepa': .054, 'es_bruno': .056, 'es_keeper': .07}

# ---- the recordings ----
files = {}
def cut(L, w, at):      # one recording out of the game's file, 24 kHz mono
    if (L, w) not in files:
        b = open(f'{VOICE}{L}_{w}.mp3', 'rb').read()
        while b[:3] == b'ID3': b = b[10 + ((b[6] & 127) << 21 | (b[7] & 127) << 14 | (b[8] & 127) << 7 | b[9] & 127):]      # a label in front does not count
        files[L, w] = b
    b = files[L, w][at[0]:at[0] + at[1]]; r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'mp3', '-i', '-', '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'], input=b, capture_output=True, check=True); return np.frombuffer(r.stdout, np.float32).copy(), hashlib.md5(b).hexdigest()
def loud(a, win=.01):      # loudness every 5 ms, in dB below the loudest moment
    n = int(win * SR); h = n // 2; c = np.cumsum(np.concatenate([[0], np.pad(a.astype(np.float64) ** 2, (h, n))])); i = np.arange(0, len(a), h); e = 10 * np.log10((c[i + n] - c[i]) / n + 1e-10); return e - e.max()
def fit(a, y):      # do two sounds lie on each other? How alike they are (1 = the same) and by how many samples they are shifted
    m = max(len(a), len(y)) + 8000; A, Y = np.zeros(m), np.zeros(m); A[4000:4000 + len(a)] = a; Y[4000:4000 + len(y)] = y; c = signal.correlate(A, Y, mode='same', method='fft')[m // 2 - 3000:m // 2 + 3001]
    return float(c.max() / np.sqrt((A ** 2).sum() * (Y ** 2).sum())), int(np.argmax(c)) - 3000

# ---- laying one sound on another one that says the same ----
HOP, NM = 120, 30; mel = lambda f: 2595 * np.log10(1 + f / 700); edge = 700 * (10 ** (np.linspace(mel(80), mel(9000), NM + 2) / 2595) - 1); freq = np.arange(513) * SR / 1024
MEL = np.array([np.maximum(0, np.minimum((freq - edge[i]) / (edge[i + 1] - edge[i]), (edge[i + 2] - freq) / (edge[i + 2] - edge[i + 1]))) for i in range(NM)]); DCT = np.cos(np.pi / NM * (np.arange(NM) + .5)[None] * np.arange(13)[:, None]) * np.sqrt(2 / NM)
def feats(x):      # what the sound is like every 5 ms: spectrum and how it changes
    p = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(np.pad(np.append(x[0], x[1:] - .95 * x[:-1]), 300), 600)[::HOP] * np.hanning(600), 1024)) ** 2; e = 10 * np.log10(p.sum(1) + 1e-9); c = np.log(p @ MEL.T + 1e-7) @ DCT.T; q = e > e.max() - 38; c = (c - c[q].mean(0)) / c[q].std(0)
    d = np.zeros_like(c); d[4:-4] = sum(k * (c[4 + k:len(c) - 4 + k] - c[4 - k:-4 - k]) for k in (1, 2, 3, 4)) / 60 * 3; return np.concatenate([c, d], 1)
@njit(cache=True)
def path(A, B, band, stay):
    n, m = len(A), len(B); D = np.full((n, m), 1e18); P = np.zeros((n, m), np.int8)
    for i in range(n):
        c = int(i * m / n)
        for j in range(max(0, c - band), min(m, c + band + 1)):
            d = 0.
            for k in range(A.shape[1]): d += (A[i, k] - B[j, k]) ** 2
            d = np.sqrt(d); b, p = (0., 0) if i == 0 and j == 0 else (1e18, 0)
            if i and j and D[i - 1, j - 1] < b: b, p = D[i - 1, j - 1], 0
            if i and D[i - 1, j] + stay < b: b, p = D[i - 1, j] + stay, 1
            if j and D[i, j - 1] + stay < b: b, p = D[i, j - 1] + stay, 2
            D[i, j] = b + d; P[i, j] = p
    i, j = n - 1, m - 1; out = [(i, j)]
    while i or j:
        p = P[i, j]
        if p != 2: i -= 1
        if p != 1: j -= 1
        out.append((i, j))
    return out[::-1], D[n - 1, m - 1] / (n + m)
def warp(y, a):      # gives a function: moment in y > the same moment in a
    f = [feats(y), feats(a)]; p, cost = path(f[0], f[1], int(max(60, .12 * len(f[1]))), 1.2); p = np.array(p); n = len(f[0]); t = np.array([p[p[:, 0] == i, 1].mean() for i in range(n)]); w = np.hanning(9); t = np.convolve(np.pad(t, 4, mode='reflect', reflect_type='odd'), w / w.sum(), 'valid'); t = np.maximum.accumulate(t)
    return (lambda s: float(np.interp(s * SR / HOP, np.arange(n), t) * HOP / SR)), float(cost)

# ---- which sound begins which word ----
each = lambda **g: {c: k for k, v in g.items() for c in v}; VOWEL = each(a='aæɑʌ', e='ɐeɛəɜɚ', i='iɪᵻ', o='oɔɒ', u='uʊ'); LIPS = each(m='mbpβ', f='fv', u='wɹʃʒ', i='szθðtdnlrɾjʝʎɲ')      # all others (k g h x ng) are made far back in the mouth and look like their neighbours
STOPS = ',.!?…:;—“”«»¡¿"()'
def letters(ph):      # [sound, place in ph, is it the first of a word]
    out, first = [], True
    for i, c in enumerate(ph):
        if c == ' ': first = True
        elif c not in 'ˈˌː\0' and c not in STOPS: out.append((c, i, first)); first = False      # \0: the silence the model puts around a text
    return out
alone = {}
def single(w, L, lang):      # a word spoken on its own
    if (w, lang) not in alone: alone[w, lang] = [c for c, _, _ in letters(make.phon(K, w, L, lang))] if re.search(r'\w', w) else []
    return alone[w, lang]
def begins(text, ph, L, lang):      # for every word of the text: the place in ph where it begins. Small words melt together ("for the" > fəðə), so both are laid on each other sound by sound
    H = [(c, i, j == 0) for i, w in enumerate(text.split()) for j, c in enumerate(single(w, L, lang))]; F = letters(ph); n, m = len(H), len(F); D = np.full((n + 1, m + 1), 1e9); B = np.zeros((n + 1, m + 1), int); D[0, 0] = 0; near = lambda a, b: 0 if a == b else .35 if (a in VOWEL) == (b in VOWEL) else 1
    for i in range(n + 1):
        for j in range(m + 1):
            d = D[i, j]
            if i < n and j < m:
                c = d + near(H[i][0], F[j][0]) + (-.5 if H[i][2] and F[j][2] else .4 if H[i][2] != F[j][2] else 0)
                if c < D[i + 1, j + 1]: D[i + 1, j + 1] = c; B[i + 1, j + 1] = 3
            if i < n and d + .7 < D[i + 1, j]: D[i + 1, j] = d + .7; B[i + 1, j] = 1
            if j < m and d + .7 < D[i, j + 1]: D[i, j + 1] = d + .7; B[i, j + 1] = 2
    i, j, hit = n, m, {}
    while i or j:
        b = B[i, j]
        if b == 3: i -= 1; j -= 1; hit[H[i][1]] = j
        elif b == 1: i -= 1
        else: j -= 1
    out = [None] * len(text.split())
    for w, j in hit.items():
        k = F[j][1]
        while k and ph[k - 1] in 'ˈˌ': k -= 1
        out[w] = k
    return out

# ---- the words on the screen ----
shown = lambda s: re.sub(r'<[^>]+>', '', re.sub(r'<br\s*/?>', ' ', s)).split()      # has to be the same as words() in game/voice.js
bare = lambda w: re.sub(r'[^\w{}]+', '', w.replace('’', '')).lower()
def pair(x, i):      # for every word on the screen the word that is spoken there: (part, number), or None
    say = [(p, n, bare(w)) for p, q in enumerate(x['say'][i]) if isinstance(q, str) for n, w in enumerate(q.split())]; say = [s for s in say if s[2]]
    if x.get('part'): return {'n': [(0, 0), (0, 1)], 'd': [(0, 2)], 'm': [(0, n) for n in range(len(x['say'][0][0].split()))]}[x['part'][0]]      # the race: "Time: 47.3" "s." "Silver medal!"
    W = shown(x['tpl']); quoted, inside, only = [], False, x.get('quoted')
    for w in W:
        if re.search('[“«]', w): inside = True
        quoted.append(inside)
        if re.search('[”»]', w): inside = False
    talk = lambda n: bare(W[n]) and '{you}' not in W[n] and (quoted[n] or not only); n, m = len(W), len(say); D = np.full((n + 1, m + 1), 1e9); B = np.zeros((n + 1, m + 1), int); D[0, 0] = 0
    def cost(a, b):
        w = bare(W[a]); return 9 if not talk(a) else 0 if w == say[b][2] or '{dog}' in w and say[b][2] in ('happy', 'your', 'tu', 'happys') else 2
    for a in range(n + 1):
        for b in range(m + 1):
            for da, db, c in ((1, 1, None), (1, 0, 1 if a < n and talk(a) and '{dog}' not in W[a] else .01), (0, 1, .3 if b < m and say[b][2] in ('dog', 'perro') else 1)):
                if a + da > n or b + db > m: continue
                v = D[a, b] + (cost(a, b) if c is None else c)
                if v < D[a + da, b + db]: D[a + da, b + db] = v; B[a + da, b + db] = 1 + da + 2 * db
    out = [None] * n; a, b = n, m; x['odd'] = round(float(D[n, m]), 2)
    while a or b:
        k = B[a, b] - 1; a -= k & 1; b -= k >> 1
        if k == 3: out[a] = say[b][:2]
    return out

# ---- times ----
def runs(q, least):      # [first, behind the last] of every run of True that is at least so long
    e = np.flatnonzero(np.diff(np.concatenate([[0], q.astype(int), [0]]))); return [(a, b) for a, b in zip(e[::2], e[1::2]) if b - a >= least]
def wordtimes(x, i, marks, E, end):
    parts, j = {}, 0      # number of the part > its sounds
    for p, q in enumerate(x['say'][i]):
        if isinstance(q, str): e = marks.index(None, j); parts[p] = marks[j:e]; j = e + 1
    first = {}
    for p, M in parts.items(): first[p] = begins(x['say'][i][p], ''.join(m[0] or '\0' for m in M), x['L'], make.CAST[x['L'] + '_' + x['w']][3])
    quiet = runs(E < -36, 10); T = []; P = pair(x, i)
    for q in P:
        if q is None or first[q[0]][q[1]] is None: T.append(None); continue
        M = parts[q[0]]; k = first[q[0]][q[1]]; t = M[k][1]; z = k - 1
        while z > 0 and M[z][0] == ' ': z -= 1
        pause = z < 1 or M[z][0] in STOPS or M[z][0] == ''
        # behind a pause the word begins where the sound begins, and so does a word that starts with a burst. Not before the middle of the sound in front of it, and not (much) behind its own first sound: a p or t is silent at first. One beginning belongs to one word
        since = -1 if z < 1 else (M[z][1] + M[z][2]) / 2; until = next(m[2] for m in M[k:] if m[0] not in 'ˈˌ') + (.05 if pause else .01); was = T[-1] if T and T[-1] is not None else -1; near = [b * .005 for a, b in quiet if abs(b * .005 - t) < .13 and max(since, was + .02) < b * .005 <= until and (pause or b - a > 24 or M[k][0] in 'ptkbdɡ')]
        if near: t = min(near, key=lambda b: abs(b - t))
        if not any(v is not None for v in T) and q[0] == 0 and q[1] == 0: t = max(t, min(until - .02, float(np.argmax(E > -36)) * .005))      # the first word of all
        T.append(max(.01, t))
    # words nobody speaks: the player's name and the like get the time of the next word; what is told between two quotations runs through the pause
    last = max(m[2] for m in marks if m and m[0] and m[0] not in STOPS + ' '); last = min(last, end - .05); n = len(T); a = 0
    while a < n:
        if T[a] is not None: a += 1; continue
        b = a
        while b < n and T[b] is None: b += 1
        if b == n: t0 = max(last, (T[a - 1] if a else 0) + .02); T[a:b] = [t0] * (b - a)
        elif a == 0 or b - a == 1 and P[a - 1] is not None and P[a - 1][0] == P[b][0] and not re.fullmatch(r'\W+', shown(x['tpl'])[a]): T[a:b] = [T[b]] * (b - a)
        else:
            g = [s for s in quiet if s[1] * .005 <= T[b] + .02 and s[0] * .005 > T[a - 1]]; t0 = max(T[a - 1] + .02, g[-1][0] * .005 if g else T[b] - .02 * (b - a)); T[a:b] = [t0 + (T[b] - t0) * k / (b - a) for k in range(b - a)]
        a = b
    return [int(round(100 * t)) for t in np.maximum.accumulate(T)]

# ---- the mouth ----
def mouth(marks, E, end):
    S = []      # [start, end, letter, stressed, is it a vowel, word]
    word = 0; flag = None
    for m in marks:
        c, s, e = m or (None, 0, 0)
        if not c or c == ' ' or c in STOPS: word += 1; flag = None; continue
        if c in 'ˈˌ': flag = (s, c == 'ˈ'); continue
        if c == 'ː':
            if S: S[-1][1] = e
            continue
        if c in 'ʃʒ' and S and S[-1][6] in 'td' and S[-1][5] == word: S[-1][1:3] = [e, 'u']; S[-1][6] = c; continue      # ch and j are one sound
        v = c in VOWEL; S.append([flag[0] if flag else s, e, VOWEL[c] if v else LIPS.get(c, ''), bool(flag and flag[1] and v), v, word, c]); flag = None
    for k, x in enumerate(S):      # əʊ begins round
        if x[6] == 'ə' and k + 1 < len(S) and S[k + 1][6] == 'ʊ' and S[k + 1][5] == x[5]: x[2] = 'o'
    for k, x in enumerate(S):      # sounds without a shape of their own, and the lips that get ready for a round vowel
        if x[4] or x[2] in ('m', 'f', 'u'): continue
        nxt = next((y for y in S[k + 1:k + 4] if y[4] and y[5] == x[5]), None); prv = next((y for y in S[k - 1::-1][:3] if y[4] and y[5] == x[5]), None) if k else None; y = nxt or prv
        if x[2] == '': x[2] = (y[2] if y else 'e') if not (nxt and nxt[2] in 'ou') else 'u'
        elif nxt and nxt[2] in 'ou' and x[6] not in 'jʝʎɲ': x[2] = 'u'
    if not S: return '.' * int(np.ceil(end / STEP))
    # gaps: a short one between two words is shared, a real pause closes the mouth. Every pause belongs to the gap it covers most
    quiet = [(a * .005, b * .005) for a, b in runs(E < -36, 24)]; Q = [[0, S[0][0], '.', False, False, -1, '']]; gap = {}
    for q in quiet:
        if q[1] - q[0] > .15 and q[0] > .05 and q[1] < end - .03 and len(S) > 1: k = max(range(1, len(S)), key=lambda k: (max(0, min(q[1], S[k][0]) - max(q[0], S[k - 1][1])), -abs(S[k - 1][1] + S[k][0] - q[0] - q[1]))); gap.setdefault(k, []).append(q)
    voice = np.flatnonzero(E > -36) * .005; a = max(0, voice[0] - .03) if len(voice) else 0; over = voice[-1] + .02 if len(voice) else end      # the mouth opens with the voice and closes with it, also in the few hundredths of silence at both ends
    if S[0][1] - a > .03: Q[0][1] = S[0][0] = max(S[0][0], a)
    for k, x in enumerate(S):
        p = Q[-1]
        if k in gap: a, b = max(p[0] + .04, gap[k][0][0]), min(x[1] - .03, gap[k][-1][1]); b = max(a, b); p[1] = a; x[0] = b; Q.append([a, b, '.', False, False, -1, ''])
        elif k and x[0] > p[1]: p[1] = x[0] = (p[1] + x[0]) / 2
        Q.append(x)
    tail = [q for q in quiet if q[1] > end - .03]; Q[-1][1] = max(Q[-1][0] + .04, min(over, tail[-1][0] if tail else Q[-1][1])); Q.append([Q[-1][1], end + 1, '.', False, False, -1, ''])
    # what is shorter than 50 ms joins a neighbour; pressed lips and teeth on the lip are what one sees best, they stay
    while True:
        s = [k for k in range(1, len(Q) - 1) if Q[k][2] not in 'mf.' and Q[k][1] - Q[k][0] < .05]
        if not s: break
        k = min(s, key=lambda k: Q[k][1] - Q[k][0]); c = [n for n in (k - 1, k + 1) if Q[n][2] not in 'mf.'] or [n for n in (k - 1, k + 1) if Q[n][2] != '.'] or [k - 1]
        n = min(c, key=lambda n: (Q[n][2] != Q[k][2], Q[n][1] - Q[n][0])); weigh = lambda q: (q[1] - q[0]) * (3 if q[3] else {'a': 2.2, 'o': 2, 'e': 1.6}.get(q[2], 1.4) if q[4] else 9 if q[2] in 'mf' else 99 if q[2] == '.' else 1)      # of the two the one that shows more gives the shape
        a, b = min(n, k), max(n, k); top = Q[a] if weigh(Q[a]) >= weigh(Q[b]) else Q[b]; Q[a:b + 1] = [[Q[a][0], Q[b][1], *top[2:]]]
    n = int(np.ceil(end / STEP)); out = ['.'] * n; T = np.arange(n) * STEP
    for s, e, c, big, *_ in Q:
        for k in np.flatnonzero((T >= s - 1e-6) & (T < e - 1e-6)): out[k] = c.upper() if big and c in 'aeiou' else c
    for s, e, c, big, v, w, snd in Q:      # lips close one step before the sound does, and are never left out
        if c not in ('m', 'f') : continue
        k = [k for k in range(n) if s - (STEP if c == 'm' and snd != 'β' else 0) - 1e-6 <= T[k] < e - 1e-6] or [max(0, min(n - 1, int(round((s + e) / 2 / STEP))))]
        for k in k: out[k] = c
    return ''.join(out)

# ---- all together ----
def listen(x, i, k):      # the sounds of one recording with their times
    a, md5 = cut(x['L'], x['w'], x['have'][i]); job = x['L'] + '_' + x['w']; marks = []; y = make.speak(k(), job, x['say'][i], marks); r, at = fit(a, y); same = abs(len(a) - len(y)) < 60 and r > .97 and abs(at) < 60; return settle(job, a, y, marks, md5, r, at, same)
def settle(job, a, y, marks, md5, r, at, same):
    lead = LEAD.get(job, .05); cost = 0
    if same: to = lambda s: s + at / SR
    else: to, cost = warp(y, a)
    return {'md5': md5, 'lead': lead, 'same': same, 'alike': round(r, 4), 'cost': round(cost, 3), 'sec': round(len(a) / SR, 3), 'marks': [m and [m[0], round(to(max(0, m[1] - lead)), 4), round(to(max(0, m[2] - lead)), 4)] for m in marks]}
def lines(): return [(x, i, make.name(x, i)) for x in json.load(open(V + '/lines.json')) for i in range(len(x['say'])) if x['have'][i]]
def kept(x, i, name): return f"{KEEP}/{name}.{make.stamp(x['L'] + '_' + x['w'], x['say'][i])}.json"
def result(x, i, d, a):
    E = loud(a); end = len(a) / SR; r = {'w': wordtimes(x, i, d['marks'], E, end), 'm': mouth(d['marks'], E, end)}; W = shown(x.get('tpl', '')); n = {k: [j for j, w in enumerate(W) if '{' + k + '}' in w] for k in ('dog', 'you')}; n = {k: v for k, v in n.items() if v}
    return {**r, 'n': n} if n else r
def check(flt):      # the finished file against the loudness of the recordings
    book = json.load(open(OUT + 'timing.json')); late, bad, shut, open_, ends, rows, n = [], [], [], [], [], {}, 0
    for x, i, name in lines():
        e = book.get(x['L'], {}).get(x['w'], {}).get(str(x['have'][i][0]))
        if not e or not re.search(flt, name): continue
        E = loud(cut(x['L'], x['w'], x['have'][i])[0]); end = len(E) * .005; P = pair(x, i); w = [t / 100 for t, q in zip(e['w'], P) if q]; n += 1; row = rows.setdefault(x['L'] + '_' + x['w'], [])
        # where the voice begins again behind at least 0.16 s of silence, a word has to begin. (Inside a word there is no such silence.)
        for a, b in runs(E < -36, 32):
            while b + 10 < len(E) and (E[b:b + 10] < -40).any(): b += 1      # a click or a breath that falls silent again at once
            on = b * .005
            if on > end - .1 or not (E[b:b + 16] > -26).any(): continue      # only a breath
            d = min((t - on for t in w), key=abs); late.append(d); row.append(d)
            if abs(d) > .06: bad.append((round(abs(d), 3), name, f'the voice begins at {on:.2f}, the next word {d * 1000:+.0f} ms'))
            q = [e['m'][k] for k in range(len(e['m'])) if a * .005 + .06 < k * STEP < on - .06]; shut += [c in '.mf' for c in q]
        over = np.flatnonzero(E > -36)[-1] * .005; ends += [e['m'][k] == '.' for k in range(len(e['m'])) if over + .06 < k * STEP]
        # and the other way round: while the mouth stays shut the voice is silent
        for a, b in runs(np.array([c == '.' for c in e['m']]), 3): v = E[int(a * STEP * 200) + 6:int(b * STEP * 200) - 6]; open_ += list(v < -24)
    q = np.abs(late) * 1000; share = lambda x: f'{100 * np.mean(x):.1f} %' if len(x) else '- %'
    print(n, 'recordings,', len(late), 'beginnings behind a pause' + (': half of them within %.0f ms, 95 %% within %.0f ms, the worst %.0f ms, %d of them more than 60 ms' % (np.median(q), np.percentile(q, 95), q.max(), len(bad)) if len(late) else ''))
    if n: print(f'in the pauses the mouth is shut in {share(shut)} of the letters, behind the last word in {share(ends)}; where the mouth stays shut it is quiet {share(open_)} of the time')
    for k, r in rows.items():
        if r: print(f'  {k:10}  {len(r):3} beginnings, on average {1000 * np.mean(r):+5.0f} ms, spread {1000 * np.std(r):4.0f} ms')
    for b in sorted(bad, reverse=True)[:30]: print('  ', *b)
if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]; limit = float(a.pop(0)) if a and re.fullmatch(r'[\d.]+', a[0]) else 1e9; flt = a[0] if a else ''; again = '--again' in sys.argv; os.makedirs(KEEP, exist_ok=True); model = []; t0 = time.time(); n = 0
    if '--check' in sys.argv: check(flt); sys.exit()
    subprocess.run(['node', V + '/lines.mjs'], check=True, env={**os.environ, 'VOICE_FILES': VOICE}); J = lines(); book = json.load(open(OUT + 'timing.json')) if os.path.exists(OUT + 'timing.json') else {}
    def heard(j):      # what is known from an earlier run on this computer
        x, i, _ = j; f = kept(*j); d = json.load(open(f)) if os.path.exists(f) else None; return d if d and d['md5'] == cut(x['L'], x['w'], x['have'][i])[1] and d['lead'] == LEAD.get(x['L'] + '_' + x['w'], .05) else None
    def known(j):      # what stands in timing.json already (pack.mjs takes it along when it packs the files anew)
        x, i, _ = j; e = book.get(x['L'], {}).get(x['w'], {}).get(str(x['have'][i][0])); return e if e and len(e['w']) == len(pair(x, i)) and abs(len(e['m']) * STEP - x['have'][i][2]) < .06 else None
    if again: [os.remove(kept(*j)) for j in J if re.search(flt, j[2]) and os.path.exists(kept(*j))]
    todo = [j for j in J if re.search(flt, j[2]) and not heard(j) and (again or not known(j))]; print(len(J), 'recordings,', len(todo), 'of them have to be listened to', flush=True)
    def k():
        if not model: model.append(timed(4))
        return model[0]
    for j in todo:
        if time.time() - t0 > limit: print(n, 'of', len(todo), 'done, call again'); sys.exit()
        d = listen(j[0], j[1], k); json.dump(d, open(kept(*j), 'w'), ensure_ascii=False); n += 1
    out = {}; miss = []
    for j in J:
        x, i, name = j; d = heard(j); e = result(x, i, d, cut(x['L'], x['w'], x['have'][i])[0]) if d else known(j); out.setdefault(x['L'], {}).setdefault(x['w'], {})[str(x['have'][i][0])] = e
        if not e: miss.append(name)
    if miss and '--part' not in sys.argv: print(len(miss), 'recordings are still missing, nothing written:', ' '.join(miss[:12])); sys.exit(1)
    for L in out:
        for w in out[L]: out[L][w] = {o: e for o, e in out[L][w].items() if e}
    s = json.dumps(out, ensure_ascii=False, separators=(',', ':')); open(OUT + '.new_timing.json', 'w').write(s); os.replace(OUT + '.new_timing.json', OUT + 'timing.json'); print('timing.json:', len(s), 'bytes, written to', OUT)
