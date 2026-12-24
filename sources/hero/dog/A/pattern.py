"""black and white pattern of the coat. It is kept as numbers on the surface of the finished dog (pattern.npz: 147,000 points in steps of 0.05 mm, distance to the next edge in steps of 0.01 mm, < 0 = black).
To change the pattern, move or paint points in this file, or let black_sd() return another function of the place in space."""
from kit import *
_pat = None
def _load():
    global _pat
    if _pat is None: from scipy.spatial import cKDTree; z = np.load(A + '/pattern.npz'); p = np.cumsum(z['p'].astype(np.int64), 0) * 5e-5; _pat = cKDTree(p), p, z['d'] * 1e-5
    return _pat
def black_sd(P, k=10):
    """signed distance (metres) to the nearest edge between black and white, < 0 = black; plane fitted through the nearest points of the file"""
    t, p, d = _load(); P = np.asarray(P, float); out = np.empty(len(P))
    for a in range(0, len(P), 200000):
        q = P[a:a + 200000]; r, i = t.query(q, k, workers=3); h = r[:, -1:] + 1e-6; w = (1 - (r / h) ** 2) ** 2 + 1e-6; x = np.concatenate([(p[i] - q[:, None]) / h[:, :, None], np.ones((*i.shape, 1))], 2); xw = x * w[:, :, None]
        out[a:a + 200000] = np.linalg.solve(np.einsum('nki,nkj->nij', xw, x) + np.diag([.02, .02, .02, 0]), np.einsum('nki,nk->ni', xw, d[i])[:, :, None])[:, 3, 0]
    return out
