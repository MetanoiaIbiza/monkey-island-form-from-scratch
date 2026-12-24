# Small cloth toolbox: pattern pieces (2D pattern = UV space), welded meshes, signed distance grids, XPBD solver, low-poly fit, plain glTF preview writer
import sys, os
import numpy as np, numba as nb, json, base64
from scipy.spatial import cKDTree
from scipy import sparse
from scipy.sparse.linalg import lsqr, spsolve

# ---------------------------------------------------------------- mesh helpers
def vert_normals(V, T):
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; fn = np.cross(b - a, c - a); N = np.zeros_like(V)
    e = [b - a, c - b, a - c]; L = [np.linalg.norm(x, axis=1) + 1e-12 for x in e]
    ang = [np.arccos(np.clip(-(e[2] * e[0]).sum(1) / L[2] / L[0], -1, 1)), np.arccos(np.clip(-(e[0] * e[1]).sum(1) / L[0] / L[1], -1, 1)), np.arccos(np.clip(-(e[1] * e[2]).sum(1) / L[1] / L[2], -1, 1))]
    fn = fn / (np.linalg.norm(fn, axis=1, keepdims=True) + 1e-20)
    for k in range(3): np.add.at(N, T[:, k], fn * ang[k][:, None])
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-20)

def quads_to_tris(Q, V=None):
    """split quads along the shorter diagonal when V is given"""
    Q = np.asarray(Q)
    if V is None: return np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    d1 = np.linalg.norm(V[Q[:, 0]] - V[Q[:, 2]], axis=1); d2 = np.linalg.norm(V[Q[:, 1]] - V[Q[:, 3]], axis=1); s = d1 <= d2
    return np.concatenate([np.where(s[:, None], Q[:, [0, 1, 2]], Q[:, [0, 1, 3]]), np.where(s[:, None], Q[:, [0, 2, 3]], Q[:, [1, 2, 3]])])

def sample_tris(V, N, T, sp):
    a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; m = np.maximum(np.maximum(np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1)), np.linalg.norm(a - c, axis=1)); k = np.clip(np.ceil(m / sp).astype(int), 1, 40); P, M = [], []
    for q in np.unique(k):
        t = T[k == q]; ij = np.array([(i, j) for i in range(q + 1) for j in range(q + 1 - i)], 'f8') / q; w = np.stack([1 - ij[:, 0] - ij[:, 1], ij[:, 0], ij[:, 1]], 1)
        P.append(np.einsum('kv,tvd->tkd', w, V[t]).reshape(-1, 3)); M.append(np.einsum('kv,tvd->tkd', w, N[t]).reshape(-1, 3))
    P = np.concatenate(P); M = np.concatenate(M); return P, M / (np.linalg.norm(M, axis=1, keepdims=True) + 1e-20)

class SDF:
    def __init__(s, org, h, g): s.org, s.h, s.g = np.asarray(org, 'f8'), float(h), g
    def __call__(s, p):
        d = np.empty(len(p)); n = np.empty((len(p), 3)); _sample_many(np.asarray(p, 'f8'), s.g, s.org, s.h, d, n); return d, n
    def union(s, o): assert o.g.shape == s.g.shape and np.allclose(o.org, s.org); return SDF(s.org, s.h, np.minimum(s.g, o.g))
    def offset(s, d): return SDF(s.org, s.h, s.g - np.float32(d))
    def blur(s, sig):
        from scipy.ndimage import gaussian_filter
        return SDF(s.org, s.h, gaussian_filter(s.g, sig / s.h).astype('f4'))

def grid_axes(lo, hi, h): lo = np.asarray(lo, 'f8'); n = np.ceil((np.asarray(hi) - lo) / h).astype(int) + 1; return lo, n

def make_sdf(V, T, lo, hi, h=.006, N=None, band=.035):
    """signed distance (positive outside) of a triangle mesh on a grid: coarse everywhere, exact near the surface"""
    from scipy.ndimage import map_coordinates
    N = vert_normals(V, T) if N is None else N; m = ((V[T].max(1) > np.asarray(lo) - .15) & (V[T].min(1) < np.asarray(hi) + .15)).all(1); T = T[m]
    def dist(G, P, M, tr, tol):
        d, i = tr.query(G, workers=1); v = G - P[i]; pl = (v * M[i]).sum(1); rim = (np.sqrt(np.maximum(d * d - pl * pl, 0)) > .72 * d) & (d > .008); return np.where(rim, d, np.where(d < tol, pl, np.sign(pl) * d))      # beyond an open edge = outside
    lo, n = grid_axes(lo, hi, h); H = h * 4; nc = np.ceil((n - 1) * h / H).astype(int) + 2; P, M = sample_tris(V, N, T, H * .8); ax = [lo[k] + np.arange(nc[k]) * H for k in range(3)]; G = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3); c = dist(G, P, M, cKDTree(P), 0).reshape(nc)
    ax = [np.arange(n[k]) * h for k in range(3)]; I = np.stack(np.meshgrid(*ax, indexing='ij'), 0); g = map_coordinates(c, I / H, order=1).astype('f4'); near = np.abs(g) < band; G = (I[:, near].T + lo); P, M = sample_tris(V, N, T, h * .7); g[near] = dist(G, P, M, cKDTree(P), h * 2.2)
    return SDF(lo, h, g)

@nb.njit(cache=True, fastmath=True)
def _samp(px, py, pz, g, ox, oy, oz, ih, n):
    fx = (px - ox) * ih; fy = (py - oy) * ih; fz = (pz - oz) * ih
    X, Y, Z = g.shape
    if fx < 0 or fy < 0 or fz < 0 or fx >= X - 1.001 or fy >= Y - 1.001 or fz >= Z - 1.001: n[0] = 0; n[1] = 0; n[2] = 1; return 1.
    i = int(fx); j = int(fy); k = int(fz); fx -= i; fy -= j; fz -= k
    a000 = g[i, j, k]; a001 = g[i, j, k + 1]; a010 = g[i, j + 1, k]; a011 = g[i, j + 1, k + 1]; a100 = g[i + 1, j, k]; a101 = g[i + 1, j, k + 1]; a110 = g[i + 1, j + 1, k]; a111 = g[i + 1, j + 1, k + 1]
    c00 = a000 + (a100 - a000) * fx; c01 = a001 + (a101 - a001) * fx; c10 = a010 + (a110 - a010) * fx; c11 = a011 + (a111 - a011) * fx
    c0 = c00 + (c10 - c00) * fy; c1 = c01 + (c11 - c01) * fy; d = c0 + (c1 - c0) * fz
    gx = ((a100 - a000) * (1 - fy) + (a110 - a010) * fy) * (1 - fz) + ((a101 - a001) * (1 - fy) + (a111 - a011) * fy) * fz
    gy = (c10 - c00) * (1 - fz) + (c11 - c01) * fz; gz = c1 - c0
    l = (gx * gx + gy * gy + gz * gz) ** .5 + 1e-12; n[0] = gx / l; n[1] = gy / l; n[2] = gz / l; return d

@nb.njit(cache=True)
def _sample_many(p, g, org, h, d, nn):
    n = np.zeros(3)
    for i in range(len(p)): d[i] = _samp(p[i, 0], p[i, 1], p[i, 2], g, org[0], org[1], org[2], 1 / h, n); nn[i] = n

# ---------------------------------------------------------------- solver
@nb.njit(cache=True)
def _pairs(x, xr, r, rex, sgrp):
    """candidate pairs closer than r that are not neighbours in the reference state (hash grid)"""
    n = len(x); ih = 1 / r; mn = np.array([x[:, 0].min(), x[:, 1].min(), x[:, 2].min()]) - r; H = 1 << 17; head = np.full(H, -1, np.int64); nxt = np.full(n, -1, np.int64); cell = np.empty((n, 3), np.int64); out = []
    for i in range(n):
        for k in range(3): cell[i, k] = int((x[i, k] - mn[k]) * ih)
        q = (cell[i, 0] * 73856093 ^ cell[i, 1] * 19349663 ^ cell[i, 2] * 83492791) & (H - 1); nxt[i] = head[q]; head[q] = i
    r2 = r * r; re2 = rex * rex
    for i in range(n):
        for a in range(-1, 2):
            for b in range(-1, 2):
                for c in range(-1, 2):
                    q = ((cell[i, 0] + a) * 73856093 ^ (cell[i, 1] + b) * 19349663 ^ (cell[i, 2] + c) * 83492791) & (H - 1); j = head[q]
                    while j >= 0:
                        if j > i and sgrp[i] >= 0 and sgrp[j] >= 0:
                            d = (x[i, 0] - x[j, 0]) ** 2 + (x[i, 1] - x[j, 1]) ** 2 + (x[i, 2] - x[j, 2]) ** 2
                            if d < r2 and (xr[i, 0] - xr[j, 0]) ** 2 + (xr[i, 1] - xr[j, 1]) ** 2 + (xr[i, 2] - xr[j, 2]) ** 2 > re2: out.append((i, j))
                        j = nxt[j]
    if len(out) == 0: return np.zeros((0, 2), np.int64)
    return np.array(out)

@nb.njit(cache=True, fastmath=True)
def _step(x, v, w, ei, ej, rest, comp, g, org, h, thick, mu, grav, dt, nsub, damp, ti, tx, tk, maxd, sg, lim, prs, pr, wind, limk, lim2, g2, ss, sl):
    n = len(x); p = x.copy(); nn = np.zeros(3); ih = 1 / h; a2 = 1 / (dt * dt); m = len(ei)
    for s in range(nsub):
        for i in range(n):
            if w[i] > 0:
                v[i, 0] = v[i, 0] * damp + wind[i, 0] * dt; v[i, 1] = v[i, 1] * damp + wind[i, 1] * dt; v[i, 2] = v[i, 2] * damp + (wind[i, 2] - grav) * dt
            else: v[i, 0] = 0; v[i, 1] = 0; v[i, 2] = 0
            for k in range(3): p[i, k] = x[i, k]; x[i, k] += v[i, k] * dt
        for c in range(m):
            i = ei[c]; j = ej[c]; wi = w[i]; wj = w[j]; q = wi + wj
            if q == 0: continue
            dx = x[i, 0] - x[j, 0]; dy = x[i, 1] - x[j, 1]; dz = x[i, 2] - x[j, 2]; l = (dx * dx + dy * dy + dz * dz) ** .5 + 1e-12
            cc = comp[c]; C = l - rest[c]
            if cc < 0:                       # one-sided (only resists stretching beyond the rest length)
                if C <= 0: continue
                cc = -cc
            la = -C / (q + cc * a2) / l; dx *= la; dy *= la; dz *= la
            x[i, 0] += wi * dx; x[i, 1] += wi * dy; x[i, 2] += wi * dz; x[j, 0] -= wj * dx; x[j, 1] -= wj * dy; x[j, 2] -= wj * dz
        for c in range(len(ti)):
            i = ti[c]; k_ = tk[c]
            for k in range(3): x[i, k] += (tx[c, k] - x[i, k]) * k_
        if pr > 0:                           # keep a minimum distance between folds / layers of the same garment
            for c in range(len(prs)):
                i = prs[c, 0]; j = prs[c, 1]; dx = x[i, 0] - x[j, 0]; dy = x[i, 1] - x[j, 1]; dz = x[i, 2] - x[j, 2]; l2 = dx * dx + dy * dy + dz * dz
                if l2 < pr * pr:
                    l = l2 ** .5 + 1e-12; q = w[i] + w[j]
                    if q > 0: la = (pr - l) / l / q * .5; x[i, 0] += w[i] * la * dx; x[i, 1] += w[i] * la * dy; x[i, 2] += w[i] * la * dz; x[j, 0] -= w[j] * la * dx; x[j, 1] -= w[j] * la * dy; x[j, 2] -= w[j] * la * dz
        for i in range(n):
            if w[i] == 0: continue
            if sg[i] != 0 and sg[i] * x[i, 0] < lim[i]: x[i, 0] += (sg[i] * lim[i] - x[i, 0]) * limk
            if sg[i] != 0 and sg[i] * x[i, 0] > lim2[i]: x[i, 0] += (sg[i] * lim2[i] - x[i, 0]) * limk
            if ss[i] != 0:                   # separating field: this vertex stays on its side (sleeve / body)
                d = _samp(x[i, 0], x[i, 1], x[i, 2], g2, org[0], org[1], org[2], ih, nn)
                if ss[i] * d < sl[i] and abs(d) < .09:
                    o = sl[i] - ss[i] * d
                    if o > .0012: o = .0012
                    x[i, 0] += ss[i] * o * nn[0]; x[i, 1] += ss[i] * o * nn[1]; x[i, 2] += ss[i] * o * nn[2]
            d = _samp(x[i, 0], x[i, 1], x[i, 2], g, org[0], org[1], org[2], ih, nn)
            if d < thick[i]:
                o = thick[i] - d
                if o > .01: o = .01          # leave deep penetrations gently
                x[i, 0] += o * nn[0]; x[i, 1] += o * nn[1]; x[i, 2] += o * nn[2]
                dx = x[i, 0] - p[i, 0]; dy = x[i, 1] - p[i, 1]; dz = x[i, 2] - p[i, 2]; q = dx * nn[0] + dy * nn[1] + dz * nn[2]; dx -= q * nn[0]; dy -= q * nn[1]; dz -= q * nn[2]; l = (dx * dx + dy * dy + dz * dz) ** .5 + 1e-12
                f = mu * (o + 2e-6) / l
                if f > 1: f = 1.
                x[i, 0] -= f * dx; x[i, 1] -= f * dy; x[i, 2] -= f * dz
            elif d > maxd[i] and d < .9:
                o = (d - maxd[i]) * .3; x[i, 0] -= o * nn[0]; x[i, 1] -= o * nn[1]; x[i, 2] -= o * nn[2]
        for i in range(n):
            for k in range(3): v[i, k] = (x[i, k] - p[i, k]) / dt

class Sim:
    """edges: list of (i, j, rest, compliance); units metre, kg, second. mass per vertex 1 -> compliance in m/N for unit mass"""
    def __init__(s, x, E, sdf, thick=.002, seed=0):
        s.x = np.array(x, 'f8'); n = len(s.x); s.v = np.zeros_like(s.x); s.w = np.ones(n); s.sdf = sdf; s.thick = np.full(n, thick, 'f8'); s.maxd = np.full(n, 9., 'f8'); s.sg = np.zeros(n); s.lim = np.zeros(n); s.lim2 = np.full(n, 9.); s.wind = np.zeros((n, 3))
        i, j, r, c = E; o = np.random.default_rng(seed).permutation(len(i)); s.ei, s.ej, s.rest1, s.comp = i[o].astype('i8'), j[o].astype('i8'), r[o].astype('f8').copy(), c[o].astype('f8').copy(); s.rest0 = np.linalg.norm(s.x[s.ei] - s.x[s.ej], axis=1); s.order = o
        s.ti = np.zeros(0, 'i8'); s.tx = np.zeros((0, 3)); s.tk = np.zeros(0); s.xr = s.x.copy(); s.pr = 0.; s.rex = .02; s.sgrp = np.zeros(n, 'i8'); s.mu = .35; s.limk = .5; s.sep = None; s.ss = np.zeros(n); s.sl = np.zeros(n)
    def pin(s, idx, pos, k=1.): s.ti = np.concatenate([s.ti, np.asarray(idx, 'i8')]); s.tx = np.concatenate([s.tx, np.asarray(pos, 'f8').reshape(-1, 3)]); s.tk = np.concatenate([s.tk, np.broadcast_to(np.asarray(k, 'f8'), len(idx)).copy()])
    def unpin(s): s.ti = np.zeros(0, 'i8'); s.tx = np.zeros((0, 3)); s.tk = np.zeros(0)
    def run(s, T, dt=1 / 1200, damp=.995, grav=9.81, k0=1., k1=1., block=24):
        """T seconds; k0->k1: blend of the rest lengths from the initial shape (0) to the pattern (1)"""
        nb_ = max(1, int(round(T / dt / block)))
        for b in range(nb_):
            k = k0 + (k1 - k0) * (b + 1) / nb_; rest = s.rest0 * (1 - k) + s.rest1 * k
            prs = _pairs(s.x, s.xr, s.pr * 2.2, s.rex, s.sgrp) if s.pr > 0 else np.zeros((0, 2), 'i8')
            if s.sep is not None: s.sep_update()
            _step(s.x, s.v, s.w, s.ei, s.ej, rest, s.comp, s.sdf.g, s.sdf.org, s.sdf.h, s.thick, s.mu, grav, dt, block, damp, s.ti, s.tx, s.tk, s.maxd, s.sg, s.lim, prs, s.pr, s.wind, s.limk, s.lim2, s.sdf.g if s.sep is None else s.sep.g, s.ss, s.sl)
        return s
    def separate(s, sdf, sign, seam, w, margin):
        """sign: +1 / -1 / 0 per vertex, seam: nearest seam vertex, w: 0 at the seam .. 1 away from it"""
        s.sep, s.ss0, s.sepv, s.sepw, s.sepm = sdf, sign.astype('f8'), seam, w, margin; s.ss = s.ss0.copy()
    def sep_update(s): F = s.sep(s.x)[0]; s.sl = s.sepw * s.sepm + (1 - s.sepw) * s.ss0 * F[s.sepv]; s.sl = np.minimum(s.sl, s.sepm); hz = np.clip((1.45 - s.x[:, 2]) / .06, 0, 1); s.sl = s.sl - (1 - hz) * .09
    def strain(s): l = np.linalg.norm(s.x[s.ei] - s.x[s.ej], axis=1); m = s.comp > -1; q = (l / s.rest1)[(s.comp >= 0) & (s.comp < 1e-6)]; return np.percentile(q, [1, 50, 99]).round(3)

# ---------------------------------------------------------------- pattern pieces
def bez(*P, n=60):
    """smooth curve through control polygon (Bezier of any degree)"""
    from math import comb
    P = np.array(P, 'f8'); t = np.linspace(0, 1, n)[:, None]; k = len(P) - 1; return sum(comb(k, i) * (1 - t) ** (k - i) * t ** i * P[i] for i in range(k + 1))
def poly(*P): return np.array(P, 'f8')
def join(*C): return np.concatenate([C[0]] + [c[1:] for c in C[1:]])
def arclen(C): return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
def at(C, s):
    """points at arc length s"""
    a = arclen(C); return np.stack([np.interp(s, a, C[:, k]) for k in range(C.shape[1])], 1)
def resample(C, n, corner=None, dens=None):
    """n+1 points evenly spaced; corner = list of (arc length, index) that must be hit exactly"""
    L = arclen(C)[-1]; ks = [(0., 0)] + list(corner or []) + [(L, n)]; s = np.interp(np.arange(n + 1), [k[1] for k in ks], [k[0] for k in ks]); return at(C, s)
def smoothcurve(C, it=10):
    C = C.copy()
    for _ in range(it): C[1:-1] = C[1:-1] * .5 + (C[:-2] + C[2:]) * .25
    return C
def fine(P, r):
    """insert r-1 points between neighbours with a smooth (Catmull-Rom) curve; original points stay"""
    if r == 1: return P.copy()
    P = np.asarray(P, 'f8'); Q = np.concatenate([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]]); out = []
    for i in range(len(P) - 1):
        a, b, c, d = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]
        for k in range(r): t = k / r; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out + [P[-1]])
def coons(bot, top, left, right):
    """bot/top: nu+1 points (left to right), left/right: nv+1 points (bottom to top) -> (nu+1, nv+1, dim)"""
    nu, nv = len(bot) - 1, len(left) - 1
    def par(C): a = arclen(C); return a / a[-1]
    ub, ut, vl, vr = par(bot), par(top), par(left), par(right); a, b = np.arange(nu + 1) / nu, np.arange(nv + 1) / nv
    u = ub[:, None] * (1 - b[None]) + ut[:, None] * b[None]; v = vl[None] * (1 - a[:, None]) + vr[None] * a[:, None]
    for _ in range(3): u = ub[:, None] * (1 - v) + ut[:, None] * v; v = vl[None] * (1 - u) + vr[None] * u
    u, v = u[..., None], v[..., None]
    P = (1 - v) * bot[:, None] + v * top[:, None] + (1 - u) * left[None] + u * right[None]
    return P - ((1 - u) * (1 - v) * bot[0] + u * (1 - v) * bot[-1] + (1 - u) * v * top[0] + u * v * top[-1])

class Mesh2:
    """set of grid pieces welded along seams. every piece: uv grid (nu+1,nv+1,2) in pattern metres, start positions (nu+1,nv+1,3)"""
    def __init__(s): s.p = []; s.names = {}; s.off = 0; s.pairs = []
    def add(s, name, uv, x3, flip=False):
        nu, nv = uv.shape[0] - 1, uv.shape[1] - 1; ids = s.off + np.arange((nu + 1) * (nv + 1)).reshape(nu + 1, nv + 1); s.off += ids.size; s.names[name] = len(s.p); s.p.append(dict(name=name, uv=uv, x=x3, ids=ids, flip=flip)); return ids
    def weld(s, a, b): a, b = np.asarray(a).ravel(), np.asarray(b).ravel(); assert len(a) == len(b), (len(a), len(b)); s.pairs += list(zip(a.tolist(), b.tolist()))
    def build(s):
        par = np.arange(s.off)
        def f(i):
            while par[i] != i: par[i] = par[par[i]]; i = par[i]
            return i
        for a, b in s.pairs: a, b = f(a), f(b); par[max(a, b)] = min(a, b)
        root = np.array([f(i) for i in range(s.off)]); u, inv = np.unique(root, return_inverse=True); s.n = len(u); s.vid = inv
        X = np.concatenate([p['x'].reshape(-1, 3) for p in s.p]); cnt = np.bincount(inv, minlength=s.n)[:, None]; s.x0 = np.stack([np.bincount(inv, X[:, k], s.n) for k in range(3)], 1) / cnt
        s.uvn = np.concatenate([p['uv'].reshape(-1, 2) for p in s.p]); Q, QN, pc = [], [], []
        for k, p in enumerate(s.p):
            i = p['ids']; q = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
            if not p['flip']: q = q[:, ::-1]
            QN.append(q); pc.append(np.full(len(q), k))
        s.qn = np.concatenate(QN); s.q = s.vid[s.qn]; s.qpiece = np.concatenate(pc); return s
    def edges(s, stretch=1e-8, shear=2e-7, bend=2e-5, seam_bend=2e-5, metric=None, scale=None, far=None):
        """constraints with rest lengths from the pattern. scale(piece name, uv mid points, direction 0|1) -> factor of the rest length"""
        I, J, R, C = [], [], [], []; MT = s.uvn if metric is None else metric       # metric: node positions (2D pattern or 3D) that give the rest lengths
        def put(a, b, uv, c, f=1.): I.append(s.vid[a].ravel()); J.append(s.vid[b].ravel()); R.append((np.linalg.norm(uv[a] - uv[b], axis=-1) * f).ravel()); C.append(np.broadcast_to(c, a.shape).ravel())
        for p in s.p:
            i = p['ids']; uv = s.uvn; fac = lambda a, b, d: 1. if scale is None else scale(p['name'], (uv[a] + uv[b]) / 2, d)
            st = p.get('stretch', stretch); bd = p.get('bend', bend); sh = p.get('shear', shear)
            put(i[:-1], i[1:], MT, st, fac(i[:-1], i[1:], 0)); put(i[:, :-1], i[:, 1:], MT, st, fac(i[:, :-1], i[:, 1:], 1))
            put(i[:-1, :-1], i[1:, 1:], MT, sh, fac(i[:-1, :-1], i[1:, 1:], 2)); put(i[1:, :-1], i[:-1, 1:], MT, sh, fac(i[1:, :-1], i[:-1, 1:], 2))
            if len(i) > 2: put(i[:-2], i[2:], MT, bd, fac(i[:-2], i[2:], 0))
            if i.shape[1] > 2: put(i[:, :-2], i[:, 2:], MT, bd, fac(i[:, :-2], i[:, 2:], 1))
            fk, fc = p.get('far', far) or (0, 0)          # wide springs: folds become larger and fewer
            if fk and len(i) > fk and i.shape[1] > fk: put(i[:-fk], i[fk:], MT, fc); put(i[:, :-fk], i[:, fk:], MT, fc)
        for a, m, b in getattr(s, 'sbend', []):      # bending across seams: a - seam - b
            a, m, b = [np.asarray(q).ravel() for q in (a, m[0], b)] if False else (np.asarray(a).ravel(), m, np.asarray(b).ravel()); ma, mb = np.asarray(m[0]).ravel(), np.asarray(m[1]).ravel()
            I.append(s.vid[a]); J.append(s.vid[b]); R.append(np.linalg.norm(MT[a] - MT[ma], axis=1) + np.linalg.norm(MT[b] - MT[mb], axis=1)); C.append(np.full(len(a), seam_bend))
        I, J, R, C = [np.concatenate(z) for z in (I, J, R, C)]; ok = I != J; return I[ok], J[ok], R[ok], C[ok]
    def seam(s, a, ma, mb, b):
        """weld ma to mb and add bending between the neighbour rows a and b"""
        s.weld(ma, mb); s.sbend = getattr(s, 'sbend', []); s.sbend.append((a, (ma, mb), b))

# ---------------------------------------------------------------- low poly fit
def fit_low(hi, x_hi, r, lam=.02, keep=None):
    """hi: Mesh2 whose grids are r times finer than the wanted low mesh. least-squares positions of the low vertices (bilinear interpolation of the grids) -> list of (ids of hi nodes used), positions per hi vertex id"""
    rows, cols, vals, rhs = [], [], [], []; nr = 0; used = np.zeros(hi.n, bool)
    for p in hi.p:
        i = hi.vid[p['ids']]; nu, nv = i.shape[0] - 1, i.shape[1] - 1; lo = i[::r, ::r]; used[lo] = True; a, b = np.meshgrid(np.arange(nu + 1), np.arange(nv + 1), indexing='ij'); ia, ib = np.minimum(a // r, nu // r - 1), np.minimum(b // r, nv // r - 1); fa, fb = (a - ia * r) / r, (b - ib * r) / r
        for da, db, w in ((0, 0, (1 - fa) * (1 - fb)), (1, 0, fa * (1 - fb)), (0, 1, (1 - fa) * fb), (1, 1, fa * fb)):
            m = w > 1e-9; rows.append((nr + (a * (nv + 1) + b))[m]); cols.append(lo[ia + da, ib + db][m]); vals.append(w[m])
        rhs.append(x_hi[i.ravel()]); nr += a.size
    A = sparse.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(nr, hi.n)); u = np.where(used)[0]; A = A[:, u]; Y = np.concatenate(rhs)
    L = sparse.identity(len(u)) * lam * 4; X = spsolve((A.T @ A + L).tocsc(), A.T @ Y + L @ x_hi[u]); out = np.full((hi.n, 3), np.nan); out[u] = X; return out, u

# ---------------------------------------------------------------- preview
def write_gltf(path, parts):
    """parts: dict(name, V, T, N?, UV?, color, tex, ntex, rough, metal, double) in Blender space (z up)"""
    buf = b''; views, acc, meshes, nodes, mats, texs, imgs = [], [], [], [], [], [], []
    def put(a, tgt, typ, ct, mm=False):
        nonlocal buf
        while len(buf) % 4: buf += b'\0'
        b = a.tobytes(); views.append(dict(buffer=0, byteOffset=len(buf), byteLength=len(b), target=tgt)); buf += b; d = dict(bufferView=len(views) - 1, componentType=ct, count=len(a) if typ != 'SCALAR' else a.size, type=typ)
        if mm: d['min'] = a.min(0).tolist(); d['max'] = a.max(0).tolist()
        acc.append(d); return len(acc) - 1
    def tex(p): imgs.append(dict(uri=os.path.relpath(p, os.path.dirname(os.path.abspath(path))))); texs.append(dict(source=len(imgs) - 1, sampler=0)); return dict(index=len(texs) - 1)
    up = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1).astype('f4')
    for p in parts:
        V, T = np.asarray(p['V'], 'f8'), np.asarray(p['T']); N = p.get('N'); N = vert_normals(V, T) if N is None else N; at_ = dict(POSITION=put(up(V), 34962, 'VEC3', 5126, True), NORMAL=put(up(N), 34962, 'VEC3', 5126))
        if p.get('UV') is not None: uv = np.asarray(p['UV'], 'f4').copy(); uv[:, 1] = 1 - uv[:, 1]; at_['TEXCOORD_0'] = put(uv, 34962, 'VEC2', 5126)
        m = dict(name=p['name'], doubleSided=bool(p.get('double', False)), pbrMetallicRoughness=dict(baseColorFactor=[*(p.get('color') or (1, 1, 1)), 1], roughnessFactor=p.get('rough', .8), metallicFactor=p.get('metal', 0.)))
        if p.get('tex'): m['pbrMetallicRoughness']['baseColorTexture'] = tex(p['tex'])
        if p.get('ntex'): m['normalTexture'] = tex(p['ntex'])
        if p.get('ormtex'): m['pbrMetallicRoughness']['metallicRoughnessTexture'] = tex(p['ormtex'])
        mats.append(m); meshes.append(dict(name=p['name'], primitives=[dict(attributes=at_, indices=put(T.astype('u4').ravel(), 34963, 'SCALAR', 5125), material=len(mats) - 1)])); nodes.append(dict(name=p['name'], mesh=len(meshes) - 1))
    g = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=meshes, materials=mats, accessors=acc, bufferViews=views, buffers=[dict(byteLength=len(buf), uri='data:application/octet-stream;base64,' + base64.b64encode(buf).decode())])
    if texs: g['textures'] = texs; g['images'] = imgs; g['samplers'] = [dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497)]
    json.dump(g, open(path, 'w'))
