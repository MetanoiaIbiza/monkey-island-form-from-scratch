# Skin weights of the garments: transfer from the body in the design pose, smoothing, skirt tuning against the movement clips, change to the bind pose
from gala_form import *
POSES = pose_file(); CLIPS = {k: POSES[k].astype('f8') for k in POSES.files if k != 'bones'}
class Transfer:
    """weights of the nearest surface point; default surface: faces of the body in the design pose"""
    def __init__(s, F, W=None, V=None): s.T = tri(np.asarray(F)) if np.asarray(F).shape[1] == 4 else np.asarray(F); s.W = BWN if W is None else W; s.V = D if V is None else V; s.b = BVHTree.FromPolygons([tuple(v) for v in s.V], [tuple(int(i) for i in t) for t in s.T])
    def __call__(s, P):
        o = np.zeros((len(P), len(bones)))
        for i, p in enumerate(P):
            q, n, k, r = s.b.find_nearest(Vector(p)); q = np.array(q); a, b, c = s.V[s.T[k]]; e1, e2, w = b - a, c - a, q - a; d11, d12, d22, w1, w2 = e1 @ e1, e1 @ e2, e2 @ e2, w @ e1, w @ e2; d = max(d11 * d22 - d12 * d12, 1e-16); v = np.clip((d22 * w1 - d12 * w2) / d, 0, 1); u = np.clip((d11 * w2 - d12 * w1) / d, 0, 1); o[i] = np.array([max(1 - v - u, 0), v, u]) @ s.W[s.T[k]]
        return o / o.sum(1, keepdims=True)
def graph(F, n, weld=None):
    F = np.asarray(F); F = F if weld is None else weld[F]; e = np.unique(np.sort(np.concatenate([F[:, [k, (k + 1) % F.shape[1]]] for k in range(F.shape[1])]), 1), axis=0); e = e[e[:, 0] != e[:, 1]]; return e, np.maximum(np.bincount(e.ravel(), minlength=n), 1)[:, None]
def smooth_w(W, F, it=6, lam=.5, mask=None):
    e, deg = graph(F, len(W)); m = np.ones((len(W), 1)) if mask is None else np.asarray(mask, float).reshape(-1, 1)
    for _ in range(it): A = np.zeros_like(W); np.add.at(A, e[:, 0], W[e[:, 1]]); np.add.at(A, e[:, 1], W[e[:, 0]]); W = W + lam * m * (A / deg - W)
    return W / W.sum(1, keepdims=True)
def limit4(W):
    W = W.copy(); k = np.argsort(-W, 1)[:, 4:]; np.put_along_axis(W, k, 0., 1); W[W < .004] = 0; return W / W.sum(1, keepdims=True)
def mirror_w(W):
    p = np.array([BI[b[:-2] + ('_r' if b.endswith('_l') else '_l')] if b.endswith(('_l', '_r')) else i for i, b in enumerate(bones)]); return W[:, p]
def to_bind(P, N, W):
    """design pose -> bind pose; N (n,k,3) corner normals per vertex or (n,3)"""
    A = np.tensordot(W, M, 1); Q = np.einsum('nij,nj->ni', np.linalg.inv(A)[:, :3, :3], P - A[:, :3, 3]); return Q, np.linalg.inv(A[:, :3, :3])
def frames(names=('idle', 'walk', 'run'), n=10): return [(c, i, CLIPS[c][i]) for c in names if c in CLIPS for i in np.unique(np.linspace(0, len(CLIPS[c]) - 1, n if c != 'idle' else 3).astype(int))]
LEGF = bodyF[(WA[bodyF] < .3).all(1) & (D[bodyF][:, :, 2] < 1.45).all(1)]
def collider():
    """what the skirt must not touch: the real trousers, or the body grown by 7 mm"""
    if os.path.exists(T + '/trousers.npz'):
        # legs: the trousers themselves; waist with belt and loops: their smooth outline as a clean closed band; above it the body with the shirt
        from scipy.spatial import cKDTree
        from scipy.ndimage import maximum_filter
        q = np.load(T + '/trousers.npz'); V, F, W = q['V'].astype('f8'), q['F'], q['W'].astype('f8'); F = F[(V[F][:, :, 2] > .50).all(1) & (V[F][:, :, 2] < .985).all(1)]
        kz = np.where((ZS > .925) & (RT0.max(1) > 0))[0]; R_ = maximum_filter(RT0[kz], (3, 3), mode='nearest'); aa = np.concatenate([TH[::4], -TH[::4][1:-1][::-1]]); ia = np.concatenate([np.arange(len(TH))[::4], np.arange(len(TH))[::4][1:-1][::-1]]); P = np.stack([np.stack([R_[k, ia] * np.sin(aa), YC - R_[k, ia] * np.cos(aa), np.full(len(aa), ZS[z])], 1) for k, z in enumerate(kz)]); P = np.concatenate([P, P[-1:] * [.9, .9, 1] + [0, YC * .1, .004]]); GF = tri(grid_faces(len(P), len(aa), wrap=True)); PV = P.reshape(-1, 3); n_ = vnormals(PV, np.column_stack([GF, GF[:, 2]])); GF = GF if (n_ * (PV - [0, YC, 0]) * [1, 1, 0]).sum() > 0 else GF[:, ::-1]
        dd, ii = cKDTree(V).query(PV, k=8); w_ = 1 / (dd + .004); GW = (W[ii] * w_[..., None]).sum(1); GW /= GW.sum(1, keepdims=True); B_ = tri(LEGF); B_ = B_[(CO[B_][:, :, 2] > 1.03).all(1)]; VB = CO + vnormals(CO, LEGF) * .004
        F = np.concatenate([F, GF + len(V), B_ + len(V) + len(PV)]); W = np.concatenate([W, GW, BWN]); V = np.concatenate([V, PV, VB]); print('collision with the trousers', len(F))
    else: V = CO + vnormals(CO, LEGF) * .007; F, W = tri(LEGF), BWN
    u = np.unique(F); re = np.full(len(V), -1); re[u] = np.arange(len(u)); return V[u], re[F], W[u]
CV, CF, CW = collider()
def posed_bvh(Mf): V = lbs(CV, CW, Mf)[0]; return BVHTree.FromPolygons([tuple(v) for v in V], [tuple(int(i) for i in t) for t in CF])
def sd_many(P, bvh):
    o = np.empty(len(P))
    for i, p in enumerate(P): q, n, k, r = bvh.find_nearest(Vector(p)); o[i] = r if (p - np.array(q)) @ np.array(n) >= 0 else -r
    return o
THL, THR, PEL = BI['thigh_l'], BI['thigh_r'], BI['pelvis']
def skirt_mix(W0, a, b): W = W0 * (1 - a - b)[:, None]; W[:, THL] += a; W[:, THR] += b; return W
def tune_skirt(P, W0, margin=.0095, fr=None, own=0, bonus=None):
    """smallest shares (left thigh, right thigh) that keep every vertex outside of the moving legs; own: 0 = left side is the near one"""
    fr = fr or frames(); near, far = np.linspace(0, 1, 11), np.array([0, .1, .2, .3, .4, .5]); combos = [(a, b) for b in far for a in near if a + b <= 1.0001]; best = np.full((len(P), len(combos)), 9.); pull = P[:, 0] if own == 0 else -P[:, 0]; ok_far = pull < .07
    B_ = [posed_bvh(Mf) for _, _, Mf in fr]
    for g, (a, b) in enumerate(combos):
        i = np.where(ok_far | (b == 0))[0]; W = skirt_mix(W0[i], np.full(len(i), a if own == 0 else b), np.full(len(i), b if own == 0 else a)); d = np.full(len(i), 9.)
        for (c, k, Mf), bv in zip(fr, B_):
            j = np.arange(len(i)) if bonus is None or c in ('idle', 'walk', 'run') else np.where(bonus[i] < 1)[0]
            if len(j): d[j] = np.minimum(d[j], sd_many(lbs(P[i][j], W[j], Mf)[0], bv) + (0 if len(j) == len(i) and c in ('idle', 'walk', 'run') else bonus[i][j]))
        best[i, g] = d; r = np.setdiff1d(np.arange(len(P)), i); best[r, g] = -9
    cost = np.array([a + 1.6 * b for a, b in combos]); sc = np.where(best >= np.asarray(margin).reshape(-1, 1), cost[None], 10 - best * 100); k = np.argmin(sc, 1); C = np.array(combos)[k]; return (C[:, 0], C[:, 1], best[np.arange(len(P)), k]) if own == 0 else (C[:, 1], C[:, 0], best[np.arange(len(P)), k])
def worst(P, W, fr): return np.min([sd_many(lbs(P, W, Mf)[0], posed_bvh(Mf)) for _, _, Mf in fr], 0)
BLEND = (105, 140)
MB = np.array([BI[b[:-2] + ('_r' if b.endswith('_l') else '_l')] if b.endswith(('_l', '_r')) else i for i, b in enumerate(bones)]); SX = np.diag([-1., 1, 1, 1])
KB, RG, CAP = ([0, 5, 7], [1., .5, .0]), ([3, 7, 10], [.35, .35, 1.]), ([0, 4, 8], [.003, .004, .009])      # weight of the bending cost, range of the shares, largest offset; by column from the front edge
def refine(P, NO, W0, nr, fa, fr, want=.0042, rows=7, sweeps=6, fixed=20, log=True):
    """shares and small outward offsets of the skirt so that also the middles of the facets stay outside of the trousers, in every frame and on both sides"""
    from scipy.spatial import cKDTree
    R, C = nr.shape; Ms, wt, tr, tn, k = [], [], [], [], 0; LT = CF
    for c, i, Mf in fr:
        for m in (0, 1):
            Mx = Mf if m == 0 else np.stack([SX @ Mf[MB[b]] @ SX for b in range(len(bones))]); X = lbs(CV, CW, Mx)[0]; nn = vnormals(X, np.column_stack([LT, LT[:, 2]])); a, b_, c_ = X[LT[:, 0]], X[LT[:, 1]], X[LT[:, 2]]; fn = nrm(np.cross(b_ - a, c_ - a)); tr.append(np.concatenate([X, (a + b_ + c_) / 3, (a + b_) / 2, (b_ + c_) / 2, (a + c_) / 2]) + [10. * k, 0, 0]); tn.append(np.concatenate([nn, fn, fn, fn, fn])); Ms.append(Mx); wt.append(1.6 if c in ('idle', 'walk', 'run') else 1.); k += 1
    T_ = cKDTree(np.concatenate(tr)); TN = np.concatenate(tn); nf = k; Ms = np.array(Ms); wt = np.array(wt); off = np.arange(nf)[:, None] * 10.
    ph = lambda Q, w: np.einsum('rcb,fbij,rcj->frci', w, Ms[:, :, :3, :3], Q) + np.einsum('rcb,fbi->frci', w, Ms[:, :, :3, 3])
    dr = lambda w: np.einsum('rcb,fbij,rcj->frci', w, Ms[:, :, :3, :3], NO); one = lambda b: np.broadcast_to(np.eye(len(bones))[b], W0.shape)
    X0, XN, XF, D0, DN, DF = ph(P, W0), ph(P, one(THL)), ph(P, one(THR)), dr(W0), dr(one(THL)), dr(one(THR)); s, o = nr.copy(), np.zeros_like(nr); s0 = nr.copy()
    def pos(r, c, s_, o_): f_ = min(fa[r, c], 1 - s_); a = 1 - s_ - f_; return a * (X0[:, r, c] + o_ * D0[:, r, c]) + s_ * (XN[:, r, c] + o_ * DN[:, r, c]) + f_ * (XF[:, r, c] + o_ * DF[:, r, c])
    Y = np.stack([np.stack([pos(r, c, s[r, c], 0.) for c in range(C)], 1) for r in range(R)], 1)
    def samples(r, c, y):
        G_ = {}; g = lambda a, b: y if (a, b) == (r, c) else Y[:, a, b]; out = [y]
        for a in (r - 1, r):
            for b in (c - 1, c):
                if 0 <= a < R - 1 and 0 <= b < C - 1: q = [g(a, b), g(a, b + 1), g(a + 1, b + 1), g(a + 1, b)]; out += [(q[0] + q[2]) / 2, (q[0] + q[1] + q[2]) / 3, (q[0] + q[2] + q[3]) / 3, (q[0] + q[1]) / 2, (q[1] + q[2]) / 2, (q[2] + q[3]) / 2, (q[3] + q[0]) / 2]
        return np.stack(out, 1)
    def dist(S_): Q = S_.copy(); Q[..., 0] += off; q = Q.reshape(-1, 3); _, i = T_.query(q); return ((q - T_.data[i]) * TN[i]).sum(1).reshape(S_.shape[:2])
    def cost(r, c, y, s_, o_):
        d = dist(samples(r, c, y)); e = (np.minimum(np.maximum(want - d, 0), .022) ** 2 * wt[:, None]).sum() * 1e6; nb = [(a, b) for a, b in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)) if 0 <= a < R and 0 <= b < C]; return e + 260 * sum((s_ - s[a, b]) ** 2 for a, b in nb) + 60 * (s_ - s0[r, c]) ** 2 + 3.0e6 * sum((o_ - o[a, b]) ** 2 for a, b in nb) + 1.2e6 * o_ ** 2 + bend(r, c, y)
    # smooth folds: bends that are sharper than in the design pose cost, most of all along the front edge and the hem
    rest = {(r, c, k): np.linalg.norm(P[r - (k == 0), c - (k == 1)] + P[r + (k == 0), c + (k == 1)] - 2 * P[r, c]) + .003 for r in range(R) for c in range(C) for k in (0, 1) if 0 < (r if k == 0 else c) < (R if k == 0 else C) - 1}; kb = np.interp(np.arange(C), *KB)
    def bend(r, c, y):
        g = lambda a, b: y if (a, b) == (r, c) else Y[:, a, b]; e = 0.
        for k in (0, 1):
            for q in (-1, 0, 1):
                a, b = (r + q, c) if k == 0 else (r, c + q)
                if (a, b, k) in rest: v = g(a - (k == 0), b - (k == 1)) + g(a + (k == 0), b + (k == 1)) - 2 * g(a, b); e += (np.maximum(np.sqrt((v * v).sum(-1)) - rest[a, b, k], 0) ** 2).sum() * kb[b]
        return e * 1e6
    def total(): return np.array([[dist(samples(r, c, Y[:, r, c])).min() for c in range(C - 1)] for r in range(rows)])
    
    for sw in range(sweeps):
        ch = 0; hs, ho = [(.12, .002), (.06, .002), (.06, .001), (.03, .001), (.03, .001), (.02, .001)][min(sw, 5)]
        for r in range(rows):
            for c in range(0, fixed):
                best = (cost(r, c, Y[:, r, c], s[r, c], o[r, c]), s[r, c], o[r, c], Y[:, r, c]); s1, o1 = s[r, c], o[r, c]
                for ds, do in ((hs, 0), (-hs, 0), (0, ho), (0, -ho), (hs, ho), (-hs, ho)):
                    rg_ = np.interp(c, *RG); a, b = np.clip(s1 + ds, max(0, s0[r, c] - rg_), min(1, s0[r, c] + rg_)), np.clip(o1 + do, 0, np.interp(c, *CAP) if r < 6 else np.interp(c, [2, 8], [0, .006]))
                    if (a, b) == (s1, o1): continue
                    y = pos(r, c, a, b); e = cost(r, c, y, a, b)
                    if e < best[0] - 1e-9: best = (e, a, b, y)
                if best[1] != s1 or best[2] != o1: s[r, c], o[r, c] = best[1], best[2]; Y[:, r, c] = best[3]; ch += 1
        if ch == 0: break
    if log: print('after'); print(np.round(total() * 1e3)); print('offsets mm'); print(np.round(o[:rows] * 1e3, 1)); print('shares'); print(np.round(s[:rows], 2))
    return s, o
def jacket_weights(V, F, L, SL, nT, mF, log=True):
    """V design pose (both halves welded, first half + sleeve = left), F quads, L lower rows of the left half, SL sleeve rings (left)"""
    n = len(V); tt, ta = Transfer(FT), Transfer(FAl); Wt = tt(V * [1, 1, 1]); left = np.zeros(n, bool); left[np.unique(F[:mF])] = True; W = Wt.copy(); th = [THL, THR]
    sl = np.unique(SL[1:]); Wa = ta(V[SL.ravel()]).reshape(SL.shape + (len(bones),)); f = np.interp(np.arange(len(SL)), [0, 1, 2, 4, 6], [.25, .5, .72, .95, 1.])[:, None, None]; w0 = Wt[SL]; W[SL] = w0 * (1 - f) + Wa * f
    # right half by symmetry
    from mathutils.kdtree import KDTree
    li = np.where(left)[0]; kd = KDTree(len(li)); [kd.insert(Vector(V[i]), int(i)) for i in li]; kd.balance(); ri = np.where(~left)[0]; W[ri] = mirror_w(W[[kd.find(Vector(V[i] * [-1, 1, 1]))[1] for i in ri]]); W[:, PEL] += W[:, th].sum(1); W[:, th] = 0; W = W / W.sum(1, keepdims=True)
    mask = np.interp(V[:, 2], [.9, 1.1], [.3, 1.]); W = smooth_w(W, F, 7, .5, mask)
    # skirt: every vertex gets a safe range of shares, inside of it the shares are made as smooth as possible
    z = V[:, 2]; tors = np.isin(np.arange(n), np.unique(F[np.concatenate([np.arange(nT), mF + np.arange(nT)])])); I = np.where((z < 1.09) & tors)[0]; fr = frames(n=9) + [(c, i, CLIPS[c][i]) for c, i in (('crouch', 60), ('crouch', 10), ('pet', 20), ('pet', 50), ('pet_in', 12), ('crouch_in', 10), ('throw', 10), ('throw', 22)) if c in CLIPS and i < len(CLIPS[c])]; P = V[I]; own = left[I] | (V[I, 0] > 0); a, b = np.zeros(len(I)), np.zeros(len(I)); ang = np.degrees(np.arctan2(np.abs(P[:, 0]), -(P[:, 1] - YC))); bk = smoothstep(100, 128, ang); MG = np.interp(P[:, 2], [.95, 1.03], [.0090, .0032]) * (1 - bk) + .0035 * bk; bonus = np.where(ang > 104, MG - .0010, 9.)
    for o in (0, 1): k = np.where(own if o == 0 else ~own)[0]; a[k], b[k], _ = tune_skirt(P[k], W[I[k]], margin=MG[k], fr=fr, own=o, bonus=bonus[k])
    m2 = np.array([kd.find(Vector(V[i] * [-1, 1, 1]))[1] if not left[i] else -1 for i in range(n)]); pos = np.full(n, -1); pos[I] = np.arange(len(I))
    near = np.where(own, a, b); far = np.where(own, b, a)
    for r in np.where(~left)[0]:
        q = m2[r]
        if pos[r] >= 0 and pos[q] >= 0: x, y = max(near[pos[r]], near[pos[q]]), max(far[pos[r]], far[pos[q]]); near[[pos[r], pos[q]]] = x; far[[pos[r], pos[q]]] = y
    BV = [posed_bvh(Mf) for _, _, Mf in fr]
    def dist(nr, fa): W_ = skirt_mix(W[I], np.where(own, nr, fa), np.where(own, fa, nr)); return np.min([sd_many(lbs(P, W_, Mf)[0], bv) + (0 if c in ('idle', 'walk', 'run') else bonus) for (c, _, Mf), bv in zip(fr, BV)], 0)
    G_ = np.linspace(0, 1, 11); tab = np.array([dist(np.minimum(g, 1 - far), far) for g in G_]).T; best = tab.max(1); okk = tab >= np.minimum(MG, best - .001)[:, None]; c0 = np.argmin(np.where(okk, np.abs(G_[None] - near[:, None]), 9), 1); lo, hi = np.zeros(len(I)), np.zeros(len(I))
    for i in range(len(I)):
        j = k = c0[i]
        while j > 0 and okk[i, j - 1]: j -= 1
        while k < 10 and okk[i, k + 1]: k += 1
        lo[i], hi[i] = G_[j], G_[k]
    for r in np.where(~left)[0]:
        q = m2[r]
        if pos[r] >= 0 and pos[q] >= 0: x, y = max(lo[pos[r]], lo[pos[q]]), min(hi[pos[r]], hi[pos[q]]); lo[[pos[r], pos[q]]] = x; hi[[pos[r], pos[q]]] = max(x, y)
    e, deg = graph(F, n); m = np.zeros(n, bool); m[I] = True; Nr, Fa = np.zeros(n), np.zeros(n); Nr[I] = np.clip(near, lo, hi); Fa[I] = far; av = lambda x: (np.bincount(e[:, 0], x[e[:, 1]], n) + np.bincount(e[:, 1], x[e[:, 0]], n)) / deg[:, 0]
    for k in range(40): Nr = .4 * Nr + .6 * av(Nr); Nr[~m] = 0; Nr[I] = np.clip(Nr[I], lo, hi)
    for k in range(3): Fa = np.maximum(.5 * Fa + .5 * av(Fa), 0); Fa[~m] = 0
    # front and sides: the shares of the body itself, they stay outside in the low poses too; the back hangs more freely
    Wb = Transfer(FT)(V[I]); lf_ = left[I] | (V[I, 0] > 0); bn_, bf_ = np.where(lf_, Wb[:, THL], Wb[:, THR]), np.where(lf_, Wb[:, THR], Wb[:, THL]); Bn = np.zeros(n); Bn[I] = bn_
    for k in range(2): Bn = .6 * Bn + .4 * av(Bn); Bn[~m] = 0
    wb = 1 - smoothstep(BLEND[0], BLEND[1], ang); Nr[I] = Nr[I] * (1 - wb) + Bn[I] * wb; Fa[I] = Fa[I] * (1 - wb)
    for r in np.where(~left)[0]:
        q = m2[r]
        if pos[r] >= 0 and pos[q] >= 0: Nr[r] = Nr[q]; Fa[r] = Fa[q]
    # shares and offsets of the left half refined against facets and trousers, then mirrored
    LL = L[:9]; NOs = vnormals(V, F)[LL]; W0L = W[LL].copy(); s_, o_ = refine(V[LL], NOs, W0L, Nr[LL].copy(), Fa[LL].copy(), fr); OFF = np.zeros((n, 3)); rk0 = KDTree(len(ri)); [rk0.insert(Vector(V[i] * [-1, 1, 1]), int(i)) for i in ri]; rk0.balance()
    for r_ in range(LL.shape[0]):
        for c_ in range(LL.shape[1]):
            i = LL[r_, c_]; q = rk0.find(Vector(V[i])); Nr[i] = s_[r_, c_]; OFF[i] = NOs[r_, c_] * o_[r_, c_]
            if q[2] < .015: Nr[q[1]] = Nr[i]; Fa[q[1]] = Fa[i]; OFF[q[1]] = OFF[i] * [-1, 1, 1]
    # both flaps of the vent move together: equal shares near the centre back
    vr = L[:6]; nc = vr.shape[1] - 1
    from mathutils.kdtree import KDTree as KD_
    rk = KD_(len(ri)); [rk.insert(Vector(V[i] * [-1, 1, 1]), int(i)) for i in ri]; rk.balance()
    for r_ in range(vr.shape[0]):
        for c_, w_ in ((nc, 1.), (nc - 1, 1.), (nc - 2, .6), (nc - 3, .25)):
            i = vr[r_, c_]; s_ = min((Nr[i] + Fa[i]) / 2, .26) if c_ >= nc - 1 else min((Nr[vr[r_, nc - 1]]), .26); x, y = Nr[i] * (1 - w_) + s_ * w_, Fa[i] * (1 - w_) + s_ * w_; q = rk.find(Vector(V[i]))[1]
            for t_ in (i, q): Nr[t_], Fa[t_] = x, y
    Fa = np.minimum(Fa, 1 - Nr); lft = left | (V[:, 0] > 0); A = np.stack([np.where(lft, Nr, Fa), np.where(lft, Fa, Nr)], 1)
    A = np.clip(A, 0, 1); t = A.sum(1); A = A / np.maximum(t, 1)[:, None]; Wn = skirt_mix(W, A[:, 0], A[:, 1]); Wn = limit4(Wn / Wn.sum(1, keepdims=True)); 
    if log:
        w = worst(V[I], Wn[I], [f for f in fr if f[0] in ('idle', 'walk', 'run')]); w2 = np.where(ang > 104, worst(V[I], Wn[I], [f for f in fr if f[0] not in ('idle', 'walk', 'run')] or fr[:1]), 9.); print('low poses, back: worst %.1f mm, below 1 mm: %d' % (w2.min() * 1e3, (w2 < .001).sum())); print('skirt: worst distance to the moving legs %.1f mm, below 3 mm: %d of %d vertices' % (w.min() * 1e3, (w < .003).sum(), len(I))); np.set_printoptions(linewidth=220, precision=2, suppress=True); wa = np.full(n, np.nan); wa[I] = w; print(np.round(wa[L[:7]] * 1e3)); wa[I] = worst(V[I], Wn[I], [f for f in fr if f[0] not in ('idle', 'walk', 'run')] or fr[:1]); print('low poses'); print(np.round(wa[L[:7]] * 1e3)); print(np.round(Nr[L[:7]], 2)); print(np.round(ang[pos[L[0]]]))
    return Wn, OFF
