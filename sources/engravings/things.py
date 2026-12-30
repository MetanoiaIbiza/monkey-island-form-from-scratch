# things.py: what the plates have in common: people, boats, sea, clouds, fire, sheets of paper
from engraver import *
GAME = os.environ.get('GAME_ASSETS', os.path.join(HERE, 'game_assets')); FIG = os.environ.get('FIGURE_TEX', GAME)      # the unpacked models lie in WIP, the pictures with holes (hair) in FIG
class Put:
    """a place in the scene: everything added through it is turned, scaled and moved the same way"""
    def __init__(s, sc, R=None, t=(0, 0, 0), k=1., up=None): s.sc, s.R, s.t, s.k = sc, np.eye(3) if R is None else np.asarray(R, float), np.asarray(t, float), k; s.up = up
    def on(s, P): P = np.asarray(P, float) * s.k @ s.R.T + s.t; return P if s.up is None else s.up.on(P)
    def inv(s, P): P = np.asarray(P, float); P = P if s.up is None else s.up.inv(P); return (P - s.t) @ s.R / s.k
    def dirn(s, d): d = np.asarray(d, float) @ s.R.T; return d if s.up is None else s.up.dirn(d)
    def add(s, m, part, **k):
        q = m.tf(s.R, s.t, s.k)
        for a in ('hole', 'tex'):
            if hasattr(m, a): setattr(q, a, getattr(m, a))
        return s.sc.add(q, part, **k) if s.up is None else s.up.add(q, part, **k)
    def line(s, P, *a, **k): return s.sc.line(s.on(P), *a, **k)
# ------------------------------------------------------------------ flat shapes
def ears(p):
    """triangles of a flat outline (n, 2), any simple shape"""
    p = np.asarray(p, float); n = len(p); a = .5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]); ix = list(range(n)) if a > 0 else list(range(n))[::-1]; out = []
    cr = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]); guard = 0
    while len(ix) > 3 and guard < 4 * n:
        guard += 1; best = None
        for k in range(len(ix)):
            i, j, l = ix[k - 1], ix[k], ix[(k + 1) % len(ix)]; A, B, D = p[i], p[j], p[l]
            if cr(A, B, D) <= 1e-12: continue
            o = p[[q for q in ix if q not in (i, j, l)]]; c1 = (B[0] - A[0]) * (o[:, 1] - A[1]) - (B[1] - A[1]) * (o[:, 0] - A[0]); c2 = (D[0] - B[0]) * (o[:, 1] - B[1]) - (D[1] - B[1]) * (o[:, 0] - B[0]); c3 = (A[0] - D[0]) * (o[:, 1] - D[1]) - (A[1] - D[1]) * (o[:, 0] - D[0])
            if ((c1 >= 0) & (c2 >= 0) & (c3 >= 0)).any(): continue
            q = np.linalg.norm(A - D);
            if best is None or q < best[0]: best = (q, k, (i, j, l))
        if best is None: break
        out.append(best[2]); ix.pop(best[1])
    if len(ix) == 3: out.append(tuple(ix))
    return np.array(out)
def flat(p, R=None, t=(0, 0, 0), g=None):
    """a flat sheet from an outline in x, y; g: grain (angle in degrees or a direction for every point)"""
    p = np.asarray(p, float); P = np.c_[p, np.zeros(len(p))]; G = None if g is None else np.repeat([[math.cos(math.radians(g)), math.sin(math.radians(g)), 0]], len(p), 0) if np.isscalar(g) else np.c_[g, np.zeros(len(p))]; return mesh(P, ears(p), 180, G, n=np.repeat([[0, 0, 1.]], len(p), 0)).tf(R, t)
def screen_shape(cam, p, z, g=None):
    """a flat shape given in picture pixels, standing at distance z"""
    p = np.asarray(p, float); P = cam.back(p[:, 0], p[:, 1], np.full(len(p), float(z))); q = p * [1, -1]; G = None if g is None else np.repeat([cam.world((math.cos(math.radians(g)), math.sin(math.radians(g)), 0))], len(p), 0); return mesh(P, ears(q), 180, G, n=np.repeat([-cam.R[2]], len(p), 0))
# ------------------------------------------------------------------ sea
def sea(cam, y=0., x=(-60, 1460), top=None, bot=1440, nx=360, ny=420, waves=None, amp=1.):
    """water as seen by the camera: a net that is fine near and coarse far. waves: list of (length, height, direction in degrees, phase); far waves flatten out"""
    hz = cam.at(cam.p + np.array([cam.R[2][0], 0, cam.R[2][2]]) * 1e5)[1]; v = np.linspace(0, 1, ny); ys = hz + .6 + (bot - hz) * (.0015 + .9985 * v ** 1.5); xs = np.linspace(x[0], x[1], nx); X, Y = np.meshgrid(xs, ys); d = cam.ray(X, Y); s = (y - cam.p[1]) / np.minimum(d[..., 1], -1e-5); s = np.minimum(s, 9000); P = cam.p + d * s[..., None]; P[..., 1] = y; H = 0; dx = 0
    pix = s / cam.f * U; q = P.copy()
    for wl, h, a, ph in (waves or [(5.2, .16, 80, 0), (2.7, .085, 104, 1), (1.45, .045, 66, 2), (.8, .02, 97, 3)]):
        k = 2 * math.pi / wl; ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a)); warp = 1.3 * noise2(P[..., 0] / wl / 2.3 + ph, P[..., 2] / wl / 2.3, 5 + int(ph)); c = k * (P[..., 0] * ca + P[..., 2] * sa) + ph * 1.7 + warp; f = h * amp * np.clip(1.6 - pix * 14 / wl, 0, 1) * (.65 + .5 * noise2(P[..., 0] / wl / 3 + 9, P[..., 2] / wl / 3 - ph, 11)); q[..., 1] += f * (np.sin(c) + .22 * np.cos(2 * c)); q[..., 0] += -f * .5 * ca * np.cos(c); q[..., 2] += -f * .5 * sa * np.cos(c)
    return grid(q[::-1], 180, uv=False), hz
def sea_tone(base=.30, k=1.5, far=.0, extra=None):
    """dark where the wave turns its face to us, light on its back and crest"""
    def f(D, P, N, x, y): v = base + k * N[:, 2] + .10 * fbm2(x / 190, y / 46, 3, 3) + (D > .8) * 0; v = v + extra(P, x, y) if extra else v; return np.maximum(v, 0)
    return f
def level_lines(cam, d, y=0., bot=1500):
    """for the style of water (key phi): the lines lie at even distances on the surface itself, so they climb over every wave as if they were ruled on it. d(y) = distance of the lines at the picture height y"""
    ys = np.linspace(0, bot, 3001); f = lambda P, a, b, kd: np.interp(cam.at(np.c_[P[:, 0], np.full(len(P), y), P[:, 2]])[:, 1], ys, np.concatenate([[0], np.cumsum(np.diff(ys) / (kd * np.asarray(d(ys[1:])) / U))])); return f
def far_rock(sc, x, y, w, z=60., part='rock', turn=0., d=5.4, **k):
    """Es Vedra far away: x, y = middle of its foot in picture units, w = its width"""
    p, f, uv = vedra(os.path.join(GAME, 'gx_vedra.json')); c = (p.max(0) + p.min(0)) / 2; p = (p - [c[0], p[:, 1].min() + 1.5, c[2]]) @ rot('y', turn).T; wd = p[:, 0].max() - p[:, 0].min(); s_ = w * z / sc.cam.f * U / wd; o = sc.cam.back(x, y, z); R = np.stack([sc.cam.R[0], [0, 1, 0], np.cross(sc.cam.R[0], [0, 1, 0])], 1)
    if part not in sc.st: sc.style(part, g='far', dir=('along', (.22, -1, 0)), alb=.98, d=d, sm=5, c=.7, ci=.42, jump=14, x=52, l2=.55, l3=9, edge=0, halo=0, gain=.9, amb=.36, **k)
    sc.add(mesh(p * s_ @ R.T + o, f, 70), part)
def dry(w, pl, lim=.97):
    """takes the water out of a boat"""
    c = pl.inv(w.p.mean(1)); near_ = (np.abs(c[:, 0]) < 1.1) & (np.abs(c[:, 2]) < 3.04) & (c[:, 1] > -.56); k = np.zeros(len(c), bool); q = c[near_]; t = np.clip((q[:, 2] / 3.1 + 1) / 2, .002, .998); us = np.linspace(0, 1, 26); H_ = HULL(t[:, None], us[None], 1); j = (H_[..., 1] < q[:, 1:2]).sum(1).clip(1, 25); i = np.arange(len(q)); y0, y1 = H_[i, j - 1, 1], H_[i, j, 1]; f = np.clip((q[:, 1] - y0) / np.maximum(y1 - y0, 1e-6), 0, 1); xb = lerp(H_[i, j - 1, 0], H_[i, j, 0], f); k[near_] = np.abs(q[:, 0]) < xb * lim
    return M(w.p[~k], w.n[~k], None if w.g is None else w.g[~k], None, w.cl)
def ruled(sc, tone, d=6.4, ang=0, g='sky', **k):
    """the sky: ruled lines; tone(x, y) = how dark, in picture units"""
    sc.sky = dict(st={**STYLE, 'g': g, 'x': 0, 'l2': 9, 'l3': 9, 'sm': 0, 'hand': .8, **k}, tone=tone, ang=ang, d=d)
def cloud_bank(sc, x, y, w, h, n=26, z=900., seed=1, part='cloud', top=.5, under=5):
    """a heap of clouds: x, y = middle of its lower edge in picture units, w, h = its size. All balls are one thing, only where one stands before another there is a line. The foot is flat, as clouds are, with a few level strokes under it"""
    g = np.random.RandomState(seed); cam = sc.cam; k = z / cam.f * U; C, R_ = [], []; L_ = cam.world((-.50, .66, .56))
    if part not in sc.st: sc.style(part, g='sky', dir=('ring', L_), alb=1.05, amb=.44, d=6.2, sm=3, c=.85, ci=.75, x=20, l2=.62, l3=9, cast=False, gain=1., halo=0, lost=1.1, merge=True, jump=2.2, edge=0)
    q = f'{part}{x:.0f}'; sc.style(q, part, tone=lambda D, P, N, X, Y: np.clip(.50 - .74 * (N @ L_) + .24 * sstep(y - h * .62, y, Y), 0, .62))
    for i in range(n):
        u = np.clip((i + .5) / n * 2 - 1 + (g.rand() - .5) * .12, -1, 1); u = lerp(u, math.sin(u * math.pi / 2), .8); e = max(.06, 1 - abs(u - (top - .5) * .8) ** 1.8); r = h * (.17 + .17 * g.rand()) * (.55 + .70 * e); v = g.rand() ** .8 * e; yy = y - r * (.10 + .25 * g.rand()) - v * max(h - 1.55 * r, 0); C.append((x + u * w / 2, yy, z * (1 + .10 * v + .02 * g.rand()))); R_.append(r * k)
    for i in range(n):      # no ball hangs alone in the air
        for _ in range(12):
            o = np.array(C)[:, :2] - np.array(C[i][:2]); o = np.hypot(o[:, 0], o[:, 1]) * k / (np.array(R_) + R_[i]); o[i] = 9
            if np.sort(o)[1] < .80 or C[i][1] > y - R_[i] / k * .1: break
            C[i] = (C[i][0], C[i][1] + R_[i] / k * .22, C[i][2])
    ms = [ball((0, 0, 0), 1, 34).bend(lambda p, i=i: p * (1 + .11 * fbm3(p * 1.8 + i * 5.1, 2, seed))[:, None]).tf(rot('y', i * 47.), cam.back(*c), (r, r * .9, r)) for i, (c, r) in enumerate(zip(C, R_))]; m = join(ms); a = cam.at(m.p.mean(1)); m.p[..., 1] = np.maximum(m.p[..., 1], cam.back(x, y, z)[1]) if abs(cam.R[1][1] - 1) < 1e-6 else m.p[..., 1]; keep = a[:, 1] < y + .6; sc.add(M(m.p[keep], m.n[keep], None if m.g is None else m.g[keep]), q)
    for i in range(under): l = w * (.16 + .20 * g.rand()); xc = x + (g.rand() - .5) * w * .8; sc.ink([(xc - l / 2, y + 5 + 5.5 * i), (xc + l / 2, y + 5 + 5.5 * i)], 1.5 - .15 * i, 'sky', taper=(.1, .1))
def drop(sc, x, y, r, a=0., z=None, w=1.05, long=1.5, g='spray'):
    """a drop of water: a small clean egg with a dark lower edge"""
    t = np.linspace(0, 2 * np.pi, 16); c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a)); u, v = np.cos(t) * r * long, np.sin(t) * r; p = np.stack([x + u * c + v * s_, y - u * s_ + v * c], 1); sc.ink(p, w * (1 + .5 * np.sin(t + math.radians(a) + .6)), g, taper=(1, 1), over=min(r * .9, 4), z=z, hand=.5)
def gull_mark(sc, x, y, s=14, a=0.):
    """a bird far away: two bows"""
    c, n = math.cos(math.radians(a)), math.sin(math.radians(a))
    for e in (-1, 1): t = np.linspace(0, 1, 12); u, v = e * s * t, -s * .42 * np.sin(t * 2.5) + s * .10 * t; sc.ink(np.stack([x + u * c - v * n, y + u * n + v * c], 1), 1.6 * (1 - .75 * t), 'sky', taper=(.8, .3), over=1.5)
def splinters(sc, c, out, n=9, L_=.12, seed=1, part='wood', spread=.8, w=.014):
    """long pointed chips that stand in the fibre of the wood at a place where it broke"""
    g = np.random.RandomState(seed); out = nrm(out)
    for i in range(n): d = nrm(out + (g.rand(3) - .5) * spread); a = np.asarray(c) + (g.rand(3) - .5) * .03; l = L_ * (.5 + .8 * g.rand()); u = nrm(np.cross(d, g.rand(3) - .5)); v = np.cross(d, u); q = w * (.5 + g.rand() * .6); P = np.array([a + u * q, a - u * q * .5 + v * q * .8, a - u * q * .5 - v * q * .8, a + d * l]); sc.add(mesh(P, [[0, 1, 3], [1, 2, 3], [2, 0, 3]], 10, np.repeat(d[None], 4, 0), edges=20), part)
def crag(n=26, seed=1, tall=1., lo=.62, hi=1.):
    """one block: the space inside random planes, with exact flat faces"""
    from scipy.spatial import HalfspaceIntersection, ConvexHull
    g = np.random.RandomState(seed); d = nrm(g.randn(n, 3) * [1, .8, 1]); d = np.concatenate([d, np.eye(3), -np.eye(3)]); h = np.concatenate([lo + (hi - lo) * g.rand(n), np.full(6, 1.05)]); p = HalfspaceIntersection(np.c_[d, -h], np.zeros(3)).intersections; p = np.unique(np.round(p, 5), axis=0); H = ConvexHull(p); F_ = H.simplices.copy(); c = np.cross(p[F_[:, 1]] - p[F_[:, 0]], p[F_[:, 2]] - p[F_[:, 0]]); fl = (c * H.equations[:, :3]).sum(1) < 0; F_[fl] = F_[fl][:, ::-1]; return mesh(p, F_, 4, edges=13).tf(None, (0, 0, 0), (1, tall, 1))
def stone(c, s, seed=1, blocks=7, n=30, spread=.62):
    """a broken rock: some blocks pushed into each other, the highest in the middle"""
    g = np.random.RandomState(seed); out = []
    for i in range(blocks): a = i * 2.4 + g.rand(); r = spread * (i / max(blocks - 1, 1)) ** .6; k = lerp(1., .55, i / max(blocks - 1, 1)) * (.8 + .3 * g.rand()); out.append(crag(n, seed * 31 + i, 1.1).tf(rot('y', 360 * g.rand()) @ rot('x', 24 * (g.rand() - .5)), (math.cos(a) * r, -.45 * r - .1 * g.rand(), math.sin(a) * r), k * .8))
    return join(out).tf(None, c, s)
def foam(sc, pts, r, part='foam', seed=1, k=14, z=None):
    """white scallops where water breaks: small balls along a path in space, only their outline is drawn"""
    if part not in sc.st: sc.style(part, g='spray', dir=('ring', (0, 1, 0)), alb=1.3, amb=.7, d=5, sm=1, c=.72, ci=.6, edge=0, cast=False, merge=True, jump=1.2, lost=.9, gain=.7)
    g = np.random.RandomState(seed); pts = np.asarray(pts, float); sc.add(join([ball(p + (g.rand(3) - .5) * r * .8, (q * 1.25, q * .55, q * 1.25), k) for p in pts for q in [r * (.55 + .8 * g.rand())]]), part)
# ------------------------------------------------------------------ clouds, smoke, steam, dust: balls in front of balls, every ball its own thing, so that the edges scallop
def puffs(sc, c, r, part, squash=.86, k=30, seed=1, lump=.10):
    for i, (a, q) in enumerate(zip(np.asarray(c, float), np.broadcast_to(np.asarray(r, float), len(c)))):
        m = ball((0, 0, 0), 1, k); f = lambda p, i=i: p * (1 + lump * fbm3(p * 1.7 + i * 5.1, 2, seed))[:, None]; m = m.bend(f); sc.add(m.tf(rot('y', i * 47.), a, (q, q * squash, q)), part)
def plume(p0, p1, r0, r1, n, seed=1, spread=.55, bow=(0, 0, 0)):
    """balls along a rising column: small and close below, wide above"""
    g = np.random.RandomState(seed); out = []; p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    for i in range(n): u = (i + g.rand() * .8) / n; r = lerp(r0, r1, u ** .85) * (.65 + .6 * g.rand()); out.append((lerp(p0, p1, u) + np.asarray(bow) * math.sin(u * math.pi) + (g.rand(3) - .5) * 2 * spread * lerp(r0, r1, u) * [1, .5, .8], r))
    return np.array([a for a, _ in out]), np.array([r for _, r in out])
# ------------------------------------------------------------------ the boat of the game: round and pointed at both ends, bow at +z, water line at y .18
def HULL(t, u, s, inn=0.):
    t, u = np.asarray(t, float), np.asarray(u, float); k = 2 * t - 1; a = np.abs(k); e = u * np.pi / 2; sheer = .66 + np.where(k > 0, .6, .46) * a ** 3.2; keel = -.55 + .2 * a ** 5; b = 1.06 * np.maximum(0, 1 - a ** 2.6) ** .62; p = lerp(.7, 1.25, a ** 3); x = np.maximum(0, b * np.maximum(np.sin(e), 1e-9) ** p - inn)
    return np.stack(np.broadcast_arrays(s * x, keel + (sheer - keel) * lerp(1 - np.cos(e), u, a * a * .8) + inn * (1 - u) * .8, (3.1 - inn) * k * (1 - .08 * (1 - u) ** 2)), -1)
def boat_styles(sc, g='boat', d=6.):
    sc.style('hull', dir=('grain',), alb=.80, d=d, sm=2, g=g, x=62, lost=.9); sc.style('hull_in', 'hull', alb=.62); sc.style('wood', dir=('grain',), alb=.86, d=d * .92, sm=1, g=g, edge=.8); sc.style('deck', 'wood', alb=.88); sc.style('mast', dir=('across',), alb=.88, d=d * .85, sm=1, g=g)
    sc.style('sail', dir=('grain',), alb=1., d=d * 1.05, sm=8, g=g, x=64, ci=.6, edge=0, gain=.95); sc.style('net', dir=('ring', (.3, 1, .2)), alb=.72, d=d * .8, sm=2, g=g); sc.style('rope', dir=('across',), alb=.9, d=4.5, sm=1, g=g, c=.8); return sc
A_, P_, C_ = np.array([.09, .98, 2.72]), np.array([.09, 5.35, -1.75]), np.array([.05, 1.12, -2.42])
def yard(s): s = np.asarray(s, float); return np.stack([np.full(s.shape, A_[0]), lerp(A_[1], P_[1], s) + .16 * np.sin(s * np.pi), lerp(A_[2], P_[2], s)], -1)
def sail_at(s, v, side=1., belly=.62, sc_=.42):
    """a place on the lateen sail: s along the yard, v from the yard to the free edge"""
    s, v = np.broadcast_arrays(np.asarray(s, float), np.asarray(v, float)); top = yard(s); a = s < sc_; q = np.where(a, s / sc_, (s - sc_) / (1 - sc_))[..., None]; F1 = lerp(A_, C_, q) + np.stack([0 * s, .1 * np.sin(q[..., 0] * np.pi), 0 * s], -1); F2 = lerp(C_, P_, q) + np.stack([0 * s, 0 * s, .12 * np.sin(q[..., 0] * np.pi)], -1); F_ = np.where(a[..., None], F1, F2)
    b = belly * np.sin(np.pi * np.clip(v, 0, 1)) ** .8 * np.sin(np.pi * np.clip(s * .92 + .04, 0, 1)) ** .7 * (1 + .05 * np.sin(s * 17) * (1 - v)); o = lerp(top, F_, v[..., None]); o[..., 0] += side * b; return o
def boat(pl, sail=True, side=1., belly=.62, stuff=True, oars=True, lamp=True, benches=(-.98, .86), nt=44, rudder=True, seams=1., shrouds=(1, -1), mast=True, posts=(1, -1)):
    """pl: a Put. The llaut of the game with planks, ribs, benches, mast, lateen sail, rudder, net and lamp"""
    T = np.linspace(.004, .996, nt); lam = np.linspace(0, 1, 5)
    for s in (-1, 1):
        for u0, u1, part in ((.10, .5, 'hull'), (.5, .8, 'hull'), (.8, .9, 'hull'), (.9, 1., 'hull')): U = lerp(u0, u1, lam); G = HULL(T[:, None], U[None], s); pl.add(grid(G, 180, flip=s < 0, g='u', uv=False), part, **({'alb': .62} if u0 == .8 else {'alb': .95} if u0 == .9 else {'alb': .72} if u0 == .5 else {}))
        U = np.linspace(.2, 1, 8); pl.add(grid(HULL(T[:, None], U[None], s, .05), 180, flip=s > 0, g='u', uv=False), 'hull_in')
        for u, r in ((1., .046), (.8, .024), (.9, .02)): p = HULL(np.linspace(.01, .99, 40), u, s); p[:, 0] += s * (.0 if u == 1 else .008); pl.add(tube(p, r, 8, g='u'), 'wood', dir=('grain',), edge=0)
        for u in (.2, .31, .42, .575, .65, .725): pl.line(HULL(np.linspace(.03, .97, 90), u, s) + [s * .004, 0, 0], .95 * seams, 'hull', lift=.004, taper=(.3, .3), tone=.4)
        for i in range(1, 13): t = i / 13; pl.add(tube(HULL(t, np.array([.22, .4, .58, .76, .97]), s, .06), .026, 6), 'wood', edge=0)
    for e, y1 in ((1, 1.62), (-1, 1.22)):
        if e not in posts: continue
        pl.add(board((0, -.2, e * 2.86), (0, .55, e * 3.06), .075, .13, (0, 0, e)), 'wood'); pl.add(board((0, .5, e * 3.05), (0, y1, e * 3.18), .078, .14, (0, 0, e), to=.92), 'wood'); pl.add(board((0, y1 - .02, e * 3.18), (0, y1 + .16, e * 3.2), .1, .165, (0, 0, e)), 'wood')
    for e, z0, n in ((1, 2.05, 5), (-1, 2.2, 4)):
        for i in range(n): z = z0 + (i + .5) * (3 - z0) / n; p = HULL(.5 + e * z / 6.2, .94, 1); pl.add(board((-p[0] + .03, p[1], e * z), (p[0] - .03, p[1], e * z), (3 - z0) / n - .006, .035), 'deck')
    for i in range(6): x = -.58 + i * .232; l = math.sqrt(max(0, 1 - (x / .95) ** 2)) * 2.15; pl.add(board((x, .268, -l), (x, .268, l), .215, .03), 'deck')
    for z in benches: w = HULL(.5 + z / 6.2, .8, 1)[0] - .05; pl.add(board((-w, .56, z), (w, .56, z), .25, .045), 'deck'); pl.add(box((0, .41, z), (.07, .26, .16)), 'deck')
    if mast: pl.add(tube([[0, .2, .86], [0, 1.6, .88], [0, 3.62, .94]], [.07, .06, .048], 12, g='u'), 'mast')
    if sail:
        s = np.linspace(.0, 1, 46); v = np.linspace(0, 1, 26); G = sail_at(s[:, None], v[None], side, belly); pl.add(grid(G, 180, g='u', uv=False), 'sail'); pl.add(tube(yard(np.linspace(-.03, 1.03, 14)), .046 - .02 * np.abs(np.linspace(0, 1, 14) - .4), 10), 'mast')
        for i in range(1, 9): q = np.full(40, i / 9.); pl.line(sail_at(q, np.linspace(.02, .985, 40), side, belly) + [side * .012, 0, 0], .8, 'sail', lift=.006, taper=(.2, .2)); pl.line(sail_at(q, np.linspace(.02, .985, 40), side, belly) - [side * .012, 0, 0], .8, 'sail', lift=.006, taper=(.2, .2))
        for i in range(10): p = yard(.02 + i * .105); a = np.linspace(0, 2 * math.pi, 14); pl.line(np.stack([p[0] + np.cos(a) * .06, p[1] + np.sin(a) * .06, np.full(14, p[2])], 1), .9, 'rope')
        for s0, s1, v0, v1 in ((.26, .37, .5, .7), (.56, .67, .2, .36), (.74, .82, .4, .66)):      # patches with stitches
            e = np.array([[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]], float); q = np.concatenate([resample(e[i:i + 2], 12) for i in range(4)]); S_ = lerp(s0, s1, q[:, 0]) + q[:, 1] * .012; V_ = lerp(v0, v1, q[:, 1])
            for d in (.014, -.014): pl.line(sail_at(S_, V_, side, belly) + [d * side, 0, 0], .9, 'sail', lift=.007)
            for i in range(0, len(q), 3): k = (q[i] - .5) * .82 + .5; pl.line(np.stack([sail_at(lerp(s0, s1, w[0]) + w[1] * .012, lerp(v0, v1, w[1]), side, belly) + [side * .016, 0, 0] for w in (q[i] * 1.06 - .03, k)]), .8, 'sail', lift=.008)
    rp = lambda a, b, sag=.03, r=.011: pl.add(tube(curve([a, (np.asarray(a) + b) / 2 - [0, sag, 0], b], 16), r, 6, cap=None), 'rope')
    if mast: rp(np.array([0, 3.58, .94]), np.array([0, 1.6, 3.12]))
    for q in (shrouds if mast else ()): rp(np.array([.02 * q, 3.55, .93]), np.array([.75 * q, .74, -.35 if q > 0 else -.2]))
    if sail: rp(C_, np.array([.28, .98, -2.75]), .05); rp(P_, np.array([-.3, .95, -2.7]), .25, .009)
    if rudder: pl.add(board((0, -.5, -3.3), (0, 1.02, -3.36), .05, .34, (1, 0, 0), to=.7).tf(), 'wood'); pl.add(tube([[0, 1.0, -3.3], [0, 1.14, -2.8], [.05, 1.12, -2.05]], [.03, .026, .022], 8), 'wood', edge=0)
    for z in (-.42, 1.35):
        for s in (-1, 1): p = HULL(.5 + z / 6.2, 1., s); pl.add(tube([[p[0] - s * .01, p[1] - .02, z], [p[0] - s * .01, p[1] + .16, z]], .018, 8), 'wood', edge=0)
    if stuff:
        a, v = np.meshgrid(np.linspace(0, 2 * math.pi, 40), np.linspace(1, .02, 14)); r = .46 * v; H = np.stack([np.cos(a) * r * 1.15 + .12, .28 + .3 * np.maximum(0, np.cos(v * np.pi / 2)) ** .8 * (1 + .16 * np.sin(a * 3 + v * 4)), -1.72 + np.sin(a) * r * .8], -1); pl.add(grid(H, 180, flip=True, uv=False), 'net')
        for i in range(9): a = i * 2.4; r = .16 + .3 * math.sqrt(i / 9); pl.add(ball((math.cos(a) * r * 1.1 + .12, .38 + .2 * (1 - r * 1.6), -1.72 + math.sin(a) * r * .8), (.055, .04, .055), 12), 'wood', dir=('ring', (0, 1, 0)))
    if lamp: pl.add(tube([[0, 1.16, -3.26], [0, 1.72, -3.25], [0, 1.95, -3.38], [0, 1.98, -3.56], [0, 1.9, -3.66], [0, 1.83, -3.66]], .016, 7), 'wood', edge=0, alb=.3); lantern(pl, (0, 1.55, -3.66), .2)
def lantern(pl, c, h):
    c = np.asarray(c, float); pl.add(lathe([(h * .42, 0), (h * .42, h * .12), (h * .34, h * .14)], 8, crease=20).tf(None, c - [0, h * .5, 0]), 'wood', alb=.3); pl.add(lathe([(h * .32, h * .14), (h * .32, h * .92)], 8, crease=20, edges=20).tf(None, c - [0, h * .5, 0]), 'sail'); pl.add(lathe([(h * .44, h * .92), (h * .12, h * 1.22), (h * .05, h * 1.35), (0, h * 1.36)], 8, crease=20, edges=20).tf(None, c - [0, h * .5, 0]), 'wood', alb=.3)
def oar(pl, a, b, up=(0, 0, 1), blade=.62, part='wood', cut=None, wide=.060):
    """from the grip a to the tip b. cut: only the part between two shares of its length (for a broken one)"""
    a, b = np.asarray(a, float), np.asarray(b, float); L_ = np.linalg.norm(b - a); t = (b - a) / L_; u0, u1 = cut or (0, 1); s = lambda x: a + t * L_ * x; ub = 1 - blade / L_; r = lambda x: .030 - .007 * x
    if u0 < ub + .1: e = min(u1, ub + blade / L_ * .55); q = np.linspace(u0, e, 12); pl.add(tube([s(x) for x in q], [r(x) * (1 if x < ub else 1 - .8 * (x - ub) / (blade / L_ * .55)) for x in q], 12, cap='round'), part, dir=('grain',), edge=0)
    if u1 > ub:
        n = nrm(np.cross(t, up)); w = nrm(np.cross(n, t)); v0 = max(u0, ub); q = np.linspace(v0, u1, 22); v = (q - ub) / (1 - ub); hw = wide * (.42 + .70 * sstep(0, .45, v)) * np.sqrt(np.clip(1 - np.clip((v - .86) / .15, 0, 1) ** 2.4, .02, 1)); u = np.linspace(-1, 1, 9)
        for e in (1, -1): G = np.array([[s(x) + w * h * k + n * e * (.004 + .010 * (1 - abs(k))) for k in u] for x, h in zip(q, hw)]); pl.add(grid(G, 180, flip=e < 0, g='u', uv=False), part, edge=0)
# ------------------------------------------------------------------ people
CLOTHES = dict(cap=[10, 13], vest=[2], shirt=[0, 1, 11, 24, 27], sash=[9, 16, 17], trousers=[3], shoes=[5, 6, 7, 21, 25, 26], soles=[4, 19], coil=[18, 20, 22, 23])
def tomeu(t=.5, clip='idle'): m = Model(os.path.join(WIP, 'm_tomeu.json')).clip(clip, t); i = [k for k, q in enumerate(m.parts) if q['mat'] == 'tomeu_clothes'][0]; return split_part(m, i, {**CLOTHES, '': None})
def people_styles(sc, g='man', d=5.6):
    C_ = dict(dir=('across',), g=g, edge=0, sm=6, x=60, jump=6, inside=.9)
    sc.style('shirt', **C_, d=d, alb=1.); sc.style('vest', **C_, d=d, alb=.66); sc.style('trousers', **C_, d=d * 1.05, alb=.72); sc.style('cap', **{**C_, 'dir': ('ring', (.25, 1, 0))}, d=d * .95, alb=.70); sc.style('sash', **{**C_, 'dir': ('ring', (0, 1, 0))}, d=d * .9, alb=.58); sc.style('shoes', **C_, d=d * .9, alb=.62); sc.style('soles', 'shoes', alb=.5); sc.style('coil', **C_, d=d * .8, alb=.95, c=1.); sc.style('coat', **C_, d=d * 1.05, alb=.55); sc.style('hat', **{**C_, 'dir': ('ring', (0, 1, 0))}, d=d, alb=.6)
    sc.style('skin', dir=('across',), g=g, edge=0, sm=3, d=d * .84, alb=1., c=.95, ci=.8, jump=3.5, gain=.92, x=52); sc.style('eyes', 'skin', alb=1., hatch=False); sc.style('hair', dir=('grain',), g=g, edge=0, sm=2, d=d * .8, alb=1.1, c=.75, ci=.5, merge=True, jump=16, x=24, l2=.62, l3=.9, gain=.85, halo=0); sc.style('brows', 'hair', alb=.8); return sc
def person(pl, m, skip=(), names=None, **over):
    """adds a figure in its present pose. skip: parts to leave out"""
    names = names or {'tomeu_beard': 'hair', 'tomeu_hair': 'hair', 'tomeu_brows': 'brows', 'tomeu_skin': 'skin', 'tomeu_eyes': 'eyes', 'tomeu_clothes': 'vest'}
    for k, q in m.get(guide='bone').items():
        if k in skip: continue
        p = names.get(k, k)
        if q.mask: q = m.get(k, guide='uv')[k]; im = Image.open(os.path.join(FIG, q.tex)); q.hole = np.where(np.asarray(im.convert('RGBA'))[..., 3] > 90, 255, 0).astype(np.uint8)
        pl.add(q, p, **over.get(p, {}))
def face_to(m, to, w=1.):
    """turns neck and head towards a point of the figure's space; w = how much of the way"""
    for b, k in (('neck_01', .45), ('head', 1.)):
        H = m.world()[m.name['head']]; d, e = H[:3, 2], nrm(np.asarray(to, float) - H[:3, 3] - H[:3, 1] * .04); ax = np.cross(d, e); l = np.linalg.norm(ax)
        if l > 1e-6: m.set(b, rot(ax, math.degrees(math.atan2(l, d @ e)) * k * (w if b == 'head' else w * .8)))
    return m
def hand_frame(m, side):
    """along the hand, towards the thumb, out of the palm"""
    W_ = m.world(); p = lambda n: W_[m.name[n]][:3, 3]; h = p(f'hand_{side}'); a = nrm((p(f'index_01_{side}') + p(f'pinky_01_{side}')) / 2 - h); t = p(f'index_01_{side}') - p(f'pinky_01_{side}'); t = nrm(t - a * (a @ t)); n = np.cross(t, a)
    if not hasattr(m, '_palm'): m._palm = {}
    if side not in m._palm: d = sum(p(f'{f}_03_{side}') - p(f'{f}_01_{side}') for f in ('index', 'middle', 'ring', 'pinky')); m._palm[side] = 1 if d @ n > 0 else -1      # at rest the fingers bend a little towards the palm
    return a, t, n * m._palm[side]
def bend_to(m, bone, tip, ax, deg, way):
    """turns a bone round ax so that its tip goes the way"""
    p, q = m.at(bone), m.at(tip); d = np.cross(ax, q - p) @ way; m.set(bone, rot(ax, deg if d >= 0 else -deg))
def fingers(m, side, curl=(62, 78, 48), thumb='wrap', spread=0.):
    a, t, n = hand_frame(m, side)
    for i, f in enumerate(('index', 'middle', 'ring', 'pinky')):
        if spread: m.set(f'{f}_01_{side}', rot(n, spread * (1.5 - i) * (1 if (np.cross(n, a) @ t) > 0 else -1)))
        for j, d in enumerate(curl if not isinstance(curl, dict) else curl[f]): b = f'{f}_0{j + 1}_{side}'; ax = t; e = m.world()[m.name[b]][:3, :3]; tip = f'{f}_0{j + 2}_{side}' if j < 2 else None; bend_to(m, b, tip, ax, d, n) if tip else m.set(b, rot(ax, d * m._sg)); m._sg = 1 if j == 2 else (1 if np.cross(ax, a) @ n > 0 else -1)
    d1, d2, d3 = dict(wrap=((.50, .42, .75), (.80, .02, .60), (.75, -.45, .10)), fist=((.55, .35, .75), (.70, -.30, .65), (.20, -.85, .40)), rest=((.70, .62, .30), (.85, .42, .25), (.9, .3, .2)), up=((.45, .85, .25), (.30, .95, .1), (.15, 1., 0.)))[thumb]; v = lambda d: a * d[0] + t * d[1] + n * d[2]
    m.aim(f'thumb_01_{side}', f'thumb_02_{side}', m.at(f'thumb_01_{side}') + v(d1)); m.aim(f'thumb_02_{side}', f'thumb_03_{side}', m.at(f'thumb_02_{side}') + v(d2)); e, f = nrm(v(d2)), nrm(v(d3)); ax = np.cross(e, f); l = np.linalg.norm(ax); l > 1e-6 and m.set(f'thumb_03_{side}', rot(ax, math.degrees(math.atan2(l, e @ f)))); return m
def turn_hand(m, side, a2, n2):
    """turns the hand: a2 = where the fingers point, n2 = where the palm looks"""
    a, t, n = hand_frame(m, side); a2 = nrm(a2); n2 = nrm(np.asarray(n2, float) - a2 * (a2 @ n2)); A = np.stack([a, np.cross(n, a), n], 1); B = np.stack([a2, np.cross(n2, a2), n2], 1); return m.set(f'hand_{side}', B @ A.T)
def grip(m, side, c, ax, pole, r=.028, thumb_to=None, reach_=.082, curl=(58, 76, 52)):
    """a hand round a pole: c = place on its middle line, ax = its direction, pole = where the elbow goes; thumb_to = towards which end the thumb points"""
    ax = nrm(ax); c = np.asarray(c, float); ok = True
    for _ in range(4):
        a, t, n = hand_frame(m, side); s = np.sign(t @ ax) or 1.; s = s if thumb_to is None else np.sign(ax @ np.asarray(thumb_to, float)); t2 = ax * s; fo = nrm(c - m.at(f'lowerarm_{side}')); a2 = nrm(fo - t2 * (fo @ t2)); n2 = np.cross(t2, a2) * m._palm[side]; ok = m.reach(f'upperarm_{side}', f'lowerarm_{side}', f'hand_{side}', c - a2 * reach_ - n2 * (r + .016), pole); turn_hand(m, side, a2, n2)
    fingers(m, side, curl); return ok
# ------------------------------------------------------------------ Tomeu's head: his own beard in locks, eyes that look somewhere, brows, an open mouth
def lock(path, r, flat_=.55, n=26, k=12, tip=.03, up=None):
    """a lock of hair: thick in the middle, pointed at the end, lines along it"""
    p = curve(path, n); s = np.linspace(0, 1, n); return tube(p, r * np.maximum(tip, np.interp(s, [0, .12, .4, .75, 1], [.55, .92, 1., .68, tip])), k, cap=None, flat=flat_, up=up)
class Head:
    """places in the space of the head bone: eyes (.032, .040, .097), nose tip (0, -.005, .141), mouth (0, -.043, .114), chin (0, -.075, .10)"""
    def __init__(s, pl, m): s.pl, s.m = pl, m; H = m.world()[m.name['head']]; s.H = H; s.q = Put(pl.sc, H[:3, :3], H[:3, 3], 1., pl)
    def loc(s, d): """a direction of the figure's space in the space of the head"""; return np.asarray(d, float) @ s.H[:3, :3]
    def beard(s, flow=(0, -1, .3), L_=.30, seed=1, wave=.020, part='beard', gather=.62, curl=1.):
        """locks from ear to ear in four layers, each with a few single hairs drawn on it"""
        g = np.random.RandomState(seed); f = nrm(s.loc(flow)); side = np.array([1., 0, 0]); root = lambda u: np.array([.080 * math.sin(u * 1.32) / math.sin(1.32), np.interp(abs(u), [0, .25, .5, .8, 1.], [-.066, -.050, -.040, -.018, .006]), np.interp(abs(u), [0, .25, .5, .8, 1.], [.104, .102, .078, .040, .008])])
        us = np.concatenate([np.linspace(-1, 1, 14), np.linspace(-.86, .86, 12), np.linspace(-.56, .56, 8), np.linspace(-.22, .22, 3)]); lay = [0] * 14 + [1] * 12 + [2] * 8 + [3] * 3
        for i, (u, l) in enumerate(zip(us, lay)):
            r0 = root(u); out = nrm(np.array([r0[0] * 1.1, -.025, r0[2] + .03])); Ln = L_ * np.interp(abs(u), [0, .5, 1], [1., .80, .42]) * (.80 + .34 * g.rand()) * (1 - .08 * l); ph = g.rand() * 6; pts = []; am = wave * (.6 + .8 * g.rand())
            for t in np.linspace(0, 1, 9): q = r0 + out * (.008 + .006 * l + .030 * math.sin(math.pi * min(1, t * 1.1)) * (1 - .4 * abs(u))) + f * Ln * t ** 1.06; q = q - side * q[0] * gather * t ** 1.4 + side * am * math.sin(ph + t * 6.5 * curl) * t ** .9 + np.cross(f, side) * am * .7 * math.cos(ph + t * 5.6 * curl) * t; pts.append(q)
            r = .0140 * (1.05 - .25 * abs(u)) * (.75 + .45 * g.rand()); m = lock(pts, r, .62, 34, 12, tip=.02); s.q.add(m, part); p = curve(pts, 34); ta, A, B = frames(p); rr = r * np.interp(np.linspace(0, 1, 34), [0, .12, .4, .75, 1], [.55, .92, 1., .68, .02])
            for w in g.rand(3) * 2 * np.pi if l else g.rand(2) * 2 * np.pi: a, b = sorted(g.randint(1, 33, 2)); a, b = (a, b) if b - a > 9 else (2, 24); ww = w + np.linspace(0, .9 * (g.rand() - .5), 34); s.q.line((p + rr[:, None] * 1.03 * (A * np.cos(ww)[:, None] + B * .62 * np.sin(ww)[:, None]))[a:b], .85, part, lift=.0015, taper=(.3, .2))
        return s
    def moustache(s, droop=.045, spread=.060, part='beard'):
        for e in (-1, 1):
            for r, dy, dz in ((.0105, 0, .004), (.0085, -.009, .000)): s.q.add(lock([(e * .004, -.026 + dy, .124 + dz), (e * .022, -.028 + dy, .126 + dz), (e * .046, -.040 + dy, .106 + dz), (e * spread, -.040 - droop + dy, .088 + dz)], r, .8, 24, 10), part)
        return s
    def brows(s, up=.006, tilt=0., part='brow'):
        for e in (-1, 1): s.q.add(lock([(e * .012, .054 + up + tilt, .121), (e * .034, .062 + up, .117), (e * .062, .052 + up - tilt, .094)], .0062, .7, 18, 8), part)
        return s
    def eyes(s, look=(0, 0, 1), r=.0052, open_=1.):
        d = nrm(s.loc(look)); a = np.linspace(0, 2 * np.pi, 20)
        for e in (-1, 1):
            c = np.array([e * .0325, .0405, .0905]); n = nrm(np.array([d[0], d[1], max(d[2], .45)])); q = c + n * .0142; x = nrm(np.cross((0, 1, 0), n)); y = np.cross(n, x)
            for k in (1., .62, .25): s.q.line(q + (x * np.cos(a)[:, None] + y * np.sin(a)[:, None]) * r * k, 1.5, 'skin', lift=.02, taper=(1, 1), hand=.2)
            b = np.linspace(0, 1, 9)[:, None]; lid = np.array([e * .018, .040, .099]) * (1 - b) + np.array([e * .049, .039, .090]) * b; lid[:, 1] += np.sin(b[:, 0] * np.pi) * .0115 * open_; lid[:, 2] += np.sin(b[:, 0] * np.pi) * .007; s.q.line(lid, 1.7, 'skin', lift=.02, hand=.3); low = lid.copy(); low[:, 1] = .040 - np.sin(b[:, 0] * np.pi) * .0085; s.q.line(low, .9, 'skin', lift=.02, hand=.3)
        return s
    def mouth(s, w=.016, h=.012, y=-.050): s.q.add(ball((0, y, .108), (w, h, .012), 18), 'dark'); return s
    def furrows(s):
        for y, w in ((.076, .042), (.085, .036)): x = np.linspace(-w, w, 14); s.q.line(np.stack([x, y - .003 * np.cos(x * 90) - 5 * x * x * .4, .124 - 9 * x * x], 1), .9, 'skin', lift=.03)
        for e in (-1, 1): s.q.line([(e * .052, .040, .087), (e * .066, .046, .070)], .8, 'skin', lift=.03); s.q.line([(e * .052, .035, .087), (e * .066, .032, .070)], .8, 'skin', lift=.03); s.q.line([(e * .020, -.004, .118), (e * .032, -.018, .112), (e * .040, -.034, .104)], .9, 'skin', lift=.03)
        return s
    def back(s, n=9, L_=.055, seed=4, part='hair', flow=(0, -1, -.2)):
        g = np.random.RandomState(seed); f = nrm(s.loc(flow))
        for i in range(n): u = lerp(-1.9, 1.9, i / (n - 1)); r0 = np.array([.083 * math.sin(u), .02, -.012 - .072 * math.cos(u)]); o = nrm(r0 * [1, 0, 1]); l = L_ * (.8 + .5 * g.rand()); s.q.add(lock([r0, r0 + o * .012 + f * l * .4, r0 + o * .014 + f * l + [(g.rand() - .5) * .02, 0, 0]], .012, .6, 14, 9), part)
        return s
def head_styles(sc, g='man', d=4.6):
    sc.style('beard', dir=('grain',), g=g, edge=0, sm=1, d=d, alb=1., amb=.62, c=.95, ci=.7, x=30, l2=.66, l3=.92, gain=.9, jump=3); sc.style('hair', 'beard', alb=.72); sc.style('brow', 'beard', alb=.62, d=d * .85); sc.style('dark', dir=('ring', (0, 1, 0)), g=g, d=d * .8, alb=.02, c=1., bias=.4); sc.style('skin', 'skin' if 'skin' in sc.st else None, d=d, gain=.78, bias=-.05); return sc
# ------------------------------------------------------------------ a sardine. Along x: nose at +.5, tail at -.5; back up. bend: how the body is curved while it leaps
def sardine(pl, bend=.5, g='fish', d=5.4, smug=1.):
    sc = pl.sc; up_ = nrm(pl.dirn((0, 1, 0))); sc.style('fish', dir=('across',), g=g, alb=.97, d=d, sm=4, c=1.15, ci=.8, edge=0, x=56, gain=.95, tone=lambda D, P, N, x, y: np.maximum(D, .40 * sstep(.42, .80, N @ up_))); sc.style('fin', g=g); sc.style('fisheye', g=g)      # a dark back, a silver side
    H = lambda s: np.interp(s, [0, .015, .05, .11, .2, .33, .5, .66, .8, .9, .955, 1.], [.004, .022, .048, .074, .098, .115, .112, .088, .056, .034, .026, .028]); top = lambda s: H(s) * np.interp(s, [0, .2, .5, 1], [.92, .92, .86, .9]); bot = lambda s: H(s) * np.interp(s, [0, .2, .5, 1], [.95, 1.05, 1.16, 1.]); wid = lambda s: H(s) * np.interp(s, [0, .1, .3, .7, .95, 1], [.8, .62, .5, .42, .22, .12])
    def warp(p): p = np.asarray(p, float); a = -p[..., 0] * bend * 2.2; r = 1 / max(abs(bend) * 2.2, 1e-3) * (1 if bend >= 0 else -1); x = p[..., 0]; y = p[..., 1]; th = x / r; return np.stack([(r + y) * np.sin(th), (r + y) * np.cos(th) - r, p[..., 2] + .05 * np.sin(x * 5) * 0], -1)
    n, k = 90, 44; s = np.linspace(0, 1, n) ** .9; w = np.arange(k) / k * 2 * np.pi; cy, sy = np.cos(w), np.sin(w); yy = np.where(cy > 0, top(s)[:, None] * cy, bot(s)[:, None] * cy); B = np.stack([np.repeat((.5 - s)[:, None], k, 1), yy, wid(s)[:, None] * sy], -1); ax = np.zeros_like(B); ax[..., 0] = 1; m = grid(B, 180, wrap=True, g=ax, uv=False); m = m if (m.n[:, 0] * (m.p[:, 0] - [0, 0, 0]) * [0, 1, 1]).sum() > 0 else grid(B, 180, wrap=True, g=ax, uv=False, flip=True); pl.add(m.bend(warp), 'fish')
    side = lambda sx, y, off=.002: np.array([.5 - sx, y * (top(sx) if y > 0 else bot(sx)), wid(sx) * math.sqrt(max(0, 1 - y * y)) + off])      # a place on the side that looks at us
    ln = lambda pts, wd, **q: pl.line(warp(np.array(pts)), wd, 'fish', lift=.02, **q)
    ln([side(lerp(.185, .20, abs(a)) + .035 * (1 - a * a) , a) for a in np.linspace(.80, -.86, 26)], [1.6] * 13 + [1.9] * 13); ln([side(.172 + .03 * (1 - a * a), a) for a in np.linspace(.6, -.7, 20)], .9)      # gill cover
    q = curve([(.010, -.26, 0), (.034, -.47, 0), (.064, -.50, 0), (.092, -.34, 0), (.108, -.06, 0)], 24); ln([side(a, b) for a, b, _ in q], np.interp(np.linspace(0, 1, 24), [0, .25, .6, 1], [1.1, 2.3, 2.7, 1.5])); ln([side(.096 + .017 * u, -.02 - .13 * u * u + .05 * u) for u in np.linspace(-.5, 1, 9)], 1.7, taper=(.3, .3)); ln([side(.050 + .022 * u, -.66 + .05 * u * u) for u in np.linspace(-1, 1, 9)], 1.)      # a long smirk that ends in the cheek, and the chin under it
    # the eye of somebody who has won: a heavy straight lid, the pupil half behind it and turned back to the loser
    e = side(.096, .32, 0); c = warp(e[None])[0]; R_ = .0270; pl.add(ball(c + [0, 0, -.002], (R_, R_, .007), 22), 'fisheye'); E_ = lambda x, y: np.stack([c[0] + np.asarray(x, float) * np.ones(np.shape(y)), c[1] + np.asarray(y, float) * np.ones(np.shape(x)), np.full(np.broadcast(x, y).shape, c[2] + .008)], 1); u = np.linspace(-1, 1, 18); lid = lambda x: .0030 + .16 * x + .0022 * (1 - (x / R_) ** 2)
    pl.line(E_(u * R_ * 1.10, lid(u * R_ * 1.10)), 3.3, 'fish', lift=.03, hand=.4, taper=(.7, .5)); pl.line(E_(u * R_ * .84, lid(u * R_ * .84) + .0086 * (1 - .5 * u * u)), .9, 'fish', lift=.03)      # the lid and its fold
    for r in np.arange(.0008, .0136, .0017): a = np.linspace(np.pi, 2 * np.pi, 16); x = -.0082 + np.cos(a) * r; pl.line(E_(x, np.minimum(lid(x), .0030 + np.sin(a) * r)), 2.4, 'fish', lift=.03, taper=(1, 1), hand=.2)
    a = np.linspace(1.12 * np.pi, 1.88 * np.pi, 14); pl.line(E_(np.cos(a) * R_ * 1.22, np.sin(a) * R_ * 1.16), 1.1, 'fish', lift=.03); a = np.linspace(.20 * np.pi, .74 * np.pi, 14); pl.line(E_(np.cos(a) * R_ * 1.42, np.sin(a) * R_ * 1.42 + .002 - .10 * np.cos(a) * R_), 1.9, 'fish', lift=.03, taper=(.3, .3))      # the lower lid, pushed up by the smile, and a raised brow
    for i in range(3): u = .115 + .017 * i; ln([side(u + .012 * (1 - a * a), a) for a in np.linspace(.05, -.42, 8)], .8)
    for r_, (y0, off) in enumerate(((.66, 0), (.42, .5), (.18, 0), (-.06, .5), (-.30, 0))):      # scales, fewer towards the belly
        for j in range(30 - 3 * r_): u = .245 + (j + off) * .0215; w = .0105; y0_ = y0; ln([side(u + w * (1 - a * a) * 1.0, y0_ - a * .115) for a in np.linspace(-1, 1, 7)], .95 if r_ < 3 else .8, taper=(.2, .2)) if u < .86 else None
    for j in range(7): u = .27 + j * .075; q = [side(u + .008 * math.cos(a), .10 + .055 * math.sin(a)) for a in np.linspace(0, 2 * np.pi, 9)]; ln(q, 2.2, taper=(1, 1)); ln([np.mean(q, 0) + [.002, 0, .001], np.mean(q, 0) - [.002, 0, -.001]], 3.2, taper=(1, 1))      # the row of dark spots
    def fin(pts, root, rays, sweep, thick=1.):      # a fin: outline, its rays as grain and as lines
        P = np.array([[x, y, 0] for x, y in pts], float); root = np.array(root, float); g_ = np.array([nrm(p[:2] - root) for p in P]); m = flat(P[:, :2], g=g_); pl.add(m.bend(warp), 'fin'); o = P[:, :2]
        for u in np.linspace(.06, .94, rays): e_ = resample(o[:sweep], 100)[int(u * 99)]; pl.line(warp(np.array([[*lerp(root, e_, v), .003] for v in np.linspace(.12, .97, 14)])), .85, 'fin', lift=.02)
    ty = .03; T_ = curve([(-.485, ty), (-.535, .075), (-.60, .135), (-.665, .168), (-.625, .09), (-.588, .0), (-.625, -.09), (-.665, -.168), (-.60, -.135), (-.535, -.075), (-.485, -ty)], 60)[:, :2]; fin(T_, (-.44, 0), 26, 60)
    D_ = curve([(.03, top(.47) - .006), (.0, .165), (-.03, .172), (-.055, .135), (-.085, top(.585) - .006)], 26)[:, :2]; fin(D_, (.03, .02), 10, 26); A2 = curve([(-.22, -bot(.72) + .006), (-.25, -.118), (-.30, -.088), (-.335, -bot(.835) + .006)], 22)[:, :2]; fin(A2, (-.23, -.02), 10, 22); V2 = curve([(-.0, -bot(.5) + .008), (-.045, -.172), (-.07, -.160), (-.065, -bot(.565) + .008)], 20)[:, :2]; fin(V2, (-.01, -.06), 7, 20)
    c = side(.225, -.42); q = curve([(0, .012), (-.05, .022), (-.112, .0), (-.10, -.03), (-.05, -.034), (0, -.012)], 26)[:, :2]; m = flat(q, g=np.array([nrm(p - [.03, 0]) for p in q])).tf(rot('y', -22) @ rot('z', 14), c + [0, 0, .004]); pl.add(m.bend(warp), 'fin')
    for u in np.linspace(.1, .9, 8): e_ = resample(q, 100)[int(u * 99)]; pl.line(warp((np.array([[*lerp(np.array([.0, 0]), e_, v), .002] for v in np.linspace(.1, .96, 10)])) @ (rot('y', -22) @ rot('z', 14)).T + c + [0, 0, .006]), .8, 'fin', lift=.02)
