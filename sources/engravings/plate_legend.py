# plate_legend.py: the rock cut open like a drawing in an old map book. In its sea cave stands a door, in the sky stand three signs, and the third one cannot be read any more
from people import *
def inside(poly, x, y):
    n = len(poly); r = np.zeros(np.shape(x), bool); j = n - 1
    for i in range(n): (xi, yi), (xj, yj) = poly[i], poly[j]; r ^= ((yi > y) != (yj > y)) & (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi); j = i
    return r
def ring(sc, x, y, r, w=1.2, g='sign', a0=0, a1=360, **k): t = np.radians(np.linspace(a0, a1, max(8, int(r * abs(a1 - a0) / 200)))); sc.ink(np.c_[x + np.cos(t) * r, y - np.sin(t) * r], w, g, taper=(1, 1) if a1 - a0 > 359 else (.3, .3), **k)
def tile(x, y, r, tilt=0., cut=.16):
    """outline of a stone tile with cut corners"""
    a = math.radians(tilt); q = np.array([(-1 + cut, -1), (1 - cut, -1), (1, -1 + cut), (1, 1 - cut), (1 - cut, 1), (-1 + cut, 1), (-1, 1 - cut), (-1, -1 + cut)]) * r; return q @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]) + [x, y]
def compass(sc, x, y, r, g='rose'):
    """a wind rose as on sea charts: eight points, each half white and half ruled, a lily for the north"""
    for k, w in ((.60, 1.5), (.54, .9), (.20, 1.)): ring(sc, x, y, r * k, w, g)
    for i in range(32): a = 2 * math.pi * i / 32; d = np.array([math.sin(a), -math.cos(a)]); sc.ink([[x, y] + d * r * .54, [x, y] + d * r * .60], .9, g, taper=(1, 1))
    for i in [1, 3, 5, 7, 0, 2, 4, 6]:
        a = 2 * math.pi * i / 8; d, n = np.array([math.sin(a), -math.cos(a)]), np.array([math.cos(a), math.sin(a)]); L_ = r * (1. if i % 2 == 0 else .74); b = r * (.150 if i % 2 == 0 else .115); o = np.array([x, y], float); tip = o + d * L_; k1, k2 = o + (d + n) * b, o + (d - n) * b; sc.ink([k1, tip], 1.4, g, taper=(1, .7)); sc.ink([k2, tip], 1.1, g, taper=(1, .7)); sc.ink([o, tip], 1., g, taper=(1, .7))
        for j in np.linspace(.06, .92, 13 if i % 2 == 0 else 9): sc.ink([lerp(k1, tip, j), o + d * (b + (L_ - b) * j)], 1.05, g, taper=(1, .8), hand=.4)
        sc.ink([o, k1], .9, g, taper=(1, 1))
    q = lambda p, w=1.3: sc.ink(np.asarray(p, float) * r + [x, y - r * 1.02], w, g, taper=(.3, .3)); [q([(s * .0, .0), (s * .05, -.07), (s * .035, -.15), (0, -.23)]) for s in (-1, 1)]; [q(curve([(s * .03, -.03, 0), (s * .10, -.11, 0), (s * .16, -.10, 0), (s * .155, -.045, 0), (s * .11, -.05, 0)], 16)[:, :2], 1.2) for s in (-1, 1)]; q([(-.07, .0), (.07, .0)], 1.6)
def sun(sc, x, y, r):
    """a sun with a face, as the map makers liked it"""
    I = lambda p, w=1.2, **k: sc.ink(np.asarray(p, float) * r / 40 + [x, y], w, 'sign', **k); ring(sc, x, y, r * .50, 1.5)
    for i in range(16):
        a = 2 * math.pi * i / 16; d, n = np.array([math.sin(a), -math.cos(a)]), np.array([math.cos(a), math.sin(a)]); t = np.linspace(0, 1, 16)[:, None]
        if i % 2 == 0: [sc.ink([[x, y] + d * r * .56 + n * s * r * .085, [x, y] + d * r * .97], 1.35, 'sign', taper=(1, .5)) for s in (-1, 1)]; sc.ink([[x, y] + d * r * .58 + n * r * .03, [x, y] + d * r * .86], 1., 'sign')
        else: [sc.ink([x, y] + d * r * (.56 + .34 * t) + n * r * (.055 * np.sin(t * 7) + s * .05 * (1 - t)), 1.2, 'sign', taper=(1, .4)) for s in (-1, 1)]
    for s in (-1, 1): I([(s * 4, -5.4), (s * 6.4, -6.6), (s * 9.6, -5.2)], 1.3); I([(s * 4.2, -2.6), (s * 6.4, -4.2), (s * 9.2, -2.6)], 1.1); I([(s * 4.4, -2.4), (s * 6.6, -1.2), (s * 9., -2.4)], .9); I([(s * 6.3, -3.), (s * 6.5, -2.4)], 2.4, taper=(1, 1)); I([(s * 9, 3.2), (s * 11.2, 5.4), (s * 10.2, 8)], .9)
    I([(-1.2, -4), (-1.6, 1.6), (-2.4, 3.6), (0, 4.4), (2, 3.6)], 1.1); I([(-5.2, 8.2), (-2, 9.6), (2, 9.6), (5.4, 7.8)], 1.5); I([(-2.6, 11.6), (0, 12.2), (2.8, 11.4)], 1.)
    for i in range(9): u = i / 8; a = math.radians(-58 + 100 * u); I([(math.cos(a) * 18.6, math.sin(a) * 18.6), (math.cos(a) * (13.2 + 1.5 * (i % 2)), math.sin(a) * (13.2 + 1.5 * (i % 2)))], .95, taper=(1, .2))
def wave(sc, x, y, r):
    """three breaking waves"""
    I = lambda p, w=1.2, **k: sc.ink(np.asarray(p, float) * r / 40 + [x, y], w, 'sign', **k)
    def curl(cx, cy, s):
        t = np.linspace(0, 1, 60); a = np.radians(lerp(205, -250, t)); q = 9.6 * s * (1 - .80 * t); c = np.c_[cx + np.cos(a) * q, cy - np.sin(a) * q]; b = curve([(cx - 33 * s, cy + 9.4 * s, 0), (cx - 21 * s, cy + 8 * s, 0), (cx - 12.5 * s, cy + 2 * s, 0), (*c[0], 0)], 24)[:, :2]; I(np.concatenate([b[:-1], c]), [1.7 - .8 * v for v in np.linspace(0, 1, 83)], taper=(.2, .2)); f = curve([(*c[8], 0), (cx + 11 * s, cy + 1 * s, 0), (cx + 8 * s, cy + 9 * s, 0), (cx + 15 * s, cy + 11 * s, 0)], 20)[:, :2]
        for k in range(5): u = .16 + .17 * k; m = b[2:] * [1, 1] + [(1.2 + 2.2 * k) * s, (2.3 + 2.0 * k) * s]; I(m[: int(24 - 2.4 * k)], .95, taper=(.25, .25))
    curl(4, -11, .92); curl(20, 7, .86); curl(-9, 9, .92)
    for k in range(4): xs = np.linspace(-31 + 4 * k, 31 - 4 * k, 30); I(np.c_[xs, 21.5 + 3.4 * k + 1.1 * np.sin(xs * .42 + k)], 1.1 - .1 * k, taper=(.2, .2))
def worn(sc, x, y, r, seed=4):
    """a tile that wind and salt have taken away: its rim comes and goes, a crack from edge to edge, a corner gone, some strokes that fit nothing"""
    g = np.random.RandomState(seed); I = lambda p, w=1.2, **k: sc.ink(np.asarray(p, float) * r / 40 + [x, y], w, 'sign', **k); c = curve([(-40, -9, 0), (-27, -13, 0), (-15, -4, 0), (-4, -8, 0), (7, 5, 0), (19, 3, 0), (29, 15, 0), (40, 13, 0)], 60)[:, :2]; c = c + np.c_[0 * c[:, 0], 1.6 * noise1(np.linspace(0, 11, 60), 5)]; I(c, 1.9, taper=(.6, .3)); I(c[:34] + [.5, 2.2], .9, taper=(.2, .2)); I(np.array([c[26], c[26] + [3, 9], c[26] + [-1, 16], c[26] + [4, 24]]), 1.2, taper=(1, .1)); I(np.array([c[42], c[42] + [5, -7], c[42] + [4, -15]]), 1.1, taper=(1, .1))
    for p, w in (([(-22, -26), (-14, -31), (-6, -29), (-3, -23)], 1.7), ([(8, -24), (17, -19)], 1.6), ([(-28, 14), (-19, 11), (-13, 16)], 1.6), ([(-8, 26), (3, 29), (9, 25)], 1.6), ([(22, -9), (24, -1)], 1.4), ([(17, 27), (24, 23)], 1.3), ([(-24, 3), (-20, 2)], 1.3)): I(p, w, taper=(.4, .6)); I(np.asarray(p) + [.6, 2.6], .8, taper=(.2, .2))
    for i in range(34): p = (g.rand(2) - .5) * 68; l = 1.2 + 2.6 * g.rand(); I([p, p + [l, -l * .5]], .85, taper=(.6, .4))
def scene():
    cam = Cam((0, .61, 4.25), (0, .61, 0), 30, shift=(0, -130)); sc = Scene('legend', cam, sun=(-.74, .52, .42), expo=1.55); hz = 570.; g = np.random.RandomState(5); B_ = lambda x, y, z: cam.back(x, y, z)
    # ------ the opening in the rock and its cut face
    CX = 634.; ci = curve([(CX - 246, 1040, 0), (CX - 240, 950, 0), (CX - 222, 860, 0), (CX - 182, 762, 0), (CX - 122, 688, 0), (CX - 58, 650, 0), (CX, 638, 0), (CX + 58, 650, 0), (CX + 122, 692, 0), (CX + 182, 768, 0), (CX + 220, 864, 0), (CX + 238, 950, 0), (CX + 244, 1040, 0)], 150)[:, :2]; n = nrm(np.c_[-np.gradient(ci[:, 1]), np.gradient(ci[:, 0])]); n = n * np.sign((n * (ci - [CX, 900])).sum(1))[:, None]; s = np.linspace(0, 1, 150); ci = ci + n * (5 * noise1(s * 26, 3) + 2.4 * noise1(s * 70, 4))[:, None]; co = ci + n * (35 + 10 * noise1(s * 13, 8) + 5 * noise1(s * 41, 9))[:, None]; mid = np.concatenate([co, [[CX + 300, 1300], [CX - 300, 1300]]]); z0 = 3.80
    sc.style('cut', g='cut', alb=1.2, cast=False, dir=('screen', 38), d=7.6, sm=1, c=1.5, ci=1.4, edge=0, tone=lambda D, P, N, x, y: .33 + 0 * D, l2=9, l3=9); u = np.linspace(0, 1, 5)[:, None, None]; q = ci[None] * (1 - u) + co[None] * u; sc.add(grid(B_(q[..., 0], q[..., 1], np.full(q.shape[:2], z0)), 180, uv=False), 'cut')
    # ------ the rock
    LR = nrm(np.array([-.90, .34, .30]))
    p, f, uv = vedra(os.path.join(GAME, 'gx_vedra.json')); c = (p.max(0) + p.min(0)) / 2; p = p - [c[0], p[:, 1].min() + 1.5, c[2]]; k = 1370 * 4.2 / cam.f * U / (p[:, 0].max() - p[:, 0].min()); p = p * [k, k * 1.10, k] + [.045, 0, 0]; t = p[f].mean(1); a = cam.at(t); keep = ~inside(mid, a[:, 0], a[:, 1]); sc.style('rock', g='rock', dir=('along', (.18, -1, .1)), alb=.80, d=6.9, sm=2, c=1.25, ci=.8, jump=5, x=54, l2=.50, l3=.82, edge=.7, amb=.34, cast=False, tone=lambda D, P, N, x, y: np.clip(.86 * (1 - np.clip(N @ LR, 0, 1)) ** 1.25 - .05 + .10 * noise2(P[:, 0] * 11, P[:, 1] * 5, 9) + .10 * sstep(.18, .0, P[:, 1]), 0, .92)); sc.add(mesh(p, f[keep], 62), 'rock'); print('rock', cam.at(p).min(0).round(0), cam.at(p).max(0).round(0))
    # ------ the cave: walls that run back from the opening and close behind the door
    K = 40; v = np.linspace(0, 1, K); ctr = np.array([CX, 880.]); zz = np.interp(v, [0, .72, 1], [z0, 4.86, 4.94]); sh = np.interp(v, [0, .10, .72, 1], [1., 1.0, .86, .02]); W_ = []
    for i in range(K): r = 1 + (.075 * noise2(s * 12 + 1.2 * noise1(v[i] * 7, 2), np.full(150, v[i] * 5), 12) + .022 * noise2(s * 30, np.full(150, v[i] * 11), 14)) * min(1, v[i] * 9); q = ctr + (ci - ctr) * (sh[i] * r)[:, None]; W_.append(B_(q[:, 0], q[:, 1], np.full(150, zz[i] + .05 * noise1(s * 19 + v[i] * 3, 7) * min(1, v[i] * 6))))
    sc.style('cave', g='cave', alb=.50, amb=.30, dir=('ring', (0, 0, 1)), d=6.4, sm=9, x=62, c=1.05, ci=.7, jump=6, edge=0, cast=False, l2=.40, l3=.80, tone=lambda D, P, N, x, y: np.clip(D * .55 + .34 - .10 * sstep(4.2, 3.8, P[:, 2]), .34, .95)); sc.style('drip', 'cave', g='cave', alb=.95, dir=('along', (0, 1, 0)), d=5., sm=1, tone=None, l2=.6, c=1.2); sc.add(grid(np.array(W_)[:, ::-1], 34, uv=False), 'cave')
    for i, (x, l, r) in enumerate(((462, 56, 8), (488, 92, 10), (520, 48, 7), (558, 30, 6), (716, 34, 6), (750, 74, 10), (780, 104, 11), (808, 50, 7), (540, 34, 5), (766, 40, 5))): y = 660 + abs(x - CX) ** 2 / 330; z = 4.2 + .3 * g.rand(); P0 = B_(x, y, z); h = l * z / cam.f * U; sc.add(lathe([(.0, -h), (.10 * r / 9 * h * .4, -h * .8), (r * z / cam.f * U * .8, -h * .3), (r * z / cam.f * U * 1.6, h * .5)], 20).bend(lambda q, i=i: q * (1 + .10 * noise1(q[:, 1:2] * 90, i))).tf(None, P0), 'drip')
    # ------ the door
    Z = lambda P: P; D0 = B_(CX, 880, 4.74); D0[1] = .062; up = Put(sc, None, D0, .345); sc.style('door', g='door', alb=1.15, amb=.42, dir=('along', (.12, -1, 0)), d=6., sm=1, c=1.35, ci=1.1, edge=.8, x=58); sc.style('frame', 'door', alb=.98, dir=('grain',)); hw, sp, tk = .30, .42, .10
    dp = np.concatenate([[(-hw, 0), (hw, 0)], np.c_[np.cos(np.linspace(0, math.pi, 30)) * hw, sp + np.sin(np.linspace(0, math.pi, 30)) * hw]]); up.add(flat(dp).tf(None, (0, 0, 0)), 'door'); [up.line(np.c_[q, np.full(len(q), .004)], 1.2, 'door') for q in ([(0, 0), (0, .10)], [(0, .50), (0, sp + hw)])]
    for i in range(9): a0, a1 = [math.pi * (j + .03) / 9 for j in (i, i + .94)]; r0, r1 = hw + .004, hw + .125 + (.035 if i == 4 else 0); t = np.linspace(a0, a1, 6); o = np.concatenate([np.c_[np.cos(t) * r0, sp + np.sin(t) * r0], np.c_[np.cos(t[::-1]) * r1, sp + np.sin(t[::-1]) * r1]]); m_ = flat(o); P8 = np.concatenate([np.c_[o, np.full(12, tk)], np.c_[o, np.zeros(12)]]); F_ = np.array([[j, j + 12, (j + 1) % 12] for j in range(12)] + [[(j + 1) % 12, j + 12, (j + 1) % 12 + 12] for j in range(12)]); d = np.repeat([[math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2), 0]], 24, 0); up.add(mesh(P8, F_, 20, d, edges=30), 'frame'); m_ = m_.tf(None, (0, 0, tk)); m_.g = np.broadcast_to(d[0], m_.p.shape).copy(); up.add(m_, 'frame')
    for sd in (-1, 1): [up.add(box((sd * (hw + .064 + .004 * (j % 2)), .07 + .14 * j, tk / 2), (.118 + .014 * (j % 2), .132, tk), None, 1), 'frame') for j in range(3)]
    for x, y, r in ((0, .53, .056), (-.105, .35, .056), (.105, .35, .056)):      # three square hollows, one for every sign
        for q, w in ((r, 1.4), (r * .76, .95)): t = tile(0, 0, q); up.line(np.c_[x + np.r_[t[:, 0], t[0, 0]], y + np.r_[t[:, 1], t[0, 1]], np.full(9, .006)], w, 'door', taper=(1, 1))
        [up.line(np.c_[x + r * .70 * np.array([-1, 1]), [y + r * .70 * h_] * 2, [.006, .006]], 1., 'door') for h_ in (.9, .45, 0., -.45)]
    sc.style('step', g='door', alb=1.0, amb=.3, dir=('ring', (0, 1, 0)), d=6., sm=1, c=1.3, ci=1., edge=.8); up.add(box((0, -.06, .16), (1.12, .12, .50), None, 0), 'step'); [up.add(box((0, -.12 - .055 * j, .46 + .09 * j), (.66 + .10 * j, .055, .10), None, 0), 'step') for j in range(4)]
    # ------ water, a boat that somebody has left
    w, _ = sea(cam, 0., bot=1500, waves=[(.36, .0075, 82, 0), (.19, .0050, 100, 1), (.105, .0026, 74, 2), (.06, .0012, 96, 3)]); sc.style('sea', g='sea', dir=('ring', (0, 0, 1)), alb=.8, d=lambda P, x, y: np.interp(y, [hz, hz + 60, 1400], [5.4, 6., 7.8]), sm=2, c=.6, ci=.6, x=-20, l2=.60, l3=.9, jump=3, self_halo=False, phi=level_lines(cam, lambda y: np.interp(y, [hz, hz + 60, 1400], [5.4, 6., 7.8])), tone=sea_tone(.33, .85, extra=lambda P, x, y: .30 * inside(ci, x, y) * sstep(996, 930, y) + .12 * sstep(1040, 1000, y) * (np.abs(x - CX) > 290) * (y > 930) - 9 * (np.hypot(x - 1050, y - 1050) < 74))); sc.add(w, 'sea'); compass(sc, 1050, 1050, 66)
    bp = B_(504, 958, 4.02); bp[1] = .004; boat_styles(sc, g='boat', d=5.4); boat(Put(sc, rot('y', 62) @ rot('z', 3), bp, .040), sail=False, stuff=False, oars=True, lamp=False, shrouds=(), nt=30)
    lo = np.linspace(0, 1, 60); [foam(sc, [B_(x, 1004 + 7 * noise1(x / 21., 3) - 14 * abs((x - 700) / 500) ** 2, 3.5 + .5 * abs(x - 700) / 500) * [1, 0, 1] + [0, .003, 0] for x in np.linspace(x0, x1, n_)], .0095, seed=x0) for x0, x1, n_ in ((150, 366, 24), (900, 1240, 28))]
    # ------ grandmother and the small boy on a ledge in front
    sc.style('stone', g='shore', dir=('along', (.35, -1, .1)), alb=.70, amb=.2, d=6.4, sm=2, c=1.2, ci=1., edge=.8, x=60, hand=2.); [sc.add(stone(B_(x, y, z), (rx, ry, .10), 41 + i, 6, 26), 'stone') for i, (x, y, z, rx, ry) in enumerate(((250, 1186, 2.2, .150, .085), (432, 1204, 2.12, .105, .075), (90, 1236, 2.2, .14, .10), (566, 1262, 2.05, .07, .05)))]
    people_styles(sc, d=5.); cloth_styles(sc, d=5.); head_styles(sc, d=4.4); sc.style('fig', dir=('ring', (0, 1, 0)), g='man', alb=.35, d=4.4, sm=1, c=1.); G0 = B_(292, 1118, 2.17); granny(Put(sc, rot('y', 180 - 38), G0, .093), sc, point=B_(640, 760, 3.6)); T0 = B_(424, 1132, 2.10); tp = Put(sc, rot('y', 24), T0, .072); small_tomeu(tp, sc); basket(tp, (.40, .22, .10), .15, .14)
    # ------ sky with three signs
    sg = [(306, 366, sun, -4), (884, 352, wave, 3), (1094, 420, worn, 9)]; R_ = 60.
    for x, y, fn, tl in sg:
        fn(sc, x, y, R_ * (.94 if fn is not worn else .98)); loop = lambda r: np.concatenate([tile(x, y, r, tl), tile(x, y, r, tl)[:1]])
        if fn is not worn: sc.ink(loop(R_ + 6), 1.9, 'sign', taper=(1, 1)); sc.ink(loop(R_ - 1), 1., 'sign', taper=(1, 1)); q = tile(x, y, R_ + 6, tl); [sc.ink(q[i] + (q[j] - q[i]) * np.linspace(0, 1, 9)[:, None] + [[2.6, 2.6]], 1.7, 'sign', taper=(.3, .3)) for i, j in ((2, 3), (3, 4), (4, 5))]
        else:      # the rim that is left
            q = resample(loop(R_ + 6), 240); q = q + 1.5 * np.c_[noise1(np.linspace(0, 40, 240), 3), noise1(np.linspace(0, 40, 240), 4)]; [sc.ink(q[a:b], 1.7, 'sign', taper=(.2, .2)) for a, b in ((4, 52), (58, 66), (98, 150), (158, 171), (176, 204), (214, 232))]; q = resample(loop(R_ - 1), 240); [sc.ink(q[a:b], .9, 'sign', taper=(.2, .2)) for a, b in ((10, 38), (106, 128), (184, 198))]
    dist = lambda x, y: np.min([np.maximum(np.abs((x - a) * math.cos(math.radians(t)) + (y - b) * math.sin(math.radians(t))), np.abs((y - b) * math.cos(math.radians(t)) - (x - a) * math.sin(math.radians(t)))) for a, b, _, t in sg], 0)
    ruled(sc, lambda x, y: np.where(dist(x, y) < R_ + 7, 0, np.clip(.40 - .30 * sstep(150, hz, y) + .16 * np.exp(-((dist(x, y) - R_) / 34) ** 2) + .12 * fbm2(x / 420, y / 60, 3, 5), 0, .7)) * sstep(hz - 4, hz - 60, y), d=6.6); cloud_bank(sc, 130, 540, 380, 110, 24, seed=3); cloud_bank(sc, 1240, 566, 330, 100, 24, seed=8); cloud_bank(sc, 420, 176, 520, 110, 26, seed=12); cloud_bank(sc, 1120, 190, 380, 90, 20, seed=15)
    sc.order = 'rock cut cave door boat sign rose sea shore man far spray clouds sky'; return sc
if __name__ == '__main__': run(scene())
