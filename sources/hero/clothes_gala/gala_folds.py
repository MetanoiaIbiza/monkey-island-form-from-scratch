# Sculpted folds: soft ridges along drawn paths, in unrolled cloth coordinates (metres)
from gala_lib import *
def smooth_path(P, n=24): P = np.asarray(P, float); return catmull(P, np.linspace(0, len(P) - 1, n))
def dist_path(Q, P):
    """signed distance and position 0..1 along the polyline P for points Q (n,2)"""
    a, b = P[:-1], P[1:]; ab = b - a; L = np.linalg.norm(ab, axis=1); cum = np.concatenate([[0], np.cumsum(L)]); best = np.full(len(Q), 1e9); sg = np.zeros(len(Q)); at = np.zeros(len(Q))
    for k in range(len(a)):
        r = Q - a[k]; t = np.clip(r @ ab[k] / max(L[k] ** 2, 1e-12), 0, 1); e = r - t[:, None] * ab[k]; d = np.hypot(e[:, 0], e[:, 1]); m = d < best; best[m] = d[m]; c = ab[k][0] * r[:, 1] - ab[k][1] * r[:, 0]; sg[m] = np.sign(c)[m]; at[m] = ((cum[k] + t * L[k]) / cum[-1])[m]
    return best * np.where(sg == 0, 1, sg), at
def fold(Q, path, A, w=.010, w2=None, t0=.25, t1=.3, trough=.45, sharp=1.):
    """ridge of height A; w / w2 half widths left / right of the path; fades out over the first t0 and last t1 of its length"""
    P = smooth_path(path); d, t = dist_path(Q, P); w2 = w2 or w * 1.6; W = np.where(d > 0, w, w2); x = np.abs(d) / W; tap = smoothstep(0, t0, t) * smoothstep(0, t1, 1 - t); W2 = (.55 + .45 * tap); x = x / W2
    h = np.exp(-x ** 2 * sharp) - trough * np.exp(-((x - 2.1) / .9) ** 2); return A * tap * h
def noise1(x, seed=0):
    r = np.random.default_rng(seed); p = r.uniform(0, 2 * np.pi, 8); a = r.uniform(.4, 1, 8); f = r.uniform(.5, 2.6, 8); return sum(a[k] * np.sin(f[k] * x + p[k]) for k in range(8)) / 3
def noise2(X, scale, seed=0, oct=2):
    """smooth value noise on 2D points"""
    r = np.random.default_rng(seed); o = np.zeros(len(X)); amp = 1.
    for k in range(oct):
        g = r.uniform(-1, 1, (64, 64)); q = X / scale * 2 ** k + 7.3 * k; i = np.floor(q).astype(int); f = q - i; f = f * f * (3 - 2 * f); a = lambda di, dj: g[(i[:, 0] + di) % 64, (i[:, 1] + dj) % 64]
        o += amp * ((a(0, 0) * (1 - f[:, 0]) + a(1, 0) * f[:, 0]) * (1 - f[:, 1]) + (a(0, 1) * (1 - f[:, 0]) + a(1, 1) * f[:, 0]) * f[:, 1]); amp *= .5
    return o
CIRC = .355
def sleeve_folds(phi, s, seed=3):
    """phi in degrees (0 outside, 90 front, 180 inside, -90 back), s metres from the shoulder joint along the arm; elbow at .262, cuff at .49"""
    h = np.zeros(len(phi)); k = CIRC / 360
    F = [ # path in (phi, s) , height, width up side, width low side
        ([(150, .100), (112, .128), (72, .165), (36, .205)], .0030, .010, .017),
        ([(158, .150), (120, .170), (84, .197), (50, .222)], .0024, .008, .013),
        ([(-150, .105), (-112, .135), (-74, .172), (-44, .212)], .0030, .010, .018),
        ([(-156, .160), (-118, .185), (-84, .212)], .0020, .008, .013),
        ([(175, .222), (135, .231), (92, .243), (48, .238), (14, .222)], .0034, .0075, .012),
        ([(178, .250), (140, .258), (98, .271), (60, .272), (28, .258)], .0038, .0070, .011),
        ([(170, .283), (134, .289), (100, .299), (64, .305), (30, .298)], .0032, .0070, .012),
        ([(150, .318), (118, .325), (84, .340), (50, .352)], .0022, .0080, .013),
        ([(-20, .232), (-52, .250), (-86, .262), (-122, .262), (-160, .250)], .0020, .009, .015),
        ([(-36, .288), (-70, .304), (-108, .312), (-150, .306)], .0021, .009, .015),
        ([(24, .322), (-8, .352), (-40, .386), (-66, .420)], .0020, .010, .017),
        ([(110, .372), (74, .392), (36, .418), (2, .436)], .0017, .009, .015),
        ([(-90, .405), (-124, .425), (-160, .440), (-190, .452)], .0016, .009, .014),
        ([(160, .432), (122, .448), (80, .462), (44, .466)], .0013, .007, .011)]
    for p, A, w, w2 in F:
        P = np.array(p, float) * [k, 1]
        for sh in (-360, 0, 360): h += fold(np.stack([(phi + sh) * k, s], 1), P, A, w, w2)
    env = smoothstep(.06, .16, s) * smoothstep(.0, .03, .485 - s); Q = np.stack([phi * k, s], 1); ph = np.radians(phi)
    n = noise2(np.stack([np.cos(ph) * .056 + .3, np.sin(ph) * .056 + s * .9 + .3], 1), .030, seed) * .5 + noise2(np.stack([np.cos(ph + 1) * .056 + .5, s * 1.4 + np.sin(ph) * .02], 1), .024, seed + 1) * .5
    return h * env + n * .0007 * env
def torso_folds(th, z, seed=5):
    """th signed degrees (0 front, + left side of the person, 180 back), z height"""
    h = np.zeros(len(th)); k = .19 * np.pi / 180; Q = lambda sh=0: np.stack([(th + sh) * k, z], 1)
    F = [ # front: soft drag from the arm holes
        ([(64, 1.375), (54, 1.330), (42, 1.285), (33, 1.235)], .0021, .013, .020), ([(-66, 1.365), (-55, 1.315), (-44, 1.262), (-36, 1.21)], .0021, .013, .020),
        ([(70, 1.330), (62, 1.27), (55, 1.215)], .0018, .011, .017), ([(-71, 1.335), (-64, 1.28), (-58, 1.222)], .0017, .011, .017),
        # waist: short folds that run around the side
        ([(48, 1.150), (68, 1.162), (92, 1.158), (118, 1.142)], .0022, .009, .015), ([(-50, 1.145), (-72, 1.160), (-96, 1.160), (-122, 1.146)], .0022, .009, .015),
        ([(60, 1.108), (82, 1.118), (106, 1.112), (128, 1.094)], .0019, .009, .014), ([(-58, 1.112), (-80, 1.121), (-104, 1.118), (-130, 1.102)], .0019, .009, .014),
        ([(74, 1.205), (96, 1.202), (120, 1.186)], .0016, .010, .015), ([(-76, 1.200), (-98, 1.199), (-124, 1.182)], .0016, .010, .015),
        # back: from the arm holes to the middle, small of the back
        ([(122, 1.385), (136, 1.335), (149, 1.285), (160, 1.225)], .0025, .013, .021), ([(-122, 1.38), (-135, 1.33), (-148, 1.275), (-159, 1.215)], .0025, .013, .021),
        ([(130, 1.300), (143, 1.255), (154, 1.21)], .0017, .011, .016), ([(-131, 1.292), (-144, 1.248), (-156, 1.20)], .0017, .011, .016),
        ([(138, 1.128), (158, 1.140), (180, 1.143), (202, 1.139), (221, 1.126)], .0024, .010, .017), ([(146, 1.083), (163, 1.096), (181, 1.099), (199, 1.094), (214, 1.082)], .0019, .009, .015),
        ([(152, 1.180), (168, 1.186), (186, 1.184), (205, 1.176)], .0013, .009, .014),
        # skirt: hanging folds
        ([(104, 1.03), (107, .96), (109, .89), (110, .850)], .0026, .016, .022), ([(-104, 1.03), (-108, .95), (-110, .88), (-111, .850)], .0026, .016, .022),
        ([(140, 1.04), (143, .97), (146, .90), (148, .850)], .0022, .015, .022), ([(-139, 1.04), (-143, .96), (-146, .89), (-147, .850)], .0022, .015, .022),
        ([(66, .99), (64, .93), (62, .87), (61, .850)], .0016, .014, .020), ([(-66, .99), (-64, .93), (-62, .87), (-61, .850)], .0016, .014, .020)]
    for p, A, w, w2 in F:
        P = np.array(p, float) * [k, 1]
        for sh in (-360, 0, 360): h += fold(Q(sh), P, A, w, w2, t1=.18 if P[-1, 1] < .86 else .3)
    r = np.radians(th); X = np.stack([np.sin(r) * .19 + .4, np.cos(r) * .12 + z + .4], 1); return h + noise2(X, .045, seed) * .0008
