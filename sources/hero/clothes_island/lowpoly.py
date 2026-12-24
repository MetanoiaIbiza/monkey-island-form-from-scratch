# from the draped fine mesh to the game mesh: low-poly fit, edge thickness, skin weights, un-posing, UV atlas, normal bake
from torso import *
from mathutils.bvhtree import BVHTree

class Hi: pass
def load_hi(path):
    d = np.load(path); m = Hi(); m.d = d; m.x = d['x']; m.uvn = d['uvn']; m.vid = d['vid']; m.qn = d['qn']; m.qpiece = d['qpiece']; m.n = len(m.x); m.r = int(d['r']); m.p = []; m.I = {}
    for nm, sh, of, fl in zip(d['names'], d['shapes'], d['offs'], d['flips']): ids = of + np.arange(sh[0] * sh[1]).reshape(sh); m.p.append(dict(name=str(nm), ids=ids, flip=bool(fl), uv=m.uvn[ids])); m.I[str(nm)] = ids
    return m

class Low:
    """game mesh under construction. V: positions (sim pose), W: weights, corners carry pattern uv (metres). faces are triangles after tri()"""
    def __init__(s, hi):
        s.hi = hi; r = hi.r; X, u = fit_low(hi, hi.x, r); s.id = np.full(hi.n, -1); s.id[u] = np.arange(len(u)); s.V = X[u]; s.src = u; Q, UV, PC = [], [], []
        for k, p in enumerate(hi.p):
            n = p['ids'][::r, ::r]; q = np.stack([n[:-1, :-1], n[1:, :-1], n[1:, 1:], n[:-1, 1:]], -1).reshape(-1, 4); q = q if p['flip'] else q[:, ::-1]; Q.append(s.id[hi.vid[q]]); UV.append(hi.uvn[q]); PC += [k] * len(q)
        s.Q = np.concatenate(Q); s.UV = np.concatenate(UV); s.pc = np.array(PC); s.kind = np.zeros(len(s.Q), int)      # kind 0 outer cloth, 1 edge, 2 inner side
        T = quads_to_tris(s.Q); s.N = vert_normals(s.V, T)
    def line(s, name, sel):
        """low vertex ids and pattern uv along a boundary line; sel(ids_coarse) picks a row/column of the coarse node grid"""
        n = sel(s.hi.I[name][::s.hi.r, ::s.hi.r]); return n
    def strip(s, edge, inner, t=.0025, w=1., closed=False, uvout=.0025, drop=None):
        """thickness at an open edge. edge / inner: hi node ids of the boundary line and of the next line inside. makes edge face + inner side face"""
        hi = s.hi; e = s.id[hi.vid[edge]]; i = s.id[hi.vid[inner]]; n0 = len(s.V); N = s.N; k = len(e); Pi = s.V[e] + (s.V[i] - s.V[e]) * w
        A = s.V[e] - N[e] * t; Bv = Pi - (N[e] * (1 - w) + N[i] * w) * t * 1.15; s.V = np.concatenate([s.V, A, Bv]); s.N = np.concatenate([s.N, -N[e], -N[i]]); s.src = np.concatenate([s.src, s.src[e], s.src[i]])
        a = n0 + np.arange(k); b = n0 + k + np.arange(k); ue, ui = hi.uvn[edge], hi.uvn[inner]; d = ue - ui; d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-12; uo = ue + d * uvout; uin = ue + (ui - ue) * w; Q, U, K = [], [], []
        for j in range(k - 1 if not closed else k):
            q = (j + 1) % k; Q.append([e[j], e[q], a[q], a[j]]); U.append([ue[j], ue[q], uo[q], uo[j]]); K.append(1); Q.append([a[j], a[q], b[q], b[j]]); U.append([ue[j], ue[q], uin[q], uin[j]]); K.append(2)
        # orientation: the edge face normal must point away from the cloth
        Q, U = np.array(Q), np.array(U); m = len(Q) // 2; f = Q[::2]; nn = np.cross(s.V[f[:, 1]] - s.V[f[:, 0]], s.V[f[:, 3]] - s.V[f[:, 0]]); out = (s.V[e] - s.V[i])[:m] if not closed else (s.V[e] - s.V[i]); 
        if (nn * out[:m]).sum() < 0: Q = Q[:, ::-1]; U = U[:, ::-1]
        s.Q = np.concatenate([s.Q, Q]); s.UV = np.concatenate([s.UV, U]); s.kind = np.concatenate([s.kind, K]); s.pc = np.concatenate([s.pc, np.full(len(Q), -1)]); return a, b
    def tri(s):
        """triangles with corner uv, normals per corner (outer cloth, edges and inner side do not share normals)"""
        d1 = np.linalg.norm(s.V[s.Q[:, 0]] - s.V[s.Q[:, 2]], axis=1); d2 = np.linalg.norm(s.V[s.Q[:, 1]] - s.V[s.Q[:, 3]], axis=1); c = d1 <= d2; ix = np.where(c[:, None], [[0, 1, 2]], [[0, 1, 3]]), np.where(c[:, None], [[0, 2, 3]], [[1, 2, 3]]); R = np.arange(len(s.Q))[:, None]
        s.T = np.concatenate([s.Q[R, ix[0]], s.Q[R, ix[1]]]); s.TU = np.concatenate([s.UV[R, ix[0]], s.UV[R, ix[1]]]); s.TK = np.r_[s.kind, s.kind]; s.TP = np.r_[s.pc, s.pc]; return s

def closest(bvh, tri, V, P, W):
    """weights of the closest surface point"""
    out = np.zeros((len(P), W.shape[1])); D = np.zeros(len(P))
    for k, p in enumerate(P):
        loc, n, f, d = bvh.find_nearest(p); t = tri[f]; a, b, c = V[t]; loc = np.array(loc); v0, v1, v2 = b - a, c - a, loc - a; d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; q = d00 * d11 - d01 * d01 + 1e-20; y = (d11 * d20 - d01 * d21) / q; z = (d00 * d21 - d01 * d20) / q; w = np.clip([1 - y - z, y, z], 0, 1); w /= w.sum(); out[k] = w @ W[t]; D[k] = d
    return out, D

def body_weights(B, posed, P, mask):
    """mask: boolean per body vertex (faces with all vertices inside are used)"""
    t = B.tri[mask[B.tri].all(1)]; bvh = BVHTree.FromPolygons([tuple(v) for v in posed], [tuple(int(i) for i in q) for q in t]); return closest(bvh, t, posed, P, B.W)

def graph(n, Q):
    E = np.concatenate([Q[:, [0, 1]], Q[:, [1, 2]], Q[:, [2, 3]], Q[:, [3, 0]]]); E = np.unique(np.sort(E, 1), axis=0); A = sparse.csr_matrix((np.ones(len(E) * 2), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(n, n)); d = np.asarray(A.sum(1)).ravel(); d[d == 0] = 1; return sparse.diags(1 / d) @ A
def smooth_w(W, A, it, k=.5, fix=None):
    for _ in range(it):
        N = W * (1 - k) + (A @ W) * k; W = N if fix is None else np.where(fix[:, None], W, N)
    return W
def limit4(W):
    i = np.argsort(-W, 1)[:, 4:]; W = W.copy(); np.put_along_axis(W, i, 0, 1); W[W < .004] = 0; return W / W.sum(1, keepdims=True)

def hi_from_low(hi, L, F):
    """bilinear interpolation of a per-low-vertex field to the fine vertices"""
    out = np.zeros((hi.n, F.shape[1])); cnt = np.zeros(hi.n); r = hi.r
    for p in hi.p:
        i = hi.vid[p['ids']]; nu, nv = i.shape[0] - 1, i.shape[1] - 1; lo = L.id[i[::r, ::r]]; a, b = np.meshgrid(np.arange(nu + 1), np.arange(nv + 1), indexing='ij'); ia, ib = np.minimum(a // r, nu // r - 1), np.minimum(b // r, nv // r - 1); fa, fb = ((a - ia * r) / r)[..., None], ((b - ib * r) / r)[..., None]
        v = F[lo[ia, ib]] * (1 - fa) * (1 - fb) + F[lo[ia + 1, ib]] * fa * (1 - fb) + F[lo[ia, ib + 1]] * (1 - fa) * fb + F[lo[ia + 1, ib + 1]] * fa * fb; out[i.ravel()] = v.reshape(-1, F.shape[1])
    return out

# ---------------------------------------------------------------- bake in UV space
@nb.njit(cache=True)
def _raster(uv, tid, attr, W, H, out, cov, tri_out):
    """uv in pixels (x right, y down) per corner (n,3,2); attr (n,3,k)"""
    k = attr.shape[2]
    for t in range(len(uv)):
        ax, ay, bx, by, cx, cy = uv[t, 0, 0], uv[t, 0, 1], uv[t, 1, 0], uv[t, 1, 1], uv[t, 2, 0], uv[t, 2, 1]; ar = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(ar) < 1e-9: continue
        x0 = max(0, int(np.floor(min(ax, bx, cx) - .5))); x1 = min(W - 1, int(np.ceil(max(ax, bx, cx) - .5))); y0 = max(0, int(np.floor(min(ay, by, cy) - .5))); y1 = min(H - 1, int(np.ceil(max(ay, by, cy) - .5)))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                px = x + .5; py = y + .5; w0 = ((bx - px) * (cy - py) - (cx - px) * (by - py)) / ar; w1 = ((cx - px) * (ay - py) - (ax - px) * (cy - py)) / ar; w2 = 1 - w0 - w1
                if w0 >= -1e-4 and w1 >= -1e-4 and w2 >= -1e-4:
                    for c in range(k): out[y, x, c] = w0 * attr[t, 0, c] + w1 * attr[t, 1, c] + w2 * attr[t, 2, c]
                    cov[y, x] = 1; tri_out[y, x] = tid[t]

def raster(uv01, attr, R, tid=None):
    """uv01 (n,3,2) in 0..1, v up -> image (row 0 = top)"""
    H, W = (R, R) if np.isscalar(R) else R; p = np.stack([uv01[..., 0] * W, (1 - uv01[..., 1]) * H], -1).astype('f8'); out = np.zeros((H, W, attr.shape[2])); cov = np.zeros((H, W), 'u1'); ti = np.full((H, W), -1, 'i8'); _raster(p, np.arange(len(p)) if tid is None else tid, attr.astype('f8'), W, H, out, cov, ti); return out, cov.astype(bool), ti

def dilate(img, cov, n=12):
    img = img.copy(); cov = cov.copy()
    for _ in range(n):
        s = np.zeros_like(img); c = np.zeros(cov.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)): r = np.roll(cov, (dy, dx), (0, 1)); s += np.roll(img, (dy, dx), (0, 1)) * r[..., None]; c += r
        new = ~cov & (c > 0); img[new] = s[new] / c[new][:, None]; cov |= new
    return img, cov

def tangent_frames(P, UV):
    """three.js style derivative frame per triangle: gradients of u and v on the surface (positions P (n,3,3), uv (n,3,2))"""
    e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]; d1, d2 = UV[:, 1] - UV[:, 0], UV[:, 2] - UV[:, 0]; return e1, e2, d1, d2

def bake_normal(hiP, hiN, hiUV, loP, loN, loUV, R, fine=None):
    """tangent space normal map (OpenGL, matches the derivative tangents of three.js). triangles with corner data. fine: optional height image in metres that is added. returns float image -1..1, coverage"""
    hn, hc, _ = raster(hiUV, hiN, R); ln, lc, ti = raster(loUV, loN, R); hn /= np.linalg.norm(hn, axis=2, keepdims=True) + 1e-12; ln /= np.linalg.norm(ln, axis=2, keepdims=True) + 1e-12
    e1, e2, d1, d2 = tangent_frames(loP, loUV); t = np.maximum(ti, 0); N = ln; det = (d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]); sg = np.sign(det)[t][..., None]
    # q1perp = cross(q1, N), q0perp = cross(N, q0) with q along the uv-triangle edges instead of screen axes (same frame up to scale)
    q1p, q0p = np.cross(e2[t], N), np.cross(N, e1[t]); T = (q1p * d1[t][..., :1] + q0p * d2[t][..., :1]); Bt = (q1p * d1[t][..., 1:] + q0p * d2[t][..., 1:]); o = np.sign((np.cross(e1, e2)[t] * N).sum(-1, keepdims=True)); T, Bt = T * o, Bt * o
    dt = np.maximum((T * T).sum(-1), (Bt * Bt).sum(-1)); s = 1 / np.sqrt(dt + 1e-30); T *= s[..., None]; Bt *= s[..., None]
    # solve [T B N] n = hn
    Mx = np.stack([T, Bt, N], -1); ok = lc & hc; n = np.zeros_like(hn); n[..., 2] = 1; n[ok] = np.linalg.solve(Mx[ok] + np.eye(3) * 1e-9, hn[ok][..., None])[..., 0]; n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-12; return n, ok

def add_height(n, h, px):
    """adds a height image h (metres) with px metres per pixel to a tangent space normal image"""
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px); gy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) / (2 * px); m = n.copy(); z = np.maximum(m[..., 2], .15); sx, sy = m[..., 0] / z - gx, m[..., 1] / z - gy; v = np.stack([sx, sy, np.ones_like(sx)], -1); return v / np.linalg.norm(v, axis=2, keepdims=True)
