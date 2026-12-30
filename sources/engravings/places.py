# places.py: towers, ships, fire, smoke, cliffs, plants, light rays
from things import *
from geo import _h
# ------------------------------------------------------------------ ground: a sheet of heights over x, z
def land(f, x, z, nx=150, nz=150, crease=50, g=None, edges=None):
    """f(x, z) -> height; x, z = (from, to)"""
    X, Z = np.meshgrid(np.linspace(*x, nx), np.linspace(*z, nz)); return grid(np.stack([X, f(X, Z), Z], -1), crease, g=g, edges=edges, uv=False)
def cliff(top, wall, h, nv=230, crease=38, flare=.12, rough=1., seed=3, bed=1.5, col=2.3, blocks=.5, turn=34., tilt=.30, joints=.6, dip=.05):
    """a rock wall below an edge. top: points of the edge (n, 3), wall: how deep it goes. Clefts that run up and down, beds of stone, and in every bed blocks that stand out or lie back. Gives a list of meshes: neighbouring blocks are always in different ones, so every face of the rock gets lines of its own direction (style: merge=True, dir=('grain',)); the joints are lines of the last one"""
    p = np.asarray(top, float); t = nrm(np.gradient(p, axis=0)); o = nrm(np.cross(t, [0, 1, 0])); v = np.linspace(0, 1, nv)[:, None]; s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); S_, V_ = np.meshgrid(s, v[:, 0]); D = V_ * wall
    cleft = np.abs(noise2(S_ / 4.3 + .35 * noise2(S_ / 5, D / 4, seed + 5), D / 16., seed)) ** .7 + .40 * np.abs(noise2(S_ / 1.7, D / 9., seed + 1)) ** .8; w = D / bed + .62 * noise1(D / (bed * 1.25), seed + 15) + dip * S_ / bed + 1.05 * noise2(S_ / 15., D / 9., seed + 6) + .30 * noise2(S_ / 5., D / 4., seed + 16); la = np.floor(w).astype(int); f = w - la; c = S_ / col * (1 + .25 * _h(la, seed + 12)) + 7.3 * _h(la, seed + 7) + .30 * noise2(S_ / 1.6, D / 1.3, seed + 9) + .35 * (f - .5) * _h(la, seed + 13); k = np.floor(c).astype(int); e = c - k; blk = _h(k + la * 977, seed + 8) + .55 * _h(la, seed + 10); joint = np.minimum(np.minimum(f, 1 - f) * bed, np.minimum(e, 1 - e) * col)
    out = flare * D + (cleft * 1.9 * rough + 1.3 * rough * noise2(S_ / 9., D / 12., seed + 17) * sstep(0, .5, V_) + blocks * (.55 + .9 * V_) * blk * sstep(0, .10, joint) + .06 * noise2(S_ / .45, D / .45, seed + 2) - .10 * (1 - sstep(0, .14, joint))) * sstep(0, .05, V_)
    P = p[None] + o[None] * out[..., None]; P[..., 1] = p[None, :, 1] - D * h / wall; m = grid(P, crease, uv=False); g = np.random.RandomState(seed); q = lambda A: np.concatenate([A[:-1, :-1].ravel()] * 2); id_ = q(la) * 4001 + q(k); cls = (q(k) % 4) + 4 * (q(la) % 3); fall = np.array([0, -1., 0])
    r1, r2, r3 = _h(id_, seed + 21), _h(id_, seed + 22), _h(id_, seed + 23); n0 = m.n + tilt * np.stack([r1, r2, r3], 1)[:, None]; m.n = nrm(n0); d = nrm(fall - m.n * (m.n @ fall)[..., None]); a = np.radians(turn * np.where(np.abs(r2) > .72, 2.2, 1.) * r1)[:, None, None]; m.g = nrm(d * np.cos(a) + np.cross(m.n, d) * np.sin(a)); ms = [M(m.p[cls == i], m.n[cls == i], m.g[cls == i]) for i in range(12)]; cl = []
    for q in range(int(w.min()) + 1, int(w.max()) + 1):
        i = np.argmax(w >= q, 0); ok = (i > 0) & (i < nv - 1); L_ = P[np.maximum(i, 1) - 1, np.arange(len(p))]; j = 0
        while j < len(p) - 6:
            n = int((8 + 34 * g.rand()) * len(p) / 300); seg = np.arange(j, min(j + n, len(p))); j += n + int((1 + 20 * g.rand()) * len(p) / 300); seg = seg[ok[seg]]
            if len(seg) > 6: cl.append(L_[seg])
        r = np.clip(i + 1, 1, nv - 2); kk = k[r, np.arange(len(p))]
        for j in np.nonzero(kk[1:] != kk[:-1])[0]:
            if g.rand() < joints and ok[j]: e_ = [y for y in range(r[j], nv - 1) if w[y, j] < q + 1]; cl.append(P[e_, j]) if len(e_) > 3 else None
    ms[-1].cl = cl; return ms
def tufts(sc, places, h=.5, n=7, seed=1, g='land', w=1.1, spread=.6, lean=0., lift=.02):
    """grass: a few blades from each place"""
    r = np.random.RandomState(seed); R_ = sc.cam.R[0]
    for p in np.asarray(places, float):
        for i in range(n): a = (i + .5) / n * 2 - 1 + (r.rand() - .5) * .3; l = h * (.6 + .6 * r.rand()) * (1 - .35 * abs(a)); u = np.linspace(0, 1, 7)[:, None]; q = p + R_ * (a * .12 * h) + (np.array([0, 1, 0]) * u + R_ * (a * spread + lean) * u ** 1.8 * .8) * l; sc.line(q, [w * (1.2 - .9 * k) for k in u[:, 0]], None, g, lift=lift, taper=(.8, .25), over=.6)
def shrub(sc, c, r, part='shrub', n=26, seed=1):
    """a low round bush of the coast: small leafy balls, dark inside"""
    if part not in sc.st: sc.style(part, g='land', dir=('ring', (.3, 1, .2)), alb=.55, amb=.22, d=5., sm=1, c=.8, ci=.7, merge=True, jump=1.6, edge=0, hand=1.8, x=48)
    g = np.random.RandomState(seed); ms = []
    for i in range(n): a, b = g.rand() * 6.28, math.acos(g.rand() * .95); q = np.array([math.sin(b) * math.cos(a), math.cos(b) * .75, math.sin(b) * math.sin(a)]) * r * .72; k = r * (.26 + .2 * g.rand()); ms.append(ball((0, 0, 0), 1, 16).bend(lambda p, i=i: p * (1 + .30 * fbm3(p * 3.1 + i * 3.3, 2, seed))[:, None]).tf(None, np.asarray(c) + q, k))
    sc.add(join(ms), part)
# ------------------------------------------------------------------ the round watchtower
def tower(pl, r=4.9, h=12.6, part='tower', door=20., seed=5, course=.52, k=120, joints=1., top=True, box_at=None):
    """a round tower that gets a little thinner, with a string course, a parapet, a door high up (door = its direction in degrees round the y axis, 0 = +z) and stone joints as lines"""
    sc = pl.sc
    if part not in sc.st: sc.style(part, g='tower', dir=('ring', (0, 1, 0)), alb=.9, d=6.2, sm=4, x=66, c=1.25, ci=.95, edge=.95)
    R_ = lambda y: r * (1.04 - .15 * y / h); y1 = h * .80; pr = [(R_(0) * 1.03, -.6), (R_(0) * 1.03, .25), (R_(.3), .3)] + [(R_(y), y) for y in np.linspace(.5, y1, 12)] + [(R_(y1) + .16, y1 + .04), (R_(y1) + .2, y1 + .2), (R_(y1) + .16, y1 + .34), (R_(y1), y1 + .38), (R_(h) + .0, h), (R_(h) - .55, h), (R_(h) - .55, h - 1.1), (0, h - 1.15)]
    pl.add(lathe(pr, k, crease=30, edges=30), part); g = np.random.RandomState(seed); ys = np.arange(.32, h - .1, course); co, si = math.cos, math.sin
    for i, y in enumerate(ys):
        if abs(y - y1 - .2) < .3: continue
        a = np.linspace(0, 2 * np.pi, 160); w = R_(y) + .012; ring = lambda a, y=y: np.stack([np.sin(a) * (R_(y) + .012), np.full(np.shape(a), y) + .035 * noise1(np.asarray(a) * 6 + i * 9, 3), np.cos(a) * (R_(y) + .012)], -1)
        for s0 in np.arange(0, 2 * np.pi, .33):      # broken joints, not every stone is drawn
            if g.rand() < .78: b = np.linspace(s0 + g.rand() * .08, s0 + .33 - g.rand() * .12, 9); pl.line(ring(b), .85 * joints, part, lift=.003, taper=(.4, .3))
        if i + 1 < len(ys):
            t = g.rand() * .2
            while t < 2 * np.pi:
                if g.rand() < .72: b = np.full(4, t); q = np.stack([np.sin(b) * (R_(y) + .012), np.linspace(y + .03, y + course - .03, 4), np.cos(b) * (R_(y) + .012)], -1); pl.line(q, .85 * joints, part, lift=.003, taper=(.5, .4))
                t += (.7 + .7 * g.rand()) / r
    if door is not None:
        a = math.radians(door); ry = h * .43; rr = R_(ry); f = Put(sc, rot('y', door), (si(a) * rr, 0, co(a) * rr), 1, pl); w, hh = .62, 1.9; arc = [(math.cos(t) * w, ry + hh - w + math.sin(t) * w) for t in np.linspace(0, np.pi, 12)]; o = [(w, ry)] + arc + [(-w, ry)]
        f.add(flat(np.array(o), None, (0, 0, .04)), part, alb=.03, dir=('along', (0, 1, 0)), g='tower'); fr = [(x * 1.34, ry + (y - ry) * 1.10 + .0) for x, y in o]; f.line(np.c_[np.array(fr), np.full(len(fr), .06)], 1.3, part, lift=.01); [f.line(np.array([[o[i][0], o[i][1], .06], [fr[i][0], fr[i][1], .06]]), .9, part, lift=.01) for i in range(0, len(o), 2)]; f.add(box((0, ry - .1, .16), (1.9, .2, .5)), part)
        for e in (-.42, .42): f.add(tube([(e, ry - .1, .3), (e * 1.5, .1, 1.1)], .06, 6), 'wood') if 'wood' in sc.st else None      # a ladder of rope and wood
        for y in np.arange(.4, ry - .2, .42): u = y / ry; f.line(np.array([[-.42 * lerp(1.5, 1, u), y, lerp(1.1, .3, u) + .03], [.42 * lerp(1.5, 1, u), y, lerp(1.1, .3, u) + .03]]), 1.7, part, lift=.01)
    if box_at is not None:      # a small stone box under the parapet, from which stones fell on visitors
        a = math.radians(box_at); f = Put(sc, rot('y', box_at), (si(a) * R_(h), 0, co(a) * R_(h)), 1, pl); f.add(box((0, h - 1.0, .3), (1.7, 1.9, .9)), part); [f.add(box((e, h - 2.2, .2), (.26, .6, .7)), part) for e in (-.62, .62)]
    return R_
# ------------------------------------------------------------------ fire: white tongues, nothing but outlines and a few inner lines
def flames(sc, x, y, w, h, z, seed=1, n=9, g='fire', part='flame', lean=.10, sparks=13):
    """x, y = middle of the foot in picture units, w, h = size, z = distance"""
    if part not in sc.st: sc.style(part, g=g, dir=('along', (0, 1, 0)), alb=9, amb=1, hatch=False, c=1.3, ci=1.05, cast=False, halo=1)
    r = np.random.RandomState(seed)
    def tongue(cx, b, t, wd, ph, dz, k=1.):
        u = np.linspace(0, 1, 34); mid = cx + wd * .55 * np.sin(u * 5.2 + ph) * u ** 1.1 + lean * t * u ** 1.6; hw = wd * .5 * np.sin(np.pi * np.clip(u * .86 + .14, 0, 1)) ** .9 * (1 - u) ** .30 * (1 + .18 * np.sin(u * 9 + ph * 2)); yy = b - t * u; L_ = np.c_[mid - hw, yy]; R__ = np.c_[mid + hw, yy]; p = np.concatenate([L_, R__[::-1][1:]]); sc.add(screen_shape(sc.cam, p, z - dz), part)
        for q in (-.42, .05, .46):      # lines inside, along the tongue
            a, e = .06 + .12 * r.rand(), .55 + .3 * r.rand(); m = (u > a) & (u < e); s = np.c_[mid + hw * q * (1 - u * .4), yy][m]
            if len(s) > 3: sc.ink(s, .95 * k, g, taper=(.3, .15), z=z - dz - .02)
    for i in range(n): u = (i + .5) / n * 2 - 1; e = 1 - u * u; tongue(x + u * w * .46, y + 3 * r.rand(), h * (.30 + .70 * e) * (.62 + .42 * r.rand()), w * (.24 + .16 * r.rand()), r.rand() * 6, .02 * (n - abs(i - n // 2)) * (1 if i % 2 else .5))
    for i in range(6): u = r.rand() * 2 - 1; tongue(x + u * w * .40, y + 6, h * (.22 + .18 * r.rand()), w * (.15 + .1 * r.rand()), r.rand() * 6, .4)
    for i in range(sparks): a = r.rand() ** .8; px, py = x + (r.rand() - .5) * w * (.35 + a) + lean * h * (1 + a), y - h * (.86 + .55 * a); l = 5 + 5 * r.rand(); sc.ink([(px - lean * l + 2 * r.rand() - 1, py + l), (px, py)], 2.6 * (1.15 - .6 * a), g, taper=(.95, .3), over=2.2, late=True)      # sparks
def woodpile(pl, c, r, part='wood', n=15, seed=2, th=.10):
    g = np.random.RandomState(seed); c = np.asarray(c, float)
    for i in range(n): a = i * 2.4 + g.rand() * .5; l = r * (.8 + .5 * g.rand()); d = np.array([math.cos(a), 0, math.sin(a)]); y = .12 + .05 * i / n * 6 * g.rand(); pl.add(tube([c + d * l + [0, .06, 0], c - d * l * .45 + [0, y + r * .55, 0]], th * (.8 + .6 * g.rand()), 9, cap='flat'), part)
def smoke(sc, pts, r0, r1, n, z=100., seed=1, part='smoke', tone=None, spread=.7, g='smoke', dz=.0):
    """a rising column of balls along a way in the picture (units); tone(D, P, N, x, y) -> dark"""
    if part not in sc.st: sc.style(part, g=g, dir=('ring', sc.cam.world((.2, .9, .3))), alb=1., amb=.4, d=6.4, sm=3, c=.95, ci=.8, x=24, l2=.55, l3=9, cast=False, merge=True, jump=2.2, edge=0, lost=1.1, halo=0, tone=tone)
    r = np.random.RandomState(seed); cam = sc.cam; p = curve(pts, 200)[:, :2]; ms = []
    for i in range(n): u = ((i + r.rand()) / n) ** .8; q = p[int(u * 199)]; rr = lerp(r0, r1, u) * (.42 + .75 * r.rand() ** 1.6); a = r.rand() * 6.28; o = lerp(r0, r1, u) * spread * math.sqrt(r.rand()); Z = z * (1 + dz * u) * (1 + .11 * (r.rand() - .5)); ms.append(ball((0, 0, 0), 1, 30).bend(lambda p, i=i: p * (1 + .12 * fbm3(p * 1.7 + i * 5.1, 2, seed))[:, None]).tf(rot('y', i * 47.), cam.back(q[0] + math.cos(a) * o, q[1] + math.sin(a) * o * .8, Z), rr * Z / cam.f * U))
    sc.add(join(ms), part)
# ------------------------------------------------------------------ light with rays in the dark: white wedges with thin lines between them
def rays(sc, x, y, r0, r1, n=16, w=4., g='light', seed=1, long={}, core=5., z=None, lines=True):
    r = np.random.RandomState(seed)
    for i in range(n):
        a = 2 * np.pi * i / n + .1; l = r1 * (1. if i % 2 == 0 else .62) * (.9 + .2 * r.rand()) * long.get(i, 1); d = np.array([math.cos(a), -math.sin(a)]); p = np.array([x, y]) + d * np.linspace(r0, l, 14)[:, None]; sc.ink(p, w * (1 + .6 * np.linspace(0, 1, 14)) * (1 - np.linspace(0, 1, 14) ** 4 * .7) * long.get(i, 1) ** .4, g, erase=True, taper=(1, .4), z=z, hand=.3, late=True)
    t = np.linspace(0, 2 * np.pi, 24); sc.ink(np.c_[x + np.cos(t) * core * .5, y + np.sin(t) * core * .5], core, g, erase=True, taper=(1, 1), z=z, hand=0, late=True)
    if lines:
        for i in range(n * 2): a = 2 * np.pi * (i + .5) / (n * 2) + .1; l = r1 * (.5 + .38 * r.rand()); d = np.array([math.cos(a), -math.sin(a)]); sc.ink(np.array([x, y]) + d * np.linspace(r0 + core * .8, l, 10)[:, None], .95, g, taper=(.5, .25), z=z, hand=.4, late=True)
    sc.ink(np.c_[x + np.cos(t) * core * 1.05, y + np.sin(t) * core * 1.05], 1.0, g, taper=(1, 1), z=z, hand=.2, late=True)
def star(sc, x, y, r=3., g='sky', cross=True):
    t = np.linspace(0, 2 * np.pi, 12); sc.ink(np.c_[x + np.cos(t) * r * .5, y + np.sin(t) * r * .5], r, g, erase=True, taper=(1, 1), hand=0, late=True)
    if cross: [sc.ink([(x - a * r * 2.6, y - b * r * 2.6), (x, y), (x + a * r * 2.6, y + b * r * 2.6)], [.6, r * .75, .6], g, erase=True, taper=(.4, .4), hand=0, late=True) for a, b in ((1, 0), (0, 1), (.6, .6), (.6, -.6))]
# ------------------------------------------------------------------ a ship of the pirates: long and low, three masts with lateen sails, oars. Bow at +z, water line y 0, metres
def xebec(pl, sails=(1, 1, 1), side=1, oars=11, g='ship', d=5.2, belly=1.5, flag=True, furl=()):
    sc = pl.sc; p_ = lambda n: f'{g}_{n}'
    if p_('hull') not in sc.st:
        sc.style(p_('hull'), dir=('grain',), g=g, alb=.60, d=d, sm=2, x=62, c=1.1, edge=.6); sc.style(p_('sail'), dir=('grain',), g=g, alb=.95, d=d * 1.08, sm=5, x=58, c=1., ci=.6, edge=0, amb=.34); sc.style(p_('spar'), dir=('across',), g=g, alb=.6, d=d * .8, sm=1, c=.8, edge=0); sc.style(p_('flag'), dir=('grain',), g=g, alb=.30, d=d * .85, sm=1, c=.9, edge=0)
    L_ = 14.; t = np.linspace(-1, 1, 46); u = np.linspace(0, 1, 12); T_, U_ = np.meshgrid(t, u, indexing='ij'); sheer = 1.7 + .9 * np.maximum(T_, 0) ** 3 + 2.6 * np.maximum(-T_ - .35, 0) ** 1.6 * 1.6; keel = -1.4 + .9 * np.abs(T_) ** 4; b = 3.0 * np.maximum(0, 1 - np.abs(T_) ** (2.6)) ** .7 + .35 * (T_ < -.8) * (np.abs(T_) < .999); y = keel + (sheer - keel) * (1 - np.cos(U_ * np.pi / 2)) ** .8; x = b * np.sin(U_ * np.pi / 2) ** .62 * (1 - .10 * U_ ** 6); z = L_ * T_ * (1 + .05 * U_ * np.sign(T_))
    for s in (-1, 1):
        P = np.stack([s * x, y, z], -1); pl.add(grid(P, 180, flip=s < 0, g='u', uv=False), p_('hull')); pl.add(tube(P[1:-1, -1], .13, 6), p_('hull'), alb=.95); pl.add(tube(P[2:-2, -3] + [s * .04, 0, 0], .09, 6), p_('hull'), alb=.95)
        for k in (-4, -6, -8): pl.line(P[2:-2, k] + [s * .02, 0, 0], .7, p_('hull'), lift=.003, taper=(.3, .3))
        for i in range(oars): zz = lerp(-6.4, 7.6, i / max(oars - 1, 1)); j = int(np.abs(z[:, -1] - zz).argmin()); a = P[j, -2]; e = np.array([s * (abs(a[0]) + 4.6), -.25, zz - 1.7]); pl.add(tube([a - [s * .3, -.1, 0], e], [.07, .06], 6), p_('spar')); pl.add(board(lerp(a, e, .80), e, .34, .06, (0, 1, 0)), p_('spar'))
    D_ = np.stack([np.stack([-x[2:-2, -3] * .96, sheer[2:-2, 0] - .45, z[2:-2, -3]], -1), np.stack([x[2:-2, -3] * .96, sheer[2:-2, 0] - .45, z[2:-2, -3]], -1)], 1); pl.add(grid(D_, 180, flip=True, g='u', uv=False), p_('hull'), alb=.8)
    pl.add(board((0, 2.35, 13.2), (0, 3.3, 19.6), .7, .3, (0, 1, 0), to=.3), p_('spar')); pl.add(board((0, 3.6, -13.4), (0, 4.9, -17.6), 3.2, .2, (0, 1, 0), to=.8), p_('hull'), alb=.8); pl.add(box((0, 3.6, -11.4), (4.4, 1.9, 4.)), p_('hull'), alb=.8)
    for e in (-1, 1): [pl.add(box((e * 2.22, 3.7, -12.6 + i * 1.2), (.05, .7, .55)), p_('hull'), alb=.05) for i in range(3)]
    for i, (zm, hm, yl) in enumerate(((7.2, 12.5, 17.), (.0, 15.5, 21.), (-8.4, 11.5, 14.))):
        rake = np.array([0, 0, 1.6 if i == 0 else .4]); m0 = np.array([0, 1.4, zm]); m1 = m0 + [0, hm, 0] + rake; pl.add(tube([m0, m1], [.26, .15], 8), p_('spar'))
        if not sails[i]: continue
        f = nrm(np.array([0, .86, -.62])); mid = lerp(m0, m1, .86) + [side * .4, 0, 0]; a = mid - f * yl * .42; e = mid + f * yl * .58; Y_ = lambda q, a=a, e=e: lerp(a, e, np.asarray(q)[..., None]) + np.array([0, .6, .4]) * np.sin(np.asarray(q) * np.pi)[..., None]; q = np.linspace(0, 1, 14); pl.add(tube(Y_(q), .17 - .1 * np.abs(q - .4), 7), p_('spar'))
        if i in furl: pl.add(tube(Y_(np.linspace(.06, .95, 22)) - [0, .35, 0], .34 + .10 * np.sin(np.arange(22) * 1.9), 9), p_('sail')); continue
        C2 = np.array([side * 1.2, 3.0, zm - yl * .40]); s_, v = np.meshgrid(np.linspace(0, 1, 26), np.linspace(0, 1, 16), indexing='ij'); top_ = Y_(s_); sc_ = .40; k = s_ < sc_; q = np.where(k, s_ / sc_, (s_ - sc_) / (1 - sc_))[..., None]; F_ = np.where(k[..., None], lerp(a, C2, q), lerp(C2, e, q)); G = lerp(top_, F_, v[..., None]); G[..., 0] += side * belly * np.sin(np.pi * v) ** .8 * np.sin(np.pi * np.clip(s_ * .92 + .04, 0, 1)) ** .7; pl.add(grid(G, 180, g='u', uv=False), p_('sail'))
        for j in range(1, 6): pl.line(G[int(j / 6 * 25)] + [side * .04, 0, 0], .6, p_('sail'), lift=.004, taper=(.2, .2)); pl.line(G[int(j / 6 * 25)] - [side * .04, 0, 0], .6, p_('sail'), lift=.004, taper=(.2, .2))
        for e2 in (-1, 1): [pl.line([m1 - [0, .8, 0], [e2 * 2.7, 1.9, zm + o]], .7, p_('spar'), g, lift=.004) for o in (-1.1, .9)]
        if flag: L2 = 5.4 if i == 1 else 3.6; q = np.linspace(0, 1, 16); w_ = (.55 if i == 1 else .42) * (1 - q * .9); c = m1 + [0, .5, 0] + np.stack([.5 * np.sin(q * 7) * q, .3 * np.sin(q * 6 + 1) * q, L2 * q], 1); pl.add(tube([m1, m1 + [0, 1.2, 0]], .06, 5), p_('spar')); pl.add(grid(np.stack([c + np.c_[0 * q, w_, 0 * q], c - np.c_[0 * q, w_, 0 * q]], 1), 180, g='u', uv=False), p_('flag'))
    return pl

def headland(sc, pts, hz, z=200., part='coast', seed=1, g='shore', d=5.6, foot=2., deep=.5):
    """a far coast seen from the sea: pts = its sky line in picture units, from the left to the right. Clefts run down it, its foot stands in the water at the height hz"""
    if part not in sc.st: sc.style(part, g=g, dir=('along', (.12, -1, .1)), alb=.84, amb=.42, d=d, sm=2, c=.8, ci=.55, x=50, l2=.62, l3=.95, jump=12, edge=0, cast=False, halo=.7, tone=lambda D, P, N, x, y: np.clip(.10 + .62 * (1 - sstep(.02, .20, np.abs(noise2(x / 24 + (y - hz) / 90, (y - hz) / 120, seed + 5)))) + .34 * sstep(.10, .5, noise2(x / 70, (y - hz) / 60, seed + 6)) + .16 * (1 - sstep(.0, .12, np.abs(noise2(x / 8., (y - hz) / 40, seed + 7)))), 0, .80) * (1 - .55 * sstep(hz - 14, hz, y)))
    cam = sc.cam; p = curve(np.asarray(pts, float), 220); x = np.linspace(p[0, 0], p[-1, 0], 420); top = np.interp(x, p[:, 0], p[:, 1]) + 2.6 * noise1(x / 9, seed) + 1.3 * noise1(x / 3.5, seed + 1); k = z / cam.f * U; v = np.linspace(0, 1, 34); X, V_ = np.meshgrid(x, v, indexing='ij'); Y = lerp(np.minimum(top, hz)[:, None], hz + foot, V_); H = (hz - np.minimum(top, hz))[:, None]; re = (np.abs(noise2(X / 34 + .5 * V_, V_ * .9 + seed, seed + 2)) * 34 + np.abs(noise2(X / 11 + .3 * V_, V_ * 1.6, seed + 3)) * 11) * deep * np.minimum(1, H / 30) - V_ * H * .5
    P_ = np.stack([cam.back(a, b, z) for a, b in zip(X.ravel(), Y.ravel())]) + np.outer(re.ravel() * k, -cam.R[2] if cam.R[2] @ (cam.p - cam.back(700, 700, z)) < 0 else cam.R[2]) * -1.; m = grid(P_.reshape(*X.shape, 3), 60, g='v', uv=False); n = m.n.mean((0, 1)); sc.add(m if n @ (cam.p - m.p.mean((0, 1))) > 0 else M(m.p[:, ::-1], -m.n, None if m.g is None else m.g[:, ::-1]), part)
