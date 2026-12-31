"""The donkey of the orchard as a distance field: a small grey donkey of the islands, 1.10 m at the withers. Faces +z, hooves at y 0, metres."""
import os, sys
HERE_D = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE_D + '/..', HERE_D + '/../creatures']
from kit import *
HS = 1.13                                                # size of the head
HD = frame((0, 1.285, .705), (0, -.69, .724))            # head: origin in the skull, z along the muzzle, y up
hw = lambda p: np.array(HD[0]) + HD[1] @ (np.array(p, float) * HS)
hl = lambda P: ((np.asarray(P) - HD[0]) @ HD[1]) / HS
def inh(prim): f, lo, hi = prim; return inframe((lambda x, y, z: f(x / HS, y / HS, z / HS) * HS, lo * HS, hi * HS), HD)
EYE = (.0745, .0240, .0880); ER = .0205                   # eyeball in head space
LIP = lambda z: np.interp(z, [.26, .30, .34, .38, .41], [-.0520, -.0610, -.0655, -.0665, -.0650])      # line of the mouth
KNEE = (.112, .372, .288); FET = (.110, .128, .288); HOCK = (.112, .438, -.545); HFET = (.112, .132, -.500)
def build(h=.010):
    f = Field((-.34, -.02, -.86), (.34, 1.52, 1.18), h)
    # trunk: deep chest, straight back, round grass belly, croup a little higher than the back
    f.add(loft([(0, .815, .500, .070, .110, .130), (0, .812, .440, .122, .175, .190), (0, .815, .330, .150, .245, .245), (0, .812, .200, .172, .272, .268), (0, .800, .060, .196, .258, .272), (0, .792, -.090, .214, .252, .278), (0, .805, -.240, .212, .262, .262), (0, .845, -.375, .186, .245, .235), (0, .880, -.490, .146, .205, .215), (0, .900, -.575, .092, .150, .175)], 44), .02)
    f.f = gaussian_filter(f.f, .014 / h)
    f.add(rcone((0, 1.066, .315), (0, 1.050, .150), .030, .030, (1.1, 1, 1)), .07); f.add(rcone((0, 1.030, .10), (0, 1.052, -.36), .026, .034, (1.2, 1, 1)), .06)      # withers and spine
    for s in (-1, 1):
        M = lambda p: mirx(p, s)
        f.add(inframe(ell((0, 0, 0), (.046, .190, .085)), frame(M((.118, .900, .285)), (0, .40, 1))), .07)            # shoulder blade
        f.add(rcone(M((.098, 1.005, .235)), M((.138, .800, .372)), .020, .030), .06)                                # its ridge
        f.add(ell(M((.132, .742, .352)), (.050, .078, .066)), .05)                                                 # point of the shoulder
        f.add(inframe(ell((0, 0, 0), (.050, .128, .080)), frame(M((.140, .705, .245)), (0, -.45, 1))), .05)           # triceps
        f.add(ell(M((.060, .770, .468)), (.055, .100, .052)), .05)                                                 # breast muscle
        f.add(inframe(ell((0, 0, 0), (.070, .205, .150)), frame(M((.112, .830, -.432)), (0, -.20, 1))), .07)          # haunch
        f.add(ell(M((.150, 1.012, -.315)), (.030, .026, .046)), .06)                                               # hip bone
        f.add(ell(M((.070, .905, -.590)), (.046, .080, .040)), .05)                                                # seat bone
        f.add(ell(M((.150, .660, -.300)), (.046, .080, .074)), .05)                                                # stifle
        f.add(ell(M((.225, .930, -.205)), (.036, .080, .050)), .055, 's')                                          # hollow of the flank
    f.add(rcone((0, .860, .520), (0, .700, .500), .016, .020), .035, 's')                                           # furrow of the breast
    # neck: short, deep, straight, carried low
    f.add(loft([(0, .930, .315, .110, .150, .215), (0, .985, .400, .104, .142, .205), (0, 1.070, .485, .088, .126, .175), (0, 1.155, .565, .077, .112, .145), (0, 1.225, .630, .072, .098, .122), (0, 1.275, .675, .070, .084, .106)], 26), .055)
    f.add(rcone((0, 1.090, .325), (0, 1.318, .578), .030, .026, (1., 1, 1)), .045)                                  # crest that carries the mane
    for s in (-1, 1): f.add(rcone(mirx((.056, 1.170, .655), s), mirx((.076, .930, .490), s), .020, .030), .045); f.add(rcone(mirx((.090, 1.12, .535), s), mirx((.108, .985, .430), s), .012, .012), .05, 's')
    # legs: slim, dry, with clear joints and sinews
    for s in (-1, 1):
        M = lambda p: mirx(p, s)
        chain(f, [(M((.128, .650, .248)), .070), (M((.124, .560, .262)), .056), (M((.117, .455, .280)), .0385), (M((.113, .402, .287)), .0335)], (.05, .03, .02)); f.add(ell(M((.142, .565, .285)), (.026, .070, .030)), .03)
        f.add(ell(M((KNEE[0], KNEE[1] + .006, KNEE[2] + .005)), (.0345, .044, .034)), .018); f.add(ell(M((KNEE[0], KNEE[1] - .004, KNEE[2] - .030)), (.016, .026, .013)), .014)
        chain(f, [(M((.111, .335, .287)), .0245), (M((.110, .235, .287)), .0215), (M((.110, .158, .287)), .0225)], .012); chain(f, [(M((.111, .330, .262)), .0110), (M((.110, .160, .262)), .0110)], .010)
        f.add(ell(M(FET), (.0275, .031, .0285)), .018); f.add(ell(M((.110, .118, .262)), (.017, .020, .015)), .012); f.add(rcone(M((.110, .112, .294)), M((.110, .068, .318)), .0225, .0245), .016)
        chain(f, [(M((.108, .690, -.410)), .118), (M((.120, .600, -.420)), .078), (M((.118, .520, -.482)), .047), (M((.114, .470, -.525)), .034)], (.07, .045, .025)); f.add(rcone(M((.112, .640, -.545)), M((.113, .490, -.570)), .034, .014), .035)
        f.add(ell(M(HOCK), (.0315, .046, .036)), .018); f.add(rcone(M((.112, .430, -.575)), M((.112, .492, -.590)), .0190, .0165), .014)
        chain(f, [(M((.112, .392, -.548)), .0265), (M((.112, .270, -.530)), .0230), (M((.112, .165, -.508)), .0235)], .014); chain(f, [(M((.112, .400, -.576)), .0125), (M((.112, .165, -.535)), .0115)], .010)
        f.add(ell(M(HFET), (.0275, .031, .0285)), .018); f.add(ell(M((.112, .120, -.526)), (.017, .020, .015)), .012); f.add(rcone(M((.112, .114, -.494)), M((.112, .068, -.472)), .0225, .0240), .016)
        for z in (.318, -.472):      # small, narrow, upright hooves: a cone cut off below, with a rim where the hair ends
            f.add(rcone(M((.111, .058, z + .001)), M((.111, .016, z + .0165)), .0285, .0350, (.94, 1, 1.10)), .004)
    f.add(rcone((0, 1.030, -.560), (0, .985, -.655), .044, .026), .05); f.add(rcone((0, .985, -.655), (0, .800, -.700), .024, .0165), .03); f.add(rcone((0, .800, -.700), (0, .560, -.700), .0165, .0125), .012)      # tail like a cow's
    # head: long and straight, big jaw, soft square muzzle
    H = lambda p, k=.02, op='u': f.add(inh(p), k, op)
    H(loft([(0, -.006, -.085, .046, .050, .062), (0, .002, -.045, .066, .063, .088), (0, .006, .010, .078, .066, .112), (0, .006, .070, .083, .064, .126), (0, .002, .130, .073, .058, .116), (0, -.004, .190, .058, .049, .090), (0, -.010, .250, .0500, .044, .070), (0, -.015, .300, .0510, .043, .061), (0, -.019, .345, .0560, .045, .058), (0, -.024, .378, .0550, .042, .051), (0, -.030, .400, .0460, .034, .040)], 40), .03)
    H(ell((0, .046, .020), (.050, .024, .070)), .03)                                                               # forehead
    H(rcone((0, .030, .100), (0, .012, .300), .026, .017, (1.25, 1, 1)), .030)                                      # straight bridge of the nose
    for s in (-1, 1):
        M = lambda p: mirx(p, s)
        H(inframe(ell((0, 0, 0), (.026, .066, .062)), frame(M((.056, -.062, .055)), (s * -.10, 0, 1))), .022)          # round jaw
        H(ell(M((.066, -.062, .058)), (.022, .046, .044)), .020)
        H(rcone(M((.074, -.012, .085)), M((.053, -.020, .215)), .0150, .0100), .022)                               # cheek bone
        H(ell(M((.058, .012, .165)), (.020, .024, .040)), .03, 's')                                                # hollow in front of it
        H(inframe(ell((0, 0, 0), (.018, .0110, .036)), frame(M((.0690, .0465, .0830)), (s * -.12, -.24, 1))), .020)    # brow
        H(ell(M((.070, .040, .036)), (.012, .012, .016)), .02, 's')                                               # hollow above the eye
        H(ell(M((EYE[0] - .0035, EYE[1] + .0095, EYE[2] - .001)), (ER * 1.03, ER * .98, ER * 1.26)), .011)               # upper lid
        H(ell(M((EYE[0] - .0030, EYE[1] - .0135, EYE[2] + .000)), (ER * 1.02, ER * 1.00, ER * 1.20)), .010)                # lower lid
        H(ell(M((.034, -.020, .362)), (.024, .027, .036)), .018)                                                  # nose cushion
        H(ell(M((.026, -.042, .384)), (.024, .020, .024)), .012)                                                  # upper lip
        H(inframe(ell((0, 0, 0), (.0105, .0190, .0085)), frame(M((.0440, -.0075, .3830)), (s * .80, .32, .62))), .010, 's')      # nostril, a comma
        H(rcone(M((.0445, .0040, .3500)), M((.0500, -.0100, .3620)), .0055, .0040), .010)                             # its wing
        H(rcone(M((.048, .018, -.052)), M((.054, .050, -.058)), .034, .027), .022)                                 # root of the ear
    H(rcone((0, -.082, .150), (0, -.074, .345), .030, .024, (1.1, .8, 1)), .022); H(ell((0, -.0770, .372), (.0310, .0190, .026)), .010)      # lower jaw, chin
    c = f.cut(HD[0] - .2, HD[0] + np.array((.2, .1, .52), F), 0); x, y, z = f.grid(c); L = [sum(HD[1][i, j] * (q - HD[0][i]) for i, q in enumerate((x, y, z))) / HS for j in range(3)]
    f.f[c] += (.0052 * np.exp(-((L[1] - LIP(L[2])) / .0055) ** 2) * sstep(.262, .290, L[2])).astype(F)                 # crease of the mouth
    f.f = np.minimum(np.maximum(f.f, (-f.grid()[1]).astype(F)), .055); return f

# ---------------------------------------------------------------- separate parts, in body space: ears, mane, tuft of the tail, halter
def ear(s, nu=15, nv=8):
    """rolled at the root like a paper bag, open above, rounded tip. Two skins that meet at the rim. Returns P, N, T, uv (0..1 across, 0..1 along), inside or not"""
    base = hw((s * .050, .046, -.052)); ax = np.array((s * .30, .95, -.10)); ax /= np.linalg.norm(ax); face = np.array((s * .62, -.10, .78)); face -= ax * (face @ ax); face /= np.linalg.norm(face); sd = np.cross(ax, face); L = .285; P = []; uv = []; ins = []
    for k in (0, 1):
        for i in range(nu + 1):
            t = i / nu; arc = .148 * np.interp(t, [0, .12, .30, .50, .70, .86, .95, 1], [.70, .80, .97, 1.0, .82, .50, .24, .02]); roll = np.interp(t, [0, .2, .5, 1], [2.35, 1.75, 1.12, .70]); R = arc / (2 * roll); c = base + ax * L * t + np.array((s * -.050, 0, .040)) * t * t + np.array((s * .02, 0, 0)) * np.sin(t * np.pi)
            for j in range(nv + 1):
                a = (j / nv * 2 - 1); q = a * roll; th = (.0032 * (1 - a * a) ** .5 * (1 - t ** 6)) * (1 if k == 0 else -1); P.append(c + sd * np.sin(q) * (R + th) - face * (np.cos(q) * (R + th) - R * .55)); uv.append((j / nv, t)); ins.append(k)
    P = np.array(P); T = []; m = nv + 1
    for k in (0, 1):
        for i in range(nu):
            for j in range(nv): a = k * (nu + 1) * m + i * m + j; q = [(a, a + 1, a + m), (a + 1, a + m + 1, a + m)]; T += q if k == 0 else [(x, z, y) for x, y, z in q]
    T = np.array(T); g = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); half = len(T) // 2
    if (g[:half] @ -face).sum() < 0: T = T[:, ::-1]
    return P, normals(P, T), T, np.array(uv), np.array(ins)
def ball(s, nu=14, nv=6, half=.60):
    """front part of an eyeball. uv: place on the disc, -1..1, x to the nose, y up"""
    c = hw(mirx(EYE, s)); ax = HD[1] @ np.array((s * .93, .10, .34)); ax /= np.linalg.norm(ax); fw = HD[1][:, 2] - ax * (HD[1][:, 2] @ ax); fw /= np.linalg.norm(fw); up = HD[1][:, 1] - ax * (HD[1][:, 1] @ ax); up -= fw * (up @ fw); up /= np.linalg.norm(up); P = [ax]; uv = [(0, 0)]; T = []
    for i in range(1, nv + 1):
        a = np.pi * half * i / nv
        for j in range(nu): b = 2 * np.pi * j / nu; P.append(ax * np.cos(a) + (fw * np.cos(b) + up * np.sin(b)) * np.sin(a)); uv.append((np.cos(b) * i / nv, np.sin(b) * i / nv))
    for j in range(nu): T.append((0, 1 + j, 1 + (j + 1) % nu))
    for i in range(nv - 1):
        for j in range(nu): a, b = 1 + i * nu + j, 1 + i * nu + (j + 1) % nu; T += [(a, a + nu, b), (b, a + nu, b + nu)]
    N = np.array(P); T = np.array(T); P = N * ER * HS + c; g = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    if (g * N[T[:, 0]]).sum() < 0: T = T[:, ::-1]
    return P, N, T, np.array(uv)
def crest(n): return curve([(0, 1.085, .275), (0, 1.170, .400), (0, 1.262, .505), (0, 1.340, .590), (0, 1.388, .650), (0, 1.392, .700)], n)
def strip(line, up, wide, uv0, uv1, rows=3, bend=None):
    """a band of hair: line n x 3 at the roots, up n x 3 with the length of the hair. uv: 0..1 along the band, 0..1 from root to tip"""
    n = len(line); P = []; uv = []
    for j in range(rows):
        v = j / (rows - 1)
        for i in range(n): P.append(line[i] + up[i] * v + (bend[i] * v * v if bend is not None else 0)); uv.append((uv0 + (uv1 - uv0) * i / (n - 1), v))
    T = [q for j in range(rows - 1) for i in range(n - 1) for a in [j * n + i] for q in ((a, a + 1, a + n), (a + 1, a + n + 1, a + n))]; P = np.array(P); return P, normals(P, np.array(T)), np.array(T), np.array(uv)
def mane(f, n=34):
    """a stiff brush from the withers to between the ears: five long bands of hair that lean apart, and short ones across. (P, N, T, uv), number of strands, how dark"""
    R = np.random.RandomState(4); out = []; line = crest(n); tg = np.gradient(line, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True); u = np.linspace(0, 1, n); size = np.interp(u, [0, .06, .22, .55, .85, 1], [.22, .55, .90, 1, .95, .62])
    for x, L in ((-.020, .062), (-.010, .082), (0, .092), (.010, .082), (.020, .062)):
        root = f.snap(line + np.array((x, -.012, 0)), 6) - np.array((0, .006, 0)); up = np.stack([np.full(n, x * 1.15), tg[:, 2], -tg[:, 1]], 1) * (L * size)[:, None]; out.append((strip(root, up, 0, 0, 1, 3, -tg * (L * size * .16)[:, None]), 128, 1 if abs(x) < .015 else .5))
    for i in np.linspace(1, n - 1, 24).astype(int):
        w = .021; root = np.array([f.snap(np.array([line[i] + np.array((x, -.012, 0))]), 6)[0] for x in (-w, 0, w)]) - np.array((0, .006, 0)); L = .082 * size[i] * R.uniform(.92, 1.05); up = np.array([(k * .32, tg[i][2], -tg[i][1]) for k in (-1, 0, 1)]) * L * np.array([.78, 1, .78])[:, None]; out.append((strip(root, up, 0, .1, .9, 2), 10, .9))
    return out
def tuft(f, n=11):
    """the brush at the end of the tail"""
    R = np.random.RandomState(9); out = []
    for i in range(n):
        a = i / n * np.pi * 2 + R.uniform(-.2, .2); y = .735 - .125 * (i % 3) / 2; c = np.array((np.cos(a), 0, np.sin(a))); sd = np.array((-np.sin(a), 0, np.cos(a))); L = .26 * R.uniform(.88, 1.1); m = 4; wv = .020
        root = np.array([np.array((0, y, -.700)) + c * .010 + sd * k * wv for k in (-1, 0, 1)]); up = np.array([(c * .16 + sd * k * .02 + np.array((0, -1, 0))) * L for k in (-1, 0, 1)]); out.append((strip(root, up, 0, 0, 1, m, np.tile(-c * L * .13, (3, 1))), 13, .8))
    return out
def ring_on(f, at, n=30, lift=.0045, part=(0, 2 * np.pi)):
    """a line on the skin: at(q) gives a point inside the head and a direction out of it, both in head space"""
    out = []
    for q in np.linspace(*part, n):
        o, d = at(q); o = hw(o); d = HD[1] @ np.array(d, float); d /= np.linalg.norm(d); t = np.linspace(0, .19, 160); v = f.at(o + d * t[:, None]); i = int(np.argmax(v > 0)); out.append(o + d * (t[i] + lift))
    return np.array(out)
def halter(f, r=.0062):
    """ropes: round the nose, up both cheeks, behind the ears, under the throat"""
    ring = lambda z, tilt: lambda q: ((0, -.018, z), (np.sin(q), np.cos(q), tilt * np.cos(q))); nose = ring_on(f, ring(.205, .22), 34); out = [nose]
    for s in (-1, 1): out.append(ring_on(f, lambda q: ((0, -.018 + .022 * q, .205 - .248 * q), (s, .16 * (q - .2) - .22 * (1 - q), .0)), 16, part=(0, 1)))
    e = 1.42; a = lambda q: ((0, -.004, -.043), (np.sin(q), np.cos(q), -.42 * max(0, np.cos(q)))); out.append(ring_on(f, a, 24, part=(-e, e))); return [(p, r) for p in out]

def round_body(f, c, u, n=30, lift=.0, part=(0, 2 * np.pi)):
    """a line round the body through c, in the plane of the x axis and u"""
    c = np.array(c, float); u = np.array(u, float) / np.linalg.norm(u); out = []
    for q in np.linspace(*part, n): d = np.array((1, 0, 0)) * np.sin(q) + u * np.cos(q); t = np.linspace(0, .75, 420); out.append(c + d * (t[int(np.argmax(f.at(c + d * t[:, None]) > 0))] + lift))
    return np.array(out)
def harness(f):
    """collar of plaited grass, two bent sticks on it, a rope along each flank to the beam, a strap over the back. (path, radius, colour)"""
    u = (0, .86, -.51); c = (0, .905, .392); ring = round_body(f, c, u, 40, .026); out = [(ring, .034, '#a88a55')]
    for s in (-1, 1):
        side = round_body(f, c, u, 14, .058, part=(s * .30, s * 2.45)); side[0] += np.array((s * .012, .055, -.035)); out.append((side, .0115, '#7d5c3b')); M = lambda p: np.array(mirx(p, s))
        way = [M((.176, .840, .400))] + [f.snap(M((.21, .835 - .022 * k, .27 - .15 * k))[None], 8)[0] + M((.016 + .004 * k, 0, 0)) for k in range(5)] + [M((.262, .742, -.47)), M((.258, .735, -.62)), M((.244, .728, -.82)), M((.240, .725, -1.02))]; out.append((curve(way, 26), .0085, '#a8946a'))
    out.append((round_body(f, (0, .80, .020), (0, 1, 0), 22, .010, part=(-1.52, 1.52)), .0130, '#6a4830')); return out

# ---------------------------------------------------------------- coat
BASE, WARM, DARK, BLACK, WHITE, CREAM = (lin(c) for c in ('#8e877e', '#84766a', '#4a423c', '#221d1b', '#e9e4d9', '#cfc4b2'))
def parts(P):
    x, y, z = P.T; L = hl(P); head = sstep(-.115, -.050, L[:, 2] - .35 * np.maximum(0, -L[:, 1] - .05)) * sstep(.98, 1.05, y) * sstep(.52, .58, z); leg = sstep(.60, .50, y) * (np.abs(x) > .05); tail = sstep(-.640, -.670, z) * sstep(1.02, .97, y); return head, leg * (1 - tail), tail, L
def flow(P, N):
    """direction the hair lies in"""
    x, y, z = P.T; head, leg, tail, L = parts(P); one = np.ones_like(x); D = np.stack([0 * x, -.35 - .75 * sstep(.95, .62, y), -one], 1)
    neck = (sstep(.26, .40, z) * sstep(.84, .98, y))[:, None]; D = D * (1 - neck) + np.array((0, -.95, -.55)) * neck; breast = (sstep(.40, .47, z) * sstep(.95, .86, y))[:, None]; D = D * (1 - breast) + np.array((0, -1, 0)) * breast
    D = D * (1 - leg[:, None]) + np.array((0, -1, -.05)) * leg[:, None]; D = D * (1 - tail[:, None]) + np.array((0, -1, 0)) * tail[:, None]; hd = -HD[1][:, 2] * 1. + HD[1][:, 1] * -.12; D = D * (1 - head[:, None]) + hd * head[:, None]
    D = D - N * (D * N).sum(1, keepdims=True); return D / (np.linalg.norm(D, axis=1, keepdims=True) + 1e-6)
def coat(P, sharp=True):
    """colour of the hair that grows at P (linear light) and how long it is 0..1. sharp: with the marks that the game draws in its shader"""
    x, y, z = P.T; head, leg, tail, L = parts(P); lx, ly, lz = L.T; ax = np.abs(x); al = np.abs(lx); n = fbm(x * 1.3 + 2, y, z, 6., 3); m = fbm(x + 5, y * .7, z, 22., 2)
    C = BASE * np.ones((len(P), 1)); mix = lambda c, k: C.__imul__(1 - np.clip(k, 0, 1)[:, None]).__iadd__(np.asarray(c) * np.clip(k, 0, 1)[:, None])
    mix(WARM, .55 * sstep(-.2, .6, n) + .35 * sstep(.92, 1.06, y) * (z < .34)); mix(DARK, .16 * sstep(.1, .8, m))
    # belly, inside of the legs, breast between the legs: white, with a soft edge
    under = sstep(.640, .575, y + .02 * n) * sstep(.42, .36, z) * sstep(-.42, -.30, z) * sstep(.175, .145, ax) * (1 - leg); mix(CREAM, under * .9); mix(WHITE, under * sstep(.600, .550, y) * .8)
    inner = leg * sstep(.106, .090, ax + .006 * m) * sstep(.24, .50, y); mix(CREAM, inner * .85); mix(WHITE, sstep(-.545, -.590, z) * sstep(.92, .84, y) * sstep(.62, .70, y) * sstep(.085, .05, ax) * .6)
    # the cross: a line along the back to the tail and a band over the shoulders
    band = np.maximum(sstep(.021, .009, ax + .010 * m) * sstep(.95, .99, y) * (z < .40), sstep(.030, .014, np.abs(z - .262 - .10 * sstep(1.02, .80, y) + .010 * m)) * sstep(.800, .900, y) * (1 - head)); mix(BLACK, band * .88 * sharp)
    mix(DARK, leg * .30 * sstep(.52, .30, y)); st = .5 + .5 * np.cos((y - .30 + .012 * m) * 150); mix(DARK, sstep(.62, .85, st) * leg * sstep(.075, .11, ax) * sstep(.36, .42, y) * sstep(.60, .52, y) * .55 * sharp)      # pale stripes on the legs, as wild asses have
    mix(BLACK, leg * sstep(.092, .066, y) * .7); mix(DARK, tail * .55); mix(BLACK, tail * sstep(.66, .60, y) * .8)
    # head: white muzzle with a sharp grey edge, white rings round the eyes, dark forehead
    mix(DARK, head * .34 * sstep(.030, .058, ly) * sstep(.26, .05, lz)); mz = head * sstep(.262, .292, lz + .010 * m - .22 * np.minimum(0, ly + .02)); mix(WHITE, mz * .96); mix(DARK, head * .5 * sstep(.235, .262, lz) * sstep(.285, .262, lz) * sstep(-.04, .0, ly))
    e = np.sqrt((al - EYE[0]) ** 2 + ((ly - EYE[1]) * 1.05) ** 2 + ((lz - EYE[2]) * .84) ** 2); mix(CREAM * 1.12, head * sstep(.058, .022, e + .014 * m) * .62); mix(CREAM, head * sstep(-.055, -.090, ly) * sstep(.25, .10, lz) * .75)
    mix(CREAM, (1 - head) * (1 - leg) * sstep(.10, .05, ax) * sstep(.62, .68, z) * sstep(1.17, 1.10, y - .6 * (z - .62)) * .5)      # throat
    ln = .45 + .35 * under + .25 * sstep(.36, .5, z) * (1 - head) - .22 * head - .25 * leg + .2 * mz * 0; return C, np.clip(ln, .05, 1)
def bare(P, sharp=True):
    """places without hair: hooves, nose, lips, lids: colour, how bare, gloss"""
    x, y, z = P.T; head, leg, tail, L = parts(P); lx, ly, lz = L.T; al = np.abs(lx); C = np.zeros((len(P), 3)); k = np.zeros(len(P)); g = np.zeros(len(P))
    def put(c, m, gl): m = np.clip(m, 0, 1); C[:] = C * (1 - m[:, None]) + lin(c) * m[:, None]; np.maximum(k, m, out=k); np.copyto(g, g * (1 - m) + gl * m)
    put('#4b423a', sstep(.0600, .0560, y) * (np.abs(x) > .05), .5); put('#6d6156', sstep(.0600, .0560, y) * sstep(.050, .055, y) * (np.abs(x) > .05), .4)
    put('#a79a90', head * sstep(.372, .392, lz) * sstep(-.062, -.050, ly) * .55, .45); put('#5d5049', head * sstep(.014, .006, np.abs(ly - LIP(lz) + .002)) * sstep(.330, .372, lz) * .75, .5)
    if not sharp: return C, k, g
    nq = np.sqrt(((al - .0420) * 1.1) ** 2 + (ly + .0075) ** 2 * .42 + ((lz - .3800) * .8) ** 2); put('#8a7c72', head * sstep(.0190, .0130, nq) * .7, .4); put('#1b1311', head * sstep(.0112, .0070, nq), .35)
    put('#2b201c', head * sstep(.0048, .0020, np.abs(ly - LIP(lz))) * sstep(.268, .285, lz), .3)
    e = np.linalg.norm(np.stack([al, ly, lz], 1) - np.array(EYE), axis=1); put('#241a16', head * sstep(ER * 1.30, ER * 1.14, e), .5); return C, k, g
def paint(P, N):
    C, _ = coat(P); c, k, _ = bare(P); return C * (1 - k[:, None]) + c * k[:, None]
if __name__ == '__main__':
    import time; t = time.time(); f = build(float(os.environ.get('HH', .012))); print('field', f.f.shape, round(time.time() - t, 1)); c = lambda P, N: paint(P, N); w = (560, 480)
    eyes = [(hw(mirx(EYE, s)), ER, (.012, .008, .006)) for s in (-1, 1)]
    V = {'side': ((3.6, .95, .05), (0, .72, .08), 25), 'front': ((.5, 1.1, 3.9), (0, .75, .1), 23), 'three': ((2.5, 1.35, 2.6), (0, .74, .1), 24), 'back': ((-2.2, 1.3, -2.7), (0, .7, 0), 24), 'head': ((1.15, 1.30, 1.25), (0, 1.17, .92), 26), 'face': ((.25, 1.35, 2.0), (0, 1.17, .92), 24)}
    sheet([shoot(f, V[k], w, c, extra=eyes) for k in (sys.argv[1].split(',') if len(sys.argv) > 1 else V)], WORK + '/donkey.jpg', 3); print('done', round(time.time() - t, 1))
