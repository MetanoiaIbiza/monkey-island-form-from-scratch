"""The sculpture: every form of the dog as a function that adds itself to a Field. World metres, dog looks along -y, left = +x."""
from kit import *; from kit import _merge
HO = np.array([0, -.37, .635]); HS = 1.05                                # head joint, head scale; head frame: x left, f forward, u up (unscaled)
def H(x, f, u): return (x * HS, HO[1] - f * HS, HO[2] + u * HS)
def Hinv(P): P = np.asarray(P); return P[..., 0] / HS, (HO[1] - P[..., 1]) / HS, (P[..., 2] - HO[2]) / HS
S2 = (1, -1)
def sx(p, s): return (p[0] * s, p[1], p[2])
def hell(F, c, r, k=.02, op=0, M=None, n=2.): ell(F, H(*c), np.array(r) * HS, k * HS, op, M, n)
def htube(F, st, k=.02, op=0, cap=(None, None), n=2., samples=36): tube(F, [(H(*s[0]), s[1] * HS, s[2] * HS, s[3] * HS) + tuple(s[4:]) for s in st], k * HS, op, tuple(c and c * HS for c in cap), (1, 0, 0), n, samples)
def hstroke(F, P, w, d, n=24): stroke(F, [H(*p) for p in P], np.array(w) * HS, np.array(d) * HS, n)

# ---------------------------------------------------------------- body
def groove(F, pts, w, d, s=1, it=8):
    """soft stroke drawn on the surface: the points are first pulled onto it"""
    P = np.array(pts, float); P[:, 0] *= s; stroke(F, project(F, P, it, .006), w, d)
def torso(F):
    tube(F, [((0, .335, .480), .050, .040, .045), ((0, .30, .476), .074, .066, .072), ((0, .24, .472), .090, .092, .094), ((0, .17, .464), .092, .104, .113), ((0, .10, .456), .100, .110, .136), ((0, .02, .450), .112, .117, .163), ((0, -.06, .448), .117, .128, .177),
             ((0, -.13, .446), .112, .140, .163), ((0, -.19, .441), .099, .134, .132), ((0, -.245, .434), .078, .102, .092), ((0, -.280, .428), .060, .066, .066)], k=.0, cap=(.018, .030), n=2.15, samples=60)
    tube(F, [((0, -.294, .394), .046, .027, .034), ((0, -.242, .352), .056, .029, .036), ((0, -.175, .330), .059, .034, .036), ((0, -.100, .316), .054, .036, .038)], k=.034, cap=(.025, .03), n=2.4)      # breast between the front legs: broad, full and flat below, it shows to the front when the dog sits
    for s in S2:
        tube(F, [(sx((.030, -.298, .445), s), .034, .022, .030), (sx((.043, -.272, .405), s), .040, .030, .032), (sx((.055, -.232, .368), s), .036, .030, .032), (sx((.063, -.190, .338), s), .028, .026, .028)], k=.040, cap=(.03, .03))      # breast muscle: breast bone -> inside of the upper arm
    tube(F, [((0, -.300, .555), .050, .038, .040), ((0, -.312, .485), .052, .040, .043), ((0, -.278, .420), .046, .030, .036), ((0, -.215, .360), .050, .036, .032)], k=.055, cap=(.03, .03))   # throat runs into the breast bone
def neck(F):
    tube(F, [((0, -.10, .470), .089, .108, .110), ((0, -.19, .522), .088, .098, .108), ((0, -.270, .576), .084, .093, .103), ((0, -.335, .620), .079, .087, .099), ((0, -.395, .650), .069, .070, .088)], k=.05, cap=(.05, .05), n=2.1)
def fore(F, s):
    ell(F, sx((.076, -.165, .465), s), (.041, .072, .118), k=.035, M=ortho((.03 * s, -.12, -.18), (0, -1, 0)))            # blade
    tube(F, [(sx((.082, -.215, .405), s), .040, .043, .064), (sx((.087, -.197, .345), s), .038, .043, .066), (sx((.084, -.180, .285), s), .033, .038, .046)], k=.030)
    tube(F, [(sx((.083, -.181, .285), s), .0325, .037, .043), (sx((.081, -.186, .235), s), .0280, .0325, .0325), (sx((.078, -.194, .175), s), .0236, .0268, .0260), (sx((.0755, -.202, .120), s), .0212, .0236, .0227), (sx((.0745, -.207, .088), s), .0222, .0236, .0232),
             (sx((.074, -.215, .060), s), .0234, .0220, .0224), (sx((.074, -.227, .038), s), .0276, .0208, .0226)], k=.022, samples=44)
    ell(F, sx((.083, -.1495, .277), s), (.0145, .0135, .0200), k=.030); ell(F, sx((.074, -.189, .084), s), (.007, .007, .009), k=.014)
    toes(F, s, *PAWS['fpaw'])
PAWS = dict(fpaw=(.074, -.226, (-.0272, -.0094, .0094, .0272), (-.2755, -.2910, -.2910, -.2755), .0108), hpaw=(.078, .262, (-.0246, -.0086, .0086, .0246), (.2055, .1912, .1912, .2055), .0099))    # middle x, y of the joint, toes: x offsets, y of the tips, half width
def claws(s, paw, m=5):
    """short curved cones: list of (V, T)"""
    cx, y0, off, tip, r = PAWS[paw]; out = []
    for o, t in zip(off, tip):
        C = np.array([(s * (cx + o * 1.03), t + .0060, .0166), (s * (cx + o * 1.04), t - .0004, .0142), (s * (cx + o * 1.05), t - .0036, .0104), (s * (cx + o * 1.05), t - .0046, .0062)]); R = np.array([.0034, .0032, .0025]); V = []; T_ = np.gradient(C, axis=0)
        for i in range(3):
            d = T_[i] / np.linalg.norm(T_[i]); a = np.array([1., 0, 0]); b = np.cross(d, a); V += [C[i] + (a * math.cos(q) * .85 + b * math.sin(q)) * R[i] for q in np.arange(m) * 2 * np.pi / m]
        V.append(C[3]); T = []
        for i in range(2):
            for k in range(m): a, b, c, d = i * m + k, i * m + (k + 1) % m, (i + 1) * m + k, (i + 1) * m + (k + 1) % m; T += [(a, b, c), (b, d, c)]
        T += [(2 * m + k, 2 * m + (k + 1) % m, 3 * m) for k in range(m)]; V = np.array(V); T = np.array(T); q = V[T]; vol = (np.cross(q[:, 0] - V.mean(0), q[:, 1] - V.mean(0)) * (q[:, 2] - V.mean(0))).sum(); out.append((V, T if vol > 0 else T[:, ::-1]))
    return out
def sub(F, lo, hi):
    """empty field on a part of the grid of F"""
    a, b = F.box(lo, hi, 0); J = Field.__new__(Field); J.f = np.full(np.maximum(b - a, 0), .2, F4); J.lo = F.lo + a * F.h; J.h = F.h; J.hi = J.lo + (np.array(J.f.shape) - 1) * F.h; return J, a, b
def toes(F, s, cx, y0, off, tip, r):
    q = np.array([[s * cx - .048, min(tip) - .012, -.012], [s * cx + .048, y0 + .022, .062]]); J, a, b = sub(F, q[0], q[1])
    if not (b > a).all(): return
    for o, t in zip(off, tip):                                                                               # single toes: knuckle high, then down to the claw
        X = lambda q: s * (cx + q)
        tube(J, [((X(o * .60), y0 - .010, .0330), r * 1.02, r * 1.2, r * 1.2), ((X(o * .88), t + .0310, .0262), r * .98, r * 1.24, r * 1.16), ((X(o), t + .0180, .0190), r * 1.02, r * 1.22, r * 1.14), ((X(o * 1.03), t + .0090, .0128), r * .95, r * 1.02, r * 1.00)], k=.0022, samples=24, cap=(.008, .0092))
        ell(J, (X(o * 1.02), t + .0165, .0085), (r * .90, .0120, .0085), k=.004)
    _merge(F.f, a, b, J.f, .0085, 0)
    ell(F, (s * cx, y0 - .010, .0150), (.0232 * r / .0096, .0250, .0150), k=.012)
    ell(F, (s * cx, y0 - .0120, .0275), (.0255 * r / .0096, .0290, .0165), k=.009)                              # the back of the paw is one smooth dome
def pads(P, s, paw):
    """distance (metres, seen from below) to the outline of the soles' pads, < 0 = on a pad"""
    cx, y0, off, tip, r = PAWS[paw]; x = P[:, 0] * s - cx; y = P[:, 1]; d = np.full(len(P), 9.); e = lambda a, b, ra, rb: (np.sqrt(((x - a) / ra) ** 2 + ((y - b) / rb) ** 2 + 1e-9) - 1) * min(ra, rb)
    for o, t in zip(off, tip): d = np.minimum(d, e(o * 1.02, t + .0170, r * .74, .0098))
    y1 = np.mean(tip) + .046; return np.minimum(d, np.minimum(e(0, y1, .0120, .0110), np.minimum(e(-.0095, y1 + .007, .0095, .0095), e(.0095, y1 + .007, .0095, .0095))))
def hind(F, s):
    tube(F, [(sx((.064, .255, .485), s), .052, .080, .082), (sx((.079, .234, .420), s), .054, .083, .093), (sx((.088, .214, .360), s), .0475, .067, .086), (sx((.090, .205, .312), s), .0385, .048, .068), (sx((.088, .214, .268), s), .0315, .034, .049),
             (sx((.084, .240, .220), s), .0258, .0245, .0355), (sx((.081, .269, .176), s), .0208, .0205, .0265), (sx((.080, .286, .146), s), .0188, .0200, .0225), (sx((.0795, .283, .110), s), .0182, .0185, .0190), (sx((.0785, .274, .066), s), .0195, .0182, .0195), (sx((.078, .264, .038), s), .0232, .0188, .0210)], k=.035, cap=(None, .02), samples=60)
    ell(F, sx((.089, .168, .318), s), (.022, .018, .024), k=.030)                                                            # knee cap
    ell(F, sx((.080, .303, .156), s), (.0095, .011, .018), k=.020)                                                            # heel
    toes(F, s, *PAWS['hpaw'])
def tail(F):
    ell(F, (0, .296, .490), (.058, .052, .046), k=.05)
    tube(F, [((0, .285, .512), .036, .032, .034), ((0, .33, .505), .0270, .026, .027), ((0, .43, .478), .0190, .019, .019), ((0, .53, .440), .0135, .0135, .0135), ((0, .605, .380), .0080, .0080, .0080)], k=.025, cap=(.02, .012), samples=40)

# ---------------------------------------------------------------- head
ER = .0130                                                               # eyeball radius (unscaled)
def eye(s):
    """centre, frame (columns: outer corner, up, opening axis), gaze -> world"""
    az, el, sl = np.radians(31), np.radians(7), np.radians(6.5)
    f = lambda a, e: np.array([s * math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
    ez = f(az, el); ex = np.cross(ez, (0, 0, 1)) * -s; ex /= np.linalg.norm(ex); ey = np.cross(ez, ex) * s; ey *= np.sign(ey[2]); X = ex * math.cos(sl) + ey * math.sin(sl); Y = ey * math.cos(sl) - ex * math.sin(sl)
    return np.array(H(s * .0405, .1440, .0465)), np.stack([X, Y, ez], 1), f(np.radians(16), np.radians(2))
A0 = 53.
def almond(a, up=21., lo=25., a0=A0):
    """lid lines in degrees over the angle a (inner corner -a0 ... outer corner +a0)"""
    a = np.where(np.asarray(a) < 0, np.asarray(a) * 1.12, a); t = np.clip(np.abs(a) / a0, 0, 1); q = np.clip(a / a0, -1, 1); return up * (1 - t ** 2.4) * (1 - .16 * q), -lo * (1 - t ** 2.2) * (1 + .10 * q)
def eye_angles(P, s):
    c, M, _ = eye(s); q = (P - c) @ M; r = np.linalg.norm(q, axis=-1) + 1e-9; return np.degrees(np.arctan2(q[..., 0], q[..., 2])), np.degrees(np.arcsin(np.clip(q[..., 1] / r, -1, 1))), r
def almond_sd(a, b, a0=A0):
    """signed angular distance (degrees, < 0 inside the opening), measured to a sampled outline"""
    t = np.linspace(-a0 / 1.12, a0, 60); u, l = almond(t); O = np.concatenate([np.stack([t, u], 1), np.stack([t, l], 1)[::-1]]); from scipy.spatial import cKDTree; dense = np.concatenate([O[i] + (O[(i + 1) % len(O)] - O[i]) * np.linspace(0, 1, 8, endpoint=False)[:, None] for i in range(len(O))])
    d = cKDTree(dense).query(np.stack([np.ravel(a), np.ravel(b)], 1))[0].reshape(np.shape(a)); u, l = almond(np.asarray(a)); ins = (a < a0) & (a > -a0 / 1.12) & (b < u) & (b > l); return np.where(ins, -d, d)

LIP = [(0, .2455, -.0330), (.0110, .2435, -.0350), (.0230, .2350, -.0405), (.0330, .2180, -.0475), (.0395, .1960, -.0515), (.0415, .1720, -.0490), (.0410, .1520, -.0435), (.0415, .1360, -.0390)]   # edge of the upper lip, front -> corner
MOUTH = {}                                                                # filled on fine grids: C = line where the upper lip meets the lower jaw (his right corner -> front -> left corner), D = field, < 0 on the lower jaw
JAW = [((0, .130, -.0335), .0350, .014, .0205), ((0, .170, -.0380), .0320, .0122, .0172), ((0, .198, -.0405), .0275, .0106, .0132), ((0, .2175, -.0416), .0200, .0080, .0100)]
def twin(F, f): J = Field.__new__(Field); J.lo, J.h, J.hi, J.f = F.lo, F.h, F.hi, f; return J
def lower_jaw(F):
    fine = F.h < .0016; MOUTH.clear()
    if fine: U = twin(F, F.f.copy()); J = twin(F, np.full(F.f.shape, .2, F4)); htube(J, JAW, k=0, cap=(.02, .0130), n=2.1)
    htube(F, JAW, k=.0035, cap=(.02, .0130), n=2.1)
    if fine:
        L = catmull(LIP, 81)[0]; L = np.concatenate([L[::-1] * [-1, 1, 1], L[1:]]); P = np.array([H(*q) for q in L]); G = lambda K, P: np.stack([sample(K, P + np.eye(3)[i] * .0012) - sample(K, P - np.eye(3)[i] * .0012) for i in range(3)], 1) / .0024
        for it in range(40):
            a, b, ga, gb = sample(U, P), sample(J, P), G(U, P), G(J, P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); M = np.stack([ga, gb, T], 1); dP = np.linalg.solve(M + 1e-5 * np.eye(3), -np.stack([a, b, 0 * a], 1)[..., None])[..., 0]; dP *= np.minimum(1, .0015 / (np.linalg.norm(dP, axis=1, keepdims=True) + 1e-9)); P = P + .7 * dP
            if it < 30: P[1:-1] = .5 * P[1:-1] + .25 * (P[:-2] + P[2:]); P = .5 * (P + P[::-1] * [-1, 1, 1])
        MOUTH.update(C=P, err=np.abs(np.stack([sample(U, P), sample(J, P)])).max()); lo, hi = np.minimum(H(-.060, .262, -.080), H(.060, .118, .005)), np.maximum(H(-.060, .262, -.080), H(.060, .118, .005)); a, b = F.box(lo, hi, 0); sl = tuple(slice(a[i], b[i]) for i in range(3)); D = twin(F, (J.f - U.f)[sl]); D.lo = F.lo + a * F.h; MOUTH['D'] = D
def head(F, lids=True):
    hell(F, (0, .076, .0475), (.0745, .092, .0645), k=.040, n=2.3)                                      # cranium
    hell(F, (0, .078, .0850), (.0500, .0620, .0335), k=.030)                                              # dome between the ears
    hell(F, (0, .113, .0485), (.0490, .0605, .0565), k=.02, n=2.05)                                        # forehead
    htube(F, [((0, .140, .010), .0350, .036, .046), ((0, .178, .004), .0360, .036, .046), ((0, .210, -.004), .0340, .031, .038), ((0, .2265, -.010), .0290, .0245, .028)], k=.026, cap=(.03, .009), n=2.4)   # muzzle block
    htube(F, [((0, .150, .030), .0185, .022, .03), ((0, .190, .018), .0195, .0205, .03), ((0, .2270, .0004), .0190, .0165, .02)], k=.014, cap=(.02, .007), n=2.5)      # bridge of the nose
    for s in S2:
        hell(F, (s * .0350, .0610, -.002), (.0315, .0520, .0465), k=.026)                                   # cheek muscle
        htube(F, [((s * .0465, .124, .018), .008, .009, .010), ((s * .0570, .100, .027), .009, .012, .011), ((s * .0625, .060, .038), .009, .013, .012)], k=.020)    # cheek arch
        hell(F, (s * .054, .040, .090), (.020, .032, .018), k=.022)                                     # muscle at the base of the ear
    htube(F, [((0, .060, -.022), .040, .02, .030), ((0, .110, -.030), .0345, .018, .0265), ((0, .145, -.034), .0290, .016, .0215)], k=.018, cap=(.03, .02))            # rear of the jaw, floor of the mouth
    hell(F, (0, .0560, -.0480), (.0400, .0480, .0270), k=.030)                                             # loose skin of the throat
    for s in S2:                                                                                        # flews: soft bags hanging over the lower jaw
        htube(F, [((s * .0200, .138, -.008), .0225, .024, .0305), ((s * .0212, .172, -.0145), .0208, .025, .0345), ((s * .0208, .205, -.0185), .0202, .024, .0318), ((s * .0165, .2290, -.0200), .0180, .018, .0226)], k=.013, cap=(.02, .0125), n=2.25)
    lower_jaw(F)
    for s in S2:
        P = [Hp(q) for q in MOUTH['C'][::8]] if MOUTH else [Hp(q) for q in project(F, np.array([H(x * s, f, u) for x, f, u in LIP]), 8)]
        if MOUTH and s < 0: continue
        n = len(P); t = np.abs(np.linspace(-1, 1, n)) if MOUTH else np.linspace(0, 1, n)                 # 0 = middle of the lip, 1 = corner
        hstroke(F, P, np.interp(t, [0, .3, .6, 1], [.0021, .0024, .0028, .0034]), np.interp(t, [0, .15, .35, .8, 1], [.0014, .0022, .0032, .0034, .0020]), n=4 * n)      # line of the mouth
    for s in S2:
        P = [Hp(q) for q in project(F, np.array([H(x * s, f, u) for x, f, u in LIP]), 8)]
        hstroke(F, [Hp(q) for q in project(F, np.array([H(x, f, u + .0085) for x, f, u in P[2:7]]), 6)], .0070, -.0010)                     # lip roll above it
        hstroke(F, [Hp(q) for q in project(F, np.array([H(s * .045, .1340, -.0385), H(s * .047, .1230, -.0310), H(s * .050, .1160, -.0180)]), 8)], [.006, .008, .010], [.0020, .0020, .0004])     # fold behind the corner of the mouth
    for s in S2:                                                                                        # flat bed for the eye: the face behind the stop is hollowed, brow and cheek bone stay
        c, M, g = eye(s); az, el = np.radians(41), np.radians(10); n = np.array([s * math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)]); a = np.cross(n, (0, 0, 1)) * -s; a /= np.linalg.norm(a); up = np.cross(n, a); up *= np.sign(up[2])
        if s == 1: blur(F, .0020)                                                                      # calm the joins of the big forms before the details
        patch(F, c + M[:, 2] * ER * .62 * HS, np.stack([a, up, n], 1), .075, np.array([.0085, .006, .005, .004]) * HS, np.array([.0340, .0380, .0400, .0360]) * HS)
        hell(F, (s * .0350, .1370, .0690), (.0200, .0120, .0095), k=.010)                                # brow
    if lids:
        for s in S2:
            c, M, g = eye(s)
            ell(F, c + M[:, 1] * .0008 * HS, np.array([ER + .0026, ER + .0024, ER + .0020]) * HS, k=.0090 * HS, M=M)                   # lids over the eyeball
            hstroke(F, [Hp(c + M @ (np.array(q) * HS)) for q in ((-.0140, .0075, .0085), (-.007, .0130, .0095), (.004, .0140, .0090), (.0135, .0095, .0060))], .0024, .0009)     # fold of the upper lid
            hstroke(F, [Hp(q) for q in project(F, np.array([c + M @ (np.array(q) * HS) for q in ((-.0095, -.0020, .0120), (-.0135, -.0045, .0120), (-.0185, -.0085, .0120))]), 6)], [.0024, .0030, .0038], [.0013, .0008, .0001])   # tear groove
            lo, hi = c - .024, c + .024; a, b = F.box(lo, hi, 0); sl = tuple(slice(a[i], b[i]) for i in range(3)); P = np.stack(np.meshgrid(*[F.ax(i)[sl[i]] for i in range(3)], indexing='ij'), -1)
            if P.size:
                q, w, r = eye_angles(P, s); e = np.radians(almond_sd(q, w)) * r; op = np.maximum(e, (ER * .72) * HS - r); f = F.f[sl]; k = .0014; h = np.maximum(k - np.abs(f + op), 0) / k; F.f[sl] = (np.maximum(f, -op) + h * h * k * .25).astype(F4)
    hstroke(F, [(0, .1780, .0580), (0, .1600, .0850), (0, .1300, .1080), (0, .1000, .1160)], [.010, .012, .013, .014], [.0008, .0016, .0014, .0003])   # furrow of the forehead
    hstroke(F, [(0, .2500, -.0080), (0, .2490, -.0180), (0, .2465, -.0270), (0, .2440, -.0330)], [.0030, .0030, .0032, .0034], [.0020, .0022, .0022, .0012])              # groove from the nose to the lip
    hell(F, (0, .2440, .0020), (.0150, .0140, .0100), k=.003, op=1)                                     # seat of the nose leather
def Hp(p): return tuple(float(v) for v in Hinv(np.asarray(p)))

NOSE_LO, NOSE_HI = H(-.03, .27, -.030), H(.03, .20, .030)
def nose(F, carve=True):
    """leather of the nose; carve=False: without the nostrils (to know how deep a point lies in them)"""
    hell(F, (0, .2335, .0040), (.0208, .0207, .0142), k=0, n=2.7)
    for s in S2: hell(F, (s * .0122, .2345, .0022), (.0116, .0186, .0112), k=.006)
    hell(F, (0, .2415, -.0050), (.0105, .0080, .0085), k=.008)                                        # philtrum
    for s in S2 if carve else ():
        htube(F, [((s * .0127, .2579, .0022), .0056, .0047, .0049), ((s * .0113, .2540, .0021), .0050, .0044, .0045), ((s * .0088, .2469, .0020), .0035, .0032, .0032), ((s * .0066, .2404, .0020), .0021, .0019, .0019)], k=.0026, op=1, cap=(.01, .002))    # nostril, a cone towards the middle of the nose (then the texture has no overlaps)
        htube(F, [((s * .0126, .2548, .0000), .0024, .0026, .0026), ((s * .0190, .2502, -.0030), .0018, .0021, .0021), ((s * .0243, .2410, -.0038), .0012, .0014, .0014)], k=.0028, op=1)   # slit of the nostril
    hstroke(F, [(0, .2600, .0060), (0, .2565, -.0020), (0, .2520, -.0090), (0, .2480, -.0150)], [.0012, .0012, .0012, .0012], [.0002, .0013, .0016, .0012])

EL = dict(B=[(.0455, .0705, .0945), (.0500, .0510, .0990), (.0565, .0270, .0955), (.0645, .0040, .0840)],         # base on the skull, front -> back
          C=[(.0560, .0725, .1068), (.0668, .0520, .1100), (.0778, .0240, .1070), (.0846, .0042, .0992)],      # crest of the fold
          E1=[(.0560, .0725, .1068), (.0660, .0735, .0940), (.0752, .0745, .0785), (.0833, .0748, .0620), (.0885, .0735, .0470), (.0908, .0700, .0368), (.0912, .0628, .0298)],     # front edge (upright in the side view) -> tip
          E2=[(.0846, .0042, .0992), (.0925, .0000, .0905), (.0985, .0028, .0805), (.1018, .0108, .0695), (.1024, .0205, .0580), (.1008, .0315, .0462), (.0987, .0430, .0358), (.0966, .0538, .0294)])     # back edge: round corner, then diagonally -> tip
def ear_grid(ns=30, nt=46, base=False):
    """grid of the ear leather: rows front -> back, columns root -> crest -> tip"""
    s = np.linspace(0, 1, ns); B = catmull(EL['B'], ns)[0]; C = catmull(EL['C'], ns)[0]; G = np.zeros((ns, nt, 3)); R = np.zeros((ns, nt))
    n1 = int(nt * .26); e1 = catmull(EL['E1'], 120)[0]; e2 = catmull(EL['E2'], 120)[0]
    for j in range(nt):
        if j <= n1:
            v = j / n1; bow = np.sin(v * np.pi) * .5; P = B * (1 - v) + C * v; P = P + np.array([-.006, .0, .010])[None] * bow; r = .0034
        else:
            v = (j - n1) / (nt - 1 - n1); q = v ** .92 * 119; i = min(int(q), 118); w = q - i; a = e1[i] * (1 - w) + e1[i + 1] * w; b = e2[i] * (1 - w) + e2[i + 1] * w; base_ = a[None] * (1 - s[:, None]) + b[None] * s[:, None]
            crown = (C - (C[0] * (1 - s[:, None]) + C[-1] * s[:, None])) * (1 - v) ** 1.4; P = base_ + crown + np.array([.0070, .0012, .001])[None] * (np.sin(s * np.pi)[:, None] * np.sin(min(1, v * 1.4 + .15) * np.pi / 1.4) * .9 * (1 - .85 * float(sstep(.60, 1., v)))) + np.array([0, 0, -.0034])[None] * np.sin(s * np.pi)[:, None] * float(sstep(.76, 1., v)); r = (.0033 - .0006 * v) * (1 - .10 * float(sstep(.85, 1., v)))
        G[:, j] = P; R[:, j] = r
    R *= (.78 + .22 * np.sin(np.pi * np.clip(s, .02, .98)) ** .6)[:, None]
    return (G[:, :n1 + 3], R[:, :n1 + 3]) if base else (G, R)
def ears(F):
    for s in S2: hell(F, (s * .0545, .0640, .0990), (.0065, .0100, .0065), k=.016)                      # closes the pocket at the front of the root
    for full, k in ((True, .007), (False, .0012)):
        G, R = ear_grid(base=full)
        for s in S2: W = np.stack(H(G[..., 0] * s, G[..., 1], G[..., 2]), -1); sheet(F, W, R * HS, k=k)

def soften(F, c, r0, r1, sg, hole=None):
    """calms the surface round a point: full strength up to r0, none beyond r1; hole = (inner radius left alone, radius from which it acts)"""
    from scipy.ndimage import gaussian_filter
    c = np.array(c, float); a, b = F.box(c - r1, c + r1, 3.5 * sg); sl = tuple(slice(a[i], b[i]) for i in range(3))
    if not (b - a > 4).all(): return
    P = np.stack(np.meshgrid(*[F.ax(i)[sl[i]] for i in range(3)], indexing='ij'), -1); d = np.linalg.norm(P - c, axis=-1); w = sstep(r1, r0, d) * (1 if hole is None else sstep(hole[0], hole[1], d)); g = gaussian_filter(F.f[sl], sg / F.h); F.f[sl] = (F.f[sl] * (1 - w) + g * w).astype(F4)
def muscles(F):
    """soft lines between the big muscles"""
    for s in S2:
        groove(F, [(.09, -.135, .560), (.10, -.170, .505), (.12, -.212, .440), (.12, -.243, .395)], [.013, .014, .014, .012], [.0006, .0032, .0036, .0010], s)                       # front edge of the shoulder
        groove(F, [(.12, -.105, .520), (.13, -.098, .440), (.13, -.108, .360), (.12, -.130, .305)], [.014, .016, .016, .012], [.0006, .0036, .0044, .0016], s)                       # back edge of shoulder and upper arm
        groove(F, [(.12, -.150, .500), (.13, -.172, .430), (.13, -.186, .370)], [.012, .012, .010], [.0004, .0022, .0006], s)                                                          # along the shoulder blade
        groove(F, [(.12, -.150, .385), (.13, -.165, .335), (.12, -.172, .295)], [.012, .013, .010], [.0004, .0022, .0006], s)                                                          # triceps
        groove(F, [(.10, .155, .520), (.12, .150, .440), (.12, .148, .370), (.11, .150, .330)], [.018, .020, .018, .012], [.0006, .0038, .0046, .0010], s)                             # flank in front of the thigh
        groove(F, [(.12, .250, .450), (.13, .248, .385), (.13, .238, .320), (.12, .250, .260)], [.012, .013, .012, .010], [.0004, .0024, .0026, .0008], s)                             # thigh, back
        groove(F, [(.11, .235, .275), (.11, .262, .225), (.10, .285, .180)], [.007, .007, .005], [.0004, .0026, .0010], s)                                                             # in front of the heel cord
        groove(F, [(.12, -.05, .335), (.13, .03, .345), (.12, .10, .375)], [.020, .024, .020], [.0004, .0024, .0004], s)                                                               # end of the rib cage
    groove(F, [(0, -.36, .470), (0, -.335, .415), (0, -.285, .355), (0, -.21, .300)], [.012, .012, .012, .012], [.0004, .0026, .0026, .0006])                                       # middle of the breast
    groove(F, [(0, .02, .62), (0, .12, .62), (0, .22, .62)], [.016, .018, .016], [.0004, .0024, .0004])                                                                            # back bone
def build(F, what='all'):
    torso(F); neck(F)
    if what in ('all', 'body'): [(fore(F, s), hind(F, s)) for s in S2]; tail(F); muscles(F)
    if what in ('all', 'head'):
        head(F); ears(F)
        for s in S2:                                                                                    # soft transition from the front of the ear to the skull, calm skin round the lids
            soften(F, H(s * .0555, .0700, .1040), .011, .022, .0034); c = eye(s)[0]; soften(F, c, .026, .036, .0022, (.0170, .0205))
    return F
def grid_all(h=.004): return Field((-.18, -.68, -.012), (.18, .640, .80), h)
def grid_head(h=.002): return Field((-.128, -.655, .515), (.128, -.300, .80), h)
def grid_nose(h=.0007): lo = np.minimum(NOSE_LO, NOSE_HI); hi = np.maximum(NOSE_LO, NOSE_HI); return Field(lo, hi, h)
PAWBOX = dict(fpaw=((.018, -.335, -.012), (.130, -.170, .080)), hpaw=((.022, .150, -.012), (.134, .325, .080)))
def paw(n, h=.0011):
    """fine grid of the left paw (the right one is its mirror image)"""
    F = Field(*PAWBOX[n], h); (fore if n == 'fpaw' else hind)(F, 1); return F
def toe_lines(F, paw):
    """valleys between neighbouring toes of the left paw: ground at the front -> over the edge -> back of the paw"""
    cx, y0, off, tip, r = PAWS[paw]; out = []
    for i in range(3):
        xs = np.linspace(cx + off[i] * 1.02, cx + off[i + 1] * 1.02, 41); w = np.linspace(-1, 1, 41); pen = .0006 * w ** 2; L = []; yf = max(tip[i], tip[i + 1])
        for z in np.linspace(.0040, .0130, 7):                                                              # seen from the front
            y = np.arange(min(tip) - .004, yf + .030, .0006); G = np.stack(np.meshgrid(xs, y, [z], indexing='ij'), -1).reshape(-1, 3); d = sample(F, G).reshape(41, len(y)); h = np.where((d < 0).any(1), y[np.argmax(d < 0, 1)], -9); k = np.argmax(h - pen); L.append((xs[k], h[k], z))
        y1 = L[-1][1]
        for y in np.arange(y1 + .003, np.mean(tip) + .034, .003):                                              # seen from above
            z = np.arange(.055, .002, -.0006); G = np.stack(np.meshgrid(xs, [y], z, indexing='ij'), -1).reshape(-1, 3); d = sample(F, G).reshape(41, len(z)); h = np.where((d < 0).any(1), z[np.argmax(d < 0, 1)], 9); k = np.argmin(h + pen); L.append((xs[k], y, h[k]))
        L = np.array(L)
        for _ in range(3): L[1:-1] = .5 * L[1:-1] + .25 * (L[:-2] + L[2:])
        out.append(project(F, catmull(L, 60)[0], 6, .0012))
    return out
def ball(c, r, n=40):
    u = np.linspace(0, np.pi, n); w = np.linspace(0, 2 * np.pi, 2 * n + 1); U, W = np.meshgrid(u, w, indexing='ij'); N = np.stack([np.sin(U) * np.cos(W), np.sin(U) * np.sin(W), np.cos(U)], -1); i = np.arange(U.size).reshape(U.shape); T = np.concatenate([np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:]], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 3)]); return c + N.reshape(-1, 3) * r, T, N.reshape(-1, 3)
