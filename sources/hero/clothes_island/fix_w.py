# corrects the weights of shirt and T-shirt until no lower layer cuts through in any clip (needs tmp/clips.npz). overwrites fin_shirt / fin_tee and the pose files
from layers import *
t0 = time.time(); C = Ctx(); B = C.B; CL = Clips(); nF = len(CL.M); inv = lambda V, W: unlbs(V, W, C.M)
def load_p(n): d = dict(np.load(f'tmp/pose_{n}.npz')); return d
def posed(V, W): R = inv(V, W); return [skin(R, W, M) for M in CL.M]
def inner_bvh(parts):
    P = [posed(V, limit4(W)) for V, T, W in parts]; off = np.cumsum([0] + [len(p[0]) for p in parts]); T = np.concatenate([p[1] + k for p, k in zip(parts, off)]); V0 = np.concatenate([p[0] for p in parts]); return [bvh_of(np.concatenate([q[f] for q in P]), T) for f in range(nF)], bvh_of(V0, T), border(T, V0)
def sample_faces(T, sel):
    """triangles whose corners are all selected"""
    return T[sel[T].all(1)]
def graph_t(n, T): return graph(n, np.stack([T[:, 0], T[:, 1], T[:, 2], T[:, 2]], 1))
def report(name, V, T, W, bv, sel, sk=None):
    F = sample_faces(T, sel); P = posed(V, W); out = {}
    for f in range(nF):
        c = np.concatenate([P[f][sel], P[f][F].mean(1)]); d = signed(bv[f], c, skip=sk); bad = d < -.001; k = CL.clip[f]; o = out.setdefault(k, [0, 0.]); o[0] = max(o[0], int(bad.sum())); o[1] = min(o[1], float(np.nanmin(np.append(d, 0))))
    if "quiet" not in sys.argv: print(name, {str(k): (a, round(b * 1000, 1)) for k, (a, b) in out.items()}, 'samples', int(sel.sum()) + len(F))
UP = np.isin(CL.clip, ['idle', 'walk', 'run', 'throw'])
def correct(name, V, T, W, parts, sel, need=.003, grid=(0, .2, .4, .6, .8, 1.), rounds=2, sm=8, spread=2, upright=None, near=None):
    """upright: vertices (mask) that only have to be right in the upright clips. near: 0..1, how strongly the correction stays local"""
    # sel: vertices that may change. parts: layers below [(V sim pose, T, W)]
    bv, b0, sk = inner_bvh(parts); report(name + ' before', V, T, W, bv, sel, sk); n = len(V); G = graph_t(n, T); Vi = np.concatenate([p[0] for p in parts]); off = np.cumsum([0] + [len(p[0]) for p in parts]); Ti = np.concatenate([p[1] + k for p, k in zip(parts, off)]); Wi = np.concatenate([p[2] for p in parts]); X = W.copy(); X[sel] = near_w(Vi, Ti, Wi, V[sel])[0]; X = np.where(sel[:, None], smooth_w(X, G, 5, fix=~sel), W); F = sample_faces(T, sel); d0 = np.full(n, 9.); q = signed(b0, V[sel], skip=sk); d0[sel] = np.where(np.isnan(q), 9., q); fd = signed(b0, V[F].mean(1), skip=sk); np.minimum.at(d0, F.ravel(), np.repeat(np.where(np.isnan(fd), 9., fd), 3)); tgt = np.minimum(need, d0 - .0015); K = np.zeros(n); lo = np.zeros(n, bool) if upright is None else upright; loF = lo[F].any(1) if len(F) else np.zeros(0, bool)
    for r in range(rounds):
        best = np.full((len(grid), n), 9.)
        for gi, k in enumerate(grid):
            kk = np.maximum(K, k) * sel; Wk = limit4(W * (1 - kk[:, None]) + X * kk[:, None]); P = posed(V, Wk)
            for f in range(nF):
                off_ = not UP[f]; d = signed(bv[f], P[f][sel], skip=sk); d = np.where(off_ & lo[sel], np.nan, d); best[gi][sel] = np.fmin(best[gi][sel], d); d = signed(bv[f], P[f][F].mean(1), skip=sk); d = np.where(off_ & loF, np.nan, d); np.minimum.at(best[gi], F.ravel(), np.repeat(np.where(np.isnan(d), 9., d), 3))
        ok = best >= tgt; first = np.where(ok.any(0), ok.argmax(0), best.argmax(0)); kn = np.maximum(np.array(grid)[first] * sel, K); A = (G > 0).astype(float)
        def wide(k0, sp, it):
            for _ in range(sp): k0 = np.maximum(k0, .85 * np.asarray((A.multiply(k0[None])).max(1).todense()).ravel() * sel)
            q = k0.copy()
            for _ in range(it): q = .5 * q + .5 * (G @ q)
            return np.maximum(q, np.minimum(k0, q + .15)) * sel
        K = wide(kn, spread, sm)
        if near is not None: K = K * (1 - near) + wide(kn, 1, 4) * near
        print('  round', r, 'k mean', K[sel].mean().round(2), 'max', K.max().round(2), 'unsolved', int((~ok.any(0) & sel).sum()), round(time.time() - t0, 1))
    W2 = limit4(W * (1 - K[:, None]) + X * K[:, None]); W2 = limit4(np.where(sel[:, None], smooth_w(W2, G, 2, fix=~sel), W2)); report(name + ' after', V, T, W2, bv, sel, sk); return W2
def visible_arms():
    """arm skin that is not hidden by hide.json: below the sleeve"""
    al, lim = arm_along(C.M, B, C.posed); ok = B.isbody & (C.wa > .5) & (al > lim - .02) & (al < .42); return (C.posed, B.tri[ok[B.tri].all(1)], B.W)
def store(nm, d): RV, RN = unpose(C, d['V'], d['W'], d['TN'], d['T']); save_fin(nm, RV, d['T'], d['TU'], RN, d['W']); np.savez_compressed(f'tmp/pose_{nm}.npz', **d)
if __name__ == '__main__':
    tr, bo = np.load('tmp/fin_trousers.npz'), np.load('tmp/fin_boots.npz'); TR = (tr['V'], tr['T'], tr['W']); kt = len(np.load('tmp/kind_trousers.npz')['kind']); arm = [i for b, i in B.bi.items() if b.split('_')[0] in ARMB]; what = sys.argv[1]; d = load_p(what); d['W0'] = d.get('W0', d['W']); V, T, W = d['V'], d['T'], d['W0']; fm = front_mask(V) > .5      # W0: weights before the correction
    cloth = np.ones(len(V), bool); cloth[d['LI']] = False
    if what == 'shirt':          # body over the trousers, sleeves over the visible part of the arms
        nv = int(d['nv']); cloth[nv:] = False; To = T[:int(d['outer'])]; Tc = To[cloth[To].all(1)]; wa = W[:, arm].sum(1); body = cloth & (wa < .30); k = (front_mask(V) * body)[:, None]; W = limit4(W * (1 - k) + hang_w(B, V, 'shirt') * k); W = correct('shirt / trousers', V, Tc, W, [TR], body & (V[:, 2] < 1.12), upright=fm, near=front_mask(V), need=.008, rounds=3); W = np.where((wa > .45)[:, None], d['W'], W) if 'quick' in sys.argv else correct('sleeve / arm', V, Tc, W, [visible_arms()], cloth & (wa > .45), need=.006); W = limit4(relink(d, W))
        n = 21; c = V[nv:].reshape(-1, n, 3).mean(1); W[nv:] = np.repeat(near_w(V[:nv], To, W[:nv], c)[0], n, 0)        # buttons follow the cloth as rigid pieces
    else: Tc = T[cloth[T].all(1)]; n = len(d['wP']); W = W.copy(); W[:n] = tee_weights(C, load_p('shirt'), d); W = correct('tee / trousers', V, Tc, W, [TR], cloth & (V[:, 2] < 1.10), upright=fm, spread=0, sm=2); W = relink(d, W)      # the T-shirt already follows the corrected shirt
    d['W'] = limit4(W); store(what, d)
    if what == 'tee':            # check only
        used = np.unique(tr['T'][kt:]); mp = np.full(len(tr['V']), 0); mp[used] = np.arange(len(used)); belt = (tr['V'][used], mp[tr['T'][kt:]], tr['W'][used]); mid = cloth & (np.abs(V[:, 0]) < .062) & (V[:, 1] < 0) & (V[:, 2] < 1.10); bv, b0, sk = inner_bvh([belt]); report('tee / belt, middle', V, T, d['W'], bv, mid, None)
        kk = np.load('tmp/kind_tee.npz')['kind']; sh = load_p('shirt'); nv = int(sh['nv']); bv, b0, sk = inner_bvh([(V, np.concatenate([T[:len(kk)][kk == 0], T[len(kk):]]), d['W'])]); wa = sh['W'][:, arm].sum(1); report('shirt / tee', sh['V'], sh['T'][:int(sh['outer'])], sh['W'], bv, (np.arange(len(sh['V'])) < nv) & ~np.isin(np.arange(len(sh['V'])), sh['LI']) & (wa < .3) & (sh['V'][:, 1] < 0), sk)
    print('done', round(time.time() - t0, 1))
