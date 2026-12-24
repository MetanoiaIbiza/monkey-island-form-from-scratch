"""The goat of Es Vedra as a distance field plus separate parts (horns, ears, eyes, locks of hair). Faces +z, hooves at y 0, metres."""
from kit import *
from scipy.spatial import cKDTree
HS = 1.42                                             # size of the head
HD = frame((0, 1.075, .585), (0, -.36, .93))           # head: origin in the skull, z along the muzzle, y up
hw = lambda p: np.array(HD[0]) + HD[1] @ (np.array(p, float) * HS)   # head space -> body space
hl = lambda P: ((np.asarray(P) - HD[0]) @ HD[1]) / HS
def inh(prim): f, lo, hi = prim; return inframe((lambda x, y, z: f(x / HS, y / HS, z / HS) * HS, lo * HS, hi * HS), HD)
EYE = (.0545, .025, .067); ER = .0262                  # eyeball in head space
LIP = lambda z: np.interp(z, [.10, .135, .16, .20, .24, .29], [-.026, -.041, -.052, -.060, -.061, -.059])   # line of the mouth: rises at the back into a grin
KNEE = (.112, .305, .262); FET = (.110, .100, .256); STIF = (.128, .470, -.235); HOCK = (.114, .338, -.400); HFET = (.112, .100, -.368)
def build(h=.010, mouth=True):
    f = Field((-.30, -.02, -.70), (.30, 1.36, 1.06), h)
    # trunk: deep chest, round belly, flat back, high hips
    f.add(loft([(0, .660, .375, .090, .120, .120), (0, .658, .290, .132, .160, .172), (0, .650, .150, .163, .188, .214), (0, .640, -.01, .188, .196, .228), (0, .640, -.16, .194, .200, .216), (0, .666, -.30, .162, .182, .182), (0, .690, -.415, .114, .138, .140)], 40), .02)
    f.f = gaussian_filter(f.f, .012 / h); f.add(rcone((0, .838, .20), (0, .848, -.36), .030, .032, (1.1, 1, 1)), .08)                       # spine
    for s in (-1, 1):
        M = lambda p: mirx(p, s)
        f.add(inframe(ell((0, 0, 0), (.050, .150, .098)), frame(M((.120, .680, .215)), (0, .18, 1))), .09)          # shoulder blade and upper arm
        f.add(ell(M((.122, .560, .205)), (.052, .080, .066)), .06)
        f.add(inframe(ell((0, 0, 0), (.060, .160, .118)), frame(M((.106, .640, -.300)), (0, -.25, 1))), .08)         # haunch
        f.add(ell(M((.078, .838, -.262)), (.028, .024, .050)), .06)                                                 # hip bone
        f.add(ell(M((.114, .510, -.240)), (.050, .070, .066)), .05)
    # neck: thick at the shoulders, deep
    f.add(loft([(0, .700, .225, .122, .150, .160), (0, .795, .320, .108, .126, .142), (0, .900, .410, .090, .100, .116), (0, .995, .485, .081, .082, .098), (0, 1.065, .540, .076, .074, .084)], 24), .06)
    # legs: bony, with thick knees, big two-toed hooves
    for s in (-1, 1):
        M = lambda p: mirx(p, s)
        chain(f, [(M((.120, .560, .212)), .062), (M((.117, .440, .226)), .041), (M((KNEE[0], .345, .254)), .0305)], (.045, .02)); f.add(ell(M(KNEE), (.0355, .046, .037)), .018)
        chain(f, [(M((.111, .275, .260)), .0265), (M((.110, .150, .256)), .0230)], .012); f.add(ell(M(FET), (.0285, .036, .032)), .022); f.add(rcone(M((.110, .092, .260)), M((.112, .058, .286)), .0265, .030), .02)
        chain(f, [(M((.112, .560, -.250)), .072), (M((.128, .455, -.245)), .054), (M((.118, .370, -.352)), .033)], (.05, .03)); f.add(ell(M(HOCK), (.032, .046, .037)), .016); f.add(ell(M((.114, .362, -.420)), (.018, .024, .020)), .014)
        chain(f, [(M((.113, .300, -.392)), .0275), (M((.112, .155, -.374)), .0240)], .012); f.add(ell(M(HFET), (.0285, .036, .032)), .022); f.add(rcone(M((.112, .092, -.364)), M((.114, .058, -.336)), .0255, .029), .014)
        for z in (.286, -.336):
            for q in (-1, 1): f.add(rcone((s * .112 + q * .0150, .058, z - .004), (s * .113 + q * .0200, .020, z + .020), .0225, .0255, (1, .9, 1.15)), .004)
    f.add(rcone((0, .838, -.440), (0, .895, -.510), .036, .020, (1.2, 1, .8)), .03)                                 # tail root
    H = lambda p, k=.02, op='u': f.add(inh(p), k, op)
    H(loft([(0, .008, -.052, .060, .060, .066), (0, .016, -.006, .073, .070, .084), (0, .012, .048, .070, .061, .085), (0, -.005, .100, .053, .048, .066), (0, -.018, .148, .043, .041, .055), (0, -.027, .190, .044, .037, .050), (0, -.032, .222, .042, .033, .044)], 30), .035)
    H(ell((0, .030, .105), (.030, .026, .075)), .03)                                                          # bridge of the nose
    H(ell((0, .074, .010), (.046, .026, .046)), .03)                                                          # crown between the horns
    for s in (-1, 1):
        M = lambda p: mirx(p, s)
        H(inframe(ell((0, 0, 0), (.021, .0135, .036)), frame(M((.053, .0600 + (.004 if s < 0 else 0), .064)), (s * .10, -.30 - .10 * s, 1))), .016)     # brow, falls outwards
        H(ell(M((.044, -.040, .010)), (.030, .054, .060)), .025)                                               # jowl
        H(ell(M((.045, -.006, .096)), (.018, .016, .040)), .02)                                                # cheek bone
        H(ell(M((.023, -.036, .222)), (.026, .023, .028)), .014)                                               # upper lip, two cushions
        H(ell(M((EYE[0] - .005, EYE[1], EYE[2] - .003)), (ER * 1.02,) * 3), .020)
        H(rcone(M((.0130, -.014, .252)), M((.0300, .000, .234)), .0058, .0078), .006, 's')                       # nostril
    H(rcone((0, -.060, .090), (0, -.072, .212), .038, .025, (1.05, .8, 1)), .02); H(ell((0, -.072, .230), (.0290, .0175, .024)), .010)       # jaw, lower lip a little in front
    H(rcone((0, -.022, .266), (0, -.052, .262), .0026, .0026), .006, 's')                                       # split lip
    if mouth:   # the mouth line: a soft crease, the dark line itself is painted
        c = f.cut(HD[0] - .2, HD[0] + np.array((.2, .1, .46), F), 0); x, y, z = f.grid(c); L = [sum(HD[1][i, j] * (q - HD[0][i]) for i, q in enumerate((x, y, z))) / HS for j in range(3)]
        f.f[c] += (.0050 * np.exp(-((L[1] - LIP(L[2])) * HS / .0062) ** 2) * sstep(.112, .135, L[2])).astype(F)
    f.f = np.maximum(f.f, (-f.grid()[1]).astype(F)); return f

# ---------------------------------------------------------------- separate parts, in body space
def horn(s, n=22, sides=9):
    """up, back, then out and down, with growth rings"""
    q = hw((s * .029, .078, -.002)); pts = [q.copy()]; m = 60
    for i in range(m): t = i / m; th = np.radians(82 + 122 * t ** .9); d = np.array([s * (.14 + .62 * t ** 1.4), np.sin(th), np.cos(th)]); q = q + d / np.linalg.norm(d) * .45 / m; pts.append(q.copy())
    pts = curve(np.array(pts)[::6], n); t = np.linspace(0, 1, n); r = .0315 * (1 - t) ** .70 + .0024; ring = 1 + .085 * np.cos(t ** .85 * 2 * np.pi * 9) * (1 - t * .7); r = r * ring
    P, N, T, uv = tube(pts, np.stack([r * .84, r * 1.12], 1), sides, up=(0, 0, 1)); return P, N, T, uv
def ear(s, nu=7, nv=4):
    """leaf shaped, cupped, thin: hollow side and back. uv: x across, y along"""
    base = hw((s * .060, .040, -.030)); ax = np.array((s * .965, -.02, -.22)); ax /= np.linalg.norm(ax); fr = np.array((s * .22, -.10, .95)); nr = fr - ax * (fr @ ax); nr /= np.linalg.norm(nr); up = np.cross(nr, ax); up = up if up[1] > 0 else -up; L = .205; out = []
    for side in (0, 1):
        P = []; uv = []
        for i in range(nu + 1):
            t = i / nu; w = .041 * np.sin(np.pi * min(1, t * .93 + .10) ** .82) ** .75 + .004 * (1 - t); w = max(w, .003); c = base + ax * L * t + np.array((0, 1, 0)) * (.030 * t - .095 * t * t)
            for j in range(nv + 1): a = (j / nv * 2 - 1); cup = (1 - a * a) * .024 * np.sin(np.pi * min(1, t + .12)); P.append(c + up * a * w + nr * (-cup + (0 if side == 0 else -.0055 * (1 - a * a)))); uv.append((j / nv, t))
        P = np.array(P); T = []; m = nv + 1
        for i in range(nu):
            for j in range(nv): a = i * m + j; T += [(a, a + 1, a + m), (a + 1, a + m + 1, a + m)]
        T = np.array(T); g = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]).sum(0)
        if (g @ nr > 0) != (side == 0): T = T[:, ::-1]
        out.append((P, normals(P, T), T, np.array(uv)))
    return out
def ball(c, r, ax, nu=12, nv=7, half=.62):
    """front part of an eyeball that looks along ax. uv: -1..1 across the disc"""
    ax = np.array(ax, float) / np.linalg.norm(ax); sd = np.cross((0, 1, 0), ax); sd /= np.linalg.norm(sd); up = np.cross(ax, sd); P = [ax]; uv = [(0, 0)]; T = []
    for i in range(1, nv + 1):
        a = np.pi * half * i / nv
        for j in range(nu): b = 2 * np.pi * j / nu; P.append(ax * np.cos(a) + (sd * np.cos(b) + up * np.sin(b)) * np.sin(a)); uv.append((np.cos(b) * i / nv, np.sin(b) * i / nv))
    for j in range(nu): T.append((0, 1 + j, 1 + (j + 1) % nu))
    for i in range(nv - 1):
        for j in range(nu): a, b = 1 + i * nu + j, 1 + i * nu + (j + 1) % nu; T += [(a, a + nu, b), (b, a + nu, b + nu)]
    N = np.array(P); return N * r + np.array(c), N, np.array(T), np.array(uv)
gaze = lambda s: HD[1] @ np.array((s * .86, .06, .50))
def lock(f, p, d, L, w, bend=(0, -1, 0), curl=.5, n=5, sides=4, flat=.55, up=None):
    """one tapered lock of hair: starts under the skin at p, runs along d and bends"""
    p = np.array(p, float); d = np.array(d, float) / np.linalg.norm(d); b = np.array(bend, float); nr = f.grad(p[None])[0]; q = p - nr * w * .9 - d * L * .10; pts = [q.copy()]
    for i in range(1, n): t = i / (n - 1); e = d * (1 - curl * t) + b * curl * t + nr * .35 * (t < .5); q = q + e / np.linalg.norm(e) * (L * 1.1) / (n - 1); pts.append(q.copy())
    t = np.linspace(0, 1, n); r = w * np.interp(t, [0, .33, .66, 1], [.45, 1, .74, .03]); return tube(np.array(pts), np.stack([r, r * flat], 1), sides, up=up if up is not None else nr, twist=np.pi / sides)

# ---------------------------------------------------------------- coat
def parts(P):
    """how much a point belongs to the head / a leg"""
    x, y, z = P.T; L = hl(P); head = sstep(-.105, -.035, L[:, 2] + .25 * np.minimum(0, L[:, 1] + .02)) * sstep(.86, .95, y) * sstep(.40, .47, z); leg = sstep(.50, .40, y); return head, leg, L
def flow(P, N):
    """direction the hair lies in"""
    x, y, z = P.T; head, leg, L = parts(P); body = np.stack([np.zeros_like(x), -.42 - .5 * sstep(.75, .5, y), -np.ones_like(x)], 1); neck = sstep(.20, .34, z)[:, None] * sstep(.66, .80, y)[:, None]; D = body * (1 - neck) + np.array((0, -.95, -.62)) * neck
    chest = (sstep(.28, .36, z) * sstep(.88, .74, y))[:, None]; D = D * (1 - chest) + np.array((0, -1, .02)) * chest; D = D * (1 - leg[:, None]) + np.array((0, -1, 0)) * leg[:, None]; hdir = -HD[1][:, 2] + HD[1][:, 1] * .15; D = D * (1 - head[:, None]) + (hdir + np.sign(x)[:, None] * np.array((.55, 0, 0)) * sstep(.02, .10, L[:, 2] * -1 + .16)[:, None] * .6) * head[:, None]
    D = D - N * (D * N).sum(1, keepdims=True); return D / (np.linalg.norm(D, axis=1, keepdims=True) + 1e-6)
CREAM, WARM, CHEST, DARK, SOCK = (lin(c) for c in ('#dfd6be', '#cbb088', '#775239', '#4b3324', '#43301f'))
def coat(P):
    """colour of the hair that grows at P (linear light)"""
    x, y, z = P.T; head, leg, L = parts(P); lx, ly, lz = L.T; w = (fbm(x * 1.1 + 4.2, y, z, 5.5, 3) * .20 + fbm(x + 1.7, y, z, 17., 2) * .06) * (1 - .75 * head)
    blob = lambda c, r, q=(1, 1, 1): 1 - np.sqrt((((P - np.array(c)) * np.array(q) / r) ** 2).sum(1))
    m = np.maximum.reduce([blob((.03, .82, -.31), .275), blob((.17, .80, .22), .165, (1, .95, .9)), blob((.18, .665, .10), .125, (1, 1.15, .75)), blob((-.20, .62, .04), .150), blob((.02, .56, .39), .115), blob((-.10, .98, .42), .115), blob((.20, .50, -.24), .095)]) + w * 2.2
    C = CREAM * np.ones((len(P), 1)); mix = lambda c, k: C.__imul__(1 - np.clip(k, 0, 1)[:, None]).__iadd__(np.asarray(c) * np.clip(k, 0, 1)[:, None])
    mix(WARM, sstep(.62, .46, y + w * .3) * .75 * (y > .3)); mix(WARM, sstep(.80, .86, y) * (z < .2) * .35)
    brown = sstep(.0, .05, m) * (1 - head); mix(CHEST, brown); mix(DARK, brown * sstep(.45, 1.0, m) * .35); mix(DARK, brown * sstep(.80, .87, y) * .45)
    mix(DARK, sstep(.030, .010, np.abs(x) + w * .10) * sstep(.80, .84, y) * (z < .24) * (1 - head) * .55)                # dark line along the back
    # face: brown with a broad pale blaze, pale muzzle and pale strokes over the eyes, which look like raised eyebrows
    fb = head * sstep(.012, .018, np.abs(lx) + w * .02 - .010 * sstep(.09, .15, lz) - .012 * sstep(.03, -.03, lz)) * sstep(.172, .150, lz + w * .08) * sstep(-.094, -.080, ly + w * .06); mix(CHEST, fb); mix(DARK, fb * sstep(.058, .018, np.sqrt(((np.abs(lx) - .052) * .7) ** 2 + (ly - .020) ** 2 + ((lz - .066) * .62) ** 2)) * .9)
    br = np.abs(lz - .070) / .046; mix(CREAM * 1.04, head * sstep(.0085, .0050, np.abs(ly - (.0625 + .004 * (lx < 0) - .22 * (lz - .058)))) * sstep(1.08, .85, br) * (np.abs(lx) > .024) * .95)
    mix(CREAM * .95, head * sstep(.150, .180, lz) * .9)
    mix(SOCK, sstep(.335, .255, y + w * .35) * leg)      # dark stockings
    return C
def bare(P):
    """places without hair: hooves, nose, lips, lids: colour, how bare, gloss"""
    x, y, z = P.T; head, leg, L = parts(P); lx, ly, lz = L.T; ax = np.abs(lx); C = np.zeros((len(P), 3)); k = np.zeros(len(P)); g = np.zeros(len(P))
    def put(c, m, gl): m = np.clip(m, 0, 1); C[:] = C * (1 - m[:, None]) + lin(c) * m[:, None]; np.maximum(k, m, out=k); np.copyto(g, g * (1 - m) + gl * m)
    put('#4a3a2c', sstep(.066, .058, y) * (np.abs(x) > .05), .55); put('#1d1410', sstep(.0055, .0020, np.abs(np.abs(x) - .1135)) * (y < .062) * (y > .0), .2)
    nose = head * sstep(.222, .236, lz) * sstep(-.050, -.040, ly) * sstep(.010, .002, ly - .012); put('#8c5a50', nose, .55); put('#22120f', head * sstep(.0095, .0070, np.hypot(ax - .0215, (ly + .007) * 1.15)) * (lz > .228), .3)
    put('#4a2722', head * sstep(.0050, .0022, np.abs(ly - LIP(lz))) * (lz > .117), .25); put('#7d5148', head * sstep(.010, .005, np.abs(ly - LIP(lz) + .003)) * (lz > .20) * .7, .45)
    e = np.linalg.norm(np.stack([ax, ly, lz], 1) - np.array(EYE), axis=1); put('#2c1a14', head * sstep(ER * 1.24, ER * 1.12, e), .45); return C, k, g
