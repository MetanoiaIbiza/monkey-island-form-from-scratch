"""The wild birds: yellow-legged gull and hoopoe (standing and flying), shag, Eleonora's falcon; and the bat. Unit 1 m, SIZE in metres. Faces +z
Standing birds have folded wings, flying ones wings of their own made of two layers with the tips of the feathers cut into the edge."""
from life_kit import *
from hen import ribbon

# ---------------------------------------------------------------- wings that are open
def wing(front, back, thick=.010, root=.03, bend=0., n=3, notch=(), dihedral=0.):
    """front, back: outline [(x, z)] with the same number of points from the body to the tip; back = where every second point is the tip of a feather. Two layers, a little arched"""
    A, Bk = np.array(front, float), np.array(back, float); m = len(A); P = []; N = []; T = []; ch = [0, .22, .6, 1]
    for s in (1, -1):
        b = len(P)
        for i in range(m):
            t = i / (m - 1); y0 = dihedral * A[i, 0]
            for c in ch: q = A[i] * (1 - c) + Bk[i] * c; arch = .055 * np.linalg.norm(A[i] - Bk[i]) * np.sin(min(1, c * 1.25) * np.pi) ** .8; P.append((q[0], y0 + arch + s * thick * (1 - t * .8) * (1 - c) ** 1.2 * (c + .12) ** .4, q[1])); v = np.array((0, s * 1., .55 * (.4 - c) * 1.)); N.append(v / np.linalg.norm(v))
        for i in range(m - 1):
            for j in range(3): a = b + i * 4 + j; T += [(a, a + 4, a + 1), (a + 1, a + 4, a + 5)]
    for j in range(3): a = (m - 1) * 4 + j; e = m * 4; T += [(a, a + 1, a + e), (a + 1, a + e + 1, a + e)]
    for i in range(m - 1): a = i * 4; e = m * 4; T += [(a, a + 4, a + e), (a + 4, a + e + 4, a + e)]
    P, N, T = np.array(P), np.array(N), np.array(T); w = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); f = (w * N[T].mean(1)).sum(1) < 0; T[f] = T[f][:, ::-1]; ok = np.linalg.norm(w, axis=1) > 1e-10; return P, N, T[ok]
def hand(P, x1, soft=.05): return 1 - sstep(x1 - soft, x1 + soft, P[:, 0])      # share of the inner bone
def fan(at, l, wide, n, thick=.006, up=0., cut=0., mid=1.):
    """tail feathers spread flat behind the body. cut: how much longer the outer ones are"""
    L = [(at[2] - l * .35, 0)]; a = np.linspace(-1, 1, 2 * n + 1); R = []
    for i, k in enumerate(a): r = l * (1 + cut * abs(k) - (0 if i % 2 else .045)) * (mid if abs(k) < .01 else 1); R.append((at[2] - r * np.cos(k * wide), r * np.sin(k * wide)))
    L += [(at[2] + .02, .02)] + [(at[2] + .02, -.02)] + R; P, N, T = plate(L, thick, ax=((0, 0, 1), (1, 0, 0))); P[:, 1] += at[1] + up * np.maximum(at[2] - P[:, 2], 0); return P, N, T
FLYB = lambda x0, x1, y, z0=0., z1=0., tail=-.3: [('body', None, (0, 0, 0)), ('head', 'body', (0, 0, .16)), ('tail', 'body', (0, 0, tail))] + [b for k, s in (('L', 1), ('R', -1)) for b in (('wingA' + k, 'body', (s * x0, y, z0)), ('wingB' + k, 'wingA' + k, (s * x1, y, z1)))]
def lines(k): return np.abs((k % 1) - .5) * 2      # 1 between two feathers, 0 on the shaft

# ---------------------------------------------------------------- yellow-legged gull, .60 long, wings 1.4
WHITE, GREY, INK, YEL, RED = map(lin, ('#f1efe9', '#9ba3ab', '#15161a', '#e3b22c', '#c8341f'))
def gull_paint(fly):
    def paint(P, N):
        x, y, z = P.T; nz = fbm(x, y, z, 16., 2); c = mix(WHITE, lin('#d9dbdc'), .35 + .35 * nz)
        if not fly:
            low = np.interp(z, [-.32, -.20, -.05, .08, .12], [.318, .306, .300, .325, .352]); back = sstep(low - .006, low + .006, y) * sstep(.150, .115, z + .25 * np.maximum(y - .372, 0)) * sstep(-.33, -.29, z) * sstep(.405, .390, y); e, t, r, sh = feathers(-z + 2 + .1 * (.4 - y), (y * .7 + x) + 3, .030, .034); g = mix(GREY, lin('#868f98'), .5 * r) * (.92 + .14 * t)[:, None]; g = mix(g, lin('#c9ced2'), .30 * sstep(.22, .05, e)); c = mix(c, g, back)
            tip = sstep(-.215, -.245, z) * sstep(.020, .028, x + .02 * (z < -.36)) * (y > .27); k = lines(z * 26 + y * 6); ink = mix(INK, WHITE, sstep(.80, .92, k) * .9 * sstep(-.24, -.27, z)); c = mix(c, ink, tip); c = mix(c, WHITE, sstep(.012, .006, np.abs(z + .205 + .20 * (y - .33))) * back * .9)
        else: c = mix(c, GREY, sstep(.025, .045, y) * sstep(.17, .12, z) * sstep(-.24, -.18, z))
        return np.clip(c, 0, 1)
    return paint
def gull_head(P, base, top, eye_, leg=None):      # colours of beak and legs, given in the space of the head
    pass
def beak_paint(z0, y0, spot_z):
    def paint(P, N):
        x, y, z = P.T; c = mix(YEL, lin('#efd27a'), sstep(z0 + .03, z0 + .065, z)); c = mix(c, RED, spot(P, (.0, y0 - .012, spot_z), (.02, .008, .009))); return c * (1 - .55 * sstep(.0022, .0008, np.abs(y - y0 + .003)))[:, None]
    return paint
def leg_paint(col, dark=.45):
    c0 = lin(col)
    def paint(P, N): s = .5 + .5 * np.sin(P[:, 1] * 700); return mix(c0, c0 * dark, .30 * s + .45 * sstep(0, -.8, N[:, 1]))
    return paint
def beak(z0, y0, l, r, hook, x=1., n=6):
    """upper and lower half as one tube with a hook at its end"""
    q = np.linspace(0, 1, n); C = np.stack([0 * q, y0 + .10 * r - hook * q ** 3, z0 + l * q], 1); return tube(C, np.stack([r * .62 * (1 - q ** 2.2 * .86), r * (1 - q ** 1.8 * .80)], 1), 7)[:3]
def legs(m, x, top, z, r, toes, paint, web=None, names=('legB', 'footE'), foot_r=None, bend=.0, stand=True):
    if stand:      # the upper half hangs on the thigh, the lower half on the knee: the leg stays whole when it bends
        k = m.B[m.ix('legBL')][2][1]; Y = np.array([top, k + (top - k) * .45, k + r * .9, k, k - r * .9, k * .5, .022]); P, N, T, _ = tube(np.stack([0 * Y + x, Y, 0 * Y + z], 1), r * np.array([1.15, .92, 1.0, 1.08, .98, .86, 1.05]), 6); m.part(P, N, T, 'legAL', paint, gloss=.2, bone2='legBL', w=sstep(k - r * 1.2, k + r * 1.2, P[:, 1]))
    else: P, N, T, _ = tube([(x, top, z), (x, top * .55, z - bend), (x, .022, z)], [r * 1.15, r * .86, r * 1.05], 6); m.part(P, N, T, names[0] + 'L', paint, gloss=.2)
    fr = foot_r or r * .85
    for a, l in toes: P, N, T, _ = tube([(x, .016, z), (x + np.sin(a) * l * .5, .016, z + np.cos(a) * l * .5), (x + np.sin(a) * l, .006, z + np.cos(a) * l)], [fr, fr * .85, fr * .35], 5); m.part(P, N, T, names[1] + 'L', paint, gloss=.2, far=web is None)
    if web: L = [(z + .3 * web, x)] + [(z + np.cos(a) * l * .9, x + np.sin(a) * l * .9) for a, l in toes[:3]] + [(z - .005, x)]; P, N, T = plate(L, .003, ax=((0, 0, 1), (1, 0, 0))); P[:, 1] += .010; m.part(P, N, T, names[1] + 'L', paint, gloss=.2)
def stand_bones(sh, hip, hd, x, z=-.02, knee=.5): return [('body', None, (0, sh[1], sh[2] * .3)), ('neck', 'body', sh), ('head', 'neck', hd), ('tail', 'body', (0, sh[1] * .95, -.16))] + [b for k, s in (('L', 1), ('R', -1)) for b in (('legA' + k, 'body', (s * x, hip, z)), ('legB' + k, 'legA' + k, (s * x, hip * knee, z)), ('footE' + k, 'legB' + k, (s * x, .022, z)))]
def eye_of(iris, ring=None):
    a = lin(iris); ring = lin(ring) if ring else None
    def f(P, N): d = np.linalg.norm(N[:, 1:] - np.array((.0, .1)), axis=1); return mix(mix(a, ring if ring is not None else a * .5, sstep(.62, .80, d)), (.004, .004, .004), sstep(.55, .47, d))
    return f
def lower(m, d, top):
    """shorter legs, after the painting: everything above the legs comes down by d"""
    f, make = lambda y: np.interp(y, [0, .03, top, 9], [0, .03, top - d, 9 - d]), m.make
    def go(tile): make(tile); m.o['P'][:, 1] = f(m.o['P'][:, 1]); m.B = [(n, q, (p[0], float(f(p[1])), p[2])) for n, q, p in m.B]; return m
    m.make = go; return m
def gull(near=1150, far=300, h=.0052):
    m = Model('gull', .92, stand_bones((0, .37, .13), .215, (0, .515, .185), .042)); f = Field((-24 * h, .10, -.44), (.17, .62, .32), h)
    f.add(loft([(0, .335, .205, .02, .02, .03), (0, .335, .170, .062, .055, .066), (0, .325, .080, .092, .072, .098), (0, .318, -.030, .098, .072, .098), (0, .322, -.130, .080, .066, .070), (0, .332, -.220, .048, .044, .040), (0, .334, -.300, .034, .022, .018), (0, .332, -.350, .028, .010, .009)], 40), .01)
    f.add(loft([(0, .345, .120, .070, .05, .08), (0, .415, .160, .050, .042, .05), (0, .470, .180, .041, .038, .04), (0, .512, .195, .040, .038, .038)], 22), .035); f.add(ell((0, .520, .205), (.0385, .038, .050)), .02); f.add(rcone((0, .512, .24), (0, .506, .268), .019, .0125, (.8, 1, 1)), .02)
    f.add(inframe(ell((0, 0, 0), (.026, .060, .175)), frame((.082, .345, -.045), (-.20, .03, -1))), .012); f.add(rcone((.050, .345, -.17), (.014, .338, -.400), .022, .0055, (.7, 1, 1)), .012)      # folded wing, the crossed black tips
    f.add(rcone((.045, .255, -.02), (.042, .175, -.018), .038, .015), .025)
    m.body(f, {'body': ((0, .33, .10), (0, .33, -.15), .10), 'neck': ((0, .40, .155), (0, .47, .18), .05), 'head': ((0, .52, .19), (0, .51, .27), .042), 'tail': ((0, .33, -.26), (0, .33, -.36), .04), 'legAL': ((.045, .23, -.02), (.042, .18, -.018), .026)}, gull_paint(False), near // 2, far // 2, lambda P: P + (sstep(.44, .52, P[:, 1]) * .8)[:, None] * (P - np.array((0, .515, .22))), gloss=.08, power=6)
    m.part(*beak(.258, .507, .070, .0155, .012), 'head', beak_paint(.258, .507, .312), half=False, gloss=.45); m.part(*ball((.0325, .528, .226), .0070, .8, 4, 6), 'head', eye_of('#e9cf6a', '#a8402a'), far=False, gloss=.95); legs(m, .042, .195, -.018, .0090, ((-.45, .075), (.04, .085), (.52, .072)), leg_paint('#dfae34'), web=.05); return lower(m, .055, .19)
def outline(span, chord, sweep, nf, nh, bx=.35):
    """front and back edge of a wing: arm to bx of the span, then the hand with nh long feathers"""
    pass
def gull_fly(near=560, far=170, h=.0065):
    m = Model('gullF', .92, FLYB(.05, .30, .02, .06, .09)); f = Field((-14 * h, -.12, -.40), (.13, .12, .34), h)
    f.add(loft([(0, .004, .275, .010, .01, .01), (0, .004, .245, .034, .034, .034), (0, .004, .200, .040, .038, .040), (0, .0, .140, .050, .044, .050), (0, -.006, .060, .068, .050, .070), (0, -.006, -.050, .066, .046, .066), (0, .0, -.160, .046, .034, .042), (0, .004, -.240, .028, .018, .020), (0, .006, -.290, .020, .010, .010)], 40), .01)
    m.body(f, {'body': ((0, 0, .08), (0, 0, -.16), .07), 'head': ((0, 0, .20), (0, 0, .28), .045), 'tail': ((0, 0, -.25), (0, 0, -.32), .04)}, gull_paint(True), near // 2, far // 2, gloss=.08)
    F_ = [(.03, .115), (.12, .125), (.22, .140), (.30, .145), (.38, .125), (.46, .095), (.53, .060), (.59, .022), (.635, -.012), (.665, -.045)]; K_ = [(.03, -.075), (.12, -.080), (.22, -.075), (.30, -.062), (.375, -.075), (.455, -.082), (.525, -.085), (.585, -.088), (.630, -.090), (.668, -.088)]; P, N, T = wing(F_, K_, .010, dihedral=.05); P[:, 1] += .018
    def wp(P, N):
        x, y, z = P.T; up = N[:, 1] > 0; front = np.interp(x, [a[0] for a in F_], [a[1] for a in F_]); back = np.interp(x, [a[0] for a in K_], [a[1] for a in K_]); c = (front - z) / np.maximum(front - back, .01); k = lines(x * 30 + (c - .5) * 1.2 * sstep(.28, .5, x)); g = mix(GREY, lin('#7f8891'), .25 * sstep(.6, .95, k) * sstep(.3, .5, c)); g = mix(g, WHITE, sstep(.86, .94, c) * (1 - sstep(.40, .50, x))); g = mix(g, WHITE, .5 * sstep(.10, .03, c))
        ink = sstep(.455, .500, x + .06 * (c - .5)); g = mix(g, INK, ink); g = mix(g, WHITE, ink * sstep(.90, .96, c) * .8 + sstep(.028, .018, np.hypot(x - .628, (z + .055) * .7)) * .95); low = mix(WHITE, lin('#c8ccd0'), .35 * sstep(.5, .9, k) + .25 * sstep(.45, .7, c)); low = mix(low, INK, .92 * sstep(.475, .515, x + .06 * (c - .5))); low = mix(low, WHITE, sstep(.028, .018, np.hypot(x - .628, (z + .055) * .7)) * .95); return np.where(up[:, None], g, low)
    m.part(P, N, T, 'wingAL', wp, bone2='wingBL', w=hand(P, .30, .06), gloss=.08); P, N, T = fan((0, .004, -.245), .135, .42, 4, .004); m.part(P, N, T, 'tail', lambda P, N: mix(WHITE, lin('#d5d7da'), .4 * lines(np.arctan2(P[:, 0], -.2 - P[:, 2]) * 9)), half=False)
    m.part(*beak(.262, .000, .060, .0140, .010), 'head', beak_paint(.262, 0., .305), half=False, gloss=.4, far=False); m.part(*ball((.029, .014, .238), .0065, .8, 3, 6), 'head', eye_of('#e9cf6a', '#a8402a'), far=False, gloss=.95); return m

# ---------------------------------------------------------------- hoopoe, .27 long, unit 1 = .5 m
SAND, SANDL, CREAM = map(lin, ('#c98f63', '#dcae86', '#f0e3cc'))
def bars(k): return sstep(.40, .56, lines(k))
def hoopoe_body(P, N, y0, fly):
    x, y, z = P.T; nz = fbm(x, y, z, 14., 3); c = mix(SAND, SANDL, .4 + .5 * nz); belly = sstep(y0 - .05, y0 - .10, y) * sstep(.10, -.05, z); c = mix(c, CREAM, belly * .8); e, t, r, s = feathers(-z + 3, np.arctan2(x, y - y0) * .07 + 2, .022, .024); return c * (.92 + .12 * t)[:, None]
def crest(m, at, n, tilt0, tilt1, l, bone='head'):
    for i in range(n):
        a = tilt0 + (tilt1 - tilt0) * i / (n - 1); L = l * (.72 + .5 * np.sin((i + .8) / n * np.pi)); q = np.linspace(0, 1, 5); d = np.array((0, np.sin(a), np.cos(a))); C = np.array(at) + d * (q * L)[:, None] + np.array((0, 0, 1)) * (-.10 * q ** 2 * L)[:, None] + np.array((.0025 * (-1) ** i, 0, 0)); P, N, T = ribbon(C, .0135 * np.sin(np.clip(q * .72 + .22, 0, 1) * np.pi) ** .7, tw=(1, 0, 0)); o = np.array(at)
        def pc(P, N, L=L): s = np.linalg.norm(P - o, axis=1) / L; return mix(mix(lin('#d98a58'), CREAM, sstep(.62, .70, s) * .5), INK, sstep(.74, .80, s))
        m.part(P, N, T, bone, pc, half=False, far=i % 2 == 0)
def hoopoe(near=1050, far=260, h=.0048):
    y0 = .235; m = Model('hoopoe', .50, stand_bones((0, .27, .10), .15, (0, .375, .135), .026, z=.0)); f = Field((-20 * h, .06, -.44), (.13, .50, .24), h)
    f.add(loft([(0, .255, .150, .02, .02, .02), (0, .250, .120, .050, .045, .050), (0, .238, .050, .068, .056, .066), (0, .230, -.040, .066, .054, .060), (0, .228, -.120, .046, .042, .040), (0, .226, -.190, .028, .022, .022), (0, .222, -.290, .022, .009, .009), (0, .218, -.385, .026, .005, .005)], 40), .01)
    f.add(loft([(0, .265, .090, .050, .04, .05), (0, .320, .115, .036, .032, .036), (0, .368, .132, .030, .029, .029)], 16), .03); f.add(ell((0, .376, .142), (.0290, .0290, .038)), .015); f.add(rcone((0, .370, .165), (0, .366, .195), .015, .0085), .015)
    f.add(inframe(ell((0, 0, 0), (.020, .046, .135)), frame((.056, .248, -.040), (-.18, -.06, -1))), .010); f.add(rcone((.030, .185, .0), (.027, .125, .004), .026, .011), .02)
    def paint(P, N):
        x, y, z = P.T; c = hoopoe_body(P, N, y0, False); q = (P - np.array((.056, .248, -.040))) @ frame((0, 0, 0), (-.18, -.06, -1))[1]; w = sstep(1.05, .97, np.sqrt((q[:, 1] / .046) ** 2 + (q[:, 2] / .136) ** 2)) * sstep(.030, .040, x); back = sstep(.262, .274, y) * sstep(.05, .01, z) * sstep(-.19, -.17, z); k = bars((q[:, 2] - .35 * np.abs(q[:, 1])) * 21 + .25); b = mix(CREAM, INK, k); c = mix(c, b, np.maximum(w * sstep(-.085, -.070, q[:, 2]), back)); tl = sstep(-.170, -.180, z); c = mix(c, mix(INK, CREAM, sstep(.016, .010, np.abs(z + .285 + 2.5 * x * x))), tl); return c
    m.body(f, {'body': ((0, .24, .07), (0, .23, -.12), .07), 'neck': ((0, .30, .105), (0, .345, .125), .035), 'head': ((0, .376, .14), (0, .37, .19), .032), 'tail': ((0, .225, -.20), (0, .22, -.38), .03), 'legAL': ((.030, .17, .0), (.027, .12, .004), .018)}, paint, near // 2, far // 2, lambda P: P + (sstep(.31, .37, P[:, 1]) * .8)[:, None] * (P - np.array((0, .375, .15))), gloss=.06, power=6)
    q = np.linspace(0, 1, 7); C = np.stack([0 * q, .366 - .040 * q ** 2, .185 + .135 * q], 1); m.part(*tube(C, .0078 * (1 - q * .82), 6)[:3], 'head', lambda P, N: mix(lin('#6b5a4c'), INK, sstep(.21, .25, P[:, 2])), half=False, gloss=.35); m.part(*ball((.0245, .383, .160), .0055, .8, 4, 6), 'head', eye_of('#2a1a10'), far=False, gloss=.95)
    crest(m, (0, .398, .138), 7, 2.95, 1.35, .098); legs(m, .027, .135, .004, .0060, ((-.40, .042), (.05, .050), (.50, .040), (3.1, .034)), leg_paint('#6f6a62', .6)); return m
def hoopoe_fly(near=480, far=150, h=.0060):
    m = Model('hoopoeF', .50, FLYB(.03, .165, .015, .04, .05, -.18)); f = Field((-12 * h, -.09, -.34), (.10, .10, .26), h); f.add(loft([(0, .012, .205, .008, .008, .008), (0, .012, .175, .025, .026, .026), (0, .008, .130, .030, .028, .030), (0, .002, .070, .046, .038, .044), (0, .0, -.020, .048, .036, .044), (0, .002, -.100, .034, .026, .030), (0, .006, -.170, .018, .013, .014), (0, .008, -.215, .012, .007, .007)], 30), .01)
    m.body(f, {'body': ((0, 0, .06), (0, 0, -.12), .05), 'head': ((0, .01, .15), (0, .01, .20), .03), 'tail': ((0, 0, -.18), (0, 0, -.25), .03)}, lambda P, N: mix(hoopoe_body(P, N, .0, True), CREAM, sstep(-.09, -.12, P[:, 2]) * sstep(.0, .012, P[:, 1])), near // 2, far // 2, gloss=.06)
    F_ = [(.02, .075), (.08, .095), (.14, .108), (.19, .112), (.24, .105), (.29, .088), (.335, .062), (.372, .028), (.392, -.005), (.396, -.035)]; K_ = [(.02, -.090), (.08, -.098), (.14, -.100), (.19, -.108), (.235, -.120), (.285, -.128), (.330, -.122), (.366, -.104), (.390, -.078), (.398, -.050)]; P, N, T = wing(F_, K_, .008, dihedral=.05); P[:, 1] += .014
    def wp(P, N): x, y, z = P.T; fr = np.interp(x, [a[0] for a in F_], [a[1] for a in F_]); bk = np.interp(x, [a[0] for a in K_], [a[1] for a in K_]); c = (fr - z) / np.maximum(fr - bk, .01); arm = 1 - sstep(.215, .235, x + .03 * c); k = bars(c * 2.9 + .12); a = mix(CREAM, INK, k * sstep(.16, .22, c)); a = mix(a, mix(SAND, SANDL, .5), sstep(.20, .13, c)); h_ = mix(INK, CREAM, sstep(.040, .030, np.abs(c - .60 + .12 * (x - .3) * 3)) + .0 * c); h_ = h_ * (1 - .25 * sstep(.7, .95, lines(x * 40)))[:, None]; r = mix(h_, a, arm); return np.where((N[:, 1] > 0)[:, None], r, mix(r, lin('#b8a893'), .25))
    m.part(P, N, T, 'wingAL', wp, bone2='wingBL', w=hand(P, .165, .04), gloss=.06); P, N, T = fan((0, .008, -.180), .150, .30, 4, .004); m.part(P, N, T, 'tail', lambda P, N: mix(INK, CREAM, sstep(.017, .011, np.abs(P[:, 2] + .268 + 3. * P[:, 0] ** 2))), half=False)
    q = np.linspace(0, 1, 5); m.part(*tube(np.stack([0 * q, .010 - .034 * q ** 2, .195 + .130 * q], 1), .0078 * (1 - q * .82), 5)[:3], 'head', lambda P, N: INK, half=False, far=False); crest(m, (0, .030, .165), 3, 3.05, 2.75, .085); return m

# ---------------------------------------------------------------- shag: stands upright on its rock, one of them dries its wings
def shag(open_=False, near=1100, far=280, h=.0066):
    m = Model('shagW' if open_ else 'shag', .86, stand_bones((0, .46, .08), .16, (0, .735, .13), .052, z=-.06) + ([('wingA' + k, 'body', (s * .06, .50, .06)) for k, s in (('L', 1), ('R', -1))] if open_ else [])); f = Field((-22 * h, .04, -.46), (.18, .84, .30), h)
    f.add(loft([(0, .50, .120, .030, .03, .03), (0, .475, .110, .068, .05, .06), (0, .400, .070, .092, .070, .088), (0, .315, .005, .096, .076, .092), (0, .235, -.075, .078, .066, .070), (0, .175, -.150, .046, .040, .040), (0, .130, -.220, .032, .016, .016), (0, .080, -.330, .036, .008, .008), (0, .055, -.390, .032, .005, .005)], 44), .01)
    f.add(loft([(0, .470, .085, .060, .05, .06), (0, .560, .110, .038, .034, .038), (0, .640, .100, .030, .029, .030), (0, .700, .095, .029, .029, .029), (0, .740, .115, .029, .028, .028)], 26), .04); f.add(ell((0, .748, .135), (.027, .027, .044)), .02); f.add(rcone((0, .742, .165), (0, .738, .200), .016, .009), .015)
    if not open_: f.add(inframe(ell((0, 0, 0), (.026, .068, .185)), frame((.080, .330, -.030), (-.16, -.72, -.75))), .012)
    f.add(rcone((.054, .20, -.055), (.052, .115, -.06), .046, .020), .03)
    BRZ, OIL, PALE = map(lin, ('#1d211d', '#2c3a31', '#6b6553'))
    def paint(P, N):
        x, y, z = P.T; nz = fbm(x, y, z, 12., 2); d = (.45 - y) * .7 - z * .7; e, t, r, s = feathers(d + 3, x * .8 + y * .2 + 3, .034, .036); c = mix(BRZ, OIL, .4 + .35 * r + .3 * nz); c = mix(c, lin('#0c110f'), .6 * sstep(.25, .05, e)); c = mix(c, PALE, .22 * sstep(.44, .34, y) * sstep(.02, .06, z)); g = spot(P, (.0, .728, .178), (.03, .016, .022)); return mix(c, lin('#d2a93a'), g * .85)
    caps = {'body': ((0, .42, .06), (0, .24, -.06), .10), 'neck': ((0, .55, .10), (0, .68, .095), .042), 'head': ((0, .748, .125), (0, .74, .20), .036), 'tail': ((0, .15, -.20), (0, .06, -.38), .04), 'legAL': ((.054, .19, -.055), (.052, .11, -.06), .032)}; m.body(f, caps, paint, near // 2, far // 2, lambda P: P + (sstep(.66, .74, P[:, 1]) * .7)[:, None] * (P - np.array((0, .74, .14))), gloss=.38, power=6)
    m.part(*beak(.190, .739, .080, .0100, .012), 'head', lambda P, N: mix(lin('#4a4232'), lin('#c9b27c'), sstep(.05, .0, np.abs(P[:, 2] - .21))), half=False, gloss=.4); m.part(*ball((.0235, .756, .152), .0052, .8, 4, 6), 'head', eye_of('#2f8f7c'), far=False, gloss=.95); legs(m, .052, .125, -.06, .0115, ((-.35, .080), (.12, .095), (.62, .080)), leg_paint('#2b2820', .6), web=.05)
    if open_:      # hung out to dry: the arm goes up and out, the feathers hang from it like fingers. a: edge in front, b: tips of the feathers, both over 0..1 from the shoulder to the last feather
        a = np.array([(0, -.02, -.02), (.18, .055, .050), (.36, .145, .115), (.47, .205, .132), (.58, .265, .118), (.70, .325, .076), (.82, .385, .016), (.92, .435, -.052), (1, .470, -.118)]); b = np.array([(0, -.02, -.165), (.18, .062, -.190), (.36, .148, -.205), (.52, .232, -.225), (.68, .325, -.250), (.82, .410, -.245), (.92, .472, -.222), (1, .512, -.188)]); nf = 11
        at = lambda q, t: np.stack([np.interp(t, q[:, 0], q[:, k]) for k in (1, 2)], -1); t = np.array([(k + o) / nf for k in range(nf) for o in (.10, .5, .90)]); cut = np.array([(.10 + .13 * sstep(.45, .8, (k + .5) / nf)) if o == 2 else (.030 + .02 * sstep(.45, .8, (k + .5) / nf)) if o == 0 else 0 for k in range(nf) for o in range(3)]); A_ = at(a, t); B_ = at(b, t); P, N, T = wing(A_, B_ + (A_ - B_) * cut[:, None], .008)
        fit = lambda P: np.stack([P[:, 0] * .96 + .03, .515 + P[:, 2] * .97, .080 - P[:, 0] * .20 + P[:, 1] * .8 + .16 * P[:, 2] - .5 * np.maximum(P[:, 0] - .2, 0) ** 2], 1); Q = fit(P); M = np.stack([N[:, 0] + .20 * N[:, 1], N[:, 2], N[:, 1]], 1)
        tt, cc = [q.ravel() for q in np.meshgrid(np.linspace(0, 1, 331), np.linspace(0, 1, 60))]; net = at(a, tt) * (1 - cc[:, None]) + at(b, tt) * cc[:, None]; net[:, 0] = net[:, 0] * .96 + .03; net[:, 1] = .515 + net[:, 1] * .97
        def wp(P, N):
            i = np.concatenate([((net[None] - q[:, None]) ** 2).sum(-1).argmin(1) for q in np.array_split(P[:, :2], max(1, len(P) // 400 + 1))]); u, c = tt[i] * nf, cc[i]; e = np.abs(u % 1 - .5) * 2; long_ = sstep(.34, .42, c); small = np.abs((u * 2 + np.floor(c * 11) * .5) % 1 - .5) * 2; row = c * 11 % 1
            q = mix(mix(BRZ, OIL, .75), lin('#0a0e0c'), .75 * sstep(.70, .97, e)); q = mix(q, lin('#4b4636'), .42 * sstep(.5, .66, e) * sstep(.84, .72, e)); q = mix(q, lin('#0a0e0c'), .5 * sstep(.10, .03, e)); s_ = mix(mix(BRZ, OIL, .9), PALE, .30 * sstep(.62, .85, row) * (1 - small * .5)); s_ = mix(s_, lin('#0a0e0c'), .6 * sstep(.86, .98, row)); return mix(mix(s_, q, long_), PALE, (.10 * (N[:, 2] > 0) + .12 * sstep(.90, 1, c)) * long_)
        m.part(Q, M, T[:, ::-1] if ((np.cross(Q[T[:, 1]] - Q[T[:, 0]], Q[T[:, 2]] - Q[T[:, 0]]) * M[T].mean(1)).sum() < 0) else T, 'wingAL', wp, gloss=.22)
        k = np.array([.0, .2, .36, .47, .62, .8, 1]); L = at(a, k); L = np.stack([L[:, 0], 0 * k, L[:, 1] - np.array([.03, .016, .012, .010, .007, .005, .003])], 1); P, N, T, _ = tube(fit(L), np.array([.040, .024, .018, .016, .011, .007, .004]), 6); m.part(P, N, T, 'wingAL', lambda P, N: mix(mix(BRZ, OIL, .8), PALE, .22 * sstep(.55, .9, np.abs((P[:, 0] * 60) % 1 - .5) * 2)), gloss=.30)
    return m

# ---------------------------------------------------------------- Eleonora's falcon: long narrow wings, long tail. Seen from below
def falcon(near=460, far=150, h=.0060):
    m = Model('falcon', .80, FLYB(.03, .20, .012, .05, .09, -.20)); f = Field((-13 * h, -.09, -.40), (.11, .10, .24), h); f.add(loft([(0, .004, .195, .010, .01, .012), (0, .006, .172, .027, .026, .028), (0, .004, .135, .033, .031, .034), (0, .0, .070, .046, .036, .046), (0, -.002, -.020, .044, .033, .042), (0, .0, -.110, .030, .024, .026), (0, .002, -.190, .017, .012, .013), (0, .003, -.230, .012, .007, .007)], 32), .01); f.add(rcone((0, .004, .190), (0, -.004, .215), .0095, .003), .006)
    SOOT, RUFF, CRM = map(lin, ('#33291f', '#8d5a38', '#e8dcc4'))
    def bp(P, N): x, y, z = P.T; c = mix(SOOT, RUFF, sstep(.005, -.012, y) * .85); s = np.sin(x * 260 + 5 * noise(x, y, z, 20.)) * sstep(-.2, .3, noise(x * 2, y, z * .5, 40.)); c = mix(c, SOOT, .7 * sstep(.35, .8, s) * (y < 0)); th = sstep(.105, .125, z) * sstep(.008, -.006, y); c = mix(c, CRM, th); c = mix(c, SOOT, th * sstep(.008, .003, np.abs(np.abs(x) - .021)) * (z < .175)); return mix(c, lin('#d9b23e'), sstep(.196, .200, z) * sstep(.210, .206, z))
    m.body(f, {'body': ((0, 0, .06), (0, 0, -.14), .05), 'head': ((0, 0, .15), (0, 0, .20), .03), 'tail': ((0, 0, -.20), (0, 0, -.30), .03)}, bp, near // 2, far // 2, gloss=.08)
    F_ = [(.02, .088), (.08, .105), (.14, .122), (.20, .128), (.27, .108), (.34, .068), (.41, .018), (.47, -.034), (.515, -.082), (.545, -.122)]; K_ = [(.02, -.055), (.08, -.058), (.14, -.052), (.20, -.045), (.265, -.050), (.335, -.066), (.405, -.086), (.463, -.106), (.510, -.124), (.545, -.136)]; P, N, T = wing(F_, K_, .008, dihedral=.05); P[:, 1] += .010
    def wp(P, N): x, y, z = P.T; fr = np.interp(x, [a[0] for a in F_], [a[1] for a in F_]); bk = np.interp(x, [a[0] for a in K_], [a[1] for a in K_]); c = (fr - z) / np.maximum(fr - bk, .01); k = lines(x * 30 + c); low = mix(lin('#231b14'), lin('#6b5a47'), sstep(.40, .52, c)); low = mix(low, SOOT, sstep(.86, .93, c) * .8 + sstep(.40, .54, x) * .6 + .35 * sstep(.7, .95, k)); top = mix(SOOT, lin('#4a3c2e'), .5 * (1 - k)); return np.where((N[:, 1] > 0)[:, None], top, low)
    m.part(P, N, T, 'wingAL', wp, bone2='wingBL', w=hand(P, .20, .05), gloss=.08); P, N, T = fan((0, .003, -.185), .200, .17, 3, .004); m.part(P, N, T, 'tail', lambda P, N: mix(mix(RUFF, lin('#b98a5e'), .4), SOOT, .7 * bars(P[:, 2] * 26) * .6), half=False); return m

# ---------------------------------------------------------------- bat: fingers with skin between them. Unit 1 = .34 m wide
def bat(near=260, far=110, h=.0085):
    m = Model('bat', .36, FLYB(.03, .20, .01, .06, .10, -.10)); f = Field((-11 * h, -.08, -.18), (.10, .13, .17), h); f.add(loft([(0, .012, .130, .012, .012, .012), (0, .012, .105, .032, .030, .030), (0, .006, .060, .040, .036, .038), (0, .0, .0, .042, .036, .040), (0, .0, -.080, .026, .022, .024), (0, .0, -.120, .010, .010, .010)], 24), .01); f.add(inframe(ell((0, 0, 0), (.016, .034, .008)), frame((.024, .050, .100), (.15, .25, 1))), .008)
    FUR, SKN = map(lin, ('#4a3628', '#2a2020')); m.body(f, {'body': ((0, 0, .05), (0, 0, -.08), .05), 'head': ((0, 0, .10), (0, 0, .13), .035)}, lambda P, N: mix(FUR, FUR * .6, .5 + .5 * fbm(P[:, 0], P[:, 1], P[:, 2], 40., 2)), near // 2, far // 2)
    F_ = [(.02, .055), (.08, .085), (.14, .112), (.20, .128), (.26, .122), (.32, .100), (.38, .066), (.435, .020), (.475, -.030)]; K_ = [(.02, -.100), (.07, -.095), (.13, -.125), (.19, -.100), (.25, -.105), (.305, -.135), (.36, -.090), (.42, -.080), (.475, -.050)]; P, N, T = wing(F_, K_, .005); P[:, 1] += .008
    def wp(P, N): x, y, z = P.T; b = np.min([seg(np.stack([x, 0 * x, z], 1), (.20, 0, .125), e)[0] for e in ((.475, 0, -.04), (.33, 0, -.13), (.13, 0, -.12), (.03, 0, .05))], 0); return mix(mix(SKN, lin('#5a3b2e'), .35 + .2 * noise(x, y, z, 30.)), lin('#15100e'), sstep(.010, .003, b))
    m.part(P, N, T, 'wingAL', wp, bone2='wingBL', w=hand(P, .20, .05), gloss=.15); return m
ALL = dict(gull=gull, gullF=gull_fly, hoopoe=hoopoe, hoopoeF=hoopoe_fly, shag=shag, shagW=lambda: shag(True), falcon=falcon, bat=bat)
if __name__ == '__main__':
    for n in sys.argv[1:] or ALL:
        m = ALL[n]().make(320); P = m.o['P']; c = (P.min(0) + P.max(0)) / 2; r = np.linalg.norm(P.max(0) - P.min(0)); hd = P[np.argmax(P[:, 2])]; V = [(c + r * np.array(d), c, 30) for d in ((1.5, .5, 1.2), (1.9, .1, 0), (-1.1, .7, -1.5), (.1, .25, 1.9), (.3, 1.9, .2), (.8, -1.6, .8) if 'F' in n or n in ('falcon', 'bat') else (1.0, .3, 1.7))]
        if 'F' not in n and n not in ('falcon', 'bat'): V[5] = (hd + np.array((.45, .10, .32)) * r, hd - np.array((0, 0, .06)) * r, 26)
        m.show(WORK + f'/{n}.jpg', V, (520, 400)); Image.fromarray((srgb(m.img) * 255).astype(np.uint8)).save(WORK + f'/{n}_tex.png')
