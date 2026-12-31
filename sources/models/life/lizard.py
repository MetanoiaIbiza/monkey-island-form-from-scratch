"""Wall lizard of the Pityusic islands (sargantana). Unit 10 cm, on the ground, faces +z"""
from life_kit import *
from scipy.ndimage import gaussian_filter
EYE = (.0615, .1560, .818); ER = .0215
B = [('body', None, (0, .115, .30)), ('chest', 'body', (0, .115, .34)), ('head', 'chest', (0, .125, .66)), ('hip', 'body', (0, .108, .06)), ('tail1', 'hip', (0, .095, -.16)), ('tail2', 'tail1', (0, .070, -.44)), ('tail3', 'tail2', (0, .046, -.76)), ('tail4', 'tail3', (0, .030, -1.04))]
SHO, ELB, WRI = (.080, .110, .490), (.205, .132, .420), (.250, .028, .540); HIP, KNE, ANK = (.066, .104, -.030), (.212, .140, .100), (.262, .030, -.055)
for k, s in (('L', 1), ('R', -1)): B += [('armA' + k, 'chest', mirx(SHO, s)), ('armB' + k, 'armA' + k, mirx(ELB, s)), ('handE' + k, 'armB' + k, mirx(WRI, s)), ('legA' + k, 'hip', mirx(HIP, s)), ('legB' + k, 'legA' + k, mirx(KNE, s)), ('footE' + k, 'legB' + k, mirx(ANK, s))]
FING = [(WRI, a, l) for a, l in ((-.95, .075), (-.42, .105), (.05, .120), (.50, .112), (1.05, .080))]; TOES = [(ANK, a, l) for a, l in ((-.55, .080), (-.05, .120), (.36, .165), (.74, .195), (1.45, .110))]
def tip(o, a, l, lift=.0): return (o[0] + np.sin(a) * l, .0105 + lift, o[2] + np.cos(a) * l)
def field(h=.0062):
    f = Field((-46 * h, -.012, -1.36), (.50, .30, 1.06), h)
    f.add(loft([(0, .118, 1.000, .010, .008, .008), (0, .121, .985, .031, .022, .020), (0, .127, .940, .050, .036, .030), (0, .134, .880, .064, .046, .038), (0, .139, .815, .078, .052, .046), (0, .137, .745, .088, .053, .054), (0, .129, .685, .086, .050, .054), (0, .122, .610, .078, .048, .052), (0, .116, .520, .092, .052, .066), (0, .110, .400, .116, .057, .080), (0, .106, .250, .132, .060, .086), (0, .104, .100, .120, .057, .080), (0, .101, -.020, .090, .051, .062), (0, .096, -.130, .064, .045, .046), (0, .084, -.260, .056, .041, .040), (0, .070, -.440, .046, .036, .034), (0, .057, -.620, .037, .030, .029), (0, .044, -.800, .028, .024, .024), (0, .032, -1.000, .019, .017, .017), (0, .022, -1.180, .011, .011, .011), (0, .016, -1.320, .005, .005, .005)], 90), .01)
    f.add(ell((.050, .166, .826), (.026, .014, .040)), .016)                       # brow above the eye
    f.add(ell((.070, .118, .720), (.030, .036, .048)), .02)                        # cheek
    f.add(ell((.090, .134, .685), (.007, .013, .011)), .008, 's')                   # ear
    f.add(rcone((.030, .112, .985), (.092, .117, .745), .0035, .0035), .004, 's')    # line of the mouth
    f.add(ell((.0165, .131, .990), (.0045, .0045, .0050)), .004, 's')                 # nostril
    f.add(ell(EYE, (.017, .0235, .0255)), .008, 's')                               # socket
    chain(f, [(SHO, .036), ((.150, .132, .440), .029), (ELB, .024)], (.03, .015)); chain(f, [(ELB, .0235), ((.232, .085, .480), .0225), (WRI, .0195)], .012)
    chain(f, [(HIP, .046), ((.140, .136, .040), .042), (KNE, .031)], (.035, .02)); chain(f, [(KNE, .030), ((.244, .085, .020), .028), (ANK, .0220)], .014)
    f.add(ell((WRI[0], .017, WRI[2] + .018), (.026, .014, .029)), .016); f.add(ell((ANK[0] + .006, .017, ANK[2] + .020), (.026, .014, .037)), .016)
    for o, a, l in FING + TOES:
        n = (o[0] + np.sin(a) * .018, .015, o[2] + .014 + np.cos(a) * .018); e = tip(o, a, l); m = tuple((np.array(n) + np.array(e)) / 2 + np.array((0, .0075, 0))); f.add(rcone(n, m, .0082, .0074), .005); f.add(rcone(m, e, .0074, .0052), .004); f.add(rcone(e, tip(o, a, l + .018, -.004), .0052, .0018), .003)
    return f
def paint(P, N):
    x, y, z = P.T; a = np.arctan2(x, y - np.interp(z, [-1.32, -.8, -.44, -.13, .1, .5, .7, 1.0], [.014, .040, .062, .082, .094, .100, .118, .118])); up = N[:, 1]; s = z; nz = fbm(x, y, z, 9., 3); fine = noise(x, y, z, 70.)
    GREEN, OLIVE, BLUE, TURQ, DARK, BELLY, BROWN = map(lin, ('#6c8f4c', '#7b8450', '#38779c', '#46998c', '#1c1a14', '#c9d8b4', '#7c6a45'))
    leg0 = sstep(.120, .150, x) * ((z > .36) | (z < .16)) * (z < .75); side = sstep(.95, 1.45, a + .10 * nz); low = sstep(1.75, 2.15, a + .06 * nz); tail = sstep(-.05, -.45, z); head = sstep(.62, .74, z)
    c = mix(GREEN, TURQ, .45 * sstep(-.5, .5, fbm(x, y, z, 4., 2)) * (1 - head) + .45 * tail); c = mix(c, mix(OLIVE, BROWN, .35), head * .75); c = mix(c, mix(BLUE, TURQ, .35 + .4 * tail), side); c = mix(c, mix(BELLY, BLUE, .28 + .35 * sstep(-.2, .5, nz)), low)
    # dark drawing: a broken line on the back, two rows of net beside it, spots on the flank
    w = .020 * noise(x, y, z, 13.) + .010 * noise(x, y, z, 37.); wide = np.clip(np.interp(z, [-1.3, -.13, .25, .6], [.10, .62, 1, .75]), .1, 1); X = np.abs(x) / wide; zz = z + .05 * noise(x, y, z, 11.)
    mid = sstep(.020, .008, np.abs(X + w * .6)) * sstep(-.35, .15, noise(x * 0, y * 0, z, 27.) + .1); r1 = sstep(.027, .012, np.abs(X - .052 - .016 * np.sin(zz * 47) - w)) * sstep(-.45, .05, np.sin(zz * 47 + 1.2) + .7 * nz); cel = cells(x * 1.0, y * 1.2, z * .8, 27.); net = sstep(.26, .08, cel[1] - cel[0]) * sstep(.62, .95, a) * (1 - sstep(1.75, 2.0, a))
    body = (1 - head) * sstep(-1.2, -.35, z) * (1 - leg0); d = np.maximum(np.maximum(mid * .8, r1 * .85), net * .9) * body * (1 - .55 * tail); ring = sstep(.35, .95, np.sin(z * 118)) * tail * .30
    # legs: olive with light drops
    leg = leg0; lc = mix(OLIVE, BROWN, .5) * (.85 + .3 * nz)[:, None]; dc = cells(x, y, z, 34.); lc = mix(lc, lin('#a9c28a'), sstep(.34, .16, dc[0]) * .75); lc = mix(lc, lin('#4a4636'), sstep(.0, .5, -up)); c = mix(c, lc, leg); c = mix(c, DARK, np.clip(d + ring, 0, .92) * (1 - leg))
    # plates of the head, lips
    hp = cells(x, y * .6, z, 25.); c = c * (1 - .42 * head * sstep(.17, .03, hp[1] - hp[0]) * sstep(.1, .5, up))[:, None]; lip = head * sstep(.128, .118, y) * sstep(.70, .76, z); c = mix(c, lin('#bfcaa0'), lip * .55); c = mix(c, DARK, head * sstep(.012, .004, np.abs(y - .1165 + (z - .985) * -.004)) * sstep(.735, .76, z) * .7 * (x > .012)); c = mix(c, DARK, spot(P, (.090, .134, .685), (.010, .015, .013)) * .85)
    # small scales: rows across the body, rings on the tail
    sc = .5 + .5 * np.sin(z * 330) * np.sin(a * 46 + np.floor(z * 330 / np.pi) * 1.57); k = 1 + .22 * (sc - .5) * (1 - head) + .10 * fine; return np.clip(c * k[:, None], 0, 1) * 1.05
def eye(P, N):
    d = np.linalg.norm(N[:, 1:] - np.array((.05, .12)), axis=1); return mix(mix(lin('#b5702a'), lin('#5b2c10'), sstep(.30, .62, d)), (.004, .004, .004), sstep(.34, .26, d))
def make(near=1500, far=360):
    m = Model('lizard', .115, B); f = field(); caps = {'body': ((0, .11, .13), (0, .11, .33), .11), 'chest': ((0, .11, .37), (0, .12, .60), .10), 'head': ((0, .13, .72), (0, .12, .98), .09), 'hip': ((0, .10, .05), (0, .10, -.10), .09), 'tail1': ((0, .09, -.20), (0, .076, -.38), .055), 'tail2': ((0, .065, -.48), (0, .050, -.70), .042), 'tail3': ((0, .042, -.80), (0, .032, -.98), .030), 'tail4': ((0, .026, -1.08), (0, .018, -1.30), .024)}
    for k, s in (('L', 1), ('R', -1)): M = lambda p: mirx(p, s); caps |= {'armA' + k: (M((.115, .12, .465)), M((.18, .13, .43)), .028), 'armB' + k: (M((.215, .115, .44)), M((.244, .05, .52)), .024), 'handE' + k: ([(M(WRI), M(tip(*q)), .020) for q in FING]), 'legA' + k: (M((.105, .118, .0)), M((.18, .138, .075)), .040), 'legB' + k: (M((.222, .12, .075)), M((.255, .05, -.02)), .030), 'footE' + k: ([(M(ANK), M(tip(*q)), .022) for q in TOES])}
    def warp(P):      # the head and the toes keep more triangles
        q = P.copy(); hd = sstep(.62, .75, P[:, 2]); q += (hd * .9)[:, None] * (P - np.array((0, .13, .82))); tl = sstep(.045, .025, P[:, 1]) * sstep(.20, .24, P[:, 0]); c = np.where(P[:, 2:3] > .3, np.array([WRI]), np.array([ANK])); q += (tl * 1.0)[:, None] * (P - c); q[:, 0] += .0; return q
    m.body(f, caps, paint, near // 2, far // 2, warp, gloss=.30); m.part(*ball(EYE, ER, .92, 4, 7), 'head', eye, far=False, gloss=.95); return m
if __name__ == '__main__':
    t = time.time(); m = make().make(448); s = .1; V6 = [((1.5, 1.1, 1.6), (0, .08, .1), 40), ((.55, .42, 1.55), (0, .12, .80), 26), ((0, 3.2, -.1), (0, 0, -.15), 44), ((1.6, .14, .85), (.0, .12, .72), 24), ((-1.6, .7, -1.2), (0, .08, -.2), 40), ((2.2, .5, .0), (0, .08, .0), 42)]; m.show(WORK + '/lizard.jpg', V6); m.show(WORK + '/lizard_far.jpg', V6[:2], far=True, wire=1); Image.fromarray((srgb(m.img) * 255).astype(np.uint8)).save(WORK + '/lizard_tex.png'); print(f'{time.time() - t:.0f} s')
