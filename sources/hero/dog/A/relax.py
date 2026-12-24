"""skin weights that behave well in all clips: the mesh is posed, relaxed there (delta mush: smooth, then put the rest details back in the turned frames) and the bone weights are fitted to the relaxed shapes"""
from kit import *; from remesh import edges; from scipy.sparse import coo_matrix, diags, identity; from scipy.sparse.linalg import splu
nrm_ = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def laplace(V, T):
    """cotangent Laplacian (no negative weights) and the area that belongs to each vertex"""
    I, J, W = [], [], []; ar = np.zeros(len(V))
    for a, b, c in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
        u, v = V[T[:, a]] - V[T[:, c]], V[T[:, b]] - V[T[:, c]]; cr = np.linalg.norm(np.cross(u, v), axis=1) + 1e-14; w = np.clip((u * v).sum(1) / cr, .05, 4) * .5; I += [T[:, a], T[:, b]]; J += [T[:, b], T[:, a]]; W += [w, w]; np.add.at(ar, T[:, a], cr / 6)
    A_ = coo_matrix((np.concatenate(W), (np.concatenate(I), np.concatenate(J))), (len(V),) * 2).tocsr(); return diags(np.asarray(A_.sum(1)).ravel()) - A_, ar
def vnorm(P, T): f = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); n = np.zeros_like(P); [np.add.at(n, T[:, j], f) for j in range(3)]; return nrm_(n)
def lbs(V, W, B): q = np.einsum('vb,bij->vij', W, B[:, :3]); return np.einsum('vij,vj->vi', q[:, :, :3], V) + q[:, :, 3]
@njit(parallel=True, cache=True, fastmath=True)
def _fit(G, R, W0, lam, it):
    """min w'Gw - 2 R'w + lam |w - w0|2 on the simplex, per vertex (projected gradient with momentum)"""
    n, m = R.shape; out = np.zeros((n, m))
    for i in prange(n):
        g = G[i] + lam[i] * np.eye(m); r = R[i] + lam[i] * W0[i]; L = 0.
        for a in range(m): L += g[a, a]
        w = W0[i].copy(); y = w.copy(); t = 1.
        for _ in range(it):
            z = y - (g @ y - r) / L; s = np.sort(z)[::-1]; c = 0.; th = 0.
            for k in range(m):
                c += s[k]; q = (c - 1.) / (k + 1)
                if s[k] - q > 0: th = q
            wn = np.maximum(z - th, 0.); t2 = (1 + math.sqrt(1 + 4 * t * t)) / 2; y = wn + (t - 1) / t2 * (wn - w); w = wn; t = t2
        out[i] = w
    return out
def relax(V, T, W, BM, sig, free, pw, rounds=3, lam=2e-4, cand=8, log=print):
    """V, T rest mesh; W weights (n x bones); BM list of bone matrices per pose; sig reach of the smoothing per vertex (metres); free 0..1 = how far a vertex may leave its present weights; pw weight per pose"""
    n, nb = W.shape; L, ar = laplace(V, T); K = len(BM); E, _, _ = edges(T); ij = np.concatenate([E, E[:, ::-1]]); M = diags(ar / np.maximum(sig, 1e-4) ** 2 * 2.); S = splu((M + L).tocsc()); sm = lambda X: S.solve(M @ S.solve(M @ X)); Vs = sm(V); dl = V - Vs; ns = vnorm(Vs, T); h = np.bincount(ij[:, 0], np.linalg.norm(V[ij[:, 0]] - V[ij[:, 1]], axis=1), n) / np.bincount(ij[:, 0], minlength=n)
    sw = S.solve(M @ W); sw = S.solve(M @ sw); C = np.argsort(-sw, 1)[:, :cand]; w = np.take_along_axis(W, C, 1); w /= w.sum(1, keepdims=True); Vh = np.concatenate([V, np.ones((n, 1))], 1); X = np.stack([np.einsum('bij,vj->vbi', B[:, :3], Vh) for B in BM], 0); X = np.stack([np.take_along_axis(X[k], C[:, :, None], 1) for k in range(K)], 0)      # K, n, cand, 3
    e0 = Vs[ij[:, 1]] - Vs[ij[:, 0]]
    for r_ in range(rounds):
        G = np.zeros((n, cand, cand)); R = np.zeros((n, cand)); err = np.zeros(n)
        for k in range(K):
            P = (X[k] * w[:, :, None]).sum(1); Ps = sm(P); m = vnorm(Ps, T); e1 = Ps[ij[:, 1]] - Ps[ij[:, 0]]; H = np.zeros((n, 3, 3)); np.add.at(H, ij[:, 0], e1[:, :, None] * e0[:, None, :]); H += (h ** 2 * 3)[:, None, None] * m[:, :, None] * ns[:, None, :]; u, _, vt = np.linalg.svd(H); d = np.sign(np.linalg.det(u @ vt)); u[:, :, 2] *= d[:, None]; D = Ps + np.einsum('vij,vj->vi', u @ vt, dl); err += pw[k] * np.linalg.norm(D - P, axis=1); G += pw[k] * np.einsum('vai,vbi->vab', X[k], X[k]); R += pw[k] * np.einsum('vai,vi->va', X[k], D)
        s = sum(pw); w = _fit(G, R, w, lam * s / np.maximum(free, 1e-4), 160); log('  relaxed: skin still moved by', (1000 * err / s).mean().round(2), 'mm on average,', (1000 * err / s).max().round(1), 'at most')
    out = np.zeros((n, nb)); np.put_along_axis(out, C, w, 1); return out
