# garm.py : from the draped fine cloth to the game mesh (low-poly fit, folded hems, weights, un-posing, normal bake). functions taken over from hero/clothes_island (lowpoly.py, fin.py, torso.py), nearest-point searches replaced by kit.BVH
from cloth import *
from tbase import *
from scipy.ndimage import gaussian_filter, distance_transform_edt, map_coordinates, zoom
from scipy.interpolate import PchipInterpolator
from PIL import ImageDraw

def smooth_body(B, co, it=6):
    """relax small skin detail (the cloth never follows it)"""
    n = len(co); E = np.concatenate([B.tri[:, [0, 1]], B.tri[:, [1, 2]], B.tri[:, [2, 0]]]); E = np.unique(np.sort(E, 1), axis=0); A = sparse.csr_matrix((np.ones(len(E) * 2), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(n, n)); d = np.asarray(A.sum(1)).ravel(); d[d == 0] = 1
    x = co.copy()
    for k in range(it):
        for lam in (.5, -.52): x = x + lam * ((A @ x) / d[:, None] - x)
    x[~B.isbody] = co[~B.isbody]; return x

def sleeve_start(A0, d, f, lat, hole, nv, s_lat, s_med, R):
    """start tube of a sleeve: from the armhole loop (points from the back underarm over the shoulder to the front underarm) to a tilted ring around the arm; returns (nu+1, nv+1, 3), row 0 = hem"""
    u = arclen(hole); u = u / u[-1]; th = u * 2 * np.pi; r = -np.cos(th)[:, None] * lat + np.sin(th)[:, None] * -f; s = s_med + (s_lat - s_med) * (.5 - .5 * np.cos(th))
    ring = A0 + s[:, None] * d + R * r; k = np.linspace(0, 1, nv + 1)[None, :, None]; bul = np.sin(k * np.pi) * .012 * r[:, None]; return ring[:, None] * (1 - k) + hole[:, None] * k + bul

def save_hi(path, m, x, r, **kw):
    np.savez_compressed(path, x=x, uvn=m.uvn, vid=m.vid, qn=m.qn, qpiece=m.qpiece, names=np.array([p['name'] for p in m.p]), shapes=np.array([p['ids'].shape for p in m.p]), offs=np.array([p['ids'][0, 0] for p in m.p]), flips=np.array([p['flip'] for p in m.p]), r=r, **kw)

def hi_part(m, x, name, color, **kw):
    """preview part with split uv"""
    V = x[m.vid]; T = np.concatenate([m.qn[:, [0, 1, 2]], m.qn[:, [0, 2, 3]]]); Tw = m.vid[T]; N = vert_normals(x, Tw)[m.vid]; return dict(name=name, V=V, T=T, N=N, UV=m.uvn, color=color, **kw)

LO,HI,HH=(-.47,-.33,.70),(.47,.25,1.56),.006
def arm_frame(M, B, side):
    s = 'l' if side > 0 else 'r'; a = lambda b: (M[B.bi[b]] @ np.r_[B.rest[b][:3, 3], 1])[:3]; A0, A1 = a('upperarm_' + s), a('lowerarm_' + s); d = A1 - A0; d /= np.linalg.norm(d); f = np.array([0, -1., 0]); f -= f @ d * d; f /= np.linalg.norm(f); lat = np.cross(f, d) * side; lat *= np.sign(lat[0] * side); return A0, d, f, lat   # joint, along the arm, forward, lateral

def armpit(sdf, c=(.236, -.020, 1.276), rad=(.050, .095), sig=.022, off=.010):
    """fills the narrow crease between arm and chest: the cloth stays below it instead of being caught in it"""
    bl = sdf.blur(sig).g - np.float32(off); ax = [sdf.org[k] + np.arange(sdf.g.shape[k]) * sdf.h for k in range(3)]; X, Y, Z = np.meshgrid(*ax, indexing='ij'); d = np.sqrt((np.abs(X) - c[0]) ** 2 + ((Y - c[1]) * .8) ** 2 + (Z - c[2]) ** 2); w = np.clip((rad[1] - d) / (rad[1] - rad[0]), 0, 1); w = (w * w * (3 - 2 * w)).astype('f4'); return SDF(sdf.org, sdf.h, sdf.g * (1 - w) + np.minimum(bl, sdf.g) * w)

def dome(px, pz, front, w, a, bf, bb, yc=-.025, z0=1.36, hps=(.088, 1.55), tip=(.226, 1.492), up=.012, ysh=-.018):
    """start position of a torso pattern point (px >= 0 half width coordinate, pz height)"""
    phi = np.clip(px / w, 0, 1.15) * np.pi / 2; x = a * np.sin(phi); b = bf if front else -bb
    zs = np.interp(x, [0, hps[0], tip[0], .3], [hps[1] + .01, hps[1], tip[1], tip[1] - .05]) + up; t = np.clip((pz - z0) / (zs - z0), 0, 1); z = np.where(pz > z0, z0 + (zs - z0) * np.sin(t * np.pi / 2), pz); k = np.where(pz > z0, np.cos(t * np.pi / 2), 1.)
    y = yc - b * np.cos(phi); y = ysh + (y - ysh) * k; return np.stack([x, y, z], -1)

def torso_sdf(B,M):
    """collider of the dressed body without the head (the chin of the short neck would push the front of the collar about)"""
    body=smooth_body(B,lbs(B.co,B.W,M)); j=arm_frame(M,B,1)[0]; hd=B.W[:,B.bi['head']]; T=B.tri[(hd[B.tri]<.5).all(1)]; N=vert_normals(body,B.tri); return armpit(make_sdf(body,T,LO,HI,HH,N=N),c=(j[0]+.033,-.015,j[2]-.165))

def layer_sdf(name,extra=.0035,lo=None,hi=None,h=None,cut=None,band=.02):
    """collider of an already draped garment (fine mesh) for the next layer. cut(x) -> bool: faces to keep"""
    q=load_hi(A+f'/wip/hi_{name}.npz'); T=hi_tris(q)
    if cut is not None: T=T[cut(q.x[T].mean(1))]
    s=make_sdf(q.x,T,lo or LO,hi or HI,h or HH); s.g=np.where(np.abs(s.g)<band,s.g,np.abs(s.g)).astype('f4'); return s.offset(extra)      # open cloth has no inside: the sign only counts close to the surface

class Hi: pass
def load_hi(path):
    d = np.load(path); m = Hi(); m.d = d; m.x = d['x']; m.uvn = d['uvn']; m.vid = d['vid']; m.qn = d['qn']; m.qpiece = d['qpiece']; m.n = len(m.x); m.r = int(d['r']); m.p = []; m.I = {}
    for nm, sh, of, fl in zip(d['names'], d['shapes'], d['offs'], d['flips']): ids = of + np.arange(sh[0] * sh[1]).reshape(sh); m.p.append(dict(name=str(nm), ids=ids, flip=bool(fl), uv=m.uvn[ids])); m.I[str(nm)] = ids
    return m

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

def hi_tris(hi, keep=None):
    q = hi.vid[hi.qn]; q = q if keep is None else q[keep]; return np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])

def hi_smooth(hi, F, it=3):
    q = hi.vid[hi.qn]; A = graph(hi.n, q); 
    for _ in range(it): F = .5 * F + .5 * (A @ F)
    return F

def linedist(R, px, lines, uvf):
    """distance (metres) to polylines given in pattern coordinates; uvf maps pattern coordinates to 0..1; px metres per pixel"""
    im = Image.new('L', (R, R), 255); d = ImageDraw.Draw(im)
    for l in lines: p = uvf(l); d.line([(float(u) * R, float(1 - v) * R) for u, v in p], fill=0, width=1)
    return distance_transform_edt(np.asarray(im) > 0) * px

def diag_split(Q, c):
    R = np.arange(len(Q))[:, None]; c = c[:, None]; T = np.concatenate([Q[R, np.where(c, [[0, 1, 2]], [[0, 1, 3]])], Q[R, np.where(c, [[0, 2, 3]], [[1, 2, 3]])]]); return T[(T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])]

def base_w(L, W):
    """weights of the folded parts from the outer cloth"""
    O = np.zeros((len(L.V), W.shape[1])); O[:len(W)] = W
    for ids, e, i, w in getattr(L, 'lnk', []): O[ids] = W[e] * (1 - w) + W[i] * w
    return O

def coarse(hi, name): return hi.I[name][::hi.r, ::hi.r]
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
class Low2(Low):
    """Low with explicit corner normals for the folded hems"""
    def __init__(s, hi):
        super().__init__(hi); s.QN = np.full((len(s.Q), 4, 3), np.nan); s.V = s.V.copy()
    def fold(s, edge, inner, t=.0025, w=.5, uvout=.002, lift=.0004, closed=False):
        """edge face and turned-in inner side. edge/inner: coarse node ids along the opening and one cell inside"""
        hi = s.hi; e = s.id[hi.vid[edge]]; i = s.id[hi.vid[inner]]; n0 = len(s.V); N = s.N; k = len(e); out = nrm(s.V[e] - s.V[i]); out = nrm(out - (out * N[e]).sum(1, keepdims=True) * N[e]); Pi = s.V[e] + (s.V[i] - s.V[e]) * w; Nm = nrm(N[e] * (1 - w) + N[i] * w)
        A = s.V[e] - N[e] * t - out * .0004; Bv = Pi - Nm * lift; s.V = np.concatenate([s.V, A, Bv]); s.src = np.concatenate([s.src, s.src[e], s.src[i]]); s.N = np.concatenate([s.N, -N[e], -Nm]); s.lnk = getattr(s, 'lnk', []) + [(n0 + np.arange(k), e, e, 0.), (n0 + k + np.arange(k), e, i, w)]
        a = n0 + np.arange(k); b = a + k; ue, ui = hi.uvn[edge], hi.uvn[inner]; d = nrm(ue - ui); uo = ue + d * uvout; uin = ue + (ui - ue) * w; j = np.arange(k if closed else k - 1); q = (j + 1) % k; pc = np.searchsorted(np.cumsum([p['ids'].size for p in hi.p]), edge[0], side='right')
        for Q, U, K, NN in ((np.stack([e[j], e[q], a[q], a[j]], 1), np.stack([ue[j], ue[q], uo[q], uo[j]], 1), 1, np.stack([nrm(out[j] + .5 * N[e[j]]), nrm(out[q] + .5 * N[e[q]]), nrm(out[q] - .5 * N[e[q]]), nrm(out[j] - .5 * N[e[j]])], 1)), (np.stack([a[j], a[q], b[q], b[j]], 1), np.stack([ue[j], ue[q], uin[q], uin[j]], 1), 2, np.stack([-N[e[j]], -N[e[q]], -Nm[q], -Nm[j]], 1))):
            g = np.cross(s.V[Q[:, 1]] - s.V[Q[:, 0]], s.V[Q[:, 3]] - s.V[Q[:, 0]])
            if (g * NN.mean(1)).sum() < 0: Q, U, NN = Q[:, ::-1], U[:, ::-1], NN[:, ::-1]
            s.Q = np.concatenate([s.Q, Q]); s.UV = np.concatenate([s.UV, U]); s.kind = np.concatenate([s.kind, np.full(len(Q), K)]); s.pc = np.concatenate([s.pc, np.full(len(Q), pc)]); s.QN = np.concatenate([s.QN, NN])
    def diag(s, Q=None):
        """True where a quad is split 0-2: at its shorter diagonal, folded sides like the outer quad they belong to"""
        Q = s.Q; d1 = np.linalg.norm(s.V[Q[:, 0]] - s.V[Q[:, 2]], axis=1); d2 = np.linalg.norm(s.V[Q[:, 1]] - s.V[Q[:, 3]], axis=1); c = d1 <= d2; mp = np.arange(len(s.V))
        for ids, e, i, w in getattr(s, 'lnk', []): mp[ids] = i if w > 0 else e
        o = {}
        for k in np.where(s.kind == 0)[0]: q = Q[k]; o[tuple(sorted(q.tolist()))] = {int(q[0]), int(q[2])} if c[k] else {int(q[1]), int(q[3])}
        for k in np.where(s.kind == 2)[0]:
            q = mp[Q[k]]; h = o.get(tuple(sorted(q.tolist())))
            if h is not None: c[k] = {int(q[0]), int(q[2])} == h
        return c
    def tris(s, m, c): Q, c = s.Q[m], c[m]; return diag_split(Q, c)
    def tuck(s, gap=.0010, it=16, lim=.007):
        """the turned-in sides stay behind the outer cloth of their own piece: folded vertices move inwards wherever the inner side would come through"""
        v0 = s.V.copy(); own = np.unique(np.concatenate([a[0] for a in s.lnk])); is_ = np.zeros(len(s.V), bool); is_[own] = True; n_ = 6; ba = np.array([(i, j, n_ - i - j) for i in range(n_ + 1) for j in range(n_ + 1 - i)]) / n_; tot = 0; c = s.diag()
        for pc in np.unique(s.pc[s.kind == 2]):
            To = s.tris((s.kind == 0) & (s.pc == pc), c); Ti = s.tris((s.kind == 2) & (s.pc == pc), c); bv = BVH(s.V, To)
            for k in range(it):
                mv = np.zeros((len(s.V), 3)); mg = np.zeros(len(s.V)); worst = 0
                Pq = np.einsum('kv,tvd->tkd', ba, s.V[Ti]); L_, F_, D_, _ = bv.near(Pq.reshape(-1, 3), .02); L_ = L_.reshape(Pq.shape); F_ = F_.reshape(Pq.shape[:2]); nn_ = bv.fn[np.maximum(F_, 0)]; q_ = ((Pq - L_) * nn_).sum(-1) + gap; q_[F_ < 0] = 0
                for a_, b_ in zip(*np.where(q_ > 1e-5)):
                    q = q_[a_, b_]; worst = max(worst, q)
                    for v, w_ in zip(Ti[a_], ba[b_]):
                        m = q * min(1., 1.5 * w_)
                        if is_[v] and m > mg[v]: mg[v] = m; mv[v] = -nn_[a_, b_] * m
                if worst < 1e-4: break
                s.V = s.V + mv; d = s.V - v0; l = np.linalg.norm(d, axis=1); far = l > lim; s.V[far] = v0[far] + d[far] * (lim / l[far])[:, None]
            tot = max(tot, worst)
        m = np.linalg.norm(s.V - v0, axis=1); print('tuck: moved', int((m > 1e-5).sum()), 'max mm', (m.max() * 1000).round(2), 'left mm', round(tot * 1000, 2)); return s
    def links(s):
        """outer vertices of the folded ones: arrays for the pose file"""
        return dict(LI=np.concatenate([a[0] for a in s.lnk]), LE=np.concatenate([a[1] for a in s.lnk]), LN=np.concatenate([a[2] for a in s.lnk]), LW=np.concatenate([np.full(len(a[0]), float(a[3])) for a in s.lnk]))
    def keep_kind(s, name): np.savez('tmp/kind_%s.npz' % name, kind=s.TK, pc=s.TP); return s
    def final(s):
        m = np.isnan(s.QN[:, 0, 0]); s.QN[m] = s.N[s.Q[m]]
        c = s.diag(); ix = np.where(c[:, None], [[0, 1, 2]], [[0, 1, 3]]), np.where(c[:, None], [[0, 2, 3]], [[1, 2, 3]]); R = np.arange(len(s.Q))[:, None]; f = lambda A: np.concatenate([A[R, ix[0]], A[R, ix[1]]]); s.T, s.TU, s.TN = f(s.Q), f(s.UV), f(s.QN); s.TK = np.r_[s.kind, s.kind]; s.TP = np.r_[s.pc, s.pc]; ok = (s.T[:, 0] != s.T[:, 1]) & (s.T[:, 1] != s.T[:, 2]) & (s.T[:, 0] != s.T[:, 2]); s.T, s.TU, s.TN, s.TK, s.TP = [a[ok] for a in (s.T, s.TU, s.TN, s.TK, s.TP)]; return s
