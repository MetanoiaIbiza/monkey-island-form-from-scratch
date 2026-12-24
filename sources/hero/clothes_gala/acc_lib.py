# Mesh, texture and measuring helpers for the head accessories (independent of the garment caches in tmp/)
import os, sys, json, time, math
S = '/tmp/vedra'; G = S + '/hero/clothes_gala'
sys.path[:0] = [S + '/hero/pylib', S + '/hero']
from herolib import *
from mathutils.bvhtree import BVHTree
from scipy.ndimage import gaussian_filter, gaussian_filter1d

nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def smoothstep(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def tri(F): return np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])
rgb = lambda r, g, b: np.where(np.array([r, g, b]) / 255 <= .04045, np.array([r, g, b]) / 255 / 12.92, ((np.array([r, g, b]) / 255 + .055) / 1.055) ** 2.4)
L2S = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - .055)
def vnormals(V, F):
    a, b, c, d = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]], V[F[:, 3]]; n = np.cross(c - a, d - b); N = np.zeros_like(V)
    for k in range(4): np.add.at(N, F[:, k], n)
    return nrm(N)
def catmull(P, n):
    """n points on the interpolating curve through P"""
    P = np.asarray(P, float); m = len(P); t = np.linspace(0, m - 1, n); i = np.minimum(t.astype(int), m - 2); f = (t - i)[:, None]; e = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); a, b, c, d = e[i], e[i + 1], e[i + 2], e[i + 3]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)

# ---------- the head ----------
class Head:
    """base mesh of a head variant with everything that lies on it"""
    def __init__(s, folder):
        t0 = time.time(); h, rig = make_player(head=folder); s.co = eval_co(h).astype('f8'); gn = {g.index: g.name for g in h.vertex_groups}; s.g = {}
        for v in h.data.vertices:
            for g in v.groups: s.g.setdefault(gn[g.group], []).append(v.index)
        s.g = {k: np.array(v) for k, v in s.g.items()}; isb = np.zeros(len(s.co), bool); isb[s.g['body']] = True; F = np.array([tuple(p.vertices) if len(p.vertices) == 4 else (*p.vertices, p.vertices[2]) for p in h.data.polygons]); F = F[isb[F].all(1) & (s.co[F][:, :, 2] > 1.52).all(1)]; s.F = F; T = tri(F); T = T[(T[:, 0] != T[:, 2]) & (T[:, 1] != T[:, 2])]; s.T = T
        s.bvh = BVHTree.FromPolygons([tuple(p) for p in s.co], [tuple(int(i) for i in t) for t in T]); ear = np.zeros(len(s.co), bool); ear[s.g['ears']] = True; Tn = T[~ear[T].any(1)]; s.noear = BVHTree.FromPolygons([tuple(p) for p in s.co], [tuple(int(i) for i in t) for t in Tn]); s.neck = rig.data.bones['head'].head_local[:]; s.parts = {}
        clear()
        f = folder + '/head.blend'
        if os.path.exists(f):      # brows, lashes and the short side hair: things that glasses and hats have to respect
            with bpy.data.libraries.load(f) as (a, b): b.objects = list(a.objects)
            for o in b.objects:
                if o is not None and o.type == 'MESH' and len(o.data.vertices): P = np.array([o.matrix_world @ v.co for v in o.data.vertices]); s.parts.setdefault(o.data.materials[0].name.split('.')[0] if o.data.materials else o.name, []).append(P)
            clear()
        s.parts = {k: np.concatenate(v) for k, v in s.parts.items()}; print('head', os.path.basename(folder), {k: len(v) for k, v in s.parts.items()}, round(time.time() - t0, 1), 's')
    def front(s, x, z):
        """y of the skin seen from the front"""
        h = s.bvh.ray_cast(Vector((x, -.6, z)), Vector((0, 1, 0))); return h[0].y if h[0] is not None else 9.
    def side(s, y, z, sg=1, noear=True):
        """|x| of the skin seen from the side"""
        h = (s.noear if noear else s.bvh).ray_cast(Vector((sg * .4, y, z)), Vector((-sg, 0, 0))); return abs(h[0].x) if h[0] is not None else 0.
    def down(s, x, y, z):
        h = s.bvh.ray_cast(Vector((x, y, z)), Vector((0, 0, -1))); return h[0].z if h[0] is not None else 0.
    def dist(s, p):
        q, n, i, d = s.bvh.find_nearest(Vector(p)); return d if (Vector(p) - q).dot(n) > 0 else -d
    def measure(s):
        """the numbers the accessories are built from (metres)"""
        c = s.co; m = {}; e = [c[s.g['helper-%s-eye' % k]] for k in 'lr']; e = [(x.min(0) + x.max(0)) / 2 for x in e]; m['eye'] = np.array([(e[0][0] - e[1][0]) / 2, (e[0][1] + e[1][1]) / 2, (e[0][2] + e[1][2]) / 2]); m['cornea_y'] = min(c[s.g['helper-l-eye']][:, 1].min(), c[s.g['helper-r-eye']][:, 1].min())
        zz = np.arange(m['eye'][2] - .012, m['eye'][2] + .018, .0005); yy = np.array([s.front(0, z) for z in zz]); k = np.argmax(yy); m['bridge'] = np.array([0, yy[k], zz[k]])      # deepest point between forehead and nose
        E = c[s.g['ears']]; m['ear_top'] = E[:, 2].max(); m['ear_y'] = (E[:, 1].min(), E[:, 1].max()); m['ear_x'] = abs(E[:, 0]).max(); r = .0008; z = m['ear_top'] + .007; gr = []
        for y in np.arange(E[:, 1].min() - .004, E[:, 1].max() + .004, .001):
            w = [s.side(y, z, sg) for sg in (1, -1)]; x = max(w); g = max(s.down(sg * (x + .0016), y, z) for sg in (1, -1)); gr.append((y, x, g))
        gr = np.array(gr); on = gr[:, 2] > m['ear_top'] - .012; m['groove'] = gr[on]; k = np.argmax(gr[:, 2] * on); m['ear_rest'] = np.array([gr[k, 1], gr[k, 0], gr[k, 2]]); m['ear_back'] = gr[on][:, 0].max(); sk = c[np.unique(s.F)]; m['top'] = sk[sk[:, 2].argmax()]; m['back_y'] = sk[(sk[:, 2] > 1.66)][:, 1].max(); s.m = m; return m
class Frame:
    """tilted plane of a hat opening: u = left of the person, v = forward, w = up"""
    def __init__(s, H, front_z, slope):
        a = np.radians(slope); s.ef = np.array([0, -np.cos(a), np.sin(a)]); s.eu = np.array([1., 0, 0]); s.en = np.array([0, np.sin(a), np.cos(a)]); yf = H.front(0, front_z); p = np.array([0, yf, front_z]); o = p - s.ef * .10; s.c = o; ob = H.parts.get('hero_hair'); th = np.radians(np.arange(360))
        def ring():
            R = np.zeros(360)
            for i, t in enumerate(th): d = s.eu * np.sin(t) + s.ef * np.cos(t); h = H.noear.ray_cast(Vector(s.c + d * .3), Vector(-d)); R[i] = np.linalg.norm(np.array(h[0]) - s.c) if h[0] is not None else 0
            return R
        for _ in range(3): R = ring(); s.c = s.c + s.ef * (R[0] - R[180]) / 2
        R = ring()
        if ob is not None:       # short side hair stands off a little
            q = s.local(ob); k = abs(q[:, 2]) < .008; a_ = (np.degrees(np.arctan2(q[k, 0], q[k, 1])) % 360).astype(int); r_ = np.hypot(q[k, 0], q[k, 1]); hr = np.zeros(360)
            for i, r in zip(a_, r_): hr[i] = max(hr[i], r)
            s.hair = np.maximum(hr - R, 0).max(); hr = np.maximum(hr, np.maximum(np.roll(hr, 2), np.roll(hr, -2))); R = np.maximum(R, np.minimum(hr, R + .004))
        else: s.hair = 0.
        s.raw = R; f = gaussian_filter1d(R, 9, mode='wrap'); s.R = f + np.maximum(gaussian_filter1d(np.maximum(R - f, 0), 6, mode='wrap'), 0) * 1.5; s.R = (s.R + s.R[(-np.arange(360)) % 360]) / 2; s.R = np.maximum(s.R, gaussian_filter1d(np.maximum(R, R[(-np.arange(360)) % 360]), 4, mode='wrap')); s.circ = float(np.sum(np.hypot(np.diff(np.append(s.R, s.R[0])), s.R * np.radians(1))))
    def local(s, P): q = np.asarray(P) - s.c; return np.stack([q @ s.eu, q @ s.ef, q @ s.en], -1)
    def world(s, P): P = np.asarray(P, float); return s.c + P[..., :1] * s.eu + P[..., 1:2] * s.ef + P[..., 2:3] * s.en
    def rad(s, t): d = np.degrees(t) % 360; return np.interp(d, np.arange(361), np.append(s.R, s.R[0]))

# ---------- meshes ----------
def auto_normals(V, F, deg):
    a, b, c, d = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]], V[F[:, 3]]; an = np.cross(c - a, d - b); un = nrm(an); key = np.unique(np.round(V * 2e5).astype('i8'), axis=0, return_inverse=True)[1].ravel(); at = {}
    for i, f in enumerate(F):
        for v in {int(key[x]) for x in f}: at.setdefault(v, []).append(i)
    N = np.zeros((len(F), 4, 3)); cs = np.cos(np.radians(deg))
    for i, f in enumerate(F):
        for k in range(4): j = [x for x in at[int(key[f[k]])] if un[x] @ un[i] > min(cs[i], cs[x]) - 1e-9] or [i]; N[i, k] = an[j].sum(0)
    return nrm(N)
class Mesh:
    """quads (triangles repeat the last corner) with corner UVs and corner normals"""
    def __init__(s): s.V, s.F, s.U, s.N, s.g, s.n = [], [], [], [], [], 0
    def add(s, V, F, U, N=None, smooth=40.): F = np.asarray(F); s.V.append(np.asarray(V, float)); s.F.append(F + s.n); s.U.append(np.asarray(U, float)); s.N.append(np.full((len(F), 4, 3), np.nan) if N is None else N); s.g.append(np.full(len(F), smooth)); s.n += len(V)
    def out(s):
        V, F, U, N, g = (np.concatenate(x) for x in (s.V, s.F, s.U, s.N, s.g)); m = np.isnan(N[:, 0, 0])
        if m.any(): N[m] = auto_normals(V, F[m], g[m])
        return V, F, U, N
def outward(V, F, U, ref):
    """turn faces away from ref (points, one per face, or one point)"""
    n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); b = (n * (V[F].mean(1) - ref)).sum(1) < 0; F, U = F.copy(), U.copy(); F[b] = F[b][:, ::-1]; U[b] = U[b][:, ::-1]; return F, U
def sweep(P, up, sec, uv, closed=False, caps=True):
    """section sec(i) -> (k,2) points (side, up) along the curve P; uv(s 0..1, j/k)"""
    P = np.asarray(P, float); n = len(P); t = nrm(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else nrm(np.gradient(P, axis=0)); up = np.broadcast_to(up, P.shape); u = nrm(up - t * (t * up).sum(1, keepdims=True)); w = np.cross(t, u); Q = np.stack([P[i] + sec(i)[:, :1] * w[i] + sec(i)[:, 1:] * u[i] for i in range(n)]); k = Q.shape[1]; s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([P, P[:1]]) if closed else P, axis=0), axis=1))]); V = Q.reshape(-1, 3); F, U, C = [], [], []
    for i in range(n if closed else n - 1):
        i2 = (i + 1) % n
        for j in range(k): j2 = (j + 1) % k; F.append([i * k + j, i * k + j2, i2 * k + j2, i2 * k + j]); U.append([uv(s[i], j / k), uv(s[i], (j + 1) / k), uv(s[i + 1], (j + 1) / k), uv(s[i + 1], j / k)]); C.append((P[i] + P[i2]) / 2)
    if caps and not closed and k == 4:
        for i, q in ((0, P[1]), (n - 1, P[-2])): F.append([i * k + j for j in range(4)]); U.append([uv(s[i], .1), uv(s[i], .2), uv(s[i], .3), uv(s[i], .4)]); C.append(q)
    F, U = outward(V, np.array(F), np.array(U), np.array(C)); return V, F, U
def tube(P, r, k, up, uv, **kw):
    r = np.broadcast_to(r, len(P)); a = (np.arange(k) + .5) / k * 2 * np.pi; return sweep(P, up, lambda i: np.stack([np.cos(a), np.sin(a)], 1) * r[i], uv, **kw)
class Grid:
    """surface piece f(t, s) on nodes rows ts x columns ss; the fine grid has N cells per node cell (for baking)"""
    def __init__(s, f, ts, ss, N=6, wrap=False, pole=False):
        fine = lambda q: np.concatenate([np.linspace(a, b, N + 1)[:-1] for a, b in zip(q[:-1], q[1:])] + [[q[-1]]]); s.N = N; s.ts, s.ss = np.asarray(ts, float), np.asarray(ss, float); T, S_ = np.meshgrid(fine(s.ts), fine(s.ss), indexing='ij'); s.H = f(T, S_); s.T, s.S = T, S_; s.wrap = wrap; s.pole = pole; R, C = len(ts) - 1, len(ss) - 1; s.R, s.C = R, C
        if wrap: s.H[:, -1] = s.H[:, 0]
    def fine_normals(s):
        H = s.H; du = np.gradient(H, axis=1); dv = np.gradient(H, axis=0)
        if s.wrap: d = (H[:, 1] - H[:, -2]) / 2; du[:, 0] = du[:, -1] = d
        n = nrm(np.cross(du, dv))
        if s.pole: q = 0; m = nrm(n[1].mean(0)); n[0] = m
        return n
    def low(s, flip=False):
        """V (nodes), F quads, st index of the node corners"""
        P = s.H[::s.N, ::s.N]; R, C = s.R, s.C; w = C if s.wrap else C + 1; V = P[:, :w].reshape(-1, 3); i, j = np.meshgrid(np.arange(R), np.arange(C), indexing='ij'); i, j = i.ravel(), j.ravel(); k = (j + 1) % w; F = np.stack([i * w + j, i * w + k, (i + 1) * w + k, (i + 1) * w + j], 1); return V, F, i, j

# ---------- textures ----------
def save_png(path, a):
    from PIL import Image
    a = (np.clip(a, 0, 1) * 255 + .5).astype('u1')[::-1]; Image.fromarray(a if a.shape[2] != 1 else a[..., 0]).save(path)
def dilate(img, mask, it=12):
    img = img.copy(); m = mask.copy()
    for _ in range(it):
        s = np.zeros_like(img); c = np.zeros(m.shape, 'f4')
        for d in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)): mm = np.roll(m, d, (0, 1)); s += np.roll(img, d, (0, 1)) * mm[..., None]; c += mm
        g = ~m & (c > 0); img[g] = s[g] / c[g][:, None]; m = m | g
    return img
def noise(n, sig, seed): q = gaussian_filter(np.random.default_rng(seed).standard_normal((n, n)).astype('f4'), sig, mode='wrap'); return q / q.std()
class Bake:
    """texture of n x n texels; pieces are drawn with attributes interpolated from their fine grids"""
    def __init__(s, n): s.n = n; s.nor = np.zeros((n, n, 3), 'f4'); s.nor[..., 2] = 1; s.id = np.full((n, n), -1, 'i4'); s.at = {}
    def draw(s, V, F, N, U, gr, Hn, ij, tag, attrs):
        """V,F,N (corner normals),U: low mesh of a Grid piece; Hn: fine normals; attrs {name: (fine rows, fine cols, c)}; faces ij = (row, column)"""
        n = s.n
        for k, A in attrs.items():
            if k not in s.at: s.at[k] = np.zeros((n, n, A.shape[2]), 'f4')
        ST = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float); M = gr.N
        for f in range(len(F)):
            r0, c0 = ij[0][f] * M, ij[1][f] * M; block = lambda A: A[r0:r0 + M + 1, c0:c0 + M + 1]; hn = block(Hn); bl = {k: block(A) for k, A in attrs.items()}
            for tr in ((0, 1, 2), (0, 2, 3)):
                tr = list(tr); p = V[F[f, tr]]; uv = U[f, tr] * n; a, b, c = uv; d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
                if abs(d) < 1e-7 or np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])) < 1e-12: continue
                x0, y0 = np.maximum(np.floor(uv.min(0) - .5).astype(int), 0); x1, y1 = np.minimum(np.ceil(uv.max(0) + .5).astype(int), n); X, Y = np.meshgrid(np.arange(x0, x1) + .5, np.arange(y0, y1) + .5); w1 = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / d; w2 = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / d; w0 = 1 - w1 - w2; ok = (w0 >= -1e-5) & (w1 >= -1e-5) & (w2 >= -1e-5)
                if not ok.any(): continue
                w = np.stack([w0[ok], w1[ok], w2[ok]], 1); ys, xs = (Y[ok] - .5).astype(int), (X[ok] - .5).astype(int); st = w @ ST[tr]; gx, gy = np.clip(st[:, 0] * M, 0, M - 1e-6), np.clip(st[:, 1] * M, 0, M - 1e-6); jx, iy = gx.astype(int), gy.astype(int); fx, fy = (gx - jx)[:, None], (gy - iy)[:, None]; smp = lambda B: B[iy, jx] * (1 - fx) * (1 - fy) + B[iy, jx + 1] * fx * (1 - fy) + B[iy + 1, jx] * (1 - fx) * fy + B[iy + 1, jx + 1] * fx * fy
                h = nrm(smp(hn)); q = nrm(w @ N[f, tr]); e1, e2 = p[1] - p[0], p[2] - p[0]; nn = np.cross(e1, e2); a2 = nn @ nn; g1, g2 = np.cross(e2, nn) / a2, np.cross(nn, e1) / a2; d1, d2 = (uv[1] - uv[0]) / n, (uv[2] - uv[0]) / n; gu, gv = g1 * d1[0] + g2 * d2[0], g1 * d1[1] + g2 * d2[1]
                t = gu - q * (q @ gu)[:, None]; bb = gv - q * (q @ gv)[:, None]; sc = 1 / np.sqrt(np.maximum(np.maximum((t * t).sum(1), (bb * bb).sum(1)), 1e-12))[:, None]; t, bb = t * sc, bb * sc; tt, b2, tb = (t * t).sum(1), (bb * bb).sum(1), (t * bb).sum(1); ht, hb, hh = (h * t).sum(1), (h * bb).sum(1), (h * q).sum(1); det = tt * b2 - tb * tb; det = np.where(abs(det) < 1e-9, 1e-9, det)
                s.nor[ys, xs] = nrm(np.stack([(ht * b2 - hb * tb) / det, (hb * tt - ht * tb) / det, np.maximum(hh, .05)], 1)); s.id[ys, xs] = tag
                for k, B in bl.items(): s.at[k][ys, xs] = smp(B)
    def add_height(s, h, px):
        """h in metres, px metres per texel"""
        gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px); gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * px); n = s.nor; s.nor = nrm(np.stack([n[..., 0] / n[..., 2] - gx, n[..., 1] / n[..., 2] - gy, np.ones_like(gx)], -1))
def occlusion(P, N, trees, rays=48, far=.12, seed=1):
    """open part of the sky dome over points (cosine weighted)"""
    r = np.random.default_rng(seed); u1, u2 = (np.arange(rays) + .5) / rays, (np.arange(rays) * .6180339) % 1; rr = np.sqrt(u1); D = np.stack([rr * np.cos(2 * np.pi * u2), rr * np.sin(2 * np.pi * u2), np.sqrt(1 - u1)], 1); sh = P.shape[:-1]; P, N = P.reshape(-1, 3), nrm(N.reshape(-1, 3)); o = np.zeros(len(P))
    for i in range(len(P)):
        n = N[i]; a = np.array([1., 0, 0]) if abs(n[0]) < .8 else np.array([0, 1., 0]); t = nrm(np.cross(n, a)); b = np.cross(n, t); d = D @ np.stack([t, b, n]); p = Vector(P[i] + n * .0009); s = 0.
        for q in d:
            for tr in trees:
                h = tr.ray_cast(p, Vector(q), far)
                if h[0] is not None: s += 1 - .6 * h[3] / far; break
        o[i] = 1 - s / rays
    return o.reshape(sh)

# ---------- blender objects ----------
def material(name, color=None, normal=None, mr=None, alpha=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = [x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'][0]; b.inputs['Roughness'].default_value = 1.; b.inputs['Metallic'].default_value = 1. if mr else 0.; m.use_backface_culling = True
    def tex(p, data): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p, check_existing=True); t.image.pack(); t.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return t
    if color:
        t = tex(color, False); nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha: nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
    if normal: nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex(normal, True).outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    if mr: sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tex(mr, True).outputs['Color'], sp.inputs['Color']); nt.links.new(sp.outputs['Green'], b.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], b.inputs['Metallic'])
    return m
def mesh_object(name, V, F, U, N, mat):
    """triangles with corner normals, everything bound to the head bone"""
    T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); Ut = np.concatenate([U[:, [0, 1, 2]], U[:, [0, 2, 3]]]); Nt = np.concatenate([N[:, [0, 1, 2]], N[:, [0, 2, 3]]]); P = V[T]; ok = (np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) > 1e-11) & (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2]); T, Ut, Nt = T[ok], Ut[ok], nrm(Nt[ok]); u, inv = np.unique(T, return_inverse=True); T = inv.reshape(T.shape); V = V[u]
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], T.tolist()); uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', Ut.reshape(-1).astype('f4')); me.polygons.foreach_set('use_smooth', np.ones(len(T), bool)); me.normals_split_custom_set([tuple(x) for x in Nt.reshape(-1, 3)]); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); g = o.vertex_groups.new(name='head'); g.add(list(range(len(V))), 1., 'REPLACE'); print('  %-20s %5d tris' % (name, len(T))); return o
