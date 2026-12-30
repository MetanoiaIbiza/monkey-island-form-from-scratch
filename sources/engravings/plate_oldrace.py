# plate_oldrace.py: "as a boy I ran from the flag at the west end of the beach to the tower door in under forty seconds", and faster than a hungry goat
from clay import *
from places import headland, tower, tufts, shrub
def crab(pl, part='crab', seed=1):
    """a shore crab that has to put up with a lot. Looks along +z, about .22 wide with its legs"""
    a = np.linspace(0, 2 * np.pi, 40, endpoint=False); pl.add(ball((0, .034, 0), (.050, .021, .037), 34), part); C = lambda p, r, n=16: pl.add(tube(curve(p, n), np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(r)), r), 12, g='u'), part)
    for s in (-1, 1):
        for i in range(4): z = .016 - .017 * i; C([(s * .040, .028, z), (s * (.072 + .004 * i), .062 - .004 * i, z * 1.7 - .004), (s * (.103 + .002 * i), .020, z * 2.5 - .010), (s * (.116 - .002 * i), .000, z * 2.8 - .012)], [.0085, .0075, .0050, .0020])
        k = 1.12 if s > 0 else .92; C([(s * .036, .032, .024), (s * .070, .046, .050), (s * .066, .078, .066)], [.0090, .0095, .0085]); h = np.array([s * .062, .098, .068]); pl.add(ball((0, 0, 0), (.0155 * k, .0230 * k, .0120 * k), 22).tf(rot('z', s * 14), h, 1.), part); [C([h + [s * q * .009, .012 * k, 0], h + [s * q * .017 * k, .032 * k, .003], h + [s * q * .004, .050 * k, .004]], [.0078 * k, .0062 * k, .0010]) for q in (-1, 1)]
        C([(s * .014, .044, .032), (s * .017, .066, .038)], [.0040, .0036], 8); pl.add(ball((s * .017, .070, .039), .0068, 14), part)
def scene():
    cam = Cam((0, 1.07, 5.95), (0, 1.07, 0), 30, shift=(0, -110)); sc = Scene('oldrace', cam, sun=(-.60, .62, .50), expo=1.5); hz = 590.; g = np.random.RandomState(4); B_ = lambda x, y, z: cam.back(x, y, z); at_ = lambda x, y, h=0.: (lambda r: cam.p + r * (h - cam.p[1]) / r[1])(cam.ray(x, y))      # the point of the ground (height h) under a point of the picture
    # ------ the runner
    P0 = Put(sc, rot('y', 116), (-.06, .0, .0), 1.); J = boy(P0, sc, d=5.1); print('head', cam.at(P0.on(J['head'])).round(0), 'feet', cam.at(P0.on(J['AL'])).round(0), cam.at(P0.on(J['AR'])).round(0))
    # ------ two hens who had other plans
    hen_styles(sc, d=5.); h1 = B_(1078, 985, 5.05); hen(Put(sc, rot('y', 62) @ rot('x', -24), h1, .98), wings=((44, 66), (30, 54)), legs=((-34, 34), (30, -24)), neck=(.0, .02), look=(-8, -30, 0), seed=1)
    p2 = at_(1122, 806); hen(Put(sc, rot('y', 116) @ rot('x', -10), p2 + [0, .34, 0], 1.25), 'hen2', wings=((26, 44), (30, 50)), legs=((50, 14), (-44, -74)), look=(0, -30, 0), seed=3)
    for i, (x, y, l, a, z) in enumerate(((930, 800, .085, 40, 5.0), (1010, 812, .070, 128, 5.1), (905, 1000, .07, 10, 5.0), (960, 1096, .07, 160, 4.9), (1214, 930, .06, 70, 5.0))): feather(Put(sc, rot('z', a) @ rot('x', 30 * math.sin(i * 2.)), B_(x, y, z)), (-l / 2, 0, 0), (l / 2, 0, 0), (0, .2, 1), .022, 'henwing', bow=.2, seed=i, n=20, quill=.14, shaft=1.1)
    # ------ the hungry goat, not fast enough
    gt = Model(os.path.join(WIP, 'm_goat.json')); i = [k for k, q in enumerate(gt.parts) if q['mat'] == 'goat'][0]; split_part(gt, i, {'horn': [1, 4], 'ear': [0, 6], 'eye': [3, 5], '': None}); D3 = lambda *v: nrm(np.array(v, float))
    for s, (f, h) in (('L', (0., .10)), ('R', (-.12, -.04))):
        for a, b, d in (('foreA' + s, 'foreB' + s, D3(0, -.42 + f, .90)), ('foreB' + s, 'foreC' + s, D3(0, -.62 + f, .78)), ('hindA' + s, 'hindB' + s, D3(0, -.86, -.30 + h)), ('hindB' + s, 'hindC' + s, D3(0, -.40, -.92 + h)), ('hindC' + s, 'hindD' + s, D3(0, -.72 + h, -.70))): p = gt.at(a); gt.aim(a, b, p + d)
    gt.set('neck1', rot('x', 16)); gt.set('head', rot('x', -16)); gt.set('jaw', rot('x', 14)); gt.set('earL', rot('z', 30)); gt.set('earR', rot('z', -30)); sc.style('goat', g='goat', dir=('grain',), alb=1.05, amb=.36, d=4.9, sm=3, c=1.05, ci=.7, edge=0, x=34, l2=.58, l3=.88, jump=3); sc.style('horn', g='goat', dir=('across',), alb=.62, d=4.4, sm=1, c=1.1, ci=.8, edge=0, x=60); sc.style('ear', 'goat', alb=.8); sc.style('eye', 'goat', alb=.1)
    G = Put(sc, rot('y', 112) @ rot('x', -7), at_(270, 822) + [0, .13, 0], 1.05); ms = gt.get(guide='bone'); [G.add(ms[k], k) for k in ('goat', 'horn', 'ear', 'eye')]; fur(G, ms['goat'], 500, .07, tone=.12, seed=2, w=1.)
    # ------ dust
    sc.style('dust', g='dust', dir=('ring', cam.world((-.50, .66, .56))), alb=1.05, amb=.44, d=5.4, sm=3, c=.9, ci=.75, x=20, l2=.62, l3=9, cast=False, gain=1., halo=.6, lost=1.1, merge=True, jump=2.2, edge=0)
    sc.st['dust']['tone'] = lambda D, P, N, x, y: np.clip(.46 - .72 * (N @ cam.world((-.50, .66, .56))), 0, .60)
    def trail(x0, x1, y0, y1, r0, r1, h, n, seed):      # it starts small at the heel and rolls away behind him: many small puffs, the later ones higher
        g = np.random.RandomState(seed); ms = []
        for i in range(n):
            u = (i + .7 * g.rand()) / n; yb = lerp(y0, y1, u); z = 1.07 * cam.f / U / (yb - hz); v = g.rand() ** 1.2; r = lerp(r0, r1, u ** .7) * (.55 + .75 * g.rand()) * (1 - .25 * v); y = yb - r * .5 - h * u ** .75 * v * (.72 + .28 * math.sin(u * 9 + seed)); m = ball((0, 0, 0), 1, 30).bend(lambda p, i=i: p * (1 + .12 * fbm3(p * 1.6 + i * 5.1, 2, seed))[:, None]); q = r / cam.f * U * z; c = B_(lerp(x0, x1, u) + r * .5 * g.randn(), y, z + .5 * (g.rand() - .5)); m = m.tf(rot('y', 47. * i) @ rot('x', 31. * i), c, (q * 1.10, q * .94, q)); m.p[..., 1] = np.maximum(m.p[..., 1], .004 * (1 + i % 3)); ms.append(m)
        sc.add(join(ms), 'dust')
    trail(446, -60, 1052, 1100, 9, 42, 150, 120, 4); trail(104, -60, 838, 856, 7, 20, 46, 40, 8)
    r = np.random.RandomState(3); [sc.ink([(x, y), (x + 4 + 5 * r.rand(), y - 1.5 - 3 * r.rand())], 1.5, 'dust', taper=(.2, .2)) for _ in range(90) for u in [r.rand() ** .8] for x, y in [(lerp(440, -10, u) + 20 * r.randn(), lerp(1030, 900, u) - 90 * u * r.rand() - 14 * abs(r.randn()))]]      # grains that fly higher
    # ------ the beach: it bends away to the headland with the tower; the sea lies to the left of it
    W_ = np.array([(-60, 6), (-9, 1.5), (-6.2, -2), (-4.4, -10), (-1, -26), (10, -66), (27, -124), (40, -170), (60, -230)], float); zz = np.linspace(-230, 6, 900); wx = np.interp(zz, W_[::-1, 1], W_[::-1, 0]); sl = -.34
    def ground(X, Z): s = X - np.interp(Z, zz, wx); f = 1 / (1 + np.maximum(-Z, 0) / 26); y = sl + .046 * s; y = np.where(s > 7.4, 0, y); y = np.minimum(y, 0) + (.030 * fbm2(X * .9, Z * .9, 3, 2) + .045 * fbm2(X * .22, Z * .22, 2, 5)) * sstep(1, 6, s) * f; return np.maximum(y, sl - .5) + np.maximum(0, s - 13 - np.maximum(-Z, 0) * .10) * .10 * sstep(6, 22, -Z)
    ys = hz + 1.2 + (1470 - hz) * np.linspace(0, 1, 300) ** 1.7; xs = np.linspace(-80, 1480, 330); X, Y = np.meshgrid(xs, ys); ry = cam.ray(X, Y); q = cam.p + ry * (-cam.p[1] / ry[..., 1])[..., None]; q[..., 1] = ground(q[..., 0], q[..., 2]); sc.style('sand', g='sand', dir=('ring', (0, 0, 1)), alb=1.02, amb=.42, d=lambda P, x, y: np.interp(y, [hz, hz + 60, 1400], [4.8, 5.4, 7.6]), sm=5, c=.7, ci=.5, edge=0, x=-26, l2=.52, l3=.86, jump=5, self_halo=False, tone=lambda D, P, N, x, y: np.clip(D * 1.05 - .10 + .16 * fbm2(P[:, 0] * .5, P[:, 2] * 1.6, 3, 7) + .10 * sstep(1180, 1400, y), 0, .85)); m = grid(q[::-1], 180, uv=False); sc.add(m, 'sand')
    wv, _ = sea(cam, sl, bot=1100, waves=[(2.2, .05, 60, 0), (1.2, .03, 84, 1), (.7, .014, 48, 2)]); dl = lambda y: np.interp(y, [hz, hz + 40, 1000], [4.6, 5.2, 7.]); sc.style('sea', g='sea', dir=('ring', (0, 0, 1)), alb=.8, d=lambda P, x, y: dl(y), sm=2, c=.6, ci=.6, x=-20, l2=.56, l3=.9, jump=3, self_halo=False, phi=level_lines(cam, dl), tone=sea_tone(.34, .9)); sc.add(wv, 'sea')
    for k, o in ((0, .10), (1, -.9), (2, -2.6)): zf = np.linspace(-90, -1, 150); xf = np.interp(zf, zz, wx) + o + .30 * noise1(zf * .5, k); foam(sc, np.stack([xf, np.full(150, sl + .02), zf], 1)[::1 + k], .10 + .02 * k, seed=k)
    # footprints
    hd = P0.dirn((0, 0, 1)); hd = nrm(hd * [1, 0, 1]); sd = np.cross((0, 1, 0), hd); t = np.linspace(0, 2 * np.pi, 20)
    for k in range(5): c = P0.on(J['AL']) * [1, 0, 1] - hd * (.10 + .92 * k) + sd * (.07 if k % 2 else -.07); u = np.cos(t) * (.092); v = np.sin(t) * (.034 + .010 * np.cos(t)); L_ = c + np.outer(u, hd) + np.outer(v, sd); L_[:, 1] = ground(L_[:, 0], L_[:, 2]) + .004; sc.line(L_, 1.3, 'sand', lift=.02, taper=(1, 1))
    # ------ the flag of the start, the headland, the tower
    f0 = at_(512, 796); Fg = Put(sc, None, f0); sc.style('pole', g='flag', dir=('across',), alb=.6, d=4.2, sm=1, c=1.1, edge=0); Fg.add(tube([(0, -.3, 0), (-.03, .9, 0), (.01, 2.02, 0)], .017, 8), 'pole'); sc.style('flag', g='flag', dir=('grain',), alb=.62, d=4.6, sm=1, c=1.2, ci=.85, edge=0); u, v = np.meshgrid(np.linspace(0, 1, 30), np.linspace(0, 1, 10), indexing='ij'); fl = np.stack([.02 + .58 * u, 1.98 - .40 * v * (1 - .55 * u) - .12 * u + .026 * np.sin(u * 7), .075 * np.sin(u * 8.5 + v * .8) * u ** .6], -1); [Fg.add(grid(fl[:, ::e] + [0, 0, .006 * (e > 0)], 180, g='u', uv=False), 'flag') for e in (1, -1)]
    headland(sc, [(822, hz), (868, hz - 16), (908, hz - 40), (946, hz - 52), (984, hz - 78), (1040, hz - 88), (1120, hz - 92), (1200, hz - 108), (1300, hz - 118), (1420, hz - 128)], hz, 150., seed=6, foot=9.)
    T_ = Put(sc, None, B_(1052, hz - 82, 153.) - [0, .4, 0], 1.); tower(T_, door=-24., box_at=None); sc.st['tower'].update(d=4.8, c=1.05, ci=.7)
    far_rock(sc, 262, hz + 1, 236, 400.)
    # grass on the dune at the right
    r = np.random.RandomState(9); pl = []
    for _ in range(46): x = 880 + 560 * r.rand() ** .7; y = lerp(hz + 22, 800, r.rand() ** 1.5); p = at_(x, y); s = p[0] - np.interp(p[2], zz, wx); pl.append(p * [1, 0, 1] + [0, float(ground(p[:1], p[2:])[0]), 0]) if s > 9 else None
    for p in pl: tufts(sc, [p], h=.42 + .2 * r.rand(), n=7, seed=int(r.rand() * 999), g='shore', w=1.1)
    # ------ things that lie about on a beach, in front
    sc.style('crab', g='near', dir=('grain',), alb=.62, amb=.30, d=4.4, sm=1.5, c=1.3, ci=1., x=54, l2=.54, jump=2.4, edge=0, halo=1.3); crab(Put(sc, rot('y', -26), at_(792, 1262), 1.10)); sc.style('stone', g='near', dir=('along', (.35, -1, .2)), alb=.74, amb=.28, d=6, sm=2, c=1.4, ci=1., x=60, edge=.42, halo=1.2, hand=2.); sc.style('pebble', 'stone', edge=0, c=1., d=5)
    for x, y, k, sd_ in ((1352, 1322, .27, 3), (1206, 1366, .15, 8), (52, 1344, .23, 5), (186, 1380, .11, 11)): sc.add(stone(at_(x, y) + [0, k * .06, 0], k, sd_), 'stone')
    r = np.random.RandomState(12)
    for _ in range(26): x, y = 1400 * r.rand(), lerp(1130, 1395, r.rand()); k = .012 + .020 * r.rand() ** 2; sc.add(ball((0, 0, 0), 1, 14).tf(rot('y', 360 * r.rand()), at_(x, y) + [0, k * .25, 0], (k * 1.5, k * .62, k)), 'pebble')
    c = at_(486, 1246); [sc.add(tube(curve([c + [0, .010, 0], c + [.035 * math.sin(q), .012, .035 * math.cos(q)], c + [.076 * math.sin(q + .10), .003, .076 * math.cos(q + .10)]], 14), np.linspace(.0150, .0030, 14), 12, flat=.7, up=(0, 1, 0), g='u'), 'crab') for q in np.radians(np.arange(5) * 72 + 14)]
    sc.style('grass', g='near', edge=0)
    for x, y, h, n in ((1384, 1240, .62, 12), (1290, 1262, .46, 10), (1408, 1330, .54, 12), (1240, 1352, .34, 9), (-6, 1300, .34, 10), (118, 1322, .24, 9), (-30, 1390, .36, 10), (300, 1392, .20, 8)): tufts(sc, [at_(x, y)], h=h, n=n, seed=int(x + y), g='near', w=2.1, spread=.75, lean=.14)
    # ------ air
    ruled(sc, lambda x, y: np.clip(.42 - .34 * sstep(110, hz - 40, y) + .12 * fbm2(x / 420, y / 70, 3, 5), 0, .6) * sstep(hz + 2, hz - 8, y), d=6.6); cloud_bank(sc, 330, 268, 470, 130, 26, seed=6); cloud_bank(sc, 1130, 214, 400, 110, 24, seed=11); [gull_mark(sc, x, y, s, q) for x, y, s, q in ((676, 320, 13, 6), (720, 298, 10, -8), (1168, 318, 11, 4))]
    sc.order = 'boy dust hen goat tower shore flag near sand far sea spray clouds sky'; return sc
if __name__ == '__main__': run(scene())
