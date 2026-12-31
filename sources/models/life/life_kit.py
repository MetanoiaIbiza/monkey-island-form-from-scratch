"""What all small animals share: one half is modelled as a distance field, simplified, unwrapped (xatlas), painted texel by texel and mirrored. See README.md
Faces +z, stands on y 0. Every model has its own unit of length, SIZE says how many metres one unit is."""
import os, sys
HERE_L = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE_L, HERE_L + '/../creatures']
from kit import *
import xatlas
from scipy.ndimage import distance_transform_edt

def mix(a, b, k): k = np.asarray(k)[..., None] if np.ndim(k) else k; return np.asarray(a) * (1 - k) + np.asarray(b) * k
def spot(P, c, r, soft=.35): return sstep(1, 1 - soft, np.linalg.norm((P - np.array(c)) / np.array(r), axis=1))
def feathers(u, v, wide, long_, seed=0.):
    """overlapping feathers: u along the flow (0 = front), v across. -> (dark edge 0..1, position on the feather 0 root .. 1 tip, random number of the feather, distance from its shaft 0..1)"""
    r = u / long_; row = np.floor(r); best = [np.full_like(u, .35), np.full_like(u, .5), np.full_like(u, .5), np.full_like(u, .5)]; done = np.zeros(u.shape, bool)
    for k in (0, 1, 2):      # the row in front lies on top: its tips reach over the next ones
        R = row - k; o = np.where(np.mod(R, 2) == 0, 0, .5); q = v / wide + o; c = np.floor(q); x = (q - c) * 2 - 1; y = (r - R) / 1.9; tip = 1 - .42 * x * x; inside = (y < tip) & (y > 0) & ~done
        h = np.abs(np.sin(R * 127.1 + c * 311.7 + seed) * 43758.5453) % 1; e = np.clip((tip - y) * 1.9, 0, 1)
        for b, val in zip(best, (e, y / np.maximum(tip, .2), h, np.abs(x))): b[inside] = val[inside]
        done |= inside
    return best

class Model:
    def __init__(s, name, size, bones): s.name, s.size, s.B, s.parts = name, size, bones, []; s.names = [b[0] for b in bones]; s.ix = s.names.index
    def two(s, P, caps, power=5):
        """the two strongest bones of every point"""
        n, W = weights(P, caps, power)
        if len(n) == 1: return np.full((len(P), 2), s.ix(n[0])), np.ones(len(P))
        o = np.argsort(-W, 1)[:, :2]; w = np.take_along_axis(W, o, 1); w = w / w.sum(1, keepdims=True); J = np.array([s.ix(a) for a in n])[o]; j1 = w[:, 0]; k = j1 > .985; J[k, 1] = J[k, 0]; return J, np.where(k, 1, j1)
    def body(s, f, caps, paint, near, far, warp=None, half=True, gloss=0., power=5, ao=True, grid=None):
        """f: the field of the whole body. Only its half x >= 0 is used"""
        g = Field.__new__(Field); g.lo, g.h, g.f = f.lo, f.h, f.f; g.ax = f.ax
        if half:
            i = int(round(-f.lo[0] / f.h)); assert abs(f.lo[0] + i * f.h) < 1e-5, 'x = 0 has to be on the grid'; cutf = Field.__new__(Field); cutf.lo = np.array((-f.h, f.lo[1], f.lo[2]), F); cutf.h = f.h; cutf.f = np.maximum(f.f[i - 1:], (-(np.arange(f.f.shape[0] - i + 1) - 1) * f.h)[:, None, None].astype(F)); cutf.ax = None
            from skimage.measure import marching_cubes
            v, t, _, _ = marching_cubes(cutf.f, 0, allow_degenerate=False); P = (v * f.h + cutf.lo).astype(F); on = P[:, 0] < f.h * .02; t = t[~on[t].all(1)]; u, t = np.unique(t, return_inverse=True); P = P[u]; t = t.reshape(-1, 3).astype(np.uint32); P[P[:, 0] < f.h * .02, 0] = 0
        else: P, _, t = f.mesh()
        q = P if warp is None else warp(P); u, TA = simplify(P, t, near, q); P = P[u]; N = f.grad(P, f.h * 1.2)
        if half: m = P[:, 0] < f.h * .02; P[m, 0] = 0; N[m, 0] = 0; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
        n = np.cross(P[TA[:, 1]] - P[TA[:, 0]], P[TA[:, 2]] - P[TA[:, 0]]); TA = TA if (n * N[TA].mean(1)).sum() > 0 else TA[:, ::-1]
        J, w = s.two(P, caps, power); A = np.ones(len(P))
        s.parts.append(dict(P=P, N=N, T=TA, J=J, w=w, paint=paint, far=far, half=half, gloss=gloss, f=f if ao else None, warp=warp)); return s.parts[-1]
    def part(s, P, N, T, bone, paint, far=True, half=True, gloss=0., bone2=None, w=None, f=None, res=1.):
        """a piece made of its own triangles. half: a second one is made on the other side"""
        m = len(P); J = np.zeros((m, 2), int); J[:, 0] = s.ix(bone); J[:, 1] = s.ix(bone2 or bone); w = np.ones(m) if w is None else np.asarray(w, float); s.parts.append(dict(P=np.asarray(P, float), N=np.asarray(N, float), T=np.asarray(T), J=J, w=w, paint=paint, far=far, half=half, gloss=gloss, f=f, res=res, own=True))
    def make(s, tile):
        """unwraps, paints and mirrors everything -> picture (tile x tile x 3, linear) and the numbers for the game"""
        at = xatlas.Atlas(); o = xatlas.PackOptions(); o.resolution = tile; o.padding = 3; o.bilinear = True; o.bruteForce = True; c = xatlas.ChartOptions(); c.max_iterations = 4; c.normal_deviation_weight = 1.2
        for p in s.parts: k = p.get('res', 1.); at.add_mesh((p['P'] * k).astype(np.float32), np.ascontiguousarray(p['T'], np.uint32), p['N'].astype(np.float32))
        lo, hi = .05, 60.
        def pack(d): o.texels_per_unit = d; at.generate(c, o); return max(at.width, at.height)
        o.resolution = 0; d = tile * .5; w = pack(d)
        for _ in range(9):      # as large as it fits into the tile
            d *= (tile - 2) / w if w > tile or w < tile * .93 else 1; q = pack(d)
            if q <= tile and q >= tile * .93: w = q; break
            w = q
        while w > tile: d *= .97; w = pack(d)
        s.dens = d; img = np.zeros((tile, tile, 3)); mask = np.zeros((tile, tile), bool); out = dict(P=[], N=[], U=[], J=[], w=[], G=[]); la, lb = [], []; n = 0; swap = np.array([s.ix(b[:-1] + 'R') if b.endswith('L') and b[:-1] + 'R' in s.names else s.ix(b[:-1] + 'L') if b.endswith('R') and b[:-1] + 'L' in s.names else i for i, b in enumerate(s.names)])
        for i, p in enumerate(s.parts):
            vm, T, uv = at.get_mesh(i); T = T.astype(np.int64); uv = np.asarray(uv, float) * np.array((at.width, at.height)) / tile; P, N, J, w = p['P'][vm], p['N'][vm], p['J'][vm], p['w'][vm]
            tri, ba = uvmap(T, uv, tile, tile); m = tri >= 0; t = T[tri[m]]; b = ba[m]; W3 = np.stack([1 - b.sum(1), b[:, 0], b[:, 1]], 1); Pt = (P[t] * W3[..., None]).sum(1); Nt = (N[t] * W3[..., None]).sum(1); Nt /= np.linalg.norm(Nt, axis=1, keepdims=True) + 1e-9
            if p.get('f') is not None and not p.get('own'): Pt = p['f'].snap(Pt, 2)
            C = p['paint'](Pt, Nt); C = np.broadcast_to(C, Pt.shape).copy()
            if p.get('f') is not None:
                ao = np.ones(len(Pt)); g = p['f']
                for e in (3., 7., 15.): ao *= np.clip(.30 + .70 * g.at(Pt + Nt * g.h * e) / (g.h * e), 0, 1) ** .7
                C *= (.38 + .62 * ao)[:, None]
            img[m] = C; mask |= m; TB = T
            if p['far'] is False: TB = T[:0]
            elif p['far'] is not True: u, q = simplify(P, T, p['far'], None if p.get('warp') is None else p['warp'](P)); TB = u[q]
            G = np.full(len(P), p['gloss']); mir = P[:, 0] <= 1e-7 if (p['half'] and not p.get('own')) else np.zeros(len(P), bool)
            for k, v in zip(out, (P, N, uv, J, w, G)): out[k].append(v)
            la.append(T + n); lb.append(TB + n); n0 = n; n += len(P)
            if p['half']:
                new = np.where(mir, np.arange(len(P)) + n0, -1); r = np.where(~mir)[0]; new[r] = np.arange(len(r)) + n; M = np.array((-1, 1, 1)); [out[k].append(v) for k, v in zip(out, (P[r] * M, N[r] * M, uv[r], swap[J[r]], w[r], G[r]))]; la.append(new[T][:, ::-1]); lb.append(new[TB][:, ::-1]); n += len(r)
        i = distance_transform_edt(~mask, return_distances=False, return_indices=True); s.img = img[tuple(i)]; s.o = {k: np.concatenate(v) for k, v in out.items()}; s.Ta, s.Tb = np.concatenate(la), np.concatenate(lb); print(f'{s.name}: {len(s.Ta)} triangles near, {len(s.Tb)} far, {n} points, tile {tile}, {d:.0f} texels per unit'); return s
    def show(s, path, views, size=(640, 480), far=False, wire=0, pose=None):
        P, N = s.o['P'], s.o['N']; m = dict(P=P, N=N, T=s.Tb if far else s.Ta, C=np.ones_like(P), G=s.o['G'], UV=s.o['U']); sheet([draw(m, v, size, tex=s.img.astype(F), wire=wire) for v in views], path, 2)
    def data(s, x, y, tile, atlas):
        o = s.o; P = o['P'] * s.size; lo = P.min(0); q = float((P.max(0) - lo).max() / 65535); b64 = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode(); U = (o['U'] * tile + np.array((x, y))) / atlas
        return dict(n=len(P), o=[round(float(v), 6) for v in lo], q=q, bones=[[b[0], s.names.index(b[1]) if b[1] else -1, *[round(float(v) * s.size, 5) for v in b[2]]] for b in s.B], p=b64(np.round((P - lo) / q).astype(np.uint16)), nn=b64(np.clip(np.round(o['N'] * 127), -127, 127).astype(np.int8)), u=b64(np.clip(np.round(U * 65535), 0, 65535).astype(np.uint16)), j=b64(np.concatenate([o['J'].astype(np.uint8), np.round(o['w'] * 255).astype(np.uint8)[:, None], np.round(o['G'] * 255).astype(np.uint8)[:, None]], 1)), a=b64(s.Ta.astype(np.uint16)), b=b64(s.Tb.astype(np.uint16)))
def ball(c, r, k=1., rings=5, seg_=8):
    """eye: a small ball. k: flattening along x"""
    P = []; T = []
    for i in range(rings + 1):
        a = np.pi * i / rings
        for j in range(seg_ + 1): b = 2 * np.pi * j / seg_; P.append((np.cos(a) * k, np.sin(a) * np.cos(b), np.sin(a) * np.sin(b)))
    for i in range(rings):
        for j in range(seg_): a = i * (seg_ + 1) + j; T += [(a, a + 1, a + seg_ + 1), (a + 1, a + seg_ + 2, a + seg_ + 1)]
    N = np.array(P); T = np.array(T); P = N * r + np.array(c); n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); T = T[np.linalg.norm(n, axis=1) > 1e-14]; n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); T = T if (n * N[T].mean(1)).sum() > 0 else T[:, ::-1]; return P, N, T
def plate(line, thick, ax=((0, 0, 1), (0, 1, 0)), at=(0, 0, 0), bend=None):
    """flat closed shape from an outline (list of 2D points, first point = middle), a little lens shaped"""
    L = np.array(line, float); m = L[0]; R = L[1:]; n = len(R); ax = np.array(ax, float); nr = np.cross(ax[0], ax[1]); P = []; N = []; T = []
    for s in (1, -1):
        b = len(P); P.append(m[0] * ax[0] + m[1] * ax[1] + nr * thick * s); N.append(nr * s)
        for q in R: P.append(q[0] * ax[0] + q[1] * ax[1] + nr * thick * s * .12); d = (q - m); d = d / (np.linalg.norm(d) + 1e-9); v = nr * s * .7 + (d[0] * ax[0] + d[1] * ax[1]) * .7; N.append(v / np.linalg.norm(v))
        for i in range(n): a, c = b + 1 + i, b + 1 + (i + 1) % n; T.append((b, a, c) if s > 0 else (b, c, a))
    for i in range(n): a, c = 1 + i, 1 + (i + 1) % n; e = n + 1; T += [(a, a + e, c), (c, a + e, c + e)]
    P = np.array(P) + np.array(at); T = np.array(T); N = np.array(N); w = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); f = (w * N[T].mean(1)).sum(1) < 0; T[f] = T[f][:, ::-1]
    if bend is not None: P = bend(P)
    return P, N, T
