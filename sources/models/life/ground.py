"""Sheep, rock crab and the small fish of the shallows. See life_kit.py"""
from life_kit import *
from hen import ribbon
from birds import eye_of

# ---------------------------------------------------------------- sheep: long legs, narrow face, wool in locks. Unit 1 m = .66 m
def sheep(near=1700, far=420, h=.0125):
    LEG = [('fore', .095, .30), ('hind', .100, -.36)]
    B = [('body', None, (0, .70, 0)), ('neck', 'body', (0, .84, .38)), ('head', 'neck', (0, 1.06, .60)), ('tail', 'body', (0, .82, -.56))]
    for k, s in (('L', 1), ('R', -1)):
        B += [('ear' + k, 'head', (s * .060, 1.095, .605))]
        for n, x, z in LEG: B += [(n + 'A' + k, 'body', (s * x, .60, z)), (n + 'B' + k, n + 'A' + k, (s * x, .325, z + (.0 if n == 'fore' else -.02))), (n + 'C' + k, n + 'B' + k, (s * x, .075, z))]
    m = Model('sheep', .72, B); f = Field((-26 * h, -.03, -.76), (.32, 1.30, .95), h)
    f.add(loft([(0, .74, .42, .06, .10, .10), (0, .745, .36, .150, .155, .175), (0, .735, .22, .205, .185, .225), (0, .720, .02, .235, .190, .245), (0, .725, -.18, .232, .190, .235), (0, .745, -.36, .205, .180, .200), (0, .765, -.50, .140, .140, .150), (0, .77, -.57, .06, .07, .08)], 40), .02)
    f.add(loft([(0, .800, .300, .130, .13, .17), (0, .900, .430, .100, .105, .13), (0, .995, .530, .078, .078, .092), (0, 1.055, .585, .064, .060, .070)], 24), .07)
    for n, x, z in LEG: f.add(ell((x + .055, .62, z), (.085, .170, .120)), .06)
    from scipy.ndimage import gaussian_filter
    # wool: locks and folds that press through the outline
    g = f.f.copy(); X, Y, Z = np.meshgrid(*f.ax, indexing='ij'); k = np.abs(g) < .09; c = cells(X[k].astype(float), Y[k].astype(float), Z[k].astype(float), 11.); w = (.5 - np.clip(c[0], 0, 1)) * .045 + .016 * fbm(X[k], Y[k], Z[k], 9., 2); face = sstep(.52, .60, Z[k] + (Y[k] - 1.0) * .4); f.f[k] -= (w * (1 - face)).astype(F)
    H = [(0, 1.085, .560, .050, .046, .050), (0, 1.085, .600, .062, .054, .064), (0, 1.065, .655, .060, .050, .066), (0, 1.036, .715, .049, .038, .056), (0, 1.008, .768, .041, .030, .046), (0, .990, .800, .037, .028, .036), (0, .982, .818, .024, .019, .024)]; f.add(loft(H, 26), .025)      # head
    f.add(ell((.044, 1.088, .638), (.020, .014, .028)), .016); f.add(ell((.0175, .998, .820), (.0065, .006, .009)), .008, 's'); f.add(rcone((.004, .971, .826), (.038, .983, .755), .0035, .0035), .006, 's'); f.add(ell((.062, 1.070, .660), (.012, .015, .018)), .012, 's')
    for n, x, z in LEG:
        b = 0 if n == 'fore' else 1; chain(f, [((x + .02, .52, z + .01), .068), ((x + .005, .40, z - .010 * b), .040), ((x, .325, z - .020 * b), .0285 + .004 * b)], .03); chain(f, [((x, .320, z - .022 * b), .0275), ((x, .190, z - .004 * b), .0195), ((x, .095, z), .0215)], .012); f.add(rcone((x, .085, z + .002), (x, .030, z + .020), .0215, .0275), .010); f.add(rcone((x, .055, z + .06), (x, -.01, z + .05), .004, .005), .006, 's')
    f.add(rcone((0, .80, -.55), (0, .60, -.62), .045, .030), .04)
    WOOL, SHADOW, DIRT, FACE, HOOF = map(lin, ('#efe5d0', '#cabb9c', '#cbb189', '#dfcbab', '#2e2720'))
    def paint(P, N):
        x, y, z = P.T; nz = fbm(x, y, z, 7., 3); c0 = cells(x, y, z, 11.); lock = sstep(.10, .55, c0[1] - c0[0]); f1 = fbm(x, y * 1.6, z, 55., 2); c = mix(SHADOW, WOOL, np.clip(.35 + .55 * lock + .25 * f1, 0, 1)); c = mix(c, DIRT, .30 * sstep(.72, .45, y) + .15 * sstep(.0, .6, nz)); bare = np.maximum(sstep(.565, .610, z + (y - 1.0) * .35) * (y > .92), sstep(.44, .40, y)); s = mix(FACE, lin('#a98a68'), .4 + .5 * nz); s = mix(s, lin('#6d4c40'), .80 * sstep(.785, .815, z)); s = mix(s, lin('#3b2a22'), .85 * spot(P, (.060, 1.071, .660), (.022, .017, .026))); s = mix(s, lin('#4a3028'), .8 * sstep(.007, .002, np.abs(y - .972 - (.826 - z) * .17)) * (z > .74) * (y > .95)); s = mix(s, lin('#2a1a16'), spot(P, (.0175, .998, .822), (.010, .009, .012))); s = mix(s, lin('#5b4636'), .35 * sstep(.35, .15, y) * (z < .5)); s = mix(s, HOOF, sstep(.058, .050, y)); return mix(c, s, bare)
    caps = {'body': ((0, .72, .24), (0, .73, -.42), .24), 'neck': ((0, .86, .40), (0, .98, .52), .11), 'head': ((0, 1.075, .60), (0, .99, .82), .065), 'tail': ((0, .74, -.58), (0, .62, -.62), .04)}
    for n, x, z in LEG: caps |= {n + 'AL': ((x + .02, .52, z), (x, .38, z), .062), n + 'BL': ((x, .28, z - .01), (x, .13, z), .034), n + 'CL': ((x, .05, z + .01), (x, .0, z + .03), .032)}
    m.body(f, caps, paint, near // 2, far // 2, lambda P: P + (sstep(.55, .66, P[:, 2]) * (P[:, 1] > .9) * 1.0)[:, None] * (P - np.array((0, 1.04, .68))), gloss=.0, power=6)
    m.part(*ball((.0525, 1.071, .660), .0130, .8, 4, 6), 'head', eye_of('#a9782e'), far=False, gloss=.95)
    q = np.linspace(0, 1, 5); C = np.stack([.055 + .115 * q, 1.095 - .02 * q - .045 * q ** 2, .600 - .030 * q], 1); P, N, T = ribbon(C, .030 * np.sin(np.clip(q * .78 + .20, 0, 1) * np.pi) ** .7, tw=(0, .3, 1)); m.part(P, N, T, 'earL', lambda P, N: mix(FACE, lin('#b98a74'), .5 * (N[:, 2] > 0)), far=True)
    # bell on a wooden collar
    P, N, T, _ = tube([(0, .800, .600), (0, .755, .610), (0, .725, .612), (0, .715, .612)], [.018, .026, .036, .030], 8); m.part(P, N, T, 'neck', lambda P, N: mix(lin('#b08b3a'), lin('#5a4420'), .5 + .5 * noise(P[:, 0], P[:, 1], P[:, 2], 60.)), half=False, gloss=.5, far=False)
    a = np.linspace(0, 2 * np.pi, 13); c0 = np.array((0, .925, .465)); D = np.stack([np.sin(a), -np.cos(a) * .66, .75 * np.cos(a)], 1); D /= np.linalg.norm(D, axis=1, keepdims=True); r = np.full(13, .02)
    for _ in range(40): r += np.maximum(f.at(c0 + D * r[:, None]) * -1, -.02) * .8
    C = c0 + D * (r + .012)[:, None]; bell = C[0] - np.array((0, .02, -.012)); m.parts[-1]['P'] += bell - np.array((0, .800, .600))
    P, N, T, _ = tube(C, np.full((13, 2), (.007, .013)), 4, cap=False); m.part(P, N, T, 'neck', lambda P, N: lin('#5b3d24') * np.ones((len(P), 1)), half=False, far=False)
    return m

# ---------------------------------------------------------------- marbled rock crab. Unit 1 = .1 m
def crab(near=1500, far=360, h=.0085):
    B = [('body', None, (0, .17, 0)), ('clawAL', 'body', (.20, .15, .17)), ('clawBL', 'clawAL', (.34, .12, .33)), ('clawAR', 'body', (-.20, .15, .17)), ('clawBR', 'clawAR', (-.34, .12, .33))]; LG = [(.22, .10, .62, .10), (.25, .02, .72, -.10), (.24, -.07, .68, -.32), (.19, -.14, .54, -.50)]      # hip x, z; tip x, z
    for i, (x, z, tx, tz) in enumerate(LG):
        for k, s in (('L', 1), ('R', -1)): B += [(f'leg{i}{k}', 'body', (s * x, .15, z))]
    m = Model('crab', .15, B); f = Field((-30 * h, -.02, -.60), (.86, .42, .62), h)
    f.add(inframe(ell((0, 0, 0), (.285, .095, .235)), frame((0, .185, .0), (0, -.10, 1))), .02); f.add(ell((0, .165, .10), (.255, .075, .125)), .05); f.add(rcone((0, .150, -.05), (0, .145, .12), .13, .15, (1.2, .6, 1)), .04)      # shell: broad square forehead
    for z in (.185, .125, .065): f.add(rcone((.245 + (z - .125) * -.10, .180, z), (.285 + (z - .125) * -.10, .190, z + .030), .020, .004), .012)      # teeth at the side
    f.add(rcone((.120, .195, .205), (.145, .235, .235), .020, .022), .012)
    f.add(rcone((.04, .245, -.10), (.15, .250, .03), .006, .006), .015, 's')
    def pt(i, q):
        x, z, tx, tz = LG[i]; d = np.array((tx - x, 0, tz - z)); K = [(x, .15, z), (x + d[0] * .38, .285, z + d[2] * .36), (x + d[0] * .74, .165, z + d[2] * .72), (tx, .0, tz)]; return K[q]
    for i in range(4): f.add(rcone(pt(i, 0), pt(i, 1), .044, .046, (1, 1, 1)), .02); f.add(rcone(pt(i, 1), pt(i, 2), .041, .029), .008); f.add(rcone(pt(i, 2), pt(i, 3), .026, .006), .008)
    f.add(rcone((.19, .15, .16), (.33, .165, .30), .045, .052), .02); f.add(rcone((.33, .15, .31), (.27, .11, .43), .058, .062), .015); f.add(ell((.245, .105, .455), (.062, .070, .075)), .02)      # claw
    f.add(rcone((.235, .135, .50), (.140, .100, .570), .034, .008), .010); f.add(rcone((.215, .075, .505), (.135, .072, .565), .026, .007), .008)
    VIO, GRN, YELL, TAN, DRK = map(lin, ('#3a2c34', '#4a5236', '#b7a35c', '#c79a68', '#17110f'))
    def paint(P, N):
        x, y, z = P.T; nz = fbm(x, y, z, 7., 3); w = .05 * noise(x, y, z, 9.); c = mix(VIO, GRN, .5 + .6 * nz); s = np.abs(np.sin((z + w) * 62 + 6 * np.abs(x))) ; net = sstep(.22, .05, s) * sstep(-.30, .25, noise(x, y, z, 14.)); c = mix(c, YELL, .75 * net * sstep(-.2, .4, N[:, 1])); c = mix(c, TAN, sstep(.0, -.6, N[:, 1]) * .8); cl = spot(P, (.235, .10, .47), (.15, .14, .15), .5); c = mix(c, mix(lin('#8a4a4a'), TAN, .4 + .4 * nz), cl * .75); c = mix(c, lin('#e2cfa6'), spot(P, (.140, .085, .565), (.045, .05, .045)))
        leg = sstep(.30, .36, x); b = np.abs(np.sin(np.hypot(x - .2, z) * 30)); c = mix(c, YELL, leg * .45 * sstep(.3, .1, b)); return mix(c, DRK, leg * sstep(.05, .0, y) * .7)
    caps = {'body': ((-.02, .17, .10), (0, .17, -.10), .22), 'clawAL': ((.22, .15, .19), (.32, .16, .29), .055), 'clawBL': ((.30, .13, .38), (.19, .09, .54), .075)}
    for i in range(4): caps[f'leg{i}L'] = [(tuple(np.array(pt(i, 0)) * .75 + np.array(pt(i, 1)) * .25), pt(i, 1), .045), (pt(i, 1), pt(i, 2), .045), (pt(i, 2), pt(i, 3), .035)]
    m.body(f, caps, paint, near // 2, far // 2, gloss=.42, power=6); m.part(*ball((.147, .240, .240), .0235, 1, 4, 6), 'body', lambda P, N: lin('#0b0a08') * np.ones((len(P), 1)), far=False, gloss=.95); return m

# ---------------------------------------------------------------- saddled bream: a silver oval with a black mark before the tail. Unit 1 = length
def fish(near=150, far=60, h=.010):
    m = Model('fish', .17, [('body', None, (0, 0, .12)), ('mid', 'body', (0, 0, .02)), ('tail', 'mid', (0, 0, -.22))]); f = Field((-14 * h, -.26, -.36), (.13, .26, .52), h); f.add(loft([(0, .0, .485, .012, .014, .014), (0, .0, .45, .034, .046, .044), (0, .004, .36, .058, .100, .092), (0, .008, .22, .070, .145, .135), (0, .006, .06, .062, .140, .135), (0, .0, -.12, .040, .090, .090), (0, .0, -.26, .020, .040, .040), (0, .0, -.34, .012, .034, .034)], 30), .01)
    def paint(P, N): x, y, z = P.T; e, t, r, s = feathers(-z + 2, y + 2, .040, .034); c = mix(lin('#cdd0c4'), lin('#4a4a33'), sstep(.0, .085, y + .02 * r)); c = mix(c, lin('#efeee4'), sstep(-.03, -.10, y)); c = c * (.90 + .16 * t)[:, None]; c = mix(c, lin('#2b2b1d'), .7 * sstep(.07, .12, y)); k = spot(P, (0, .012, -.235), (.2, .060, .034)); c = mix(c, lin('#0c0f12'), k); e = np.hypot(y - .030, z - .385); c = mix(c, lin('#e8d9a0'), sstep(.036, .030, e)); c = mix(c, (.003, .003, .003), sstep(.021, .016, e)); return mix(c, lin('#6d7f86'), .5 * sstep(.012, .004, np.abs(np.hypot(y - .01, z - .47) - .19)) * (z > .25))
    m.body(f, {'body': ((0, 0, .40), (0, 0, .12), .1), 'mid': ((0, 0, -.02), (0, 0, -.12), .1), 'tail': ((0, 0, -.27), (0, 0, -.40), .1)}, paint, near // 2, far // 2, gloss=.75)
    fin = lambda P, N: mix(lin('#a3a390'), lin('#565746'), .5 + .5 * np.sin((P[:, 1] * 90 + P[:, 2] * 40)))
    for b, (L, fr) in zip(('tail', 'body', 'mid'), (([(-.40, 0), (-.32, .034), (-.42, .10), (-.52, .165), (-.485, .06), (-.445, 0), (-.485, -.06), (-.52, -.165), (-.42, -.10), (-.32, -.034)], True), ([(.05, .14), (.25, .142), (.17, .215), (.02, .200), (-.16, .120), (-.17, .085)], True), ([(-.10, -.10), (.0, -.125), (-.05, -.165), (-.17, -.115), (-.17, -.070)], True))): P, N, T = plate(L, .004); m.part(P, N, T, b, fin, half=False, far=fr, gloss=.4)
    return m
# ---------------------------------------------------------------- bee. Unit 1 = its length. What has the gloss 1 is a wing: half clear in the game
def bee():
    m = Model('bee', .0165, [('body', None, (0, 0, 0)), ('wingL', 'body', (.09, .19, .10)), ('wingR', 'body', (-.09, .19, .10))]); HON, DRK = lin('#c08a34'), lin('#20160e')
    def egg(c, r, paint, turn=0., seg_=9, rings=6): P, N, T = ball((0, 0, 0), 1., 1, rings, seg_); r = np.array(r); c0, s0 = np.cos(turn), np.sin(turn); R = np.array([[1, 0, 0], [0, c0, -s0], [0, s0, c0]]); Q = (P[:, [1, 2, 0]] * r) @ R.T + np.array(c); M = N[:, [1, 2, 0]] / r; M = (M / np.linalg.norm(M, axis=1, keepdims=True)) @ R.T; m.part(Q, M, T, 'body', paint, half=False)
    def fur(P, N): n = noise(P[:, 0], P[:, 1], P[:, 2], 26.); return mix(lin('#a87838'), lin('#5a3c1e'), np.clip(.35 + .55 * n - .4 * N[:, 1], 0, 1))
    egg((0, -.01, -.20), (.195, .185, .30), lambda P, N: mix(mix(HON, DRK, sstep(-.25, .45, np.sin(P[:, 2] * 44))), DRK, .55 * sstep(-.38, -.49, P[:, 2])), .30); egg((0, .05, .13), (.200, .195, .195), fur, 0, 9, 6); egg((0, .00, .37), (.135, .125, .095), lambda P, N: mix(DRK, lin('#5d4426'), sstep(.1, .8, N[:, 1])), 0, 7, 4)
    P, N, T = plate([(.40, -.02), (.02, .02), (.16, .13), (.44, .15), (.70, .06), (.72, -.10), (.52, -.24), (.20, -.22)], .002, ((1, 0, 0), (0, 0, 1))); m.part(P + np.array((.09, .20, .10)), N, T, 'wingL', lambda P, N: mix(lin('#f4f0e4'), lin('#b9b09c'), sstep(.75, 1., np.abs(np.sin(P[:, 0] * 14 + P[:, 2] * 9)))), gloss=1.); return m
ALL = dict(sheep=sheep, crab=crab, fish=fish, bee=bee)
if __name__ == '__main__':
    for n in sys.argv[1:] or ALL:
        m = ALL[n]().make(320); P = m.o['P']; c = (P.min(0) + P.max(0)) / 2; r = np.linalg.norm(P.max(0) - P.min(0)); V = [(c + r * np.array(d), c, 28) for d in ((1.5, .6, 1.2), (2., .1, 0), (-1.1, .8, -1.5), (.1, .35, 1.9), (.3, 1.9, .2))]; hd = np.array((.0, 1.04, .68)) if n == 'sheep' else c; V.append((hd + np.array((.5, .18, .6)) * r * (.8 if n == 'sheep' else 1), hd, 26)); m.show(WORK + f'/{n}.jpg', V, (520, 400)); Image.fromarray((srgb(m.img) * 255).astype(np.uint8)).save(WORK + f'/{n}_tex.png')
