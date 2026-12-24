# asr.py en|es [test] : a listening test without ears. A small speech recogniser made on the spot learns the sounds of a language from the sentences that were in the game before (their texts are known)
# and then has to write down the new recordings. Words are compared as they sound ("to", "two"). It works on the files pack.mjs has written last.
# test: no new recordings needed, every eighth of the old ones is kept back and has to be written down, to see how good the recogniser is at all.
# What counts: every recording is recognised as its own text ("TAKEN FOR ..." is a wrong or badly spoken one), and the worst words, which are worth listening to. Writing down single words is only half right at best.
import json, re, sys, os, time, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lib import V, SR; import make, quality
from numba import njit
HOP, NF, NM = 128, 600, 28; PUNCT = ',.!?…:;—“”«»¡¿"()'
def mel():
    m = lambda f: 2595 * np.log10(1 + f / 700); e = 700 * (10 ** (np.linspace(m(70), m(10500), NM + 2) / 2595) - 1); f = np.arange(513) * SR / 1024
    return np.array([np.maximum(0, np.minimum((f - e[i]) / (e[i + 1] - e[i]), (e[i + 2] - f) / (e[i + 2] - e[i + 1]))) for i in range(NM)])
MEL = mel(); DCT = np.cos(np.pi / NM * (np.arange(NM) + .5)[None] * np.arange(13)[:, None]) * np.sqrt(2 / NM); WIN = np.hanning(NF)
def feats(x):
    x = np.append(x[0], x[1:] - .95 * x[:-1]); f = np.lib.stride_tricks.sliding_window_view(np.pad(x, NF // 2), NF)[::HOP] * WIN; p = np.abs(np.fft.rfft(f, 1024)) ** 2; c = np.log(p @ MEL.T + 1e-7) @ DCT.T
    d = lambda c: sum(k * (np.roll(c, -k, 0) - np.roll(c, k, 0)) for k in (1, 2, 3, 4)) / 60; e = 10 * np.log10(p.sum(1) + 1e-9); d1 = d(c); d1[:4] = d1[-4:] = 0; d2 = d(d1); d2[:4] = d2[-4:] = 0; return np.concatenate([c, d1 * 3, d2 * 6], 1), e - e.max()
def words(parts, L, lang):
    out = []      # [[sounds], pause after it]
    for q in parts:
        if not isinstance(q, str):
            if out: out[-1][1] = True
            continue
        for w in re.sub('([' + re.escape(PUNCT) + '])', r'\1 ', make.phon(quality.K, q, L, lang)).split():
            s = re.findall('.ː?', ''.join(c for c in w if c not in PUNCT + 'ˈˌ-\u0361')); stop = any(c in PUNCT for c in w)
            if s: out.append([s, stop])
            elif stop and out: out[-1][1] = True
    return out
@njit(cache=True)
def align(ll, sid, skip):
    T, N = ll.shape[0], len(sid); D = np.full(N, -1e18); bp = np.zeros((T, N), np.int8); D[0] = ll[0, sid[0]]
    if skip[0]: D[1] = ll[0, sid[1]]
    for t in range(1, T):
        for j in range(N - 1, -1, -1):
            b, k = D[j], 0
            if j > 0 and D[j - 1] > b: b, k = D[j - 1], 1
            if j > 1 and skip[j - 1] and D[j - 2] > b: b, k = D[j - 2], 2
            D[j] = b + ll[t, sid[j]]; bp[t, j] = k
    j = N - 1 if not skip[N - 1] or D[N - 1] >= D[N - 2] else N - 2; score = D[j]; path = np.zeros(T, np.int32)
    for t in range(T - 1, -1, -1):
        path[t] = j; j -= bp[t, j]
    return score / T, path
# every word may follow every other one
@njit(cache=True)
def listen(ll, sid, first, last, lm, sil):
    T, N, W = ll.shape[0], len(sid), len(first); D = np.full(N, -1e18); S = np.zeros(N, np.int32); E = np.full(T + 1, -1e18); E[0] = 0; ew = np.zeros(T + 1, np.int32); es = np.zeros(T + 1, np.int32)
    for t in range(T):
        for w in range(W):
            for j in range(last[w], first[w], -1):
                if D[j - 1] > D[j]: D[j] = D[j - 1]; S[j] = S[j - 1]
                D[j] += ll[t, sid[j]]
            j = first[w]; e = E[t] + lm[w]
            if e > D[j]: D[j] = e; S[j] = t
            D[j] += ll[t, sid[j]]
            if D[last[w]] > E[t + 1]: E[t + 1] = D[last[w]]; ew[t + 1] = w; es[t + 1] = S[last[w]]
    out = []; t = T
    while t > 0: out.append((ew[t], es[t], t)); t = es[t]
    return out[::-1]
class Model:
    def __init__(m, sets):
        n = {}; [n.__setitem__(p, n.get(p, 0) + 1) for u in sets for w, _ in u['words'] for p in w]; m.known = sorted(p for p, c in n.items() if c >= 5); m.id = {p: i for i, p in enumerate(m.known)}; m.S = 3 * len(m.known) + 1; m.sil = m.S - 1; m.lost = set()
    NEAR = {'r': 'ɹɾ', 'ɾ': 'dtr', 'β': 'bv', 'x': 'hk', 'e': 'ɛeɪ', 'o': 'ɔoʊəɒ', 'ɲ': 'n', 'ʎ': 'lj', 'ʝ': 'jʎ', 'ɚ': 'əɜ', 'ɣ': 'ɡg', 'ɡ': 'gɣ', 'ɛ': 'e', 'a': 'æɑa', 'æ': 'a', 'ɑ': 'ɒa', 'ɔ': 'ɒo', 'ʃ': 's', 'ʒ': 'ʃdʒ', 'ŋ': 'n', 'ɐ': 'əa', 'ᵻ': 'ɪ', 'ɜ': 'ə', 'i': 'ɪj', 'u': 'ʊw', 'ɪ': 'i', 'ʊ': 'u', 'θ': 'sf', 'ð': 'dv', 'v': 'fβ', 'z': 's', 'w': 'u', 'h': 'x', 'ɱ': 'mn', 'j': 'i'}
    def unit(m, p):
        if p in m.id: return m.id[p]
        for q in [p[0], p[0] + 'ː', *[z + e for z in m.NEAR.get(p[0], '') for e in ('', 'ː')]]:
            if q in m.id: m.lost.add(p + '>' + q); return m.id[q]
        m.lost.add(p + '>?'); return 0
    def chain(m, ws):
        sid, skip, own = [m.sil], [1], [-1]
        for i, (w, stop) in enumerate(ws):
            for p in w: u = m.unit(p); sid += [3 * u, 3 * u + 1, 3 * u + 2]; skip += [0] * 3; own += [i] * 3
            sid.append(m.sil); skip.append(1); own.append(-1)
        return np.array(sid), np.array(skip), np.array(own)
    def first(m, sets):      # sounds of equal length between the pauses
        A = []
        for u in sets:
            e = u['e'] < -33; T = len(e); q = np.array([i for i in range(T) if not e[i]]); ws = u['words']; n = np.cumsum([len(w) for w, _ in ws]); a = np.full(T, m.sil); runs = []; i = 0
            while i < T:
                j = i
                while j < T and e[j]: j += 1
                if j - i > 22 and i > 20 and j < T - 5: runs.append((np.searchsorted(q, i), i, j))
                i = max(j, i + 1)
            marks = [(0, 0)]; stops = [int(n[k]) for k in range(len(ws) - 1) if ws[k][1]]
            for r, i, j in runs:
                c = [s for s in stops if s > marks[-1][1]]
                if c: s = min(c, key=lambda s: abs(s / n[-1] - r / len(q)));  marks.append((int(r), s)) if abs(s / n[-1] - r / len(q)) < .12 and r > marks[-1][0] else None
            marks.append((len(q), int(n[-1]))); ph = [m.unit(p) for w, _ in ws for p in w]
            for (r0, n0), (r1, n1) in zip(marks, marks[1:]):
                k = np.minimum(((np.arange(r1 - r0) + .5) / max(1, r1 - r0) * (n1 - n0) * 3).astype(int), (n1 - n0) * 3 - 1); a[q[r0:r1]] = [3 * ph[n0 + z // 3] + z % 3 for z in k]
            A.append(a)
        return A
    def learn(m, sets, turns=26):
        X = np.concatenate([u['x'] for u in sets]); A = np.concatenate(m.first(sets)); D = X.shape[1]; floor = X.var(0) * .06; m.M = 1; m.mu = np.zeros((m.S, 1, D)); m.va = np.ones((m.S, 1, D)); m.w = np.ones((m.S, 1)); R = np.ones((len(X), 1)); cut = np.cumsum([0] + [len(u['x']) for u in sets]); last = 0
        for it in range(turns):
            for s in range(m.S):
                i = np.nonzero(A == s)[0]
                if len(i) < 4: 
                    if it == 0: m.mu[s] = X.mean(0); m.va[s] = X.var(0)
                    continue
                r = R[i]; c = r.sum(0) + 1e-6; mu = r.T @ X[i] / c[:, None]; va = r.T @ X[i] ** 2 / c[:, None] - mu ** 2; m.mu[s] = np.where(c[:, None] > 8, mu, m.mu[s]) if it else mu; m.va[s] = np.maximum(np.where(c[:, None] > 8, va, m.va[s]) if it else va, floor); m.w[s] = (c + 1) / (c + 1).sum()
            if it in (9, 15): d = np.sqrt(m.va) * .3; m.mu = np.concatenate([m.mu - d, m.mu + d], 1); m.va = np.concatenate([m.va, m.va], 1); m.w = np.concatenate([m.w, m.w], 1) / 2; m.M *= 2
            tot = 0; A = []; RR = []
            for u in sets: ll, r = m.like(u['x'], True); sid, skip, own = m.chain(u['words']); sc, p = align(ll, sid, skip); tot += sc * len(p); a = sid[p]; A.append(a); RR.append(r[np.arange(len(a)), a])
            A = np.concatenate(A); R = np.concatenate(RR)
        m.fit = tot / len(X); return m
    def like(m, x, parts=False):
        iv = 1 / m.va; g = -.5 * (np.log(m.va).sum(2) + (m.mu ** 2 * iv).sum(2) + x.shape[1] * np.log(2 * np.pi)) + np.log(m.w); f = lambda a: a.reshape(m.S * m.M, -1); l = (g.reshape(-1) + x @ f(m.mu * iv).T - .5 * x ** 2 @ f(iv).T).reshape(len(x), m.S, m.M); k = l.max(2); r = np.exp(l - k[..., None]); s = r.sum(2)
        return (k + np.log(s), r / s[..., None]) if parts else k + np.log(s)
def diff(a, b):      # which words differ
    n, k = len(a), len(b); D = np.zeros((n + 1, k + 1), int); D[:, 0] = range(n + 1); D[0] = range(k + 1)
    for i in range(n):
        for j in range(k): D[i + 1, j + 1] = min(D[i, j] + (a[i] != b[j]), D[i, j + 1] + 1, D[i + 1, j] + 1)
    i, j, out = n, k, []
    while i or j:
        if i and j and D[i, j] == D[i - 1, j - 1] + (a[i - 1] != b[j - 1]):
            if a[i - 1] != b[j - 1]: out.append((a[i - 1], b[j - 1]))
            i -= 1; j -= 1
        elif i and D[i, j] == D[i - 1, j] + 1: out.append((a[i - 1], '-')); i -= 1
        else: out.append(('-', b[j - 1])); j -= 1
    return D[n, k], out[::-1]
if __name__ == '__main__':
    L = sys.argv[1]; t0 = time.time(); teach, test = [], []
    for p in json.load(open(V + '/tmp/pieces.json'))['pieces']:
        if p['L'] == L: (test if p['new'] else teach).append({'w': p['w'], 'key': p['key'] + ('' if p['i'] == 0 else '~%d' % p['i']), 'say': p['say'], 'snd': quality.cut(L, p['w'], p['at'])[0]})
    teach = [u for u in teach if 'race' not in u['key']]
    if 'test' in sys.argv: test = teach[::8]; teach = [u for i, u in enumerate(teach) if i % 8]
    if not test: print('no new recordings in', L); sys.exit()
    for u in teach + test: u['x'], u['e'] = feats(u['snd']); u['words'] = words(u['say'], L, make.CAST[L + '_' + u['w']][3])
    for w in {u['w'] for u in teach}:      # every voice is measured against itself
        X = np.concatenate([u['x'][u['e'] > -33] for u in teach if u['w'] == w]); a, s = X.mean(0), X.std(0)
        for u in teach + test:
            if u['w'] == w: u['x'] = (u['x'] - a) / s
    m = Model(teach).learn(teach); print(L, 'learned from', len(teach), 'recordings,', round(sum(len(u['snd']) for u in teach) / SR / 60, 1), 'min,', len(m.known), 'sounds, fit %.1f,' % m.fit, round(time.time() - t0), 's')
    voc = {}
    for u in teach + test:
        for w, _ in u['words']: voc[tuple(w)] = voc.get(tuple(w), 0) + 1
    V_ = list(voc); sid, first, last = [], [], []
    for w in V_:
        first.append(len(sid))
        for p in w: k = m.unit(p); sid += [3 * k, 3 * k + 1, 3 * k + 2]
        last.append(len(sid) - 1)
    first.append(len(sid)); sid.append(m.sil); last.append(len(sid) - 1); n = sum(voc.values()); lm = np.array([2.5 * np.log((voc[w] + 1) / n) - 9 for w in V_] + [-4.]); sid, first, last = map(np.array, (sid, first, last)); every = test + teach; chains = [m.chain(u['words']) for u in every]; bad = tot = right = 0; rows = []
    for i, u in enumerate(test):
        ll = m.like(u['x']); o = [''.join(V_[w]) for w, a, b in listen(ll, sid, first, last, lm, m.sil) if w < len(V_)]; want = [''.join(w) for w, _ in u['words']]; d, wh = diff(want, o); bad += d; tot += len(want)
        s = [align(ll, *c[:2])[0] if 3 * len(c[0]) // 4 < len(ll) else -1e9 for c in chains]; own = s[i]; same = [k for k in range(len(every)) if [w for w, _ in every[k]['words']] == [w for w, _ in u['words']]]; k = int(np.argmax(s)); hit = k in same; right += hit; rows.append((d / max(1, len(want)), u['w'], u['key'], len(want), d, wh, hit, every[k]['key']))
    # how well every word fits its sounds, compared with the best sounds at that moment: the worst ones are worth a look
    G = {}
    for u, (sid_, skip_, own_) in zip(test, chains):
        ll = m.like(u['x']); sc, p = align(ll, sid_, skip_); g = ll[np.arange(len(p)), sid_[p]] - ll.max(1)
        for i, (w, _) in enumerate(u['words']):
            q = own_[p] == i
            if q.any(): G.setdefault(''.join(w), []).append((float(g[q].mean()), int(q.sum()), u['w'] + ' ' + u['key']))
    v = sorted((np.mean([g for g, _, _ in x]), w, len(x), x[0][2]) for w, x in G.items() if len(w) > 2); print('worst words:', '; '.join(f'{w} {g:.0f} ({n}x, {k})' for g, w, n, k in v[:24])); print('middle word %.1f' % np.median([x[0] for x in v]))
    print('missing sounds taken from', ' '.join(sorted(m.lost))); print(f"{L}: {right} of {len(test)} recordings recognised as their own text among {len(every)} texts; words written down right: {100 * (1 - bad / tot):.1f} % of {tot} (vocabulary {len(V_)})", round(time.time() - t0), 's')
    for r in sorted(rows, key=lambda r: -r[0])[:14]: print(f"  {r[1]} {r[2]}: {r[4]} of {r[3]} words", '' if r[6] else 'TAKEN FOR ' + r[7], ' '.join(f"{a}>{b}" for a, b in r[5][:9]))
