"""Adaptive isotropic remeshing of a closed triangle mesh (split, collapse, flip, tangential smoothing, projection). Batch passes with independent sets, numba."""
from kit import *

@njit(cache=True)
def vf_csr(F, nv):
    c = np.zeros(nv + 1, np.int64)
    for i in range(F.shape[0]):
        for j in range(3): c[F[i, j] + 1] += 1
    for i in range(nv): c[i + 1] += c[i]
    p = c[:-1].copy(); a = np.empty(F.shape[0] * 3, np.int64)
    for i in range(F.shape[0]):
        for j in range(3): v = F[i, j]; a[p[v]] = i; p[v] += 1
    return c, a

def edges(F):
    e = np.concatenate([F[:, [1, 2]], F[:, [2, 0]], F[:, [0, 1]]]); s = np.sort(e, 1); n = int(F.max()) + 1; key = s[:, 0].astype(np.int64) * n + s[:, 1]; u, inv, cnt = np.unique(key, return_inverse=True, return_counts=True); return np.stack([u // n, u % n], 1), inv.reshape(3, -1).T, cnt      # edges, per face the edge opposite to corner j, number of faces

def split(V, F, S, lim=4 / 3):
    E, fe, cnt = edges(F); L = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1); h = .5 * (S[E[:, 0]] + S[E[:, 1]]); m = L > lim * h
    if not m.any(): return V, F, 0
    idx = np.full(len(E), -1); idx[m] = len(V) + np.arange(m.sum()); V2 = np.concatenate([V, .5 * (V[E[m, 0]] + V[E[m, 1]])]); q = idx[fe]; n = (q >= 0).sum(1); out = [F[n == 0]]
    for j in range(3):                                          # one split edge (opposite to corner j)
        k = (n == 1) & (q[:, j] >= 0); a, b, c = F[k, j], F[k, (j + 1) % 3], F[k, (j + 2) % 3]; x = q[k, j]; out += [np.stack([a, b, x], 1), np.stack([a, x, c], 1)]
        k = (n == 2) & (q[:, j] < 0); a, b, c = F[k, j], F[k, (j + 1) % 3], F[k, (j + 2) % 3]; x = q[k, (j + 1) % 3]; y = q[k, (j + 2) % 3]     # edges ca (x) and ab (y) are split
        d1 = np.linalg.norm(V2[y] - V2[c], axis=1); d2 = np.linalg.norm(V2[x] - V2[b], axis=1); w = d1 < d2
        out += [np.stack([a, y, x], 1), np.where(w[:, None], np.stack([y, b, c], 1), np.stack([y, b, x], 1)), np.where(w[:, None], np.stack([y, c, x], 1), np.stack([b, c, x], 1))]
    k = n == 3; a, b, c = F[k].T; x, y, z = q[k].T; out += [np.stack([a, z, y], 1), np.stack([z, b, x], 1), np.stack([y, x, c], 1), np.stack([x, y, z], 1)]
    return V2, np.concatenate(out), int(m.sum())

@njit(cache=True)
def _ring(F, c, a, v, buf):
    n = 0
    for i in range(c[v], c[v + 1]):
        f = a[i]
        for j in range(3):
            w = F[f, j]
            if w == v: continue
            for k in range(n):
                if buf[k] == w: break
            else:
                if n < buf.shape[0]: buf[n] = w; n += 1
    return n
@njit(cache=True)
def _nrm(p, q, r):
    a0 = q[0] - p[0]; a1 = q[1] - p[1]; a2 = q[2] - p[2]; b0 = r[0] - p[0]; b1 = r[1] - p[1]; b2 = r[2] - p[2]; return a1 * b2 - a2 * b1, a2 * b0 - a0 * b2, a0 * b1 - a1 * b0
@njit(cache=True)
def _collapse(V, F, S, E, order, bnd, lim, hi, mind):
    nv = V.shape[0]; c, a = vf_csr(F, nv); lock = np.zeros(nv, np.uint8); mp = np.arange(nv); dead = np.zeros(F.shape[0], np.uint8); ra = np.empty(64, np.int64); rb = np.empty(64, np.int64); cnt = 0
    for e in order:
        u = E[e, 0]; v = E[e, 1]
        if lock[u] or lock[v]: continue
        na = _ring(F, c, a, u, ra); nb_ = _ring(F, c, a, v, rb); ok = True
        for i in range(na):
            if lock[ra[i]]: ok = False; break
        if ok:
            for i in range(nb_):
                if lock[rb[i]]: ok = False; break
        if not ok: continue
        com = 0
        for i in range(na):
            for j in range(nb_):
                if ra[i] == rb[j]:
                    com += 1
                    if c[ra[i] + 1] - c[ra[i]] <= 3: ok = False
        edge_b = bnd[u] and bnd[v]
        if not ok or com != (1 if edge_b and _isb(F, c, a, u, v) else 2) or na + nb_ - com - 2 < 3 or na + nb_ > 22: continue
        if edge_b and not _isb(F, c, a, u, v): continue
        t = .5
        if bnd[u] and not bnd[v]: t = 0.
        elif bnd[v] and not bnd[u]: t = 1.
        p = np.array([V[u, 0] * (1 - t) + V[v, 0] * t, V[u, 1] * (1 - t) + V[v, 1] * t, V[u, 2] * (1 - t) + V[v, 2] * t]); s = .5 * (S[u] + S[v])
        for i in range(na):
            w = ra[i]
            if w != v and math.sqrt((V[w, 0] - p[0]) ** 2 + (V[w, 1] - p[1]) ** 2 + (V[w, 2] - p[2]) ** 2) > hi * .5 * (s + S[w]): ok = False; break
        if ok:
            for i in range(nb_):
                w = rb[i]
                if w != u and math.sqrt((V[w, 0] - p[0]) ** 2 + (V[w, 1] - p[1]) ** 2 + (V[w, 2] - p[2]) ** 2) > hi * .5 * (s + S[w]): ok = False; break
        if not ok: continue
        for x in (u, v):
            for i in range(c[x], c[x + 1]):
                f = a[i]; has = 0
                for j in range(3): has += (F[f, j] == u) + (F[f, j] == v)
                if has == 2: continue
                o = _nrm(V[F[f, 0]], V[F[f, 1]], V[F[f, 2]]); q0 = p if F[f, 0] == x else V[F[f, 0]]; q1 = p if F[f, 1] == x else V[F[f, 1]]; q2 = p if F[f, 2] == x else V[F[f, 2]]; n = _nrm(q0, q1, q2)
                lo = math.sqrt(o[0] ** 2 + o[1] ** 2 + o[2] ** 2) + 1e-20; ln = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2) + 1e-20
                if o[0] * n[0] + o[1] * n[1] + o[2] * n[2] < mind * lo * ln: ok = False; break
            if not ok: break
        if not ok: continue
        V[u] = p; S[u] = s; mp[v] = u; cnt += 1; lock[u] = 1; lock[v] = 1
        for i in range(na): lock[ra[i]] = 1
        for i in range(nb_): lock[rb[i]] = 1
        for i in range(c[v], c[v + 1]):
            f = a[i]
            for j in range(3):
                if F[f, j] == u: dead[f] = 1
    return mp, dead, cnt
@njit(cache=True)
def _isb(F, c, a, u, v):
    n = 0
    for i in range(c[u], c[u + 1]):
        f = a[i]
        for j in range(3):
            if F[f, j] == v: n += 1
    return n == 1
def compact(V, F, *arr):
    used = np.zeros(len(V), bool); used[F.ravel()] = True; m = np.cumsum(used) - 1; return (V[used], m[F]) + tuple(x[used] for x in arr)
def bverts(F, n):
    E, fe, cnt = edges(F); b = np.zeros(n, bool); b[E[cnt == 1].ravel()] = True; return b
def collapse(V, F, S, lim=.8, hi=4 / 3, mind=.35):
    E, fe, cnt = edges(F); L = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1); r = L / (.5 * (S[E[:, 0]] + S[E[:, 1]])); k = np.flatnonzero(r < lim); order = k[np.argsort(r[k])]
    b = np.zeros(len(V), bool); b[E[cnt == 1].ravel()] = True; V = V.copy(); S = S.copy(); mp, dead, n = _collapse(V, F, S, E, order, b, lim, hi, mind); F = mp[F[dead == 0]]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])]; V, F, S = compact(V, F, S); return V, F, S, n

@njit(cache=True)
def _flip(V, F, E, f1, f2, bnd, dela):
    nv = V.shape[0]; c, a = vf_csr(F, nv); val = np.empty(nv, np.int64); lock = np.zeros(nv, np.uint8); buf = np.empty(64, np.int64); n = 0
    for v in range(nv): val[v] = _ring(F, c, a, v, buf)
    for e in range(E.shape[0]):
        if f2[e] < 0: continue
        u = E[e, 0]; v = E[e, 1]; A = f1[e]; B = f2[e]; x = -1; y = -1
        for j in range(3):
            if F[A, j] != u and F[A, j] != v: x = F[A, j]
            if F[B, j] != u and F[B, j] != v: y = F[B, j]
        if lock[u] or lock[v] or lock[x] or lock[y] or x == y: continue
        if val[u] <= 3 or val[v] <= 3: continue
        for j in range(3):                                     # orient: A = (u, v, x)
            if F[A, j] == x: u = F[A, (j + 1) % 3]; v = F[A, (j + 2) % 3]
        if dela:
            def_ = _ang(V[x], V[u], V[v]) + _ang(V[y], V[u], V[v])
            if def_ <= math.pi + .02: continue
        else:
            tu = 4 if bnd[u] else 6; tv = 4 if bnd[v] else 6; tx = 4 if bnd[x] else 6; ty = 4 if bnd[y] else 6
            o = (val[u] - tu) ** 2 + (val[v] - tv) ** 2 + (val[x] - tx) ** 2 + (val[y] - ty) ** 2; w = (val[u] - 1 - tu) ** 2 + (val[v] - 1 - tv) ** 2 + (val[x] + 1 - tx) ** 2 + (val[y] + 1 - ty) ** 2
            if w >= o: continue
        k = _ring(F, c, a, x, buf); has = False
        for i in range(k):
            if buf[i] == y: has = True
        if has: continue
        n1 = _nrm(V[u], V[v], V[x]); n2 = _nrm(V[v], V[u], V[y]); m1 = _nrm(V[x], V[u], V[y]); m2 = _nrm(V[y], V[v], V[x]); s0 = n1[0] + n2[0]; s1 = n1[1] + n2[1]; s2 = n1[2] + n2[2]; ls = math.sqrt(s0 * s0 + s1 * s1 + s2 * s2) + 1e-20; bad = False
        for m in (m1, m2):
            lm = math.sqrt(m[0] ** 2 + m[1] ** 2 + m[2] ** 2) + 1e-20
            if m[0] * s0 + m[1] * s1 + m[2] * s2 < .6 * lm * ls or lm < 1e-3 * ls: bad = True
        if bad: continue
        F[A, 0] = x; F[A, 1] = u; F[A, 2] = y; F[B, 0] = y; F[B, 1] = v; F[B, 2] = x; lock[u] = lock[v] = lock[x] = lock[y] = 1; n += 1
    return n
@njit(cache=True)
def _ang(p, q, r):
    a = q - p; b = r - p; return math.acos(min(max((a[0] * b[0] + a[1] * b[1] + a[2] * b[2]) / (math.sqrt((a[0] ** 2 + a[1] ** 2 + a[2] ** 2) * (b[0] ** 2 + b[1] ** 2 + b[2] ** 2)) + 1e-20), -1.), 1.))
def flip(V, F, dela=False):
    E, fe, cnt = edges(F); f1 = np.full(len(E), -1); f2 = np.full(len(E), -1); fi = np.repeat(np.arange(len(F)), 3); e = fe.ravel(); f1[e[::-1]] = fi[::-1]; f2[e] = fi; f2[cnt != 2] = -1; b = np.zeros(len(V), bool); b[E[cnt == 1].ravel()] = True; F = F.copy(); n = _flip(V, F, E, f1, f2, b, dela); return F, n

@njit(cache=True)
def _smooth(V, F, S, N, bnd, lam):
    num = np.zeros_like(V); den = np.zeros(V.shape[0])
    for i in range(F.shape[0]):
        a, b, c = F[i]; n = _nrm(V[a], V[b], V[c]); ar = math.sqrt(n[0] ** 2 + n[1] ** 2 + n[2] ** 2) * .5; s = (S[a] + S[b] + S[c]) / 3; w = ar / (s * s * s) * s
        for j in range(3):
            g = (V[a, j] + V[b, j] + V[c, j]) / 3
            num[a, j] += w * g; num[b, j] += w * g; num[c, j] += w * g
        den[a] += w; den[b] += w; den[c] += w
    O = V.copy()
    for i in range(V.shape[0]):
        if bnd[i] or den[i] == 0: continue
        d0 = num[i, 0] / den[i] - V[i, 0]; d1 = num[i, 1] / den[i] - V[i, 1]; d2 = num[i, 2] / den[i] - V[i, 2]; k = d0 * N[i, 0] + d1 * N[i, 1] + d2 * N[i, 2]; O[i, 0] += lam * (d0 - k * N[i, 0]); O[i, 1] += lam * (d1 - k * N[i, 1]); O[i, 2] += lam * (d2 - k * N[i, 2])
    return O
def vnormals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V); [np.add.at(N, F[:, j], n) for j in range(3)]; return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-20)

def remesh(V, F, size, proj, iters=12, coarse=60, log=print):
    """size(P) -> edge length, proj(P) -> points on the surface"""
    V = np.asarray(V, float); F = np.asarray(F, np.int64); S = size(V)
    for k in range(coarse):                                    # from the dense grid mesh down to the wanted density
        V, F, S, n = collapse(V, F, S, lim=.75, hi=1.5, mind=.2)
        if k % 3 == 2: V = proj(V); S = size(V)
        if n < .004 * len(V): break
    log('coarse', len(V), len(F))
    for k in range(iters):
        last = k >= iters - 4; V, F, a = split(V, F, S); S = size(V); V, F, S, b = collapse(V, F, S); F, c = flip(V, F, last); F, c2 = flip(V, F, last)
        for q in range(2): V = proj(_smooth(V, F, S, vnormals(V, F), bverts(F, len(V)), .6))
        S = size(V)
    log('fine', len(V), len(F), 'last pass split/collapse/flip', a, b, c); return V, F
def quality(V, F):
    a = np.linalg.norm(V[F[:, 1]] - V[F[:, 0]], axis=1); b = np.linalg.norm(V[F[:, 2]] - V[F[:, 1]], axis=1); c = np.linalg.norm(V[F[:, 0]] - V[F[:, 2]], axis=1); s = (a + b + c) / 2; ar = np.sqrt(np.maximum(s * (s - a) * (s - b) * (s - c), 0)); return 4 * math.sqrt(3) * ar / (a * a + b * b + c * c + 1e-20)
