"""Sculpting kit for the two animals: distance fields on a grid, quick shaded previews without a browser, mesh, texture bake, glTF export."""
import sys, time, json, base64, os, subprocess, hashlib, ctypes
sys.path.insert(0, '/tmp/vedra/models')
import numpy as np
from sdf import V, lin, sstep, smin, frame, rcone, ell, inframe, noise, fbm, cells, seg, relax, F
from scipy.ndimage import map_coordinates, gaussian_filter
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.environ.get('WORK') or HERE + '/tmp'; os.makedirs(WORK, exist_ok=True)      # everything that is made goes to WORK
BPY = os.environ.get('BPY') or sys.executable      # a Python that has Blender's module bpy, only needed for the unwrapping
def mirx(p, s): return (p[0] * s, p[1], p[2])
def smax(a, b, k): return -smin(-a, -b, k)

class Field:
    """distance grid; add() blends a primitive in, only inside its own box"""
    def __init__(s, lo, hi, h):
        s.lo = np.array(lo, F); s.h = h; n = (np.ceil((np.array(hi) - lo) / h) + 1).astype(int); s.f = np.full(n, .6, F); s.ax = [(lo[i] + h * np.arange(n[i])).astype(F) for i in range(3)]
    def cut(s, lo, hi, pad): return tuple(slice(max(0, int((lo[i] - pad - s.lo[i]) / s.h)), max(0, min(s.f.shape[i], int((hi[i] + pad - s.lo[i]) / s.h) + 2))) for i in range(3))
    def grid(s, c=(slice(None),) * 3): return s.ax[0][c[0]][:, None, None], s.ax[1][c[1]][None, :, None], s.ax[2][c[2]][None, None, :]
    def add(s, prim, k=.05, op='u'):
        f, lo, hi = prim; c = s.cut(lo, hi, k + .08)
        if any(q.start >= q.stop for q in c): return
        d = f(*s.grid(c)).astype(F); a = s.f[c]
        s.f[c] = smin(a, d, k) if op == 'u' else -smin(-a, d, k)
    def at(s, P): return map_coordinates(s.f, ((np.asarray(P, F) - s.lo) / s.h).T, order=1, mode='nearest')
    def grad(s, P, e=None):
        e = e or s.h; P = np.asarray(P, F); g = np.stack([s.at(P + np.eye(3, dtype=F)[i] * e) - s.at(P - np.eye(3, dtype=F)[i] * e) for i in range(3)], 1); return g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-9)
    def snap(s, P, it=5):
        P = np.array(P, F)
        for _ in range(it):
            e = s.h * .7; g = np.stack([s.at(P + np.eye(3, dtype=F)[i] * e) - s.at(P - np.eye(3, dtype=F)[i] * e) for i in range(3)], 1) / (2 * e); P -= (s.at(P) / np.maximum((g * g).sum(1), .2))[:, None] * g
        return P
    def mesh(s):
        from skimage.measure import marching_cubes
        v, t, _, _ = marching_cubes(s.f, 0, allow_degenerate=False); P = (v * s.h + s.lo).astype(F); return P, s.grad(P), t.astype(np.uint32)

def chain(f, pts, ks, s=(1, 1, 1)):
    """row of cones through (point, radius)"""
    if np.isscalar(ks): ks = [ks] * (len(pts) - 1)
    for (a, r), (b, q), k in zip(pts, pts[1:], ks): f.add(rcone(a, b, r, q, s), k)
def curve(pts, n):
    """smooth curve (Catmull-Rom) through points of any dimension"""
    P = np.array(pts, float); P = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); out = []; m = len(P) - 3
    for i in range(n):
        x = i / (n - 1) * m; j = min(int(x), m - 1); t = x - j; a, b, c, d = P[j:j + 4]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)

# ---------------------------------------------------------------- preview
def shoot(f, cam, size=(420, 420), color=None, sun=(-.55, .55, .65), extra=(), bg=(.36, .42, .50), floor=True, grey=False):
    """one shaded picture of the field. extra: list of (centre, radius, colour) balls (eyes)"""
    (p, t, fov) = cam; W, H = size; p = np.array(p, float); fw = np.array(t, float) - p; fw /= np.linalg.norm(fw); rt = np.cross(fw, (0, 1, 0)); rt /= np.linalg.norm(rt); up = np.cross(rt, fw)
    k = np.tan(np.radians(fov) / 2); y, x = np.mgrid[0:H, 0:W]; D = fw + rt * ((x.ravel() + .5) / W * 2 - 1)[:, None] * k * W / H - up * ((y.ravel() + .5) / H * 2 - 1)[:, None] * k; D /= np.linalg.norm(D, axis=1, keepdims=True); D = D.astype(F)
    lo = s_lo = f.lo; hi = f.lo + f.h * (np.array(f.f.shape) - 1); inv = 1 / np.where(np.abs(D) < 1e-6, 1e-6, D); t0 = ((lo - p) * inv); t1 = ((hi - p) * inv); tn = np.maximum(np.minimum(t0, t1).max(1), 0); tx = np.maximum(t0, t1).min(1)
    T = tn + 1e-3; alive = np.where(tn < tx)[0]; hit = np.zeros(len(D), bool)
    for i in range(110):
        d = f.at(p + D[alive] * T[alive][:, None]); h = d < f.h * .06; hit[alive[h]] = True; T[alive] += np.maximum(d * .85, f.h * .12) * ~h; alive = alive[~h & (T[alive] < tx[alive])]
        if not len(alive): break
    col = np.tile(np.array(bg, F), (len(D), 1)); S = np.array(sun, float); S /= np.linalg.norm(S)
    fl = np.full(len(D), 1e9)
    if floor: q = D[:, 1] < -1e-4; fl[q] = -p[1] / D[q, 1]
    P = p + D * T[:, None]; hs = np.where(hit & (T < fl))[0]
    def shade(P, N, C, shadow=True):
        nl = np.clip(N @ S, 0, 1)
        if shadow:
            o = P + N * f.h * 2.2; a = np.arange(len(P)); a = a[nl > 0]; tt = np.full(len(P), f.h * 2); lit = np.ones(len(P))
            for _ in range(26):
                d = f.at(o[a] + S * tt[a][:, None]); lit[a] = np.minimum(lit[a], np.clip(d * 14 / np.maximum(tt[a], .05) + .35, 0, 1)); tt[a] += np.maximum(d, f.h * 1.6); a = a[(lit[a] > .02) & (tt[a] < 2.6)]
                if not len(a): break
            nl = nl * lit
        ao = np.ones(len(P))
        for e in (2.5, 6, 13): ao *= np.clip(.42 + .58 * f.at(P + N * f.h * e) / (f.h * e), 0, 1)
        sky = .5 + .5 * N[:, 1:2]; amb = (np.array((.30, .36, .50)) * sky + np.array((.22, .17, .13)) * (1 - sky)) * (.25 + .75 * ao[:, None])
        rimv = np.clip(1 + (N * (P - p) / np.linalg.norm(P - p, axis=1, keepdims=True)).sum(1), 0, 1) ** 3 * .22
        return C * (amb + np.array((2.5, 1.95, 1.35)) * nl[:, None] * .95) + rimv[:, None] * np.array((.5, .6, .85)) * ao[:, None]
    if len(hs):
        Ph = P[hs]; N = f.grad(Ph, f.h * .8); C = np.full((len(hs), 3), .42) if grey or color is None else color(Ph, N); col[hs] = shade(Ph, N, C)
    bestT = np.where(hit, np.minimum(T, fl), fl)
    for c, r, cc in extra:
        oc = p - np.array(c, float); b = D @ oc; q = b * b - (oc @ oc - r * r); ok = q > 0; te = -b - np.sqrt(np.maximum(q, 0)); ok &= (te > 0) & (te < bestT); i = np.where(ok)[0]
        if len(i): Pe = p + D[i] * te[i][:, None]; Ne = (Pe - c) / r; Ce = cc(Pe, Ne) if callable(cc) else np.tile(np.array(cc, float), (len(i), 1)); hv = S - D[i]; hv /= np.linalg.norm(hv, axis=1, keepdims=True); col[i] = shade(Pe, Ne, Ce, False) + (np.clip((Ne * hv).sum(1), 0, 1) ** 90)[:, None] * 2.2; bestT[i] = te[i]
    g = np.where((bestT >= fl - 1e-6) & (fl < 60))[0]
    if len(g) and floor:
        Pg = p + D[g] * fl[g][:, None]; lit = np.ones(len(g)); a = np.where((np.abs(Pg - (lo + hi) / 2) < (hi - lo) / 2 + 1.5).all(1) | True)[0]; tt = np.full(len(g), .01); a = a[(np.abs(Pg[a, 0]) < 4) & (np.abs(Pg[a, 2]) < 9)]
        for _ in range(26):
            d = f.at(Pg[a] + S * tt[a][:, None]); ins = ((Pg[a] + S * tt[a][:, None] >= lo) & (Pg[a] + S * tt[a][:, None] <= hi)).all(1); d = np.where(ins, d, .12); lit[a] = np.minimum(lit[a], np.clip(d * 12 / np.maximum(tt[a], .05) + .3, 0, 1)); tt[a] += np.maximum(d, f.h * 1.5); a = a[(lit[a] > .02) & (tt[a] < 3)]
            if not len(a): break
        col[g] = np.array((.26, .20, .14)) * (np.array((.32, .36, .46)) + np.array((2.5, 1.95, 1.35)) * S[1] * lit[:, None])
    c = np.clip(col, 0, None); c = c * (2.51 * c + .03) / (c * (2.43 * c + .59) + .14); c = np.where(c < .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)
    return Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8).reshape(H, W, 3))
def sheet(ims, path, cols=3):
    w, h = ims[0].size; r = (len(ims) + cols - 1) // cols; o = Image.new('RGB', (w * cols, h * r))
    for i, m in enumerate(ims): o.paste(m, (i % cols * w, i // cols * h))
    o.save(path, quality=90)

# ---------------------------------------------------------------- triangle preview and texture raster (rast.c, compiled when it is first needed)
def _lib():
    so, c = WORK + '/rast.so', HERE + '/rast.c'
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(c): subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', '-o', so, c, '-lm'], check=True)
    return ctypes.CDLL(so)
_L = _lib()
def _p(a, t): return a.ctypes.data_as(ctypes.POINTER(t)) if a is not None else None
def draw(m, cam, size=(420, 420), sun=(-.55, .6, .6), sunI=2.6, bg=(.30, .36, .45), wire=0, tex=None, ntex=None):
    """m: dict(P, N, T, C, G, UV) -> picture. cam: (eye, target, fov)"""
    P = np.ascontiguousarray(m['P'], F); N = np.ascontiguousarray(m['N'], F); T = np.ascontiguousarray(m['T'], np.int32).reshape(-1, 3); C = np.ascontiguousarray(m['C'] if m.get('C') is not None else np.full((len(P), 3), .45), F); G = np.ascontiguousarray(m['G'], F) if m.get('G') is not None else None
    UV = np.ascontiguousarray(m['UV'], F) if m.get('UV') is not None and tex is not None else None; tx = np.ascontiguousarray(tex, F) if tex is not None else None; nt = np.ascontiguousarray(ntex, F) if ntex is not None else None
    c = np.array([*cam[0], *cam[1], cam[2]], F); out = np.zeros((size[1], size[0], 3), np.uint8); f = ctypes.c_float; i = ctypes.c_int; s = np.array(sun, F); b = np.array(bg, F)
    _L.render(i(len(T)), _p(T, i), _p(P, f), _p(N, f), _p(C, f), _p(G, f), _p(UV, f), _p(tx, f), _p(nt, f), i(tx.shape[1] if tx is not None else 0), i(tx.shape[0] if tx is not None else 0), _p(c, f), i(size[0]), i(size[1]), _p(s, f), f(sunI), _p(b, f), i(wire), _p(out, ctypes.c_ubyte))
    return Image.fromarray(out)
def join(ms):
    """several meshes -> one"""
    o = {k: [] for k in ('P', 'N', 'T', 'C', 'G')}; n = 0
    for m in ms: o['P'].append(m['P']); o['N'].append(m['N']); o['T'].append(np.asarray(m['T']).reshape(-1, 3).astype(np.int64) + n); o['C'].append(m['C'] if m.get('C') is not None else np.full((len(m['P']), 3), .45)); o['G'].append(m['G'] if m.get('G') is not None else np.zeros(len(m['P']))); n += len(m['P'])
    return {k: np.concatenate(v) for k, v in o.items()}
def normals(P, T):
    T = np.asarray(T).reshape(-1, 3); n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); N = np.zeros_like(P); [np.add.at(N, T[:, i], n) for i in range(3)]; return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
def tube(path, rad, sides=8, flat=(1, 1), up=(0, 1, 0), cap=True, twist=0.):
    """swept tube. path n x 3, rad n (or n x 2: half width along side, along up). Returns P, N, T, uv (u around, v along)"""
    path = np.array(path, float); n = len(path); rad = np.array(rad, float); rad = np.stack([rad * flat[0], rad * flat[1]], 1) if rad.ndim == 1 else rad
    tg = np.gradient(path, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True); side = np.cross(np.array(up, float), tg[0]); side = side if np.linalg.norm(side) > 1e-3 else np.cross((1, 0, 0), tg[0]); P = []; uv = []
    for i in range(n):
        side = side - tg[i] * (side @ tg[i]); side /= np.linalg.norm(side); u = np.cross(tg[i], side)
        for j in range(sides + 1): a = 2 * np.pi * j / sides + twist; P.append(path[i] + side * np.cos(a) * rad[i, 0] + u * np.sin(a) * rad[i, 1]); uv.append((j / sides, i / (n - 1)))
    P = np.array(P); T = []; m = sides + 1
    for i in range(n - 1):
        for j in range(sides): a = i * m + j; T += [(a, a + 1, a + m), (a + 1, a + m + 1, a + m)]
    T = np.array(T); w = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); T = T[np.linalg.norm(w, axis=1) > 1e-12]
    N = np.zeros_like(P); w = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); [np.add.at(N, T[:, i], w) for i in range(3)]
    for i in range(n): a, b = i * m, i * m + sides; s = N[a] + N[b]; N[a] = N[b] = s
    N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
    if np.sum(N * (P - np.repeat(path, m, 0))) < 0: T = T[:, ::-1]; N = -N
    return P, N, T, np.array(uv)
def loft(pts, n=26, cap=1.):
    """body from oval cross-sections along a line. pts: (x, y, z, half width, half height up, half height down). Oval axes: side = world x, up = across the line"""
    C = curve(pts, n); c = C[:, :3]; r = np.maximum(C[:, 3:], 1e-3); lo = (c - r.max(1, keepdims=True) * 1.05).min(0); hi = (c + r.max(1, keepdims=True) * 1.05).max(0)
    def g(x, y, z):
        x, y, z = np.broadcast_arrays(x, y, z); best = np.full(x.shape, 1e9, F); out = np.full(x.shape, 1e9, F)
        for i in range(n - 1):
            a, b = c[i], c[i + 1]; ab = b - a; l2 = ab @ ab; l = np.sqrt(l2); d = ab / l; px, py, pz = x - a[0], y - a[1], z - a[2]; t = (px * ab[0] + py * ab[1] + pz * ab[2]) / l2; tc = np.clip(t, 0, 1)
            up = np.array((0, 1., 0)) - d * d[1]; ul = np.linalg.norm(up); up = up / ul if ul > .05 else np.array((0, 0, 1.)); sd = np.cross(up, d); qx, qy, qz = px - ab[0] * tc, py - ab[1] * tc, pz - ab[2] * tc
            s = qx * sd[0] + qy * sd[1] + qz * sd[2]; u = qx * up[0] + qy * up[1] + qz * up[2]; w = (t - tc) * l; rx = r[i, 0] + (r[i + 1, 0] - r[i, 0]) * tc; ru = r[i, 1] + (r[i + 1, 1] - r[i, 1]) * tc; rd = r[i, 2] + (r[i + 1, 2] - r[i, 2]) * tc; ry = np.where(u > 0, ru, rd); rz = np.minimum(rx, ry) * cap
            q = np.sqrt(s * s + u * u + w * w); rho = np.sqrt((s / rx) ** 2 + (u / ry) ** 2 + (w / rz) ** 2) + 1e-6; e = np.where(rho > .02, q * (1 - 1 / rho), -np.minimum(rx, ry)); out = np.minimum(out, e)
        return out.astype(F)
    return g, lo, hi

# ---------------------------------------------------------------- low model, texture bake, export
def cached(name, files, fn):
    """keeps a finished distance field until the shape script changes"""
    k = hashlib.md5(b''.join(open(HERE + '/' + f, 'rb').read() for f in files) + name.encode()).hexdigest()[:12]; p = f'{WORK}/{name}_{k}.npz'
    if os.path.exists(p): z = np.load(p); f = Field.__new__(Field); f.lo, f.h, f.f = z['lo'], float(z['h']), z['f']; f.ax = [(f.lo[i] + f.h * np.arange(f.f.shape[i])).astype(F) for i in range(3)]; return f
    f = fn(); [os.remove(f'{WORK}/{q}') for q in os.listdir(WORK) if q.startswith(name + '_') and q.endswith('.npz')]; np.savez(p, lo=f.lo, h=f.h, f=f.f); return f
def simplify(P, T, n, warp=None, lock=False):
    np.asarray(P if warp is None else warp, np.float32).tofile(WORK + '/P.bin'); np.asarray(T, np.uint32).tofile(WORK + '/T.bin'); print(' ', subprocess.run(['node', HERE + '/simplify.mjs', WORK, str(n)] + (['lock'] if lock else []), capture_output=True, text=True, check=True).stdout.strip())
    S = np.fromfile(WORK + '/S.bin', np.uint32).reshape(-1, 3); u, i = np.unique(S, return_inverse=True); return u, i.reshape(-1, 3)
def unwrap(P, T, angle=66, margin=.006, seams=()):
    """-> uv per corner (n triangles x 3 x 2)"""
    np.savez(WORK + '/U.npz', P=np.asarray(P, float), T=np.asarray(T, int), seams=np.asarray(list(seams), int).reshape(-1, 2)); r = subprocess.run([BPY, HERE + '/unwrap.py', WORK, str(angle), str(margin)], capture_output=True, text=True)
    if 'islands ok' not in r.stdout: print(r.stdout[-800:], r.stderr[-1500:]); raise SystemExit('unwrap failed')
    u = np.load(WORK + '/UV.npy').reshape(-1, 3, 2); lo, hi = u.min((0, 1)), u.max((0, 1)); return (u - lo) / (hi - lo) * (1 - margin) + margin / 2
def split(T, uvc, dec=5):
    """one vertex per different uv: -> index of the old vertex, uv, new triangles"""
    k = np.concatenate([T.reshape(-1, 1).astype(float), np.round(uvc.reshape(-1, 2), dec)], 1); u, i = np.unique(k, axis=0, return_inverse=True); return u[:, 0].astype(int), u[:, 1:], i.reshape(-1, 3)
def uvmap(T, UV, W, H):
    T = np.ascontiguousarray(T, np.int32); UV = np.ascontiguousarray(UV, F); tri = np.zeros((H, W), np.int32); b = np.zeros((H, W, 2), F); i = ctypes.c_int; f = ctypes.c_float; _L.uvraster(i(len(T)), _p(T, i), _p(UV, f), i(W), i(H), _p(tri, i), _p(b, f)); return tri, b
def tframe(P, N, UV, T, tri, bary):
    """the same tangent frame that three.js builds in the pixel shader: T, B (scaled), N for every texel"""
    t = T[tri]; w = np.stack([1 - bary.sum(1), bary[:, 0], bary[:, 1]], 1); p = (P[t] * w[..., None]).sum(1); n = (N[t] * w[..., None]).sum(1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; E1, E2 = P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]; d1, d2 = UV[t[:, 1]] - UV[t[:, 0]], UV[t[:, 2]] - UV[t[:, 0]]
    p2, p1 = np.cross(E2, n), np.cross(n, E1); A = p2 * d1[:, :1] + p1 * d2[:, :1]; B = p2 * d1[:, 1:] + p1 * d2[:, 1:]; s = np.maximum((A * A).sum(1), (B * B).sum(1)) ** -.5; s = np.where(np.isfinite(s), s, 0)[:, None]; return p, n, A * s, B * s
def to_tangent(M, A, B, N):
    """normal M written in the frame (A, B, N)"""
    m = np.stack([A, B, N], 2); d = np.abs(np.linalg.det(m)) > 1e-4; o = np.tile(np.array((0, 0, 1.)), (len(M), 1)); o[d] = np.linalg.solve(m[d], M[d][..., None])[..., 0]; o[:, 2] = np.maximum(o[:, 2], .05); return o / np.linalg.norm(o, axis=1, keepdims=True)
def srgb(c): c = np.clip(c, 0, 1); return np.where(c < .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)
def fill(img, mask):
    from scipy.ndimage import distance_transform_edt
    i = distance_transform_edt(~mask, return_distances=False, return_indices=True); return img[tuple(i)]
def shrink(a, k): h, w = a.shape[0] // k, a.shape[1] // k; return a[:h * k, :w * k].reshape(h, k, w, k, -1).mean((1, 3))
def export(path, meshes, bones, images, rough=.9):
    """meshes: dict(name, P, N, T, UV, UV1, C (rgba), J, W). bones: (name, parent, head). images: [colour file, normal file]"""
    buf = bytearray(); views = []; acc = []
    def put(a, ct, ty, target=None, mm=False, norm=False):
        a = np.ascontiguousarray(a); buf.extend(b'\0' * (-len(buf) % 4)); v = {'buffer': 0, 'byteOffset': len(buf), 'byteLength': a.nbytes}
        if target: v['target'] = target
        buf.extend(a.tobytes()); views.append(v); d = {'bufferView': len(views) - 1, 'componentType': ct, 'count': len(a), 'type': ty}
        if norm: d['normalized'] = True
        if mm: d['min'] = a.min(0).tolist(); d['max'] = a.max(0).tolist()
        acc.append(d); return len(acc) - 1
    names = [b[0] for b in bones]; H = {b[0]: np.array(b[2], float) for b in bones}; nodes = []
    for n, p, h in [b[:3] for b in bones]:
        d = {'name': n, 'translation': (H[n] - (H[p] if p else 0)).tolist()}; k = [names.index(b[0]) for b in bones if b[1] == n]
        if k: d['children'] = k
        nodes.append(d)
    ibm = put(np.stack([np.array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, *(-H[n]), 1], F) for n in names]), 5126, 'MAT4'); prims = []; mats = []; ms = []
    for q in meshes:
        at = {'POSITION': put(q['P'].astype(F), 5126, 'VEC3', 34962, True), 'NORMAL': put(q['N'].astype(F), 5126, 'VEC3', 34962), 'COLOR_0': put(np.clip(q['C'], 0, 1).astype(F), 5126, 'VEC4', 34962), 'JOINTS_0': put(q['J'].astype(np.uint8), 5121, 'VEC4', 34962), 'WEIGHTS_0': put(q['W'].astype(F), 5126, 'VEC4', 34962)}
        for k, n in (('UV', 'TEXCOORD_0'), ('UV1', 'TEXCOORD_1')):
            if q.get(k) is not None: at[n] = put(q[k].astype(F), 5126, 'VEC2', 34962)
        m = {'name': q['name'], 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': q.get('rough', rough)}}
        if images and q.get('textured', True): ci, ni = q.get('tex', (0, 1)); m['pbrMetallicRoughness']['baseColorTexture'] = {'index': ci}; m['normalTexture'] = {'index': ni}
        if q.get('extras'): m['extras'] = q['extras']
        mats.append(m); ms.append({'name': q['name'], 'primitives': [{'attributes': at, 'indices': put(q['T'].reshape(-1).astype(np.uint32), 5125, 'SCALAR', 34963), 'material': len(mats) - 1}]}); nodes.append({'name': q['name'], 'mesh': len(ms) - 1, 'skin': 0})
    roots = [names.index(b[0]) for b in bones if not b[1]]
    g = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': roots + [i for i, n in enumerate(nodes) if 'mesh' in n]}], 'nodes': nodes, 'meshes': ms, 'materials': mats, 'skins': [{'joints': list(range(len(bones))), 'inverseBindMatrices': ibm, 'skeleton': roots[0]}], 'accessors': acc, 'bufferViews': views, 'buffers': [{'byteLength': len(buf), 'uri': 'data:application/octet-stream;base64,' + base64.b64encode(bytes(buf)).decode()}]}
    if images: g['images'] = [{'uri': os.path.basename(i)} for i in images]; g['textures'] = [{'source': i, 'sampler': 0} for i in range(len(images))]; g['samplers'] = [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 33071, 'wrapT': 33071}]
    json.dump(g, open(path, 'w')); print(os.path.basename(path), ' '.join(f"{q['name']} {len(q['T'])} triangles {len(q['P'])} points" for q in meshes))
def weights(P, bones, power=5):
    """bones: name -> (start, end, radius) or a list of such; soft weights by distance to the bone relative to its radius"""
    names = list(bones); D = []
    for n in names:
        v = bones[n]; v = v if isinstance(v, list) else [v]; D.append(np.min([seg(P, a, b)[0] / r for a, b, r in v], 0))
    return names, 1 / (np.stack(D, 1) + .10) ** power
def top4(W, idx):
    """W: n x bones, idx: number of each column in the skeleton -> joints, weights"""
    W = W / W.sum(1, keepdims=True); o = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, o, 1); w = np.where(w < .03, 0, w); w /= w.sum(1, keepdims=True); j = np.asarray(idx)[o]; return np.where(w > 0, j, 0), w
def rigid(n, b): J = np.zeros((n, 4), int); J[:, 0] = b; W = np.zeros((n, 4)); W[:, 0] = 1; return J, W
