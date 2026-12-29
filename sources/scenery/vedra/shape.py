# The form of the two islands and the stacks: ridges set by hand after the elevation model, gullies cut by water, beds, joints and cliffs
import numpy as np, sys, time
from scipy.ndimage import gaussian_filter as gf, map_coordinates, distance_transform_edt as edt, zoom
from noise import fbm, worley, erode
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
# world coordinates: x to the right, z towards the beach. ridge: points [x, z, height]
ISLES = [
 dict(name='vedra', seed=11, box=(-134, 116, -562, -418), px=(0, 0, 2048, 1440), cave=(-10.6, 17, 7.6), rough=1., crest=[(-128,-503,-2),(-119,-501,8),(-108,-500,13),(-100,-502,28),(-92,-504,33),(-86,-504,52),(-78,-505,58),(-70,-506,63),(-66,-507,84),(-60,-508,97),(-51,-509,103),(-43,-511,105),(-37,-512,122),(-28,-513,135),(-20,-512,146),(-14,-511,154),(-9,-511,160),(-5,-511,167),(-1,-511,164),(4,-510,157),(9,-510,150),(14,-509,150),(19,-508,144),(23,-507,134),(30,-507,132),(36,-506,127),(40,-505,109),(47,-505,104),(52,-504,87),(58,-503,81),(62,-502,63),(70,-500,51),(76,-498,37),(84,-496,29),(90,-496,14),(98,-494,8),(108,-492,-2)],
  arms=[[(-4,-511,165),(-1,-496,138),(6,-480,94),(13,-466,54),(17,-452,30),(19,-438,14)], [(-26,-513,139),(-29,-496,115),(-33,-481,76),(-33,-465,42),(-35,-446,18)], [(-50,-509,99),(-58,-492,82),(-64,-476,50),(-67,-458,26),(-69,-442,13)], [(-80,-505,56),(-88,-488,44),(-94,-470,24),(-97,-456,13)], [(27,-507,133),(33,-490,106),(40,-477,66),(44,-462,36),(47,-446,15)], [(52,-504,86),(62,-487,60),(70,-470,34),(74,-456,17)], [(-10,-511,162),(-14,-497,130),(-15,-484,100),(-13,-470,70)]],
  shore=[(-134,-505),(-127,-494),(-116,-484),(-104,-466),(-97,-450),(-84,-441),(-72,-433),(-60,-431),(-48,-436),(-40,-432),(-30,-430),(-21,-428),(-15,-428.5),(-6,-428.5),(1,-428),(10,-429),(20,-428),(30,-433),(40,-436),(50,-434),(60,-442),(72,-447),(82,-458),(92,-472),(104,-486),(114,-494)], cliff=(15, 10), side=1.55),
 dict(name='vedranell', seed=29, box=(2, 208, -500, -392), px=(0, 1456, 1480, 584), cave=None, rough=.8, crest=[(10,-462,-2),(22,-460,6),(34,-458,9),(42,-456,17),(50,-454,26),(57,-452,34),(63,-451,41),(69,-449,39),(76,-448,32),(83,-446,36),(90,-444,42),(97,-442,40),(104,-440,34),(111,-438,29),(118,-437,33),(125,-435,27),(132,-433,24),(139,-431,15),(147,-429,8),(160,-426,6),(174,-423,4),(188,-420,-2)],
  arms=[[(63,-451,41),(60,-441,28),(56,-431,12)], [(90,-444,42),(93,-433,28),(98,-422,12)], [(118,-437,33),(123,-427,20),(128,-417,9)], [(42,-456,17),(38,-447,10)]],
  shore=[(4,-468),(12,-454),(26,-447),(38,-439),(50,-430),(60,-425),(72,-427),(82,-425),(94,-416),(106,-415),(118,-414),(132,-409),(146,-411),(160,-414),(176,-413),(190,-416),(204,-420)], cliff=(9, 6), side=1.5),
 dict(name='stack1', seed=43, box=(-176, -126, -476, -436), px=(1488, 1456, 560, 190), cave=None, rough=.6, crest=[(-166,-453,-2),(-160,-454,5),(-155,-455,13),(-151,-455,16.5),(-147,-456,14),(-143,-457,9),(-138,-458,4),(-133,-459,-2)], arms=[[(-151,-455,16),(-150,-449,6)]], shore=[(-172,-452),(-160,-446),(-150,-444),(-140,-449),(-130,-456)], cliff=(7, 3), side=1.9),
 dict(name='stack2', seed=57, box=(-150, -100, -458, -424), px=(1488, 1654, 560, 190), cave=None, rough=.5, crest=[(-139,-436,-2),(-133,-438,2),(-128,-439,5),(-124,-440,7.5),(-120,-441,6),(-116,-442,3),(-111,-444,-2)], arms=[[(-124,-440,7),(-123,-435,3)]], shore=[(-144,-435),(-132,-431),(-122,-430),(-112,-437),(-105,-443)], cliff=(4, 2), side=1.7),
 dict(name='stack3', seed=71, box=(168, 226, -478, -432), px=(1488, 1852, 560, 188), cave=None, rough=.5, crest=[(178,-452,-2),(186,-453,4),(192,-454,9),(197,-454,11),(202,-453,7),(208,-452,5),(216,-451,-2)], arms=[[(197,-454,11),(198,-448,5)]], shore=[(172,-450),(184,-446),(197,-443),(210,-446),(222,-450)], cliff=(5, 2), side=1.8),
]
def lerp1(a, b, t): return a + (b - a) * t
def ridge_field(X, Z, L, slope, fall):
    # height of the flanks of one ridge: steep near the edge, gentler further down
    best = np.full(X.shape, -99.)
    for (x0, z0, h0), (x1, z1, h1) in zip(L, L[1:]):
        dx, dz = x1 - x0, z1 - z0; t = np.clip(((X - x0) * dx + (Z - z0) * dz) / (dx * dx + dz * dz), 0, 1); d = np.hypot(X - x0 - t * dx, Z - z0 - t * dz); h = h0 + t * (h1 - h0)
        best = np.maximum(best, h - slope * d * (1 - fall * np.clip(d / 90, 0, .6)))
    return best
def field(I, G=.2):
    x0, x1, z0, z1 = I['box']; E = .5; xs = np.arange(x0, x1, E); zs = np.arange(z0, z1, E); X, Z = np.meshgrid(xs, zs); r = np.random.default_rng(I['seed']); s = I['seed'] * 100; O = np.zeros_like(X); k = I['rough']
    wx = 7 * k * fbm(X / 34, Z / 34, O, s + 1, 3) + 2.4 * k * fbm(X / 9, Z / 9, O, s + 2, 2); wz = 6 * k * fbm(X / 34, Z / 34, O + 5, s + 3, 3) + 2.4 * k * fbm(X / 9, Z / 9, O, s + 4, 2); fade = ss(4, 16, np.abs(Z - np.interp(X, [p[0] for p in I['crest']], [p[1] for p in I['crest']])))
    U, V = X + wx * fade, Z + wz * fade
    h = ridge_field(X, V, I['crest'], I['side'] * 2.1, .15)
    for A in I['arms']: h = np.maximum(h, ridge_field(U, V, A, I['side'] * 1.2, .35))
    # the shore, given in front; at the back the island goes on and is never seen
    sx, sz = zip(*I['shore']); front = np.interp(X, sx, sz) + 2.2 * k * fbm(X / 15, O, O, s + 5, 3) * 2; back = np.interp(X, [p[0] for p in I['crest']], [p[1] for p in I['crest']]) - 44
    inside = (Z < front) & (Z > back) & (X > sx[0] + 1) & (X < sx[-1] - 1); t = edt(inside) * E; ch, cv = I['cliff']; low = ch + cv * 1.6 * fbm(X / 26, O, O, s + 6, 3) * 2; low = np.maximum(low, 24 * np.exp(-((X + 11) / 13) ** 4)) if I['cave'] else low
    apron = low * .85 + (.98 + .75 * np.clip(fbm(X / 20, O, O, s + 18, 2), -.5, .5)) * np.clip(t, 0, 60) - 2; h = np.maximum(h, np.where(inside, apron * ss(0, 30, np.interp(X, [p[0] for p in I['crest']], [p[2] for p in I['crest']])), -9))
    near = np.exp(-(np.abs(Z - np.interp(X, [p[0] for p in I['crest']], [p[1] for p in I['crest']])) / 9) ** 2); jag = sum(a * (np.round(fbm(X / l, Z / (3 * l), O, s + 40 + i, 1) * 3) / 3 * .6 + .4 * fbm(X / l, Z / (3 * l), O, s + 40 + i, 1)) for i, (l, a) in enumerate(((15, 6), (7, 3.6), (3, 2)))); h += k * jag * near * ss(8, 40, h)      # teeth of the crest
    tf = front - Z; cap = low * .9 + .92 * tf; give = lerp1(.22, 1, ss(24, 54, tf)); give = np.maximum(give, np.exp(-((X + 11) / 17) ** 4)) if I['cave'] else give; h = np.where(inside & (h > cap), cap + (h - cap) * give, h)      # slopes of fallen stones below the walls
    h += k * (6. * fbm(X / 22, Z / 22, O, s + 7, 5) + 1.0 * fbm(X / 3, Z / 3, O, s + 8, 2)) * ss(2, 25, h)
    top0 = h.copy(); base = np.where(inside, 1.5, -9.); h = np.where(inside, h, -9.)
    soft = .55 + .45 * ss(-.35, .35, fbm(X / 40, Z / 40, O, s + 9, 3)); crest = np.interp(X, [p[0] for p in I['crest']], [p[1] for p in I['crest']])
    keep = inside * soft * (.12 + .88 * ss(1, 12, np.abs(Z - crest))); Sc = 2.1 + 2.2 * ss(-.15, .35, fbm(X / 30, Z / 30, O, s + 10, 3))
    h, A = erode(h.copy(), base, r.random(100003), 30, .018 * k, .46, Sc, E, keep)
    h = np.where(inside, h, -9)
    # finer grid
    f = E / G; xs2 = np.arange(x0, x1 - E, G); zs2 = np.arange(z0, z1 - E, G); X, Z = np.meshgrid(xs2, zs2); O = np.zeros_like(X); smooth = gf(h, .8); q = lambda a, o=3: map_coordinates(a, [(Z - z0) / E, (X - x0) / E], order=o, mode='nearest')
    h = q(smooth); t = q(t, 1); A = q(np.log(A), 1); low = q(low, 1); ins = q(inside.astype(float), 1)
    h += k * ss(3, 12, h) * (1.2 * fbm(X / 8, Z / 8, O, s + 11, 4, True) + .55 * fbm(X / 2.2, Z / 2.2, O, s + 12, 3))
    # beds: steep where the stone is hard, ledges where it is soft
    tilt = .30 * X + .10 * Z + 5 * fbm(X / 55, Z / 55, O, s + 13, 3); d = h + tilt; lo, hi = d.min(), d.max(); y = np.arange(lo - 40, hi + 40, .1); g = np.zeros_like(y); rr = np.random.default_rng(I['seed'] + 5)
    big = np.zeros_like(y); p = lo - 40
    while p < hi + 40: a = 15 + 15 * rr.random(); b = 7 + 8 * rr.random(); big[(y >= p) & (y < p + a)] = 1; p += a + b
    G2 = np.cumsum(.22 + 1.2 * gf(big, 12)) * .1 + lo - 40; G2 -= gf(G2 - y, 420); m = ss(-.3, .2, fbm(X / 38, Z / 38, O, s + 17, 2)) * ss(10, 30, h) * k; h = h + (np.interp(d, y, G2) - d) * m; d = h + tilt
    p = lo - 40; hard = np.zeros_like(y)
    while p < hi + 40:
        a = (3.5 + 9 * rr.random() ** 1.5) * (.6 + .4 * k); b = (1.2 + 3.2 * rr.random()) * (.6 + .4 * k); hard[(y >= p) & (y < p + a)] = 1; p += a + b
    hard = gf(hard, 5); gr = .30 + 1.25 * hard; g = np.cumsum(gr) * .1; g += lo - 40; g -= gf(g - y, 260); st = np.interp(d, y, g) - d
    where = ss(-.30, .25, fbm(X / 24, Z / 24, h / 60, s + 14, 3)) * ss(6, 22, h); h = h + st * where * .95
    # sheer cliffs above the sea
    ramp = -3.5 + 6.5 * gf(t, 3); h = np.where(t > 0, np.minimum(h, ramp), -4 + -1.0 * edt(ins < .5) * G); h = np.maximum(h, -14); h = gf(h, .8)
    return dict(X=X, Z=Z, h=h, x0=x0, z0=z0, G=G, tilt=tilt, A=A, t=t, hard=(y, hard), low=low)
def surface(I, F, scale=1):
    # points of the surface on the picture: u along x, v along the way up the slope, over the crest and a little down behind it
    px, py, W, H = [int(round(v * scale)) for v in I['px']]; G = F['G']; h = F['h']; nz, nx = h.shape; sm = gf(h, .35 / G); X0, Z0 = F['x0'], F['z0']; M = max(2, round(6 * scale))
    xs = np.interp(np.arange(W), [M, W - 1 - M], [X0 + 3, X0 + (nx - 1) * G - 3]); cx = [p[0] for p in I['crest']]; cz = [p[1] for p in I['crest']]; sx, sz = zip(*I['shore'])
    P = np.empty((H, W, 2), np.float32)
    zc = np.interp(xs, cx, cz); zf = gf(np.interp(xs, sx, sz) + 5.0, 12 * scale); v = np.interp(np.arange(H), [M, H - 1 - M], [0, 1])
    span = 14 if I['name'] == 'vedra' else 8; n = 1600; T = np.linspace(0, 1, n)[:, None]; zz = zf + (zc - span - zf) * T; c = map_coordinates(sm, [(zz - Z0) / G, np.broadcast_to((xs - X0) / G, zz.shape)], order=1, mode='nearest')
    dz = np.diff(zz, axis=0); dh = np.diff(c, axis=0); s = np.vstack([np.zeros((1, W)), np.cumsum(np.sqrt(dz ** 2 + (dh * .95) ** 2) + .02, axis=0)]); s /= s[-1:]; s = gf(s, (0, 4 * scale))
    for i in range(W): P[:, i, 1] = np.interp(v, s[:, i], zz[:, i])
    P[:, :, 0] = xs; y = map_coordinates(h, [(P[:, :, 1] - Z0) / G, (P[:, :, 0] - X0) / G], order=3, mode='nearest'); return np.dstack([P[:, :, 0], y, P[:, :, 1]]).astype(np.float64)
def normals(P):
    a = np.gradient(P, axis=1); b = np.gradient(P, axis=0); n = np.cross(a, b); n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9; return n
def detail(I, F, P):
    # joints, small beds, blocks: pushed out along the surface. Returns the new points and what the colours need
    k = .6 + .4 * I['rough']; s = I['seed'] * 100 + 50; n = normals(P); n = np.dstack([gf(n[..., i], 4) for i in range(3)]); n /= np.linalg.norm(n, axis=2, keepdims=True); X, Y, Z = [P[..., i].astype(np.float32) for i in range(3)]
    steep = 1 - ss(.45, .80, n[..., 1]); up = ss(-1, 3, Y); X0, Z0, G = F['x0'], F['z0'], F['G']; tilt = map_coordinates(F['tilt'], [(Z - Z0) / G, (X - X0) / G], order=1, mode='nearest'); d = Y + tilt; q = Y / 3.6
    wild = ss(-.35, .30, fbm(X / 26, Y / 40, Z / 26, s, 3)); warp = 1.6 * fbm(X / 9, Y / 14, Z / 9, s + 1, 3)
    fl = 1.5 * k * wild * fbm((X + warp) / 11, q / 6, (Z + warp) / 11, s + 2, 2, True) + .75 * k * fbm((X + warp) / 3.9, q / 3.6, (Z + warp) / 3.9, s + 3, 2, True) * (.4 + .6 * wild) + 0.3 * k * fbm(X / 1.5, q / 1.3, Z / 1.5, s + 4, 2, True) * wild
    rr = np.random.default_rng(I['seed'] + 9); out = 0; joint = 0
    for th, a, sd in ((4.4, 1.15, 0), (1.55, .34, 1), (.62, .13, 2)):
        b = d / th + .55 * fbm(X / (12 * th), Y / (12 * th), Z / (12 * th), s + 5 + sd, 2) * 2; i = np.floor(b); f = b - i; R = rr.random(4096); hd = R[(i.astype(int) + 2000) % 4096]; lens = ss(-.12, .35, fbm(X / (6 * th) + hd * 9, Y / (30 * th), Z / (6 * th), s + 9 + sd, 2))
        prof = ss(0, .10, f) * (1 - .35 * f) - ss(.80, 1., f) * .8; out = out + a * k * (prof - .45) * (.25 + .9 * hd) * lens; joint = np.maximum(joint, (1 - ss(0, .12, np.minimum(f, 1 - f))) * lens * (.2 + .8 * hd) * (.75 - .25 * sd))
    f1, e1, c1 = worley((X + warp * .5) / 5.2, d / 6.5, (Z + warp * .5) / 5.2, s + 20); f2, e2, c2 = worley(X / 2.0, d / 2.2, Z / 2.0, s + 21)
    blk = 1.5 * k * (c1 - .5) * ss(0, .14, e1) + .55 * k * (c2 - .5) * ss(0, .16, e2) * wild; crack = np.maximum((1 - ss(.0, .09, e1)) * .8, (1 - ss(0, .10, e2)) * .55 * wild)
    fine = .16 * fbm(X / 1.1, Y / 1.1, Z / 1.1, s + 22, 4)
    D = (steep * (fl + out + blk - .35 * crack) + (1 - steep) * .35 * (fl * .4 + out * .3) + fine * (.5 + .5 * steep)) * (.35 + .65 * up)
    # the waves have hollowed out the foot
    foot = np.exp(-((Y - .8) / 1.7) ** 2) * steep; D -= foot * (1.3 + .8 * fbm(X / 6, Y / 6, Z / 6, s + 23, 2))
    N = n.copy(); N[..., 1] *= .45 + .55 * n[..., 1]; N /= np.linalg.norm(N, axis=2, keepdims=True); Q = P + N * D[..., None]
    cave = np.zeros_like(D)
    if I['cave']:
        cx, ch, cw = I['cave']; y = np.clip(Q[..., 1] / ch, 0, 1); x = Q[..., 0] - cx - 3.4 * y * y + .9 * fbm(X / 4, Y / 5, X * 0, s + 30, 2) * 2 + .5 * fbm(X / 1.6, Y / 1.8, X * 0, s + 31, 2) * 2; w = cw * np.maximum(1 - y, 0) ** .62 * (1 + .22 * y); cave = ss(w + .7, w - .7, np.abs(x)) * (Q[..., 1] < ch) * (Q[..., 2] > -458); Q[..., 2] -= 16 * cave
    return Q, dict(steep=steep, joint=joint, crack=crack, d=d, wild=wild, cave=cave, bed=c1, blk=c2, tilt=tilt, hard=np.interp(d, *F['hard']))
