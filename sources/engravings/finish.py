# finish.py <name>: from the strokes of an engraved plate to the files of the game
#   plate_<name>.webp 1400 x 1400 (< 130 KB), plate_<name>_m.webp 900 x 900 (< 60 KB): paper white, ink black. plate_<name>_t.webp 350 x 350 (< 12 KB): the moment at which each place gets its ink
#   plate_<name>_c.webp 700 x 700, black and white: where the outlines are. Outlines take the same moment, but the game lets them run about twice as fast, so they are always ahead of the shading
import sys, io, json
from engraver import *
OUT = os.environ.get('PLATE_OUT', os.path.join(HERE, 'out')); TS, CS = 350, int(os.environ.get('PLATE_CS', 700))
def store(a, path, limit):
    """lines keep crisp edges and stay small when they are stored without loss, but with few steps of grey. The narrower the grey step, the smaller the file: try until it fits"""
    for lo, hi in ((None, None), (.34, .66), (.36, .64), (.38, .62), (.40, .60), (.42, .58), (.44, .56)):
        q = np.where(a > hi, 1, np.where(a > lo, .5, 0)) if lo else np.round(a * 3) / 3; b = io.BytesIO(); Image.fromarray((255 - q * 255).round().astype(np.uint8)).convert('RGB').save(b, 'WEBP', lossless=True, quality=100, method=6)
        if b.tell() <= limit or lo == .44: open(path, 'wb').write(b.getvalue()); print(f'  {os.path.basename(path)}: {b.tell()} bytes, greys {(lo, hi) if lo else 4}' + ('  TOO BIG' if b.tell() > limit else '')); return q
def moments(d, order):
    """when every stroke is drawn, 0..1: the main thing first, in each thing the hand moves from the upper left to the lower right, first the main direction, then the crossed lines"""
    gr = d['groups']; names = [g for g in order if g in set(gr) | {q['g'] for q in d['free']}]; rest = [g for g in dict.fromkeys(gr + [q['g'] for q in d['free']]) if g not in names]; names += [g for g in rest if g != 'sky'] + (['sky'] if 'sky' in rest else []); gi = {g: i for i, g in enumerate(names)}; og = np.array([gi[g] for g in gr] + [gi.get('sky', len(names) - 1)]); K = len(names); amount = np.zeros(K); S = []
    def add(x, y, r, start, o, lay, src):
        st = start.astype(int); idx = np.nonzero(np.diff(st) > 1)[0]
        for l in idx: a, b = st[l], st[l + 1]; k = a + int(np.argmax(r[a:b])); g = int(og[int(o[k])]) if not isinstance(o, str) else gi[o]; L_ = float(np.hypot(np.diff(x[a:b]), np.diff(y[a:b])).sum()); e = b - 1; back = x[e] * .9 + y[e] * .55 < x[a] * .9 + y[a] * .55; e = e if back else a; S.append((src, l, g, lay, float(x[e]), float(y[e]), L_, back)); amount[g] += L_      # a hand begins at the upper left end
    for i, h in enumerate(d['hatch']): add(h['x'], h['y'], h['r'], h['start'], h['o'], h['layer'], ('h', i))
    c = d['contour']; add(c['x'], c['y'], c['r'], c['start'], c['o'], 0, ('c', 0))
    for i, q in enumerate(d['free']): add(q['x'], q['y'], q['r'], np.array([0, len(q['x'])]), q['g'], 0, ('f', i))
    w = np.sqrt(amount) + 1e-6; w = np.maximum(w, w.max() * .12) * (amount > 0); w[0] *= 1.6; c_ = np.concatenate([[0], np.cumsum(w)]) / max(w.sum(), 1e-6); lo = .10 + .84 * np.maximum(c_[:-1] - .04, 0); hi = np.minimum(np.maximum(.10 + .84 * (c_[1:] + .06), lo + .22), 1); lo = np.minimum(lo, hi - .16)      # windows of the things: the first one gets most time, and the hand comes back to everything, so they overlap a lot
    if os.environ.get('PLATE_TALK'): print('  windows', *[f'{n}:{a:.2f}-{b:.2f}' for n, a, b in zip(names, lo, hi)])
    A = np.array([(s[2], s[4], s[5]) for s in S]); box_ = {}; T = {}
    for g in range(K): m = A[:, 0] == g; q = A[m][:, 1] * .9 + A[m][:, 2] * .55 if m.any() else np.zeros(1); box_[g] = (np.percentile(q, 1), np.percentile(q, 99) + 1)
    for (src, l, g, lay, x, y, L_, back) in S:
        u = np.clip((x * .9 + y * .55 - box_[g][0]) / (box_[g][1] - box_[g][0]), 0, 1); u, dur = (u * .90, min(.16, .015 + L_ / W * .14)) if lay == 0 else (u * .72 + .13 * (lay - 1), min(.10, .010 + L_ / W * .09)); t0 = max(0, min(lo[g] + (hi[g] - lo[g]) * u, 1 - dur)); T[(src, l)] = (t0 + dur, -dur) if back else (t0, dur)
    return T, names
def timemap(d, order):
    n = W * RS; ts = n // TS; T, names = moments(d, order); tm = np.full(TS * TS, 9., np.float32); cov = np.zeros(n * n, np.uint8)
    def go(x, y, r, start, src):
        t = np.zeros(len(x), np.float32); s = arcs(x, y, start)[0] if len(x) else np.zeros(0)
        for l in range(len(start) - 1):
            a, b = start[l], start[l + 1]
            if (src, l) in T: t0, du = T[(src, l)]; t[a:b] = t0 + du * s[a:b] / max(s[b - 1], 1e-3)
            else: t[a:b] = 1
        L.strokes(n, n, len(start) - 1, ptr(i4(start)), ptr(f4(x * RS)), ptr(f4(y * RS)), ptr(f4(r * RS)), ptr(f4(t)), ptr(u1(np.ones(len(start) - 1))), ptr(cov), ts, ptr(tm))
    for i, h in enumerate(d['hatch']): go(h['x'], h['y'], h['r'], h['start'], ('h', i))
    c = d['contour']; go(c['x'], c['y'], c['r'], c['start'], ('c', 0))
    for i, q in enumerate(d['free']): go(q['x'], q['y'], q['r'], np.array([0, len(q['x'])]), ('f', i)) if not q['erase'] else None
    m = tm.reshape(TS, TS); has = m < 5; i = ND.distance_transform_edt(~has, return_distances=False, return_indices=True); f = m[tuple(i)]; w = has.astype(np.float32) * .9 + .1; s = ND.gaussian_filter(f * w, 1.1) / ND.gaussian_filter(w, 1.1); f = np.where(has, f * .55 + s * .45, ND.gaussian_filter(f, 2.)); return np.clip(f, 0, 1), names
def outlines(d, n):
    """where outlines and single drawn lines are. Things named in sc.last do not run ahead: they are a surprise for the end"""
    last = d['sc'].get('last', '').split(); k = np.clip(ink(None, dict(hatch=[], contour=d['contour'], free=[q for q in d['free'] if q['g'] not in last])) * 1.6, 0, 1); return np.asarray(Image.fromarray((k * 255).astype(np.uint8)).resize((n, n), Image.BOX)) > 56
def plate(name, d):
    """the engraving itself"""
    a = np.load(f'{WIP}/{name}_{W}.npy').astype(np.float32) / 255; a[[0, 1, -2, -1]] = 0; a[:, [0, 1, -2, -1]] = 0; print(name, W, 'ink', round(float(a.mean()), 3)); store(a, f'{OUT}/plate_{name}{"" if W == 1400 else "_m"}.webp', (130 if W == 1400 else 60) * 1000)
def clock(name, d):
    """what the drawing needs to grow: the moments and the outlines"""
    f, names = timemap(d, d['sc'].get('order', '').split()); print('  order:', ' '.join(names)); im = Image.fromarray((f * 255).round().astype(np.uint8)).convert('RGB')
    for q in range(98, 4, -3):
        b = io.BytesIO(); im.save(b, 'WEBP', quality=q, method=6)
        if b.tell() < 11800: break
    open(f'{OUT}/plate_{name}_t.webp', 'wb').write(b.getvalue()); p = f'{OUT}/plate_{name}_c.webp'; Image.fromarray(np.where(outlines(d, CS), 0, 255).astype(np.uint8)).convert('RGB').save(p, 'WEBP', lossless=True, quality=100, method=6); print(f'  moments {b.tell()} bytes, quality {q}; outlines {os.path.getsize(p)} bytes')
if __name__ == '__main__':      # finish.py <name> [plate|clock]: both, or only one of them
    name, what = sys.argv[1], sys.argv[2:] or ['plate', 'clock']; os.makedirs(OUT, exist_ok=True); d = pickle.load(open(f'{WIP}/{name}_{W}.pkl', 'rb'))
    if 'plate' in what: plate(name, d)
    if 'clock' in what and W == 1400: clock(name, d)
