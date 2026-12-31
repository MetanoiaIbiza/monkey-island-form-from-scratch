"""Farm hen and cock of the island. Unit 1 m = the bird is .47 high, SIZE makes it smaller. Faces +z"""
from life_kit import *
COCK = False
def bones(k):
    B = [('body', None, (0, .50, -.02)), ('neck', 'body', (0, .62, .17)), ('head', 'neck', (0, .885, .285)), ('tail', 'body', (0, .62, -.32))]
    for a, s in (('L', 1), ('R', -1)): B += [('wing' + a, 'body', (s * .150, .62, .10)), ('legA' + a, 'body', (s * .085, .43, -.03)), ('legB' + a, 'legA' + a, (s * .085, .225, .015)), ('footE' + a, 'legB' + a, (s * .085, .030, -.005))]
    return B
EYE = (.0445, .915, .322); ER = .0125
TOES = [(-.42, .115), (.05, .135), (.52, .110), (3.05, .055)]
def field(cock, h=.0072):
    f = Field((-34 * h, -.02, -.72), (.30, 1.10, .52), h); t = .06 if cock else 0
    # body like a boat: full breast in front, back to the tail in one hollow line
    f.add(loft([(0, .58, .305, .020, .03, .03), (0, .575, .270, .080, .085, .095), (0, .565, .200, .135, .125, .150), (0, .545, .090, .172, .135, .185), (0, .530, -.040, .186, .130, .195), (0, .530, -.170, .176, .128, .180), (0, .550, -.290, .138, .125, .150), (0, .595, -.390, .088, .110, .115), (0, .640, -.450, .045, .080, .080)], 40), .02)
    f.add(loft([(0, .60, .140, .120, .10, .14), (0, .69, .195, .098, .085, .10), (0, .775, .240, .072, .066, .075), (0, .85, .270, .054, .052, .056), (0, .90, .290, .047, .044, .048)], 24), .055)      # neck, wide below: the long feathers of the hackle
    f.add(ell((0, .912, .310), (.0460, .046, .060)), .025); f.add(ell((0, .890, .335), (.034, .032, .042)), .02)
    f.add(rcone((0, .902, .362), (0, .888, .420), .0190, .0050, (.80, 1.1, 1)), .012); f.add(rcone((0, .880, .360), (0, .876, .404), .0130, .0040, (.85, .7, 1)), .008); f.add(rcone((.022, .8885, .420), (.024, .8855, .365), .0022, .0022), .003, 's')      # beak with the gap between its halves
    # the tail: a steep fan, narrow from behind like a roof
    q = [((0, .66, -.36), (0, .815, -.560 - t)), ((0, .64, -.36), (0, .735, -.610 - t)), ((0, .68, -.34), (0, .870, -.490 - t))] if not cock else [((0, .66, -.36), (0, .82, -.50)), ((0, .65, -.36), (0, .75, -.54)), ((0, .68, -.33), (0, .87, -.44))]
    for a, b in q: f.add(inframe(ell((0, 0, 0), (.030, .055, .175 if not cock else .13)), frame(tuple((np.array(a) + b) / 2), tuple(np.array(b) - a))), .045)
    # wing, lies on the side, its tip a little away from the body
    f.add(inframe(ell((0, 0, 0), (.034, .108, .225)), frame((.158, .575, -.055), (-.16, .10, -1))), .018); f.add(inframe(ell((0, 0, 0), (.020, .050, .13)), frame((.128, .600, -.235), (-.30, .22, -1))), .02)
    f.add(rcone((.092, .43, -.03), (.086, .265, .010), .100, .040, (.9, 1, 1.15)), .05)      # thigh with its feathers
    chain(f, [((.085, .255, .012), .022), ((.085, .150, .010), .0150), ((.085, .040, -.004), .0165)], .02); f.add(ell((.085, .024, .002), (.020, .016, .024)), .012)
    for a, l in TOES: e = (.085 + np.sin(a) * l, .010, .0 + np.cos(a) * l); m = (.085 + np.sin(a) * l * .5, .021, np.cos(a) * l * .5); f.add(rcone((.085, .020, .0), m, .0125, .0110), .008); f.add(rcone(m, e, .0110, .0075), .005); f.add(rcone(e, (.085 + np.sin(a) * (l + .022), .006, np.cos(a) * (l + .022)), .0065, .0020), .004)
    return f
def painter(cock):
    RUST, GOLD, HONEY, DARK, BLACK, HORN, SKIN, GREEN = map(lin, (('#8c3f16', '#c98a30', '#d9a548', '#3a1a0c', '#0f100e', '#8c7a4a', '#b5281c', '#16352c') if cock else ('#9a5a2a', '#c99a58', '#dcb67c', '#4a2a16', '#17120f', '#a08a56', '#a83a2c', '#231c18')))
    def paint(P, N):
        x, y, z = P.T; nz = fbm(x, y, z, 14., 3); body = np.array((0, .55, 0)); th = np.arctan2(x, y - .52)
        # which part: neck, wing, tail, thigh, leg, head
        ax = sstep(.66, .74, y + (z - .22) * .55) * (z > .10); leg = sstep(.262, .235, y); head = sstep(.858, .885, y + .15 * (z - .3)) * (z > .2); face = head * sstep(.300, .322, z) * sstep(.945, .925, y); beak = sstep(.356, .366, z) * (y < .925) * (y > .8)
        wq = (P - np.array((.158, .575, -.055))) @ frame((0, 0, 0), (-.16, .10, -1))[1]; wing = sstep(1.04, .96, np.sqrt((wq[:, 1] / .108) ** 2 + (wq[:, 2] / .232) ** 2)) * sstep(.118, .135, x + .25 * np.maximum(-z - .1, 0)); tail = sstep(-.36, -.44, z - .3 * (y - .66)) * sstep(.54, .66, y + .25 * (z + .45))
        # flow of the feathers in each part
        u, v, w, l = -z * 1.0 - (y - .5) * .25 + .006 * noise(x, y, z, 22.), np.arctan2(x, y - .52) * .19 + .006 * noise(z, x, y, 22.), .027, .026
        e, t, r, sh = feathers(u + 2, v + 4, w, l); c = mix(RUST, GOLD, .22 + .25 * r + .30 * nz); c = c * (.80 + .34 * t)[:, None]; c = mix(c, DARK, .42 * sstep(.22, .04, e)); c = mix(c, HONEY, .22 * sstep(.25, .05, sh)); belly = sstep(.42, .34, y) * (1 - leg); c = mix(c, mix(RUST, DARK, .45) if cock else mix(HONEY, RUST, .25), belly * .7)
        e2, t2, r2, s2 = feathers(wq[:, 2] + 3 + .005 * noise(x, y, z, 25.), wq[:, 1] + 3, .026, .034, 5.); cw = mix(RUST, DARK if cock else GOLD, (.25 + .4 * r2)); cw = cw * (.76 + .40 * t2)[:, None]; cw = mix(cw, BLACK, .50 * sstep(.22, .03, e2)); q = sstep(.00, .05, wq[:, 2] - .5 * wq[:, 1] - .02) * sstep(.045, .02, wq[:, 1])      # long feathers of the folded wing: lines to the tip
        ln = np.abs(((wq[:, 1] * 46 + wq[:, 2] * 3.) % 1) - .5) * 2; long_ = mix(mix(RUST, DARK, .35), GOLD, .30 * ln); long_ = mix(long_, BLACK, .85 * sstep(.84, .97, ln)); cw = mix(cw, mix(GREEN, long_, .15) if cock else long_, q); c = mix(c, cw, wing)
        # hackle: narrow, long, gold with a dark line
        a = np.arctan2(x, (z - .20) - (y - .70) * .45); hk = np.abs(((a * 5.2 + .8 * noise(x, y, z, 9.)) % 1) - .5) * 2; ch = mix(GOLD, HONEY, sstep(.70, .88, y)) * (.78 + .30 * hk)[:, None]; ch = mix(ch, mix(RUST, BLACK, .6), .8 * sstep(.30, .08, hk) * sstep(.90, .72, y)); c = mix(c, ch, ax)
        tl = np.abs((((np.arctan2(y - .60, -z - .30)) * 9.) % 1) - .5) * 2; ct = mix(BLACK, GREEN, .55 * tl); ct = ct if cock else mix(ct, RUST, .20 + .25 * sstep(.4, .9, tl)); ct = mix(ct, BLACK, .7 * sstep(.82, .97, tl)); c = mix(c, ct, tail)
        sc = .5 + .5 * np.sin(y * 420) * np.sign(np.sin(np.arctan2(x - .085, z) * 3)); cl = mix(lin('#b99a4c'), lin('#8a6e34'), .5 * sc * (np.abs(np.arctan2(x - .085, z)) < 1.2)); cl = mix(cl, lin('#4a3c22'), sstep(-.1, -.8, N[:, 1]) * .5); c = mix(c, cl, leg)
        c = mix(c, mix(SKIN, lin('#d2705a'), .35 + .4 * nz), face); bk = mix(HORN, lin('#d9c48c'), sstep(.37, .42, z)); bk = mix(bk, lin('#2a2016'), spot(P, (.013, .9045, .378), (.005, .003, .007))); bk = bk * (1 - .6 * sstep(.0032, .0010, np.abs(y - .8870)) * (z > .366))[:, None]; c = mix(c, bk, beak); ear = spot(P, (.043, .888, .298), (.02, .014, .012)); c = mix(c, lin('#e9ddc4'), ear)
        return np.clip(c * (1 + .16 * nz)[:, None], 0, 1)
    def red(P, N): n = fbm(P[:, 0], P[:, 1], P[:, 2], 60., 2); return mix(lin('#c02a1c'), lin('#8a1710'), .4 + .5 * n)
    def sickle(P, N):
        k = np.abs(P[:, 0]); s = np.linalg.norm(P - np.array((0, .66, -.36)), axis=1); b = .5 + .5 * np.sin(s * 260 + k * 90); return mix(lin('#0b1512'), lin('#1f5a48'), .35 + .3 * b * sstep(.0, .3, s))
    return paint, red, sickle
def eye(P, N): d = np.linalg.norm(N[:, 1:] - np.array((.0, .1)), axis=1); return mix(mix(lin('#d8741c'), lin('#7a3008'), sstep(.45, .78, d)), (.004, .004, .004), sstep(.46, .38, d))
def ribbon(path, wid, n_side=2, tw=(1, 0, 0)):
    """a curved feather: two layers"""
    C = np.array(path, float); n = len(C); tg = np.gradient(C, axis=0); tg /= np.linalg.norm(tg, axis=1, keepdims=True); sd = np.cross(np.array(tw, float), tg); sd /= np.linalg.norm(sd, axis=1, keepdims=True); nr = np.cross(tg, sd); P = []; N = []; T = []
    for s in (1, -1):
        b = len(P)
        for i in range(n):
            for j in (-1, 0, 1): P.append(C[i] + sd[i] * wid[i] * j + nr[i] * s * (.0045 if j == 0 else .0006)); v = nr[i] * s + sd[i] * j * .35; N.append(v / np.linalg.norm(v))
        for i in range(n - 1):
            for j in range(2): a = b + i * 3 + j; T += [(a, a + 1, a + 3), (a + 1, a + 4, a + 3)] if s > 0 else [(a, a + 3, a + 1), (a + 1, a + 3, a + 4)]
    P, N, T = np.array(P), np.array(N), np.array(T); w = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); f = (w * N[T].mean(1)).sum(1) < 0; T[f] = T[f][:, ::-1]; return P, N, T
def make(cock=False, near=1700, far=380):
    m = Model('cock' if cock else 'hen', .50 if cock else .43, bones(cock)); f = field(cock); paint, red, sickle = painter(cock)
    caps = {'body': ((0, .53, .14), (0, .54, -.22), .19), 'neck': ((0, .70, .20), (0, .82, .255), .085), 'head': ((0, .905, .30), (0, .895, .40), .055), 'tail': ((0, .70, -.42), (0, .80, -.56), .09)}
    for k, s in (('L', 1), ('R', -1)): M = lambda p: mirx(p, s); caps |= {'wing' + k: (M((.190, .60, .06)), M((.155, .60, -.27)), .045), 'legA' + k: (M((.090, .38, -.02)), M((.086, .29, .0)), .075), 'legB' + k: (M((.085, .20, .012)), M((.085, .08, .0)), .024), 'footE' + k: ([(M((.085, .02, .0)), M((.085 + np.sin(a) * l, .01, np.cos(a) * l)), .022) for a, l in TOES])}
    def warp(P): q = P.copy(); hd = sstep(.80, .90, P[:, 1]); q += (hd * 1.5)[:, None] * (P - np.array((0, .90, .33))); ft = sstep(.06, .03, P[:, 1]); q += (ft * .7)[:, None] * (P - np.array((.085, .02, 0))); return q
    m.body(f, caps, paint, near // 2, far // 2, warp, gloss=.12, power=6); m.part(*ball(EYE, ER, .8, 4, 7), 'head', eye, far=False, gloss=.95)
    # comb and wattles: thin red skin
    k = 1.45 if cock else 1.; z0, y0 = .322, .945; teeth = 5; L = [(z0 - .01, y0 + .012 * k)]; L += [(z0 + .058, y0 - .030), (z0 + .064, y0 - .006)]
    for i in range(teeth): c = z0 + .048 - i * .025 * (.9 + .1 * k); hh = (.022, .036, .042, .038, .026)[i] * k; L += [(c, y0 + .002 + hh), (c - .0125, y0 + .002 + hh * .45)]
    L += [(z0 - .080, y0 + .004), (z0 - .055, y0 - .020)]; P, N, T = plate(L, .0085 * k ** .5, bend=lambda P: P + np.stack([.010 * np.sin((P[:, 2] - z0) * 60) * np.clip((P[:, 1] - y0) * 20, 0, 1), 0 * P[:, 0], 0 * P[:, 0]], 1)); m.part(P, N, T, 'head', red, half=False, gloss=.25)
    w = .8 * k; L = [(.0, -.022 * w)] + [(np.sin(a) * .017 * w, -.024 * w - np.cos(a) * .026 * w * (1.0 if np.cos(a) > 0 else .8)) for a in np.linspace(0, 2 * np.pi, 9)[:-1]]; P, N, T = plate(L, .0055, at=(.017, .872, .357)); m.part(P, N, T, 'head', red, gloss=.25)
    if cock:      # the long bent feathers of the tail
        for i, (x, l, up, wd) in enumerate(((.012, .58, 1.22, .034), (.024, .50, 1.00, .034), (.036, .42, .76, .032), (.022, .44, 1.44, .032), (.046, .34, .50, .028), (.050, .27, .24, .024))):
            q = np.linspace(0, 1, 8); a = up + .30 - q * (1.75 + .45 * up); step = l / 7; C = np.cumsum(np.stack([0 * q + .003 * np.sign(x), np.sin(a) * step, -np.cos(a) * step], 1), 0) + np.array((x, .665 - .012 * i, -.385)); m.part(*ribbon(C, wd * np.sin(np.clip(q * .92 + .12, 0, 1) * np.pi) ** .6), 'tail', sickle, gloss=.35, far=i < 3)
    return m
V6 = [((1.7, .75, 1.3), (0, .50, -.05), 38), ((.62, .98, .95), (0, .84, .27), 26), ((2.2, .55, -.2), (0, .48, -.08), 32), ((-1.2, 1.1, -1.7), (0, .50, -.05), 36), ((.0, .62, 2.2), (0, .50, 0), 34), ((.5, 2.4, .2), (0, .4, -.05), 34)]
if __name__ == '__main__':
    for c, n in ((False, 'hen'), (True, 'cock')): m = make(c).make(384); m.show(WORK + f'/{n}.jpg', V6); m.show(WORK + f'/{n}_far.jpg', V6[:2], far=True, wire=1); Image.fromarray((srgb(m.img) * 255).astype(np.uint8)).save(WORK + f'/{n}_tex.png')
