# Catmull-Clark subdivision with a regular sample grid per cage face, interpolating fit, and a texture baker that works on those grids.
from gala_lib import *

def _edges(F):
    e = np.concatenate([F[:, [k, (k + 1) % 4]] for k in range(4)]); s = np.sort(e, 1); key = s[:, 0].astype('i8') * (F.max() + 1) + s[:, 1]; u, idx, inv, cnt = np.unique(key, return_index=True, return_inverse=True, return_counts=True)
    return s[idx], inv.reshape(4, -1).T, cnt          # edges, face->edge ids (m,4), number of faces
class Sub:
    """topology of k subdivision steps; apply(V) evaluates. sharp: set of cage edges (a,b) to keep hard, corner: vertices that stay"""
    def __init__(s, F, n, k=2, sharp=(), corner=()):
        s.steps = []; F = np.asarray(F); st = np.tile(np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float), (len(F), 1, 1)); par = np.arange(len(F)); sharp = {tuple(sorted(x)) for x in sharp}; corner = np.asarray(sorted(corner), int); s.m = len(F); s.k = k
        for _ in range(k):
            E, FE, cnt = _edges(F); ne, nf = len(E), len(F); hard = cnt != 2
            if sharp: hard = hard | np.array([tuple(x) in sharp for x in E.tolist()])
            val = np.bincount(F.ravel(), minlength=n); hv = np.bincount(E[hard].ravel(), minlength=n); s.steps.append((F, E, FE, hard, val, hv, n, corner)); vf = n + ne + np.arange(nf); ve = n + FE
            C = np.stack([np.stack([F[:, c], ve[:, c], vf, ve[:, (c + 3) % 4]], 1) for c in range(4)], 1); mid = st.mean(1); S2 = np.stack([np.stack([st[:, c], (st[:, c] + st[:, (c + 1) % 4]) / 2, mid, (st[:, c] + st[:, (c + 3) % 4]) / 2], 1) for c in range(4)], 1)
            if sharp:
                ns = set()
                for i in np.where(hard & (cnt == 2))[0]: a, b = E[i]; ns.add((int(a), int(n + i))); ns.add((int(b), int(n + i)))
                sharp = {tuple(sorted(x)) for x in ns}
            F = C.reshape(-1, 4); st = S2.reshape(-1, 4, 2); par = np.repeat(par, 4); n = n + ne + nf
        s.F, s.st, s.par, s.n = F, st, par, n; N = 2 ** k; G = np.zeros((s.m, N + 1, N + 1), int); ij = np.rint(st * N).astype(int); G[par[:, None], ij[..., 1], ij[..., 0]] = F; s.G = G      # G[face, t, s]
    def apply(s, V):
        for F, E, FE, hard, val, hv, n, corner in s.steps:
            P = V[:n]; fp = P[F].mean(1); em = P[E].mean(1); fs = np.zeros((len(E), V.shape[1])); 
            for c in range(4): np.add.at(fs, FE[:, c], fp)
            ep = np.where(hard[:, None], em, em / 2 + fs / 4); Q = np.zeros_like(P)
            for c in range(4): np.add.at(Q, F[:, c], fp)
            Rm = np.zeros_like(P); np.add.at(Rm, E[:, 0], em); np.add.at(Rm, E[:, 1], em); ec = np.bincount(E.ravel(), minlength=n); v = np.maximum(val, 1)[:, None]; e = np.maximum(ec, 1)[:, None]
            smooth = (Q / v + 2 * Rm / e + (v - 3.) * P) / v; Hs = np.zeros_like(P); np.add.at(Hs, E[hard][:, 0], P[E[hard][:, 1]]); np.add.at(Hs, E[hard][:, 1], P[E[hard][:, 0]])
            new = np.where((hv == 2)[:, None], (6 * P + Hs) / 8, np.where((hv > 2)[:, None], P, smooth)); new[val == 0] = P[val == 0]
            if len(corner): new[corner] = P[corner]
            V = np.concatenate([new, ep, fp])
        return V
    def fit(s, X, it=10):
        """cage whose subdivided surface passes through X at the cage vertices"""
        C = X.copy(); n = len(X)
        for _ in range(it): C = C + (X - s.apply(C)[:n]) * .95
        return C
def quads_to_faces(F): return np.asarray(F)

def hnormals(V, F): return vnormals(V, F)

# ---------- baking: low-poly triangles <-> sample grids ----------
class Atlas:
    def __init__(s, size, ss=1): s.n = size * ss; s.size = size; n = s.n; s.nor = np.zeros((n, n, 3), 'f4'); s.nor[..., 2] = 1; s.pos = np.zeros((n, n, 3), 'f4'); s.gn = np.zeros((n, n, 3), 'f4'); s.id = np.full((n, n), -1, 'i4'); s.extra = {}
    def raster(s, tri_uv, cb):
        """calls cb(k, ys, xs, bary) for the texels of every triangle"""
        n = s.n; P = tri_uv * [n, n]
        for k in range(len(P)):
            a, b, c = P[k]; x0, y0 = np.floor(P[k].min(0) - .5).astype(int); x1, y1 = np.ceil(P[k].max(0) + .5).astype(int); x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, n), min(y1, n)
            if x1 <= x0 or y1 <= y0: continue
            X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5); d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(d) < 1e-9: continue
            w1 = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / d; w2 = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / d; w0 = 1 - w1 - w2; e = -1e-6; ok = (w0 >= e) & (w1 >= e) & (w2 >= e)
            if ok.any(): cb(k, (Y[ok] - .5).astype(int), (X[ok] - .5).astype(int), np.stack([w0[ok], w1[ok], w2[ok]], 1))
def grid_sample(Gf, A, s, t):
    """bilinear sample of per-vertex attribute A on the (N+1)^2 vertex-id grid Gf at (s,t) in 0..1"""
    N = Gf.shape[0] - 1; x = np.clip(s * N, 0, N - 1e-6); y = np.clip(t * N, 0, N - 1e-6); i, j = y.astype(int), x.astype(int); u, v = (x - j)[:, None], (y - i)[:, None]
    return A[Gf[i, j]] * (1 - u) * (1 - v) + A[Gf[i, j + 1]] * u * (1 - v) + A[Gf[i + 1, j]] * (1 - u) * v + A[Gf[i + 1, j + 1]] * u * v
ST = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float); TRI = ((0, 1, 2), (0, 2, 3))
def tangent_frame(P, UV):
    """per triangle: gradients of u and v in 3D (as three.js derives them)"""
    e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]; d1, d2 = UV[:, 1] - UV[:, 0], UV[:, 2] - UV[:, 0]; n = np.cross(e1, e2); a2 = np.maximum((n * n).sum(1, keepdims=True), 1e-18)
    g1, g2 = np.cross(e2, n) / a2, np.cross(n, e1) / a2; return g1 * d1[:, :1] + g2 * d2[:, :1], g1 * d1[:, 1:] + g2 * d2[:, 1:]
def bake(at, low_P, low_N, F, UV, sub, hiP, hiN, tag=0, attrs=None, faces=None):
    """low_P (n,3) positions, low_N (m,4,3) corner normals, F (m,4), UV (m,4,2), sub: Sub with grids, hiP/hiN per subdivided vertex, attrs {name: per hi vertex array (n,c)}"""
    m = len(F); idx = np.arange(m) if faces is None else np.asarray(faces); fi = np.repeat(idx, 2); tr = np.tile(np.array(TRI), (len(idx), 1)); P = low_P[F[fi[:, None], tr]]; U = UV[fi[:, None], tr]; N = low_N[fi[:, None], tr]; Gu, Gv = tangent_frame(P, U)
    for k in (attrs or {}): 
        if k not in at.extra: at.extra[k] = np.zeros((at.n, at.n, attrs[k].shape[1]), 'f4')
    def cb(k, y, x, w):
        f = fi[k]; st = w @ ST[tr[k]]; n = nrm(w @ N[k]); hn = nrm(grid_sample(sub.G[f], hiN, st[:, 0], st[:, 1])); gu, gv = Gu[k], Gv[k]
        t = gu - n * (n @ gu)[:, None]; b = gv - n * (n @ gv)[:, None]      # projected gradients = frame of the shader
        # shader: T = cross(q1,N)*du.. equals gradient on the plane, projected: solve for tangent space components
        sc = 1 / np.sqrt(np.maximum(np.maximum((t * t).sum(1), (b * b).sum(1)), 1e-12))[:, None]; t, b = t * sc, b * sc; tt, bb, tb = (t * t).sum(1), (b * b).sum(1), (t * b).sum(1); ht, hb, hh = (hn * t).sum(1), (hn * b).sum(1), (hn * n).sum(1); det = tt * bb - tb * tb; det = np.where(abs(det) < 1e-9, 1e-9, det)
        o = nrm(np.stack([(ht * bb - hb * tb) / det, (hb * tt - ht * tb) / det, np.maximum(hh, .05)], 1)); at.nor[y, x] = o; at.pos[y, x] = grid_sample(sub.G[f], hiP, st[:, 0], st[:, 1]); at.gn[y, x] = hn; at.id[y, x] = tag
        for q, A in (attrs or {}).items(): at.extra[q][y, x] = grid_sample(sub.G[f], A, st[:, 0], st[:, 1])
    at.raster(U.astype(float), cb)
def dilate(img, mask, it=12):
    """grow the filled area of a texture so that mip levels do not bleed"""
    img = img.copy(); m = mask.copy()
    for _ in range(it):
        s = np.zeros_like(img); c = np.zeros(m.shape, 'f4')
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)): mm = np.roll(m, (dy, dx), (0, 1)); s += np.roll(img, (dy, dx), (0, 1)) * mm[..., None]; c += mm
        g = ~m & (c > 0); img[g] = s[g] / c[g][:, None]; m = m | g
    return img
def save_png(path, a, flip=True):
    from PIL import Image
    a = np.clip(a, 0, 1); a = (a * 255 + .5).astype('u1'); a = a[::-1] if flip else a; Image.fromarray(a if a.ndim == 2 or a.shape[2] != 1 else a[..., 0]).save(path)
