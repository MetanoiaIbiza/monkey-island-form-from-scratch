# clear.py: keeps hanging hands out of trousers, shirt and jacket. For a pose it finds the smallest extra angle away from the body with which hand and wrist are free of the cloth of BOTH outfits (GAP metres of air)
from rig import *; from scipy.spatial import cKDTree
from touch import cover, shares
GAP = .0025; WORN = ('hero_shirt', 'hero_tee', 'hero_trousers', 'hero_jacket', 'hero_shirt_black')
def thin(x, n, size):
    _, i = np.unique(np.floor(x / size).astype(int), axis=0, return_index=True); return np.sort(i)
class Clear:
    def __init__(C, M, sk):
        far, whole, share = shares(M); C.sk = sk; J = M.joints; C.J = J; C.cloth = {}; C.hand = {}; mix = lambda p, V, w: (np.einsum('ij,ijk->ik', w, p.pos[V]), np.einsum('ij,ijk->ik', w, p.nor[V]))
        def dense(p, V, w):      # weights of the bones for points inside triangles
            D = np.zeros((len(V), len(J)))
            for a in range(3):
                for k in range(4): np.add.at(D, (np.arange(len(V)), p.J[V[:, a], k]), w[:, a] * p.wt[V[:, a], k])
            return D
        for s in 'lr':
            P_, N_, W_ = [], [], []
            for p in M.parts:
                if p.material not in WORN: continue
                y = p.pos[:, 1]; tri = p.tri[(share(p, whole[s])[p.tri] < .3).all(1) & (y[p.tri] > .52).all(1) & (y[p.tri] < 1.2).all(1) & ((p.pos[:, 0][p.tri] * (1 if s == 'l' else -1)) > -.03).all(1)]; t, w = cover(p, tri, .012); V = tri[t]; a, b = mix(p, V, w); P_.append(a); N_.append(b); W_.append(dense(p, V, w))
            C.cloth[s] = C.pack(np.concatenate(P_), np.concatenate(N_), np.concatenate(W_)); P_, W_ = [], []
            for p in M.parts:
                if p.material not in ('hero_skin', 'hero_skin_island', 'hero_skin_gala', 'hero_rings', 'hero_watch'): continue
                v = np.flatnonzero(share(p, far[s]) > .97); v = v[np.isin(p.J[v, np.argmax(p.wt[v], 1)], [i for i, n in enumerate(J) if n.endswith('_' + s) and 'lowerarm' not in n])] if p.material == 'hero_skin' else v
                if len(v): v = v[thin(p.pos[v], 0, .009)]; P_.append(p.pos[v]); D = np.zeros((len(v), len(J))); [np.add.at(D, (np.arange(len(v)), p.J[v, k]), p.wt[v, k]) for k in range(4)]; W_.append(D)
            x = np.concatenate(P_); C.hand[s] = C.pack(x, x * 0, np.concatenate(W_))
    @staticmethod
    def pack(x, n, W): u = np.flatnonzero(W.sum(0) > 0); return x, n, W[:, u] / W[:, u].sum(1, keepdims=True), u
    def bend(C, g, p):
        x, n, W, u = g; R = np.stack([UP.T @ p.D(C.J[i]) @ UP for i in u]); H = np.stack([UP.T @ C.sk.P0[C.J[i]] for i in u]); T = np.stack([UP.T @ p.pos(C.J[i]) for i in u]); A = np.einsum('ij,jkl->ikl', W, R); b = W @ (T - np.einsum('jkl,jl->jk', R, H)); return np.einsum('ikl,il->ik', A, x) + b, np.einsum('ikl,il->ik', A, n)
    def body(C, p): return {s: (lambda x, n: (cKDTree(x), n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9), x))(*C.bend(C.cloth[s], p)) for s in 'lr'}
    def depth(C, p, s, B):
        """how far the hand is too deep (m); <= 0 = free"""
        x, _ = C.bend(C.hand[s], p); T, n, c = B[s]; d, j = T.query(x, k=5, distance_upper_bound=.07); ok = np.isfinite(d); j = np.where(ok, j, 0); h = np.einsum('ijk,ijk->ij', x[:, None] - c[j], n[j]); ins = ok[:, 0] & (np.where(ok, h < 0, True).all(1)); near = ok[:, 0] & ~ins & (d[:, 0] < GAP + .006); dd = np.where(ok[:, 0], d[:, 0], .05); hh = np.where(ins, -dd, np.where(near, np.maximum(h[:, 0], 0), .05)); return GAP - float(hh.min())
    def extra(C, make, s, B=None, top=16., soft=0.):
        """make(angle) -> pose; smallest angle that frees the hand; soft = how deep it may press into the cloth (m)"""
        p = make(0.); B = B or C.body(p)
        if C.depth(p, s, B) <= soft: return 0.
        a, b = 0., top
        if C.depth(make(top), s, B) > soft: return top
        for _ in range(5): m = (a + b) / 2; a, b = (a, m) if C.depth(make(m), s, B) <= soft else (m, b)
        return b
