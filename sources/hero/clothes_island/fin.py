# finishing helpers: folded hems, occlusion, texture space distances, un-posing, saving of finished parts
from lowpoly import *
from scipy.ndimage import gaussian_filter, distance_transform_edt, map_coordinates
from PIL import Image, ImageDraw
nrm = lambda a: a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12)
sstep = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
ARMB = ('upperarm', 'lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb')
class Ctx:
    def __init__(s):
        s.B = B = load(); s.M = sim_pose(B); s.posed = lbs(B.co, B.W, s.M); s.wa = B.W[:, [i for b, i in B.bi.items() if b.split('_')[0] in ARMB]].sum(1); s.wh = B.W[:, B.bi['head']] + B.W[:, B.bi['neck_01']]
def coarse(hi, name): return hi.I[name][::hi.r, ::hi.r]
class Low2(Low):
    """Low with explicit corner normals for the folded hems"""
    def __init__(s, hi):
        super().__init__(hi); s.QN = np.full((len(s.Q), 4, 3), np.nan); s.V = s.V.copy()
    def fold(s, edge, inner, t=.0025, w=.5, uvout=.002, lift=.0004, closed=False):
        """edge face and turned-in inner side. edge/inner: coarse node ids along the opening and one cell inside"""
        hi = s.hi; e = s.id[hi.vid[edge]]; i = s.id[hi.vid[inner]]; n0 = len(s.V); N = s.N; k = len(e); out = nrm(s.V[e] - s.V[i]); out = nrm(out - (out * N[e]).sum(1, keepdims=True) * N[e]); Pi = s.V[e] + (s.V[i] - s.V[e]) * w; Nm = nrm(N[e] * (1 - w) + N[i] * w)
        A = s.V[e] - N[e] * t - out * .0004; Bv = Pi - Nm * lift; s.V = np.concatenate([s.V, A, Bv]); s.src = np.concatenate([s.src, s.src[e], s.src[i]]); s.N = np.concatenate([s.N, -N[e], -Nm]); s.lnk = getattr(s, 'lnk', []) + [(n0 + np.arange(k), e, e, 0.), (n0 + k + np.arange(k), e, i, w)]
        a = n0 + np.arange(k); b = a + k; ue, ui = hi.uvn[edge], hi.uvn[inner]; d = nrm(ue - ui); uo = ue + d * uvout; uin = ue + (ui - ue) * w; j = np.arange(k if closed else k - 1); q = (j + 1) % k; pc = np.searchsorted(np.cumsum([p['ids'].size for p in hi.p]), edge[0], side='right')
        for Q, U, K, NN in ((np.stack([e[j], e[q], a[q], a[j]], 1), np.stack([ue[j], ue[q], uo[q], uo[j]], 1), 1, np.stack([nrm(out[j] + .5 * N[e[j]]), nrm(out[q] + .5 * N[e[q]]), nrm(out[q] - .5 * N[e[q]]), nrm(out[j] - .5 * N[e[j]])], 1)), (np.stack([a[j], a[q], b[q], b[j]], 1), np.stack([ue[j], ue[q], uin[q], uin[j]], 1), 2, np.stack([-N[e[j]], -N[e[q]], -Nm[q], -Nm[j]], 1))):
            g = np.cross(s.V[Q[:, 1]] - s.V[Q[:, 0]], s.V[Q[:, 3]] - s.V[Q[:, 0]])
            if (g * NN.mean(1)).sum() < 0: Q, U, NN = Q[:, ::-1], U[:, ::-1], NN[:, ::-1]
            s.Q = np.concatenate([s.Q, Q]); s.UV = np.concatenate([s.UV, U]); s.kind = np.concatenate([s.kind, np.full(len(Q), K)]); s.pc = np.concatenate([s.pc, np.full(len(Q), pc)]); s.QN = np.concatenate([s.QN, NN])
    def diag(s, Q=None):
        """True where a quad is split 0-2: at its shorter diagonal, folded sides like the outer quad they belong to"""
        Q = s.Q; d1 = np.linalg.norm(s.V[Q[:, 0]] - s.V[Q[:, 2]], axis=1); d2 = np.linalg.norm(s.V[Q[:, 1]] - s.V[Q[:, 3]], axis=1); c = d1 <= d2; mp = np.arange(len(s.V))
        for ids, e, i, w in getattr(s, 'lnk', []): mp[ids] = i if w > 0 else e
        o = {}
        for k in np.where(s.kind == 0)[0]: q = Q[k]; o[tuple(sorted(q.tolist()))] = {int(q[0]), int(q[2])} if c[k] else {int(q[1]), int(q[3])}
        for k in np.where(s.kind == 2)[0]:
            q = mp[Q[k]]; h = o.get(tuple(sorted(q.tolist())))
            if h is not None: c[k] = {int(q[0]), int(q[2])} == h
        return c
    def tris(s, m, c): Q, c = s.Q[m], c[m]; return diag_split(Q, c)
    def tuck(s, gap=.0010, it=16, lim=.007):
        """the turned-in sides stay behind the outer cloth of their own piece: folded vertices move inwards wherever the inner side would come through"""
        v0 = s.V.copy(); own = np.unique(np.concatenate([a[0] for a in s.lnk])); is_ = np.zeros(len(s.V), bool); is_[own] = True; n_ = 6; ba = np.array([(i, j, n_ - i - j) for i in range(n_ + 1) for j in range(n_ + 1 - i)]) / n_; tot = 0; c = s.diag()
        for pc in np.unique(s.pc[s.kind == 2]):
            To = s.tris((s.kind == 0) & (s.pc == pc), c); Ti = s.tris((s.kind == 2) & (s.pc == pc), c); bv = BVHTree.FromPolygons([tuple(v) for v in s.V], [tuple(int(i) for i in t) for t in To])
            for k in range(it):
                mv = np.zeros((len(s.V), 3)); mg = np.zeros(len(s.V)); worst = 0
                for t in Ti:
                    for w, p in zip(ba, ba @ s.V[t]):
                        loc, n, f, d = bv.find_nearest(tuple(p), .02)
                        if loc is None: continue
                        n = np.array(n); q = (p - np.array(loc)) @ n + gap
                        if q <= 1e-5: continue
                        worst = max(worst, q)
                        for v, w_ in zip(t, w):
                            m = q * min(1., 1.5 * w_)
                            if is_[v] and m > mg[v]: mg[v] = m; mv[v] = -n * m
                if worst < 1e-4: break
                s.V = s.V + mv; d = s.V - v0; l = np.linalg.norm(d, axis=1); far = l > lim; s.V[far] = v0[far] + d[far] * (lim / l[far])[:, None]
            tot = max(tot, worst)
        m = np.linalg.norm(s.V - v0, axis=1); print('tuck: moved', int((m > 1e-5).sum()), 'max mm', (m.max() * 1000).round(2), 'left mm', round(tot * 1000, 2)); return s
    def links(s):
        """outer vertices of the folded ones: arrays for the pose file"""
        return dict(LI=np.concatenate([a[0] for a in s.lnk]), LE=np.concatenate([a[1] for a in s.lnk]), LN=np.concatenate([a[2] for a in s.lnk]), LW=np.concatenate([np.full(len(a[0]), float(a[3])) for a in s.lnk]))
    def keep_kind(s, name): np.savez('tmp/kind_%s.npz' % name, kind=s.TK, pc=s.TP); return s
    def final(s):
        m = np.isnan(s.QN[:, 0, 0]); s.QN[m] = s.N[s.Q[m]]
        c = s.diag(); ix = np.where(c[:, None], [[0, 1, 2]], [[0, 1, 3]]), np.where(c[:, None], [[0, 2, 3]], [[1, 2, 3]]); R = np.arange(len(s.Q))[:, None]; f = lambda A: np.concatenate([A[R, ix[0]], A[R, ix[1]]]); s.T, s.TU, s.TN = f(s.Q), f(s.UV), f(s.QN); s.TK = np.r_[s.kind, s.kind]; s.TP = np.r_[s.pc, s.pc]; ok = (s.T[:, 0] != s.T[:, 1]) & (s.T[:, 1] != s.T[:, 2]) & (s.T[:, 0] != s.T[:, 2]); s.T, s.TU, s.TN, s.TK, s.TP = [a[ok] for a in (s.T, s.TU, s.TN, s.TK, s.TP)]; return s
def diag_split(Q, c):
    R = np.arange(len(Q))[:, None]; c = c[:, None]; T = np.concatenate([Q[R, np.where(c, [[0, 1, 2]], [[0, 1, 3]])], Q[R, np.where(c, [[0, 2, 3]], [[1, 2, 3]])]]); return T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]
def base_w(L, W):
    """weights of the folded parts from the outer cloth"""
    O = np.zeros((len(L.V), W.shape[1])); O[:len(W)] = W
    for ids, e, i, w in getattr(L, 'lnk', []): O[ids] = W[e] * (1 - w) + W[i] * w
    return O
def fold_pos(L):
    """recompute nothing: positions of the folds are fixed after fold()"""
def relink(d, W):
    """folded sides: weights of the outer cloth they belong to (d: pose file with the arrays of Low2.links)"""
    W = W.copy(); w = d['LW'][:, None]; W[d['LI']] = W[d['LE']] * (1 - w) + W[d['LN']] * w; return W
HANG = ((1.02, (1., 0, 0, 0)), (1.06, (.80, .20, 0, 0)), (1.10, (.55, .40, .05, 0)), (1.15, (.28, .42, .20, .10)), (1.20, (.10, .28, .30, .32)), (1.26, (0, .10, .25, .65)))
HEM = dict(tee=((.927, .31), (.947, .22), (.971, .11), (1.000, 0.)), shirt=((.880, .33), (.905, .33), (.927, .31), (.947, .28), (.971, .23), (1.000, .13), (1.025, .05), (1.050, 0.)))      # thigh share by height
def hang_w(B, V, part='tee'):
    """weights of cloth that hangs free in front of belly and lap: pelvis at belt height, spine above. no thigh share at the belt (a raised thigh would drag the cloth behind the belt), a growing one towards the hem (it draws the hem up into the lap when crouching)"""
    z, x = V[:, 2], V[:, 0]; W = np.zeros((len(z), len(B.bones))); h = np.array([a for a, _ in HANG]); t = np.array([b for _, b in HANG])
    for k, b in enumerate(('pelvis', 'spine_01', 'spine_02', 'spine_03')): W[:, B.bi[b]] = np.interp(z, h, t[:, k])
    s = np.interp(z, [a for a, _ in HEM[part]], [b for _, b in HEM[part]]); l = .5 + .5 * sstep(0, .070, np.abs(x)) * np.sign(x); W *= (1 - s)[:, None]; W[:, B.bi['thigh_l']] += s * l; W[:, B.bi['thigh_r']] += s * (1 - l); return W
def tee_weights(C, sh, d):
    """T-shirt without neck band: like the shirt where it is covered, like the body at the neck line, hanging cloth in front. sh, d: pose files of shirt and T-shirt"""
    B = C.B; o = int(sh['outer']); sT = sh['T'][:o][(sh['kind'] == 0) & (sh['piece'] != list(sh['names']).index('C'))]; P, cover, dn, Q = d['wP'], d['wcover'], d['wdn'], d['wQ']; skT = B.tri[((C.wa < .62) & B.isbody)[B.tri].all(1)]; W = near_w(sh['V'], sT, sh['W'], P)[0]; A = graph(len(P), Q); free = (cover < .5) & (dn > .034)
    kn = sstep(.085, .036, dn)[:, None]; W = W * (1 - kn) + near_w(C.posed, skT, B.W, P)[0] * kn; W = smooth_w(W, A, 60, fix=~free); W = smooth_w(W, A, 3, fix=dn < .034); k = (front_mask(P) * (1 - cover))[:, None]; return limit4(W * (1 - k) + hang_w(B, P) * k)
def front_mask(V):
    """1 where the cloth hangs in front of belly and lap, 0 from the hips on and at the chest"""
    return sstep(.170, .110, np.abs(V[:, 0])) * sstep(.0, -.06, V[:, 1]) * sstep(1.26, 1.17, V[:, 2])
def unpose(C, V, W, N=None, T=None):
    """rest pose positions and corner normals"""
    A = np.einsum('ij,jkl->ikl', W, C.M); R = unlbs(V, W, C.M)
    if N is None: return R
    X = np.einsum('nkij,nki->nkj', A[T][:, :, :3, :3], N); return R, nrm(X)
def rays(n=48, seed=1):
    """cosine weighted directions around +z"""
    i = np.arange(n) + .5; r = np.sqrt(i / n); a = i * 2.399963; return np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - r * r)], 1)
def ao(P, N, occ, n=40, far=.16, eps=.0025):
    """ambient occlusion per point: occ = list of (V, T)"""
    V = np.concatenate([o[0] for o in occ]); off = np.cumsum([0] + [len(o[0]) for o in occ]); T = np.concatenate([o[1] + k for o, k in zip(occ, off)]); bvh = BVHTree.FromPolygons([tuple(v) for v in V], [tuple(int(i) for i in t) for t in T]); D = rays(n); a = np.where(np.abs(N[:, :1]) > .8, [[0, 1., 0]], [[1., 0, 0]]); X = nrm(np.cross(N, a)); Y = np.cross(N, X); out = np.zeros(len(P))
    for k in range(len(P)):
        d = D[:, :1] * X[k] + D[:, 1:2] * Y[k] + D[:, 2:] * N[k]; o = P[k] + N[k] * eps; s = 0.
        for q in d.tolist():
            h = bvh.ray_cast(o, q, far)
            if h[0] is not None: s += 1 - (h[3] / far) ** 1.5 * .9
        out[k] = 1 - s / n
    return out
def hi_tris(hi, keep=None):
    q = hi.vid[hi.qn]; q = q if keep is None else q[keep]; return np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
def hi_smooth(hi, F, it=3):
    q = hi.vid[hi.qn]; A = graph(hi.n, q); 
    for _ in range(it): F = .5 * F + .5 * (A @ F)
    return F
def linedist(R, px, lines, uvf):
    """distance (metres) to polylines given in pattern coordinates; uvf maps pattern coordinates to 0..1; px metres per pixel"""
    im = Image.new('L', (R, R), 255); d = ImageDraw.Draw(im)
    for l in lines: p = uvf(l); d.line([(float(u) * R, float(1 - v) * R) for u, v in p], fill=0, width=1)
    return distance_transform_edt(np.asarray(im) > 0) * px
def save_img(a, path, R=None):
    a = np.clip(a, 0, 1); im = Image.fromarray((a * 255 + .5).astype('u1'))
    if R and im.size[0] != R: im = im.resize((R, R), Image.LANCZOS)
    im.save(path)
def save_normal(n, path, R):
    k = n.shape[0] // R; n = n.reshape(R, k, R, k, 3).mean((1, 3)); n = nrm(n); Image.fromarray(((n * .5 + .5) * 255 + .5).astype('u1')).save(path)
def save_fin(name, V, T, TU, NC, W, mat=None, tex=None):
    """TU: 0..1 texture coordinates per corner, everything in the rest pose"""
    np.savez_compressed(f'tmp/fin_{name}.npz', V=V, T=T, TU=TU, NC=NC, W=limit4(W)); print(name, 'verts', len(V), 'tris', len(T))
def bvh_of(V, T): return BVHTree.FromPolygons([tuple(v) for v in V], [tuple(int(i) for i in t) for t in T])
def near_w(V, T, W, P):
    """weights of the nearest surface point of another part, and the distance"""
    b = bvh_of(V, T); return closest(b, T, V, P, W)
