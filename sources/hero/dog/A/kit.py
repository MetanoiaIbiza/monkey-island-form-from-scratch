"""Sculpting kit for dog variant A: distance fields on a grid (numba), swept tubes, sheets, strokes, marching cubes, clay renderer.
Blender axes: x = the dog's left, y = back (the dog looks along -y), z = up. Metres."""
import sys, os
A = '/tmp/vedra/hero/dog/A'
sys.path.insert(0, A + '/site')
os.environ.setdefault('NUMBA_CACHE_DIR', A + '/cache/numba'); os.environ.setdefault('NUMBA_NUM_THREADS', '3')
import numpy as np, numba as nb, math
from numba import njit, prange
F4 = np.float32

# ---------------------------------------------------------------- grid
class Field:
    def __init__(s, lo, hi, h):
        s.lo = np.array(lo, np.float64); s.h = float(h); n = (np.ceil((np.array(hi) - s.lo) / h) + 1).astype(int)
        s.f = np.full(n, .2, F4); s.hi = s.lo + (n - 1) * h
    def box(s, lo, hi, pad):
        a = np.clip(np.floor((np.array(lo) - pad - s.lo) / s.h).astype(int), 0, np.array(s.f.shape)); b = np.clip(np.ceil((np.array(hi) + pad - s.lo) / s.h).astype(int) + 1, 0, np.array(s.f.shape)); return a, b
    def ax(s, i): return s.lo[i] + s.h * np.arange(s.f.shape[i])
    def grids(s): return s.ax(0)[:, None, None].astype(F4), s.ax(1)[None, :, None].astype(F4), s.ax(2)[None, None, :].astype(F4)

@njit(inline='always')
def _smin(a, b, k):
    """quartic smooth minimum (continuous curvature); k as in the quadratic form: k/4 is added where a = b"""
    if k <= 0: return min(a, b)
    k *= 1.3333333; h = max(k - abs(a - b), 0.) / k
    return min(a, b) - h * h * h * (4 - h) * k * .0625
@njit(inline='always')
def _op(a, d, k, op):
    if op == 0: return _smin(a, d, k)
    if op == 1: return -_smin(-a, d, k)          # subtract
    return -_smin(-a, -d, k)                     # intersect

@njit(parallel=True, cache=True, fastmath=True)
def _ell(f, lo, h, a, b, c, M, r, n, k, op):
    for i in prange(a[0], b[0]):
        x = lo[0] + h * i - c[0]
        for j in range(a[1], b[1]):
            y = lo[1] + h * j - c[1]
            for l in range(a[2], b[2]):
                z = lo[2] + h * l - c[2]
                p = abs(M[0, 0] * x + M[1, 0] * y + M[2, 0] * z); q = abs(M[0, 1] * x + M[1, 1] * y + M[2, 1] * z); w = abs(M[0, 2] * x + M[1, 2] * y + M[2, 2] * z)
                if n == 2.:
                    k0 = math.sqrt((p / r[0]) ** 2 + (q / r[1]) ** 2 + (w / r[2]) ** 2); k1 = math.sqrt((p / r[0] ** 2) ** 2 + (q / r[1] ** 2) ** 2 + (w / r[2] ** 2) ** 2) + 1e-9
                    d = k0 * (k0 - 1) / k1
                else:
                    u = (p / r[0]) ** n + (q / r[1]) ** n + (w / r[2]) ** n; k0 = u ** (1 / n) + 1e-9
                    g = k0 ** (1 - n); gx = g * (p / r[0]) ** (n - 1) / r[0]; gy = g * (q / r[1]) ** (n - 1) / r[1]; gz = g * (w / r[2]) ** (n - 1) / r[2]; d = (k0 - 1) / (math.sqrt(gx * gx + gy * gy + gz * gz) + 1e-9)
                if k0 < .2: d = -min(r[0], r[1], r[2]) * (1 - k0)
                f[i, j, l] = _op(f[i, j, l], d, k, op)

def ortho(zdir, up=(0, 0, 1)):
    """columns x,y,z : z along zdir, y as close as possible to up"""
    z = np.array(zdir, float); z /= np.linalg.norm(z); x = np.cross(up, z); x /= np.linalg.norm(x); return np.stack([x, np.cross(z, x), z], 1)

def ell(F, c, r, k=.02, op=0, M=None, n=2.):
    c = np.array(c, float); r = np.array(r, float); M = np.eye(3) if M is None else np.array(M, float); e = np.sqrt(((M * r) ** 2).sum(1)) if n <= 2 else np.abs(M) @ r
    a, b = F.box(c - e, c + e, max(k, 0) * 1.7 + .014)
    if (b > a).all(): _ell(F.f, F.lo, F.h, a, b, c, M, r, float(n), float(k), op)

@njit(cache=True, fastmath=True)
def _tube_d(x, y, z, S, cap0, cap1):
    """S rows: cx cy cz  tx ty tz  lx ly lz  rl ra rb n   (ra on the side of +(t x l) , rb on the other)"""
    m = S.shape[0]; best = 1e9; bi = 0; bt = 0.
    for i in range(m - 1):
        ax = S[i, 0]; ay = S[i, 1]; az = S[i, 2]; bx = S[i + 1, 0] - ax; by = S[i + 1, 1] - ay; bz = S[i + 1, 2] - az
        t = ((x - ax) * bx + (y - ay) * by + (z - az) * bz) / (bx * bx + by * by + bz * bz + 1e-12); tt = min(max(t, 0.), 1.)
        dx = x - ax - tt * bx; dy = y - ay - tt * by; dz = z - az - tt * bz; d = dx * dx + dy * dy + dz * dz
        if d < best: best = d; bi = i; bt = tt
    sq = bi + bt
    for _ in range(5):                                  # foot point with a continuous tangent: no ripples on the inside of a bend
        i = min(int(sq), m - 2); t = sq - i; u = 1 - t
        tx = S[i, 3] * u + S[i + 1, 3] * t; ty = S[i, 4] * u + S[i + 1, 4] * t; tz = S[i, 5] * u + S[i + 1, 5] * t
        g = (x - S[i, 0] * u - S[i + 1, 0] * t) * tx + (y - S[i, 1] * u - S[i + 1, 1] * t) * ty + (z - S[i, 2] * u - S[i + 1, 2] * t) * tz
        sl = math.sqrt((S[i + 1, 0] - S[i, 0]) ** 2 + (S[i + 1, 1] - S[i, 1]) ** 2 + (S[i + 1, 2] - S[i, 2]) ** 2) + 1e-9
        sq = min(max(sq + .85 * g / sl, 0.), m - 1.0)
    i = min(int(sq), m - 2); t = sq - i; u = 1 - t
    px = x - (S[i, 0] * u + S[i + 1, 0] * t); py = y - (S[i, 1] * u + S[i + 1, 1] * t); pz = z - (S[i, 2] * u + S[i + 1, 2] * t)
    tx = S[i, 3] * u + S[i + 1, 3] * t; ty = S[i, 4] * u + S[i + 1, 4] * t; tz = S[i, 5] * u + S[i + 1, 5] * t; q = 1 / math.sqrt(tx * tx + ty * ty + tz * tz); tx *= q; ty *= q; tz *= q
    lx = S[i, 6] * u + S[i + 1, 6] * t; ly = S[i, 7] * u + S[i + 1, 7] * t; lz = S[i, 8] * u + S[i + 1, 8] * t; e = lx * tx + ly * ty + lz * tz; lx -= e * tx; ly -= e * ty; lz -= e * tz; q = 1 / math.sqrt(lx * lx + ly * ly + lz * lz); lx *= q; ly *= q; lz *= q
    nx = ty * lz - tz * ly; ny = tz * lx - tx * lz; nz = tx * ly - ty * lx
    p = abs(px * lx + py * ly + pz * lz); s = px * nx + py * ny + pz * nz; a = px * tx + py * ty + pz * tz
    rl = S[i, 9] * u + S[i + 1, 9] * t; ra = S[i, 10] * u + S[i + 1, 10] * t; rb = S[i, 11] * u + S[i + 1, 11] * t; n = S[i, 12] * u + S[i + 1, 12] * t
    w = .5 + .5 * min(max(s / (.08 * (ra + rb)), -1.), 1.); rs = ra * w + rb * (1 - w); s = abs(s); ac = 0.
    if sq <= 0 and a < 0: ac = -a / cap0
    elif sq >= m - 1 and a > 0: ac = a / cap1
    g0 = (p / rl) ** n + (s / rs) ** n + ac ** n; k0 = g0 ** (1 / n) + 1e-9; g = k0 ** (1 - n); cp = cap0 if sq <= 0 else cap1
    gx = g * (p / rl) ** (n - 1) / rl; gy = g * (s / rs) ** (n - 1) / rs; gz = g * ac ** (n - 1) / cp if ac > 0 else 0.
    if k0 < .25: return -min(rl, rs) * (1 - k0)
    return (k0 - 1) / (math.sqrt(gx * gx + gy * gy + gz * gz) + 1e-9)

@njit(parallel=True, cache=True, fastmath=True)
def _tube(f, lo, h, a, b, S, cap0, cap1, k, op, mirror):
    for i in prange(a[0], b[0]):
        x = lo[0] + h * i
        for j in range(a[1], b[1]):
            y = lo[1] + h * j
            for l in range(a[2], b[2]):
                f[i, j, l] = _op(f[i, j, l], _tube_d(x, y, lo[2] + h * l, S, cap0, cap1), k, op)

def pchip(t, v, q):
    from scipy.interpolate import PchipInterpolator
    return PchipInterpolator(t, v, axis=0)(q)
def catmull(P, n=40, alpha=.5):
    """smooth curve through the points, n samples; returns (points, parameter in station units)"""
    P = np.array(P, float); d = np.maximum(np.linalg.norm(np.diff(P[:, :3], axis=0), axis=1), 1e-6) ** alpha; t = np.concatenate([[0], np.cumsum(d)])
    from scipy.interpolate import CubicSpline
    q = np.linspace(0, t[-1], n); m = len(P)
    if m == 2: return P[0] + (P[1] - P[0]) * (q / t[-1])[:, None], q / t[-1]
    # finite-difference tangents (non-uniform), hermite
    T = np.zeros_like(P); T[1:-1] = ((P[1:-1] - P[:-2]) / d[:-1, None] * d[1:, None] + (P[2:] - P[1:-1]) / d[1:, None] * d[:-1, None]) / (d[1:] + d[:-1])[:, None]; T[0] = (P[1] - P[0]) / d[0] * 1.5 - T[1] * .5; T[-1] = (P[-1] - P[-2]) / d[-1] * 1.5 - T[-2] * .5
    i = np.clip(np.searchsorted(t, q, 'right') - 1, 0, m - 2); u = ((q - t[i]) / d[i])[:, None]; h = d[i][:, None]
    return (2 * u ** 3 - 3 * u ** 2 + 1) * P[i] + (u ** 3 - 2 * u ** 2 + u) * h * T[i] + (-2 * u ** 3 + 3 * u ** 2) * P[i + 1] + (u ** 3 - u ** 2) * h * T[i + 1], i + u[:, 0]

def tube(F, st, k=.02, op=0, cap=(None, None), lat=(1, 0, 0), n=2., samples=36):
    """st: stations [(x,y,z), r_lateral, r_a, r_b(, exponent)]. r_a = radius on the side of +(tangent x lateral), r_b = other side.
    With lat = +x: for a tangent pointing down (legs, hip -> foot) side a is the front (-y, towards the head)."""
    C = np.array([s[0] for s in st], float); R = np.array([[s[1], s[2], s[3], (s[4] if len(s) > 4 else n)] for s in st], float); P, q = catmull(C, samples); r = pchip(np.arange(len(st)), R, q) if len(st) > 2 else R[0] + (R[1] - R[0]) * q[:, None]
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); L = np.tile(np.array(lat, float), (len(P), 1)); S = np.concatenate([P, T, L, r], 1)
    c0 = cap[0] or min(R[0, :3]); c1 = cap[1] or min(R[-1, :3]); m = r[:, :3].max(1)[:, None] + 0; lo = (P - m).min(0); hi = (P + m).max(0); lo = np.minimum(lo, np.minimum(P[0] - T[0] * c0, P[-1] + T[-1] * c1) - .004); hi = np.maximum(hi, np.maximum(P[0] - T[0] * c0, P[-1] + T[-1] * c1) + .004)
    a, b = F.box(lo, hi, max(k, 0) * 1.7 + .014)
    if (b > a).all(): _tube(F.f, F.lo, F.h, a, b, S, float(c0), float(c1), float(k), op, 0)

@njit(parallel=True, cache=True, fastmath=True)
def _cloud(f, lo, h, a, b, P, R, k, op):
    """union of spheres centred on a dense point set (thin sheets, strands)"""
    for i in prange(a[0], b[0]):
        x = lo[0] + h * i
        for j in range(a[1], b[1]):
            y = lo[1] + h * j
            for l in range(a[2], b[2]):
                z = lo[2] + h * l; best = 1e9
                for m in range(P.shape[0]):
                    d = (x - P[m, 0]) ** 2 + (y - P[m, 1]) ** 2 + (z - P[m, 2]) ** 2
                    if d < best * best or best < 0:
                        e = math.sqrt(d) - R[m]
                        if e < best: best = e
                f[i, j, l] = _op(f[i, j, l], best, k, op)

@njit(parallel=True, cache=True, fastmath=True)
def _tris_d(P, A, B, C, Ra, Rb, Rc, maxd):
    """distance from points to a triangle soup with thickness interpolated over each triangle (brute force)"""
    n = P.shape[0]; out = np.empty(n, np.float32)
    for i in prange(n):
        px = P[i, 0]; py = P[i, 1]; pz = P[i, 2]; best = maxd
        for t in range(A.shape[0]):
            ax = px - A[t, 0]; ay = py - A[t, 1]; az = pz - A[t, 2]
            e0x = B[t, 0] - A[t, 0]; e0y = B[t, 1] - A[t, 1]; e0z = B[t, 2] - A[t, 2]; e1x = C[t, 0] - A[t, 0]; e1y = C[t, 1] - A[t, 1]; e1z = C[t, 2] - A[t, 2]
            a = e0x * e0x + e0y * e0y + e0z * e0z; b = e0x * e1x + e0y * e1y + e0z * e1z; c = e1x * e1x + e1y * e1y + e1z * e1z
            # cheap reject by bounding sphere
            rr = math.sqrt(max(a, c)) + max(Ra[t], Rb[t], Rc[t]); dd = ax * ax + ay * ay + az * az; lim = best + rr
            if lim < 0 or dd > lim * lim: continue
            d = -(e0x * ax + e0y * ay + e0z * az); e = -(e1x * ax + e1y * ay + e1z * az); det = a * c - b * b; s = b * e - c * d; q = b * d - a * e
            if s + q <= det:
                if s < 0:
                    if q < 0:
                        if d < 0: q = 0.; s = 1. if -d >= a else -d / a
                        else:
                            s = 0.; q = 0. if e >= 0 else (1. if -e >= c else -e / c)
                    else: s = 0.; q = 0. if e >= 0 else (1. if -e >= c else -e / c)
                elif q < 0: q = 0.; s = 0. if d >= 0 else (1. if -d >= a else -d / a)
                else: s /= det + 1e-20; q /= det + 1e-20
            else:
                if s < 0:
                    t0 = b + d; t1 = c + e
                    if t1 > t0: nu = t1 - t0; de = a - 2 * b + c; s = 1. if nu >= de else nu / de; q = 1 - s
                    else: s = 0.; q = 1. if t1 <= 0 else (0. if e >= 0 else -e / c)
                elif q < 0:
                    t0 = b + e; t1 = a + d
                    if t1 > t0: nu = t1 - t0; de = a - 2 * b + c; q = 1. if nu >= de else nu / de; s = 1 - q
                    else: q = 0.; s = 1. if t1 <= 0 else (0. if d >= 0 else -d / a)
                else:
                    nu = (c + e) - (b + d)
                    if nu <= 0: s = 0.
                    else: de = a - 2 * b + c; s = 1. if nu >= de else nu / de
                    q = 1 - s
            rx = ax - s * e0x - q * e1x; ry = ay - s * e0y - q * e1y; rz = az - s * e0z - q * e1z
            v = math.sqrt(rx * rx + ry * ry + rz * rz) - (Ra[t] * (1 - s - q) + Rb[t] * s + Rc[t] * q)
            if v < best: best = v
        out[i] = best
    return out

def sheet(F, G, R, k=.004, op=0, pad=.012):
    """G: (m,n,3) grid of points of an open surface, R: (m,n) half thickness -> rounded sheet"""
    m, n = G.shape[:2]; i = np.arange(m * n).reshape(m, n); q = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)]); V = G.reshape(-1, 3); r = R.reshape(-1)
    lo = V.min(0) - r.max(); hi = V.max(0) + r.max(); a, b = F.box(lo, hi, k + pad); sl = tuple(slice(a[t], b[t]) for t in range(3)); X, Y, Z = np.meshgrid(*[F.ax(t)[sl[t]] for t in range(3)], indexing='ij'); P = np.stack([X, Y, Z], -1).reshape(-1, 3)
    d = _tris_d(P, V[q[:, 0]], V[q[:, 1]], V[q[:, 2]], r[q[:, 0]], r[q[:, 1]], r[q[:, 2]], pad + k).reshape(X.shape); _merge(F.f, a, b, d, float(k), op)
@njit(parallel=True, cache=True)
def _merge(f, a, b, d, k, op):
    for i in prange(a[0], b[0]):
        for j in range(a[1], b[1]):
            for l in range(a[2], b[2]): f[i, j, l] = _op(f[i, j, l], d[i - a[0], j - a[1], l - a[2]], k, op)

@njit(parallel=True, cache=True, fastmath=True)
def _stroke(f, lo, h, a, b, P, W, D, band):
    for i in prange(a[0], b[0]):
        x = lo[0] + h * i
        for j in range(a[1], b[1]):
            y = lo[1] + h * j
            for l in range(a[2], b[2]):
                v = f[i, j, l]
                if abs(v) > band: continue
                z = lo[2] + h * l; best = 1e9; w = 1.; dp = 0.
                for m in range(P.shape[0] - 1):
                    bx = P[m + 1, 0] - P[m, 0]; by = P[m + 1, 1] - P[m, 1]; bz = P[m + 1, 2] - P[m, 2]; t = ((x - P[m, 0]) * bx + (y - P[m, 1]) * by + (z - P[m, 2]) * bz) / (bx * bx + by * by + bz * bz + 1e-12); t = min(max(t, 0.), 1.)
                    dx = x - P[m, 0] - t * bx; dy = y - P[m, 1] - t * by; dz = z - P[m, 2] - t * bz; ww = W[m] * (1 - t) + W[m + 1] * t; q = (dx * dx + dy * dy + dz * dz) / (ww * ww)
                    if q < best: best = q; dp = D[m] * (1 - t) + D[m + 1] * t
                if best < 9: f[i, j, l] = v + dp * math.exp(-best)
def stroke(F, pts, w, d, n=24, band=.02):
    """soft stroke along a curve: d > 0 cuts a groove, d < 0 raises a ridge. w,d: numbers or one per point"""
    P, q = catmull(pts, n); ix = np.arange(len(pts)); W = np.interp(q, ix, np.broadcast_to(w, len(pts)).astype(float)); D = np.interp(q, ix, np.broadcast_to(d, len(pts)).astype(float)); a, b = F.box(P.min(0), P.max(0), 3 * W.max())
    if (b > a).all(): _stroke(F.f, F.lo, F.h, a, b, P, W, D, float(band))

def patch(F, c, M, R, ins, outs, depth=.045):
    """pull the surface near c onto a sphere of radius R that touches c (frame M: columns a, b, n; n = outward). ins/outs: half widths (-a, +a, -b, +b) with full weight / where the influence ends"""
    c = np.array(c, float); a, b = F.box(c - max(outs) - .005, c + max(outs) + .005, 0); sl = tuple(slice(a[i], b[i]) for i in range(3)); P = np.stack(np.meshgrid(*[F.ax(i)[sl[i]] for i in range(3)], indexing='ij'), -1)
    if not P.size: return
    q = (P - c) @ M; u = np.where(q[..., 0] < 0, (-q[..., 0] - ins[0]) / (outs[0] - ins[0]), (q[..., 0] - ins[1]) / (outs[1] - ins[1])); v = np.where(q[..., 1] < 0, (-q[..., 1] - ins[2]) / (outs[2] - ins[2]), (q[..., 1] - ins[3]) / (outs[3] - ins[3]))
    r = np.sqrt(np.clip(u, 0, None) ** 2 + np.clip(v, 0, None) ** 2); r = np.clip(r, 0, 1); w = 1 - r ** 3 * (r * (r * 6 - 15) + 10); w = w * (1 - sstep(depth * .6, depth, np.abs(q[..., 2]))); d = np.sqrt(q[..., 0] ** 2 + q[..., 1] ** 2 + (q[..., 2] + R) ** 2) - R; F.f[sl] = (F.f[sl] * (1 - w) + d * w).astype(F4)
def mx(p): p = np.array(p, float); q = p.copy(); q[..., 0] *= -1; return q

# ---------------------------------------------------------------- sampling
@njit(parallel=True, cache=True, fastmath=True)
def _sample(f, lo, h, P, grad):
    n = P.shape[0]; out = np.empty((n, 4), np.float32); nx, ny, nz = f.shape
    for i in prange(n):
        u = (P[i, 0] - lo[0]) / h; v = (P[i, 1] - lo[1]) / h; w = (P[i, 2] - lo[2]) / h
        u = min(max(u, 0.), nx - 1.001); v = min(max(v, 0.), ny - 1.001); w = min(max(w, 0.), nz - 1.001)
        a = int(u); b = int(v); c = int(w); u -= a; v -= b; w -= c
        c000 = f[a, b, c]; c100 = f[a + 1, b, c]; c010 = f[a, b + 1, c]; c110 = f[a + 1, b + 1, c]; c001 = f[a, b, c + 1]; c101 = f[a + 1, b, c + 1]; c011 = f[a, b + 1, c + 1]; c111 = f[a + 1, b + 1, c + 1]
        x00 = c000 + (c100 - c000) * u; x10 = c010 + (c110 - c010) * u; x01 = c001 + (c101 - c001) * u; x11 = c011 + (c111 - c011) * u; y0 = x00 + (x10 - x00) * v; y1 = x01 + (x11 - x01) * v
        out[i, 0] = y0 + (y1 - y0) * w
        if grad:
            out[i, 3] = (y1 - y0) / h; out[i, 2] = ((x10 - x00) * (1 - w) + (x11 - x01) * w) / h
            out[i, 1] = (((c100 - c000) * (1 - v) + (c110 - c010) * v) * (1 - w) + ((c101 - c001) * (1 - v) + (c111 - c011) * v) * w) / h
    return out
def sample(F, P, grad=False): r = _sample(F.f, F.lo, F.h, np.asarray(P, np.float64), grad); return r if grad else r[:, 0]
def normal(F, P, e=None):
    """smooth outward normal by central differences over +-e"""
    e = e or F.h; P = np.asarray(P, np.float64); g = np.stack([sample(F, P + np.eye(3)[i] * e) - sample(F, P - np.eye(3)[i] * e) for i in range(3)], 1) / (2 * e); m = np.linalg.norm(g, axis=1, keepdims=True); return g / (m + 1e-9), m[:, 0]
def project(F, P, it=6, e=None):
    P = np.array(P, np.float64)
    for _ in range(it): N, m = normal(F, P, e); d = sample(F, P); P -= N * np.clip(d / np.maximum(m, .3), -.01, .01)[:, None]
    return P
def blur(F, s, lo=None, hi=None):
    from scipy.ndimage import gaussian_filter
    F.f = gaussian_filter(F.f, s / F.h).astype(F4)

def march(F):
    from skimage.measure import marching_cubes
    v, t, _, _ = marching_cubes(F.f, 0, allow_degenerate=False); v = v * F.h + F.lo; return v, t.copy()

# ---------------------------------------------------------------- value noise
_R = np.random.RandomState(7).rand(64, 64, 64).astype(F4)
@njit(parallel=True, cache=True, fastmath=True)
def _noise(P, s, R, ox, oy, oz):
    n = P.shape[0]; out = np.empty(n, np.float32)
    for i in prange(n):
        x = P[i, 0] * s + ox; y = P[i, 1] * s + oy; z = P[i, 2] * s + oz; a = math.floor(x); b = math.floor(y); c = math.floor(z); u = x - a; v = y - b; w = z - c; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); w = w * w * (3 - 2 * w); a = int(a) & 63; b = int(b) & 63; c = int(c) & 63; a1 = (a + 1) & 63; b1 = (b + 1) & 63; c1 = (c + 1) & 63
        x00 = R[a, b, c] * (1 - u) + R[a1, b, c] * u; x10 = R[a, b1, c] * (1 - u) + R[a1, b1, c] * u; x01 = R[a, b, c1] * (1 - u) + R[a1, b, c1] * u; x11 = R[a, b1, c1] * (1 - u) + R[a1, b1, c1] * u
        out[i] = ((x00 * (1 - v) + x10 * v) * (1 - w) + (x01 * (1 - v) + x11 * v) * w) * 2 - 1
    return out
def noise(P, s, o=(31.7, 17.3, 5.1)): return _noise(np.ascontiguousarray(P, np.float64), float(s), _R, float(o[0]), float(o[1]), float(o[2]))
def fbm(P, s, n=3, o=(31.7, 17.3, 5.1)): return sum(noise(P, s * 2 ** i, (o[0] + 7.7 * i, o[1] + 3.1 * i, o[2] + 5.3 * i)) * .5 ** i for i in range(n)) / sum(.5 ** i for i in range(n))
def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def lin(h):
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]); return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)

# ---------------------------------------------------------------- clay renderer
@njit(cache=True, fastmath=True)
def _raster(P, T, W, H, zb, ib, bc):
    for t in range(T.shape[0]):
        a, b, c = T[t]
        x0 = P[a, 0]; y0 = P[a, 1]; x1 = P[b, 0]; y1 = P[b, 1]; x2 = P[c, 0]; y2 = P[c, 1]
        if P[a, 2] <= 0 or P[b, 2] <= 0 or P[c, 2] <= 0: continue
        ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(ar) < 1e-12: continue
        xa = max(int(math.ceil(min(x0, x1, x2) - .5)), 0); xb = min(int(math.floor(max(x0, x1, x2) - .5)), W - 1); ya = max(int(math.ceil(min(y0, y1, y2) - .5)), 0); yb = min(int(math.floor(max(y0, y1, y2) - .5)), H - 1)
        for y in range(ya, yb + 1):
            for x in range(xa, xb + 1):
                px = x + .5; py = y + .5; w1 = ((px - x0) * (y2 - y0) - (x2 - x0) * (py - y0)) / ar; w2 = ((x1 - x0) * (py - y0) - (px - x0) * (y1 - y0)) / ar; w0 = 1 - w1 - w2
                if w0 < -1e-9 or w1 < -1e-9 or w2 < -1e-9: continue
                iz = w0 / P[a, 2] + w1 / P[b, 2] + w2 / P[c, 2]
                if iz > zb[y, x]: zb[y, x] = iz; ib[y, x] = t; bc[y, x, 0] = w0 / P[a, 2] / iz; bc[y, x, 1] = w1 / P[b, 2] / iz; bc[y, x, 2] = w2 / P[c, 2] / iz

def camera(pos, tgt, fov, W, H, up=(0, 0, 1)):
    pos = np.array(pos, float); f = np.array(tgt, float) - pos; dist = np.linalg.norm(f); f /= dist; r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f); s = H / 2 / math.tan(math.radians(fov) / 2)
    return lambda V: (lambda q: np.stack([W / 2 + s * (q @ r) / (q @ f), H / 2 - s * (q @ u) / (q @ f), q @ f], 1))(np.asarray(V) - pos), pos, (r, u, f)

def ao(F, V, N, steps=((.004, .8), (.010, .7), (.022, .55), (.045, .4))):
    o = np.ones(len(V))
    for d, w in steps: o -= w * np.clip((d - sample(F, V + N * d)) / d, 0, 1) * .55
    return np.clip(o, .12, 1)
def render(meshes, cam, W=600, H=600, ss=2, bg=(.52, .56, .60), key=(-.75, .75, .55), env=1.):
    """meshes: list of (V,T,N,C) C = linear albedo per vertex or tuple. Light directions are given in camera space (x right, y up, z to the camera). cam = (pos,target,fov)"""
    w, h = W * ss, H * ss; proj, pos, (r, u, f) = camera(cam[0], cam[1], cam[2], w, h, cam[3] if len(cam) > 3 else (0, 0, 1)); zb = np.zeros((h, w)); img = np.tile(np.array(bg) ** 2.2, (h, w, 1)); 
    L = [(np.array(key) / np.linalg.norm(key), np.array([1., .96, .90]) * 2.0), (np.array([.8, .15, .45]) / np.linalg.norm([.8, .15, .45]), np.array([.55, .62, .75]) * .75), (np.array([.1, .5, -.9]) / np.linalg.norm([.1, .5, -.9]), np.array([.9, .9, 1.]) * .9)]
    for me in meshes:
        V, T, N, C = me[:4]; AO = me[4] if len(me) > 4 else None
        ib = np.full((h, w), -1, np.int64); bc = np.zeros((h, w, 3)); _raster(proj(V), np.asarray(T, np.int64), w, h, zb, ib, bc); m = ib >= 0
        if not m.any(): continue
        t = np.asarray(T)[ib[m]]; b = bc[m]; n = (N[t] * b[:, :, None]).sum(1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; p = (np.asarray(V)[t] * b[:, :, None]).sum(1); vd = pos - p; vd /= np.linalg.norm(vd, axis=1, keepdims=True); fl = (n * vd).sum(1) < 0; n[fl] *= -1
        col = np.tile(np.array(C, float), (len(p), 1)) if np.ndim(C) == 1 else (C[t] * b[:, :, None]).sum(1); ao = 1. if AO is None else (AO[t] * b).sum(1)[:, None]
        nc = np.stack([n @ r, n @ u, -(n @ f)], 1); amb = (.20 + .16 * nc[:, 1:2]) * np.array([.95, 1., 1.1]) * env * ao; out = col * amb
        for d, c in L:
            l = d[0] * r + d[1] * u - d[2] * f; nl = np.clip(n @ l, 0, 1); hv = l + vd; hv /= np.linalg.norm(hv, axis=1, keepdims=True); sp = np.clip((n * hv).sum(1), 0, 1) ** 28 * .06 * (nl > 0); out = out + (col * nl[:, None] / 2.2 + sp[:, None]) * c * (.45 + .55 * ao)
        img[m] = out
    img = img / (img + .55) * 1.35; img = np.clip(img, 0, 1) ** (1 / 2.2); return (img.reshape(H, ss, W, ss, 3).mean((1, 3)) * 255).astype(np.uint8)

def montage(ims, cols, path, labels=None):
    from PIL import Image, ImageDraw
    h, w = ims[0].shape[:2]; rows = (len(ims) + cols - 1) // cols; M = Image.new('RGB', (w * cols, h * rows))
    for i, a in enumerate(ims):
        im = Image.fromarray(a)
        if labels: ImageDraw.Draw(im).text((6, 4), labels[i], fill=(255, 255, 0))
        M.paste(im, ((i % cols) * w, (i // cols) * h))
    M.save(path, quality=92)
