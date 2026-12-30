# geo.py: things to engrave. A mesh is a bag of loose triangles: p points, n directions they face, g direction of the grain (along a plank, a rope, a sleeve), uv places in a texture, cl its sharp edges as lines
# Space as in the game: x right, y up, z towards us, metres
import numpy as np, json, base64, math, os
F = np.float32
def V(*a): return np.array(a, float)
def nrm(v, ax=-1): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=ax, keepdims=True), 1e-12)
def lerp(a, b, t): return a + (b - a) * t
def sstep(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def rot(ax, deg):
    """turn round x, y, z or any axis, in degrees"""
    k = nrm(dict(x=(1, 0, 0), y=(0, 1, 0), z=(0, 0, 1)).get(ax, ax) if isinstance(ax, str) else ax); a = math.radians(deg); K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
class M:
    def __init__(s, p, n, g=None, uv=None, cl=()): s.p, s.n, s.g, s.uv, s.cl = p, n, g, uv, list(cl)
    def tf(s, R=None, t=(0, 0, 0), k=1.):
        """turned, scaled (one number or three), moved"""
        R = np.eye(3) if R is None else np.asarray(R, float); k = np.broadcast_to(np.asarray(k, float), 3); A = R @ np.diag(k); B = R @ np.diag(1 / k); fl = np.linalg.det(A) < 0; t = np.asarray(t, float)
        m = M(s.p @ A.T + t, nrm(s.n @ B.T), None if s.g is None else nrm(s.g @ A.T), s.uv, [np.asarray(c) @ A.T + t for c in s.cl])
        if fl: m.p = m.p[:, ::-1]; m.n = m.n[:, ::-1]; m.g = None if m.g is None else m.g[:, ::-1]; m.uv = None if m.uv is None else m.uv[:, ::-1]
        return m
    def bend(s, f, eps=1e-4):
        """every point goes through f(points (n, 3)) -> points; directions follow"""
        q = s.p.reshape(-1, 3); P = f(q); n = s.n.reshape(-1, 3); a = nrm(np.cross(n, np.where(np.abs(n[:, :1]) < .7, [[1, 0, 0]], [[0, 1, 0]]))); b = np.cross(n, a); A = f(q + a * eps) - P; B = f(q + b * eps) - P; N = nrm(np.cross(A, B)); g = None if s.g is None else nrm(f(q + s.g.reshape(-1, 3) * eps) - P).reshape(s.p.shape)
        return M(P.reshape(s.p.shape), N.reshape(s.p.shape), g, s.uv, [f(np.asarray(c)) for c in s.cl])
    def lo(s): return s.p.reshape(-1, 3).min(0)
    def hi(s): return s.p.reshape(-1, 3).max(0)
def join(ms):
    ms = [m for m in ms if m is not None and len(m.p)]; g = None if all(m.g is None for m in ms) else np.concatenate([np.zeros_like(m.p) if m.g is None else m.g for m in ms]); uv = None if all(m.uv is None for m in ms) else np.concatenate([np.zeros((len(m.p), 3, 2)) if m.uv is None else m.uv for m in ms])
    return M(np.concatenate([m.p for m in ms]), np.concatenate([m.n for m in ms]), g, uv, sum([m.cl for m in ms], []))
def link_lines(P, E):
    """loose edges (pairs of point numbers) -> long lines; at a corner it goes on as straight as possible, but not round a sharp corner"""
    from collections import defaultdict
    nb = defaultdict(list); [(nb[a].append((b, i)), nb[b].append((a, i))) for i, (a, b) in enumerate(E)]; used = np.zeros(len(E), bool); out = []
    def walk(a, b, i):
        ln = [a, b]; used[i] = True
        while True:
            d = nrm(P[ln[-1]] - P[ln[-2]]); best, bj = .5, None
            for c, j in nb[ln[-1]]:
                if used[j]: continue
                q = float(d @ nrm(P[c] - P[ln[-1]]));
                if q > best: best, bj = q, (c, j)
            if bj is None: return ln
            ln.append(bj[0]); used[bj[1]] = True
    for i, (a, b) in enumerate(E):
        if used[i]: continue
        f = walk(a, b, i); r = walk(f[1], f[0], i) if len(f) > 1 else f; out.append(P[r[::-1][:-2] + f if len(r) > 2 else f])
    return out
def weld(P, Fa, eps=1e-5):
    q = np.round(P / eps).astype(np.int64); _, i, inv = np.unique(q, axis=0, return_index=True, return_inverse=True); return P[i], inv.reshape(-1)[Fa]
def mesh(P, Fa, crease=40., g=None, uv=None, n=None, edges=None, wel=True):
    """points and triangles (point numbers) -> M. crease: faces that meet at a smaller angle are drawn as one smooth surface. edges: from this angle on an edge is also kept as a line"""
    P = np.asarray(P, float); Fa = np.asarray(Fa, int).reshape(-1, 3); T = P[Fa]; fn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ar = np.linalg.norm(fn, axis=1); keep = ar > 1e-14; Fa, T, fn, ar = Fa[keep], T[keep], fn[keep], ar[keep]; fu = fn / ar[:, None]
    P2, F2 = weld(P, Fa) if wel else (P, Fa)
    if n is not None: N = np.asarray(n, float)[Fa]
    else:
        c = F2.reshape(-1); o = np.argsort(c, kind='stable'); st = np.searchsorted(c[o], np.arange(len(P2))); cn = np.bincount(c, minlength=len(P2)); face = np.repeat(np.arange(len(F2)), 3); N = np.zeros((len(c), 3)); cs = math.cos(math.radians(crease))
        for j in range(min(int(cn.max()), 60)):
            ok = j < cn[c]; q = o[np.minimum(st[c] + j, len(o) - 1)]; f = face[q]; w = ok & ((fu[face] * fu[f]).sum(1) > cs); N += fn[f] * w[:, None]
        N = np.where(np.linalg.norm(N, axis=1, keepdims=True) > 1e-12, nrm(N), fu[face]).reshape(-1, 3, 3)
    cl = []
    if edges:
        e = np.sort(np.concatenate([F2[:, [0, 1]], F2[:, [1, 2]], F2[:, [2, 0]]]), 1); fi = np.tile(np.arange(len(F2)), 3); u, inv, k = np.unique(e, axis=0, return_inverse=True, return_counts=True); inv = inv.reshape(-1); a = np.full((len(u), 2), -1); ordr = np.argsort(inv, kind='stable'); pos = np.concatenate([[0], np.cumsum(k)[:-1]]); a[:, 0] = fi[ordr[pos]]; two = k > 1; a[two, 1] = fi[ordr[pos[two] + 1]]
        sharp = ~two | ((fu[a[:, 0]] * fu[a[:, 1]]).sum(1) < math.cos(math.radians(edges))); cl = link_lines(P2, u[sharp])
    return M(T, N, None if g is None else nrm(np.asarray(g, float)[Fa]), None if uv is None else np.asarray(uv, float)[Fa], cl)
def quads(a, b, wrap=False, base=0):
    """triangles of a grid with a rows and b columns; wrap: the last column meets the first"""
    i, j = np.meshgrid(np.arange(a - 1), np.arange(b if wrap else b - 1), indexing='ij'); j2 = (j + 1) % b; q = np.stack([i * b + j, i * b + j2, (i + 1) * b + j2, (i + 1) * b + j], -1).reshape(-1, 4) + base; return np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]])
def grid(P, crease=180., wrap=False, flip=False, g=None, edges=None, uv=True):
    """P (a, b, 3): a sheet. grain: 'u' along the rows' direction (first index), 'v' along the second, or an array"""
    P = np.asarray(P, float); a, b = P.shape[:2]; f = quads(a, b, wrap); f = f[:, ::-1] if flip else f; G = None
    if isinstance(g, str): G = np.gradient(P, axis=0 if g == 'u' else 1) if not (wrap and g == 'v') else np.roll(P, -1, 1) - np.roll(P, 1, 1)
    elif g is not None: G = g
    u = np.stack(np.meshgrid(np.linspace(0, 1, a), np.linspace(0, 1, b), indexing='ij')[::-1], -1).reshape(-1, 2) if uv else None
    return mesh(P.reshape(-1, 3), f, crease, None if G is None else G.reshape(-1, 3), u, edges=edges)
def curve(pts, n=40, closed=False):
    """a smooth line through some points (centripetal Catmull-Rom), n points of even distance"""
    p = np.asarray(pts, float); p = np.concatenate([p[-1:], p, p[:2]]) if closed else np.concatenate([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]]); out = []
    for i in range(1, len(p) - 2):
        P0, P1, P2, P3 = p[i - 1:i + 3]; t0 = 0; t1 = t0 + max(np.linalg.norm(P1 - P0), 1e-9) ** .5; t2 = t1 + max(np.linalg.norm(P2 - P1), 1e-9) ** .5; t3 = t2 + max(np.linalg.norm(P3 - P2), 1e-9) ** .5; t = np.linspace(t1, t2, 24, endpoint=False)[:, None]
        A1 = (t1 - t) / (t1 - t0) * P0 + (t - t0) / (t1 - t0) * P1; A2 = (t2 - t) / (t2 - t1) * P1 + (t - t1) / (t2 - t1) * P2; A3 = (t3 - t) / (t3 - t2) * P2 + (t - t2) / (t3 - t2) * P3; B1 = (t2 - t) / (t2 - t0) * A1 + (t - t0) / (t2 - t0) * A2; B2 = (t3 - t) / (t3 - t1) * A2 + (t - t1) / (t3 - t1) * A3; out.append((t2 - t) / (t2 - t1) * B1 + (t - t1) / (t2 - t1) * B2)
    out.append(p[-2:-1]); q = np.concatenate(out); return resample(q, n)
def resample(q, n):
    q = np.asarray(q, float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); u = np.linspace(0, s[-1], n); return np.stack([np.interp(u, s, q[:, k]) for k in range(q.shape[1])], 1)
def frames(p, up=None):
    """a frame (side, other side) for every point of a path that does not twist"""
    t = nrm(np.gradient(p, axis=0)); a = np.cross(t[0], up if up is not None else ((0, 1, 0) if abs(t[0][1]) < .9 else (1, 0, 0))); A = [nrm(a)]
    for i in range(1, len(p)): v = A[-1] - t[i] * (A[-1] @ t[i]); A.append(nrm(v))
    if up is not None: A = [nrm(np.cross(x, up)) if np.linalg.norm(np.cross(x, up)) > .05 else y for x, y in zip(t, A)]
    A = np.array(A); return t, A, np.cross(A, t)
def tube(path, r, k=14, cap='round', flat=1., up=None, crease=60., g='u'):
    """a round body along a path; r: one radius or one for every point; flat: other radius / radius (the direction 'up' side)"""
    p = np.asarray(path, float); n = len(p); r = np.broadcast_to(np.asarray(r, float), n); fl = np.broadcast_to(np.asarray(flat, float), n)
    if cap == 'round':
        t = nrm(np.gradient(p, axis=0)); e = np.array([1., .92, .7, .38]); a = np.array([0, .38, .72, .93]); p0 = p[0] - t[0] * r[0] * e[:, None] * min(1, fl[0]); p1 = p[-1] + t[-1] * r[-1] * e[::-1, None] * min(1, fl[-1]); r = np.concatenate([r[0] * a, r, r[-1] * a[::-1]]); fl = np.concatenate([[fl[0]] * 4, fl, [fl[-1]] * 4]); p = np.concatenate([p0, p, p1]); n = len(p)
    t, A, B = frames(p, up); w = np.arange(k) / k * 2 * math.pi; R = p[:, None] + r[:, None, None] * (A[:, None] * np.cos(w)[None, :, None] + B[:, None] * (np.sin(w)[None, :, None] * fl[:, None, None])); G = np.repeat(t[:, None], k, 1) if g == 'u' else None
    m = grid(R, crease, wrap=True, g=G, uv=False)
    if cap == 'flat':
        for i, s in ((0, 1), (n - 1, -1)): c = np.concatenate([R[i], p[i:i + 1]]); f = np.array([[j, (j + 1) % k, k] for j in range(k)]); m = join([m, mesh(c, f[:, ::-1] if s < 0 else f, 20, np.repeat(A[i:i + 1], k + 1, 0))]); m.cl.append(np.concatenate([R[i], R[i][:1]]))
    return m
def lathe(prof, k=64, a0=0., a1=360., crease=35., edges=None):
    """a turned body round the y axis; prof: (radius, height) from below to above on the outside"""
    q = np.asarray(prof, float); full = a1 - a0 >= 359.9; w = np.radians(np.linspace(a0, a1, k, endpoint=not full)); P = np.stack([q[:, None, 0] * np.sin(w), np.repeat(q[:, None, 1], k, 1), q[:, None, 0] * np.cos(w)], -1); return grid(P, crease, wrap=full, edges=edges, uv=False)
def box(c, s, R=None, g=0, bev=0.):
    """a box: middle, size, turn; g: which side the grain runs along (0 x, 1 y, 2 z)"""
    s = np.asarray(s, float) / 2; P = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float) * s; f = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]]); G = np.zeros((8, 3)); G[:, g] = 1; return mesh(P, f, 20, G, edges=30).tf(R, c)
def board(a, b, w, th, up=(0, 1, 0), n=1, to=1., bow=0.):
    """a plank from a to b, w wide, th thick; up: the side it shows; to: how wide at the end"""
    a, b = np.asarray(a, float), np.asarray(b, float); t = nrm(b - a); s = nrm(np.cross(t, up)); u = np.cross(s, t); k = np.linspace(0, 1, n + 1); p = a + (b - a) * k[:, None] + u * (bow * np.sin(k * math.pi))[:, None]; W = w / 2 * (1 + (to - 1) * k)[:, None]
    P = np.stack([p - s * W - u * th / 2, p + s * W - u * th / 2, p + s * W + u * th / 2, p - s * W + u * th / 2], 1); f = quads(n + 1, 4, True); e = np.array([[0, 2, 1], [0, 3, 2]]); f = np.concatenate([f[:, ::-1], e[:, ::-1], e + n * 4]); return mesh(P.reshape(-1, 3), f, 25, np.repeat(t[None], (n + 1) * 4, 0), edges=30)
def ball(c, r, k=28, R=None):
    """a ball or egg: middle, radius or three radii"""
    a = np.linspace(0, math.pi, k // 2 + 1); w = np.arange(k) / k * 2 * math.pi; P = np.stack([np.sin(a)[:, None] * np.sin(w), np.repeat(-np.cos(a)[:, None], k, 1), np.sin(a)[:, None] * np.cos(w)], -1); return grid(P, 180, wrap=True, uv=False).tf(R, c, r)
def loft(S, crease=180., closed=True, g=None, cap=True, edges=None):
    """cross sections (a, b, 3), one after the other"""
    S = np.asarray(S, float); a, b = S.shape[:2]; m = grid(S, crease, wrap=closed, g=g, edges=edges, uv=False)
    if cap and closed:
        for i, s in ((0, 1), (a - 1, -1)): c = np.concatenate([S[i], S[i].mean(0, keepdims=True)]); f = np.array([[j, (j + 1) % b, b] for j in range(b)]); m = join([m, mesh(c, f[:, ::-1] if s < 0 else f, 60)])
    return m
# ------------------------------------------------------------------ smooth noise
def _h(i, seed): i = (np.asarray(i, np.int64) * 374761393 + seed * 668265263) & 0xffffffff; i = ((i ^ (i >> 13)) * 1274126177) & 0xffffffff; return ((i ^ (i >> 16)) & 0xffffff) / 0xffffff * 2 - 1
def noise1(x, seed=0): x = np.asarray(x, float); i = np.floor(x).astype(np.int64); f = x - i; f = f * f * f * (f * (f * 6 - 15) + 10); return _h(i, seed) * (1 - f) + _h(i + 1, seed) * f
def noise2(x, y, seed=0):
    x, y = np.asarray(x, float), np.asarray(y, float); i, j = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); f, g = x - i, y - j; f = f * f * f * (f * (f * 6 - 15) + 10); g = g * g * g * (g * (g * 6 - 15) + 10); h = lambda a, b: _h(a + b * 57005, seed); return (h(i, j) * (1 - f) + h(i + 1, j) * f) * (1 - g) + (h(i, j + 1) * (1 - f) + h(i + 1, j + 1) * f) * g
def noise3(p, seed=0):
    p = np.asarray(p, float); i = np.floor(p).astype(np.int64); f = p - i; f = f * f * f * (f * (f * 6 - 15) + 10); o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): o = o + _h(i[..., 0] + a + (i[..., 1] + b) * 57005 + (i[..., 2] + c) * 961748927, seed) * (f[..., 0] if a else 1 - f[..., 0]) * (f[..., 1] if b else 1 - f[..., 1]) * (f[..., 2] if c else 1 - f[..., 2])
    return o
def fbm3(p, n=4, seed=0): p = np.asarray(p, float); return sum(noise3(p * 2 ** k + k * 7.3, seed + k) * .5 ** k for k in range(n))
def fbm2(x, y, n=4, seed=0): return sum(noise2(x * 2 ** k + k * 3.7, y * 2 ** k - k * 1.9, seed + k) * .5 ** k for k in range(n))
# ------------------------------------------------------------------ models of the game (opened with unpack.mjs)
def dec(s, t=F): return np.frombuffer(base64.b64decode(s), t)
def quat(q): x, y, z, w = nrm(q); return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
class Model:
    """a figure or thing from the game. pose: {bone: 3x3 turn in the bone's own space, or ('w', 3x3 turn in the space of the figure)}"""
    def __init__(s, path):
        s.j = json.load(open(path)); s.nodes = s.j['nodes']; s.name = {n['name']: i for i, n in enumerate(s.nodes) if not (n['name'] in {m['name'] for m in s.nodes[:i]})}; s.par = {}; [s.par.__setitem__(k, i) for i, n in enumerate(s.nodes) for k in n['kids']]; s.dir = os.path.dirname(path); s.loc = [(np.array(n['t'], float), quat(n['r']), np.array(n['s'], float)) for n in s.nodes]; s.turn = {}
        if s.j['skins']: k = s.j['skins'][0]; s.joints = k['joints']; s.ibm = dec(k['ibm']).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float); s.jn = [s.nodes[i]['name'] for i in s.joints]; s.name.update({n: i for n, i in zip(s.jn, s.joints)})
        s.parts = []
        for p in s.j['parts']: q = dict(node=p['node'], mat=p['mat'], mesh=p['mesh'], skin=p['skin'], tex=p['tex'], alpha=p['alpha'], P=dec(p['pos']).reshape(-1, 3).astype(float), N=dec(p['nor']).reshape(-1, 3).astype(float) if p['nor'] else None, uv=dec(p['uv']).reshape(-1, 2).astype(float) if p['uv'] else None, F=dec(p['idx'], np.uint32).reshape(-1, 3).astype(int)); q['col'] = dec(p['col']['a']).reshape(-1, p['col']['n']) if p['col'] else None; q['J'] = dec(p['jo'], np.uint16).reshape(-1, 4) if p['jo'] else None; q['W'] = dec(p['we']).reshape(-1, 4) if p['we'] else None; s.parts.append(q)
    def clip(s, name, t):
        """the pose of a movement at a moment"""
        c = [c for c in s.j['clips'] if c['name'].split('.')[0] == name][0]
        for h in c['ch']:
            T = dec(h['t']); v = dec(h['v']).reshape(len(T), -1, h['n']); v = v[:, 0]; x = np.array([np.interp(t, T, v[:, k]) for k in range(h['n'])], float) if h['path'] != 'rotation' else None; a, r, k = s.loc[h['node']]
            if h['path'] == 'rotation': i = int(np.clip(np.searchsorted(T, t) - 1, 0, len(T) - 1)); j = min(i + 1, len(T) - 1); u = 0 if T[j] == T[i] else np.clip((t - T[i]) / (T[j] - T[i]), 0, 1); q0, q1 = v[i].astype(float), v[j].astype(float); q1 = q1 if q0 @ q1 >= 0 else -q1; r = quat(q0 * (1 - u) + q1 * u)
            elif h['path'] == 'translation': a = x
            else: k = x
            s.loc[h['node']] = (a, r, k)
        return s
    def world(s):
        W = [None] * len(s.nodes)
        def go(i):
            if W[i] is not None: return W[i]
            a, r, k = s.loc[i]; n = s.nodes[i]['name']; L = np.eye(4); L[:3, 3] = a; pm = go(s.par[i]) if i in s.par else np.eye(4); q = s.turn.get(i)
            if q is not None and not isinstance(q, tuple): r = r @ q
            elif q is not None: b = pm[:3, :3] @ r; b = q[1] @ b; r = np.linalg.inv(pm[:3, :3]) @ b
            L[:3, :3] = r * k; W[i] = pm @ L; return W[i]
        for i in range(len(W)): go(i)
        return W
    def set(s, bone, R, world=True):
        """turns a bone: R in the space of the figure (world) or of the bone; adds to earlier turns of the same kind"""
        i = s.name[bone]; o = s.turn.get(i)
        if world: s.turn[i] = ('w', R @ o[1] if isinstance(o, tuple) else R)
        else: s.turn[i] = o @ R if o is not None and not isinstance(o, tuple) else R
        return s
    def move(s, bone, v):
        """moves a bone and all that hangs on it by v (space of the figure)"""
        i = s.name[bone]; W = s.world(); pm = W[s.par[i]][:3, :3] if i in s.par else np.eye(3); a, r, k = s.loc[i]; s.loc[i] = (a + np.linalg.inv(pm) @ np.asarray(v, float), r, k); return s
    def at(s, bone, off=(0, 0, 0)): return s.world()[s.name[bone]][:3, :3] @ np.asarray(off, float) + s.world()[s.name[bone]][:3, 3]
    def aim(s, bone, tip, to, w=1.):
        """turns a bone so that the place of the bone 'tip' lies in the direction of the point to"""
        W = s.world(); a = W[s.name[bone]][:3, 3]; b = W[s.name[tip]][:3, 3]; d, e = nrm(b - a), nrm(np.asarray(to, float) - a); ax = np.cross(d, e); l = np.linalg.norm(ax); an = math.degrees(math.atan2(l, d @ e)) * w
        if l > 1e-6: s.set(bone, rot(ax, an))
        return s
    def reach(s, up, low, end, to, pole):
        """arm or leg: the bone end comes to the point to, the elbow or knee points towards pole"""
        W = s.world(); A, B, C = [W[s.name[k]][:3, 3] for k in (up, low, end)]; to = np.asarray(to, float); l1, l2 = np.linalg.norm(B - A), np.linalg.norm(C - B); d = to - A; D = np.linalg.norm(d); D2 = min(D, (l1 + l2) * .9995); d = d / D; a = (l1 * l1 - l2 * l2 + D2 * D2) / (2 * D2); h = math.sqrt(max(l1 * l1 - a * a, 0)); p = np.asarray(pole, float) - A; p = nrm(p - d * (p @ d)); s.aim(up, low, A + d * a + p * h); s.aim(low, end, A + d * D2); return D <= (l1 + l2)
    def get(s, *mats, crease=180., edges=None, split=False, colour=False, guide='bone'):
        """the parts with these material names (all without names) as meshes in the present pose: {name: M}"""
        W = s.world(); out = {}
        for k, q in enumerate(s.parts):
            nm = q['mat'] or q['mesh'] or str(k); nm = f'{nm}#{k}' if split else nm
            if mats and not any(nm.startswith(m) for m in mats): continue
            P, N = q['P'], q['N']
            if q['skin'] >= 0 and q['J'] is not None:
                B = np.array([W[j] for j in s.joints]) @ s.ibm; w = q['W'] / np.maximum(q['W'].sum(1, keepdims=True), 1e-6); A = np.einsum('ij,ijkl->ikl', w, B[q['J']]); P = np.einsum('ikl,il->ik', A[:, :3, :3], P) + A[:, :3, 3]; N = None if N is None else nrm(np.einsum('ikl,il->ik', A[:, :3, :3], N))
            else: A = W[q['node']]; P = P @ A[:3, :3].T + A[:3, 3]; N = None if N is None else nrm(N @ np.linalg.inv(A[:3, :3]))
            g = s.grain(q, W) if q['skin'] >= 0 and q['J'] is not None else None
            if guide == 'uv' and q['uv'] is not None: g = strand(P, q['F'], q['uv'])
            m = mesh(P, q['F'], crease, g, q['uv'], n=N if crease >= 180 else None, edges=edges, wel=True); m.tex = None if not q['tex'] else q['tex']; m.mask = q['alpha'] == 'MASK'; m.col = q['col'][q['F']] if colour and q['col'] is not None else None; m.src = q; out[nm] = join([out[nm], m]) if nm in out else m
            if nm in out and out[nm] is not m: pass
        return out
def strand(P, F, uv):
    """the direction in which v grows on the surface: how the hair runs on a strip of hair"""
    T, U = P[F], uv[F]; e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; a, b = U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]; d = a[:, 0] * b[:, 1] - b[:, 0] * a[:, 1]; t = (e2 * a[:, :1] - e1 * b[:, :1]) * np.sign(d)[:, None]; g = np.zeros_like(P); [np.add.at(g, F[:, k], nrm(t)) for k in range(3)]; return nrm(g)
def _grain(s, q, W):
    """for every point the direction of the bone it hangs on: along the arm, along the finger"""
    d = []
    for i in s.joints:
        c = [k for k in s.nodes[i]['kids'] if k in s.joints]; nm = s.nodes[i]['name']; pick = [k for k in c if any(w in s.nodes[k]['name'] for w in ('spine', 'neck', 'head', 'lower', 'calf', 'foot', 'ball', '_02', '_03', 'middle'))] or c
        if pick: v = np.mean([W[k][:3, 3] for k in pick], 0) - W[i][:3, 3]
        elif i in s.par: v = W[i][:3, 3] - W[s.par[i]][:3, 3]
        else: v = np.array([0, 1., 0])
        d.append(v if np.linalg.norm(v) > 1e-6 else np.array([0, 1., 0]))
    d = nrm(np.array(d)); return nrm(np.einsum('ij,ijk->ik', q['W'], d[q['J']]) + 1e-9)
Model.grain = _grain
def vedra(path):
    """the great rock of the game (gx_vedra.json)"""
    m = json.load(open(path)); raw = base64.b64decode(m['b']); v, f = m['v'], m['f']; p = np.frombuffer(raw, np.int16, v * 3).reshape(-1, 3) * m['unit'] + np.array(m['at'], float); uv = np.frombuffer(raw, np.uint16, v * 2, v * 6).reshape(-1, 2) / 65535.; i = np.frombuffer(raw, np.uint16, f * 3, v * 10).reshape(-1, 3).astype(int); return p, i, uv
def comps(q):
    """number of the connected piece for every triangle of a part of a Model (pieces sewn together in one mesh: cap, shirt, rope ...)"""
    from scipy.sparse import csr_matrix; from scipy.sparse.csgraph import connected_components
    P2, F2 = weld(q['P'], q['F'], 1e-5); n = len(P2); return connected_components(csr_matrix((np.ones(len(F2) * 2), (np.r_[F2[:, 0], F2[:, 1]], np.r_[F2[:, 1], F2[:, 2]])), (n, n)))[1][F2[:, 0]]
def split_part(mod, i, groups):
    """part i of a model -> several parts by the pieces they are made of: groups {name: [piece numbers]}; '' = the rest"""
    q = mod.parts.pop(i); c = comps(q); used = np.zeros(len(c), bool)
    for nm, ids in groups.items(): k = np.isin(c, ids) if nm else ~used; used |= k; mod.parts.append({**q, 'mat': nm or q['mat'], 'F': q['F'][k]})
    return mod
