# distance between layers in all clips
from fin import *
class Clips:
    def __init__(s): d = np.load('tmp/clips.npz'); s.M, s.clip, s.t = d['M'], d['clip'], d['t']
def topk(W, k=4): i = np.argsort(-W, 1)[:, :k]; w = np.take_along_axis(W, i, 1); return i, w / np.maximum(w.sum(1, keepdims=True), 1e-9)
def skin(V, W, M):
    i, w = topk(W); A = np.einsum('nk,nkab->nab', w, M[i]); return np.einsum('nab,nb->na', A[:, :3, :3], V) + A[:, :3, 3]
def border(T, V, rings=1):
    """triangles at an open border of the mesh (positions welded)"""
    key = np.unique(np.round(V, 5), axis=0, return_inverse=True)[1].ravel(); t = key[T]; e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1); u, inv_, c = np.unique(e, axis=0, return_inverse=True, return_counts=True); bv_ = np.unique(u[c == 1]); m = np.isin(t, bv_).any(1)
    for _ in range(rings - 1): m = np.isin(t, np.unique(t[m])).any(1)
    return m
def signed(bv, P, lim=.09, skip=None):
    """signed distance to a surface, nan where the nearest point lies on an open border or too far away. skip: triangles that do not count"""
    o = np.full(len(P), np.nan)
    for k, p in enumerate(P.tolist()):
        loc, n, f, d = bv.find_nearest(p, lim)
        if loc is None or (skip is not None and skip[f]): continue
        v = np.array(p) - np.array(loc); q = v @ np.array(n)
        if d < 1e-5 or abs(q) > .75 * d: o[k] = np.sign(q) * d
    return o
