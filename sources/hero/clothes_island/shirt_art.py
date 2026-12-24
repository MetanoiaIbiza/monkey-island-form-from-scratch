# the print of the shirt: engineered per pattern piece, own design. atlas is 1.25 m x 1.25 m
from ornament import *
SZ = 1.25
# piece -> offset (atlas metres) that is added to the pattern coordinates
OFF = dict(Br=(.625 - 1.3, .010 - .822), Bl=(.625 - 1.3, .010 - .822), Fl=(.935 - .02 + .004, .010 - .822), Fr=(.315 + .02 - .004, .010 - .822), Sl=(.232 - 2.4, .754 - .938), Sr=(.232 + .462 - 2.95, .754 - .938), C=(.022, 1.032 - 2.0))
SLEEVE = .178      # length of the sleeve pattern below the top of the cap (m), also used by the cut in shirt.py
BOX = dict(B=(-.306, .814, .306, 1.562), Fl=(.012, .814, .322, 1.562), Fr=(-.322, .814, -.012, 1.562), Sl=(-.228, -.270, .228, .012), Sr=(-.228, -.270, .228, .012))
def uv(piece, p): return (np.asarray(p) + np.array(OFF[piece])) / SZ
# ---------------------------------------------------------------- fields
def f_acanthus(g, w, h, bg='black', cell=.150, c='gold', eye='rust', hi='light', lo='shade', o='out', drops='tealp', ox=0., oy=0., eye2='blue'):
    """large leafy volutes in mirrored pairs"""
    g.rect(-w, -h, w, h, bg); nx, ny = int(w / cell / 2) + 2, int(h / cell / 2) + 2
    for j in range(-ny, ny + 1):
        for i in range(-nx, nx + 1):
            x, y = (i + .5 * (j % 2)) * cell + ox, j * cell * .74 + oy
            if abs(x) > w / 2 + cell or abs(y) > h / 2 + cell: continue
            for s in (1, -1): g.push(x, y, 0, s, 1); scroll(g, cell * .245, 0, cell * .205, 205, 1.45, 1, eye=eye if (i + j) % 2 else eye2, c=c, hi=hi, lo=lo, o=o, lead=(cell * .01, -cell * .30)); g.pop()
            acanth(g, (x, y - cell * .30), 90, cell * .40, cell * .080, 0, c, hi, lo, o, 4)
            for k in (-1, 0, 1): drop(g, x + k * cell * .035, y + cell * (.205 - .03 * abs(k)), cell * (.13 - .035 * abs(k)), 90 - k * 34, drops, o)
def f_engraved(g, w, h, cell=.112, bg='#A8832F', c='#DCBD60', hi='#F6E8B0', lo='#8A6626', o='#33240C', ox=0., oy=0., eyes=('tealp', 'rust')):
    """gold on gold: light acanthus volutes with dark engraving, the ground between them filled with small curls and dots"""
    g.rect(-w, -h, w, h, bg); nx, ny = int(w / cell / 2) + 2, int(h / cell / 2) + 2; rg = np.random.default_rng(3); q = cell * .115
    for j in range(-int(h / q) - 1, int(h / q) + 2):          # ground: small curls
        for i in range(-int(w / q) - 1, int(w / q) + 2):
            x, y = (i + .5 * (j % 2)) * q, j * q * .86
            if abs(x) > w / 2 + q or abs(y) > h / 2 + q: continue
            P, _, _ = spiral(x, y, q * .44, rg.uniform(0, 360), 1.15, 1 if (i + j) % 2 else -1, .15, 16); g.line(smooth(P[::2], False), '#5E441A', cell * .0105); g.dot(*P[-1].tolist(), cell * .011, '#D9BB62')
    for j in range(-ny, ny + 1):
        for i in range(-nx, nx + 1):
            x, y = (i + .5 * (j % 2)) * cell + ox, j * cell * .585 + oy
            if abs(x) > w / 2 + cell or abs(y) > h / 2 + cell: continue
            for s in (1, -1):
                g.push(x, y, 0, s, 1); scroll(g, cell * .262, 0, cell * .205, 205, 1.5, 1, eye=eyes[(i + j) % 2], c=c, hi=hi, lo=lo, o=o, lead=(cell * .01, -cell * .30), leaves=7)
                for a_, L_ in ((96, .30), (52, .26)): acanth(g, (cell * .05, cell * .10), a_ - 40, cell * L_, cell * L_ * .24, 62, c, hi, lo, o, 3)
                g.pop()
            acanth(g, (x, y - cell * .31), 90, cell * .50, cell * .098, 0, c, hi, lo, o, 4)
            for k in (-1, 0, 1): drop(g, x + k * cell * .032, y + cell * (.215 - .03 * abs(k)), cell * (.110 - .026 * abs(k)), 90 - k * 34, 'cream' if k == 0 else 'slate', o)
def f_filigree(g, w, h, bg='teal', c2='cream', cell=.078, ox=0., oy=0.):
    """mint field, wide open, with fine gold tendrils and drops"""
    g.rect(-w, -h, w, h, bg); nx, ny = int(w / cell / 2) + 2, int(h / cell / 2) + 2
    for j in range(-ny, ny + 1):
        for i in range(-nx, nx + 1):
            x, y = (i + .5 * (j % 2)) * cell + ox, j * cell * .80 + oy; k = cell * .74
            for s in (1, -1):
                P, _, _ = spiral(x + s * k * .24, y + k * .06, k * .20, 268, 1.35, s, .10, 48); S = smooth(np.concatenate([[[x, y - k * .42], [x + s * k * .05, y - k * .24]], P[::4]]), False); g.line(S, 'deep', .0024, .8); g.line(S, 'gold', .0015); g.dot(*P[-1].tolist(), k * .050, 'gold')
                for b, a, L in (((x + s * k * .11, y - k * .15), -20, .24), ((x + s * k * .36, y - k * .11), 24, .19), ((x + s * k * .45, y + k * .07), 72, .15)): q, rb = leaf(b, a if s > 0 else 180 - a, k * L, k * L * .23, 60 * s, 2); g.line(q, 'deep', .0010, .8); g.fill(q, 'gold')
            drop(g, x, y + k * .62, k * .27, -90, c2, 'deep'); g.dot(x, y - k * .45, k * .038, 'deep'); g.dot(x, y - k * .45, k * .026, 'light')
            for a in (-.13, .13): g.dot(x + a * k, y + k * .34, k * .018, 'deep')
def f_lattice(g, w, h, bg='blue', c='gold', cell=.040, dia='navy', star='cream'):
    g.rect(-w, -h, w, h, bg); n = int((w + h) / cell) + 3
    for lw, cc in ((.0032, 'out'), (.0019, c)):
        for i in range(-n, n + 1):
            for s in (1, -1): g.line(polyg([(i * cell - s * 2, -2 * 1.25), (i * cell + s * 2, 2 * 1.25)], False), cc, lw, cap=False)
    H = cell * 1.25
    for j in range(-int(h / H) - 1, int(h / H) + 2):
        for i in range(-int(w / cell) - 1, int(w / cell) + 2):
            for q in (0, 1):
                x, y = (i + .5 * q) * cell, (j + .5 * q) * H
                if abs(x) < w / 2 + cell and abs(y) < h / 2 + H: g.dot(x, y, cell * .10, 'light'); g.push(x, y + H / 2); g.fill(polyg([(math.cos(a * math.pi / 4) * cell * (.20 if a % 2 == 0 else .07), math.sin(a * math.pi / 4) * cell * (.24 if a % 2 == 0 else .08)) for a in range(8)]), star); g.pop()
def f_ovals(g, w, h, bg='black', cell=.088, ox=0., oy=0.):
    """dark field with gold ovals (star and pearls) and blue-grey blossoms"""
    g.rect(-w, -h, w, h, bg); nx, ny = int(w / cell / 2) + 2, int(h / cell / 2) + 2
    for j in range(-ny, ny + 1):
        for i in range(-nx, nx + 1):
            x, y = (i + .5 * (j % 2)) * cell + ox, j * cell * .86 + oy
            if abs(x) > w / 2 + cell or abs(y) > h / 2 + cell: continue
            g.push(x, y); E = lambda a, b: skia.Path().addOval(skia.Rect.MakeLTRB(-a * cell, -b * cell, a * cell, b * cell)); g.emboss(E(.27, .36), 'gold', w=.0010, d=.0008); g.fill(E(.215, .305), 'out'); g.fill(E(.200, .288), 'light'); g.fill(E(.170, .255), 'shade')
            for k in range(14): a = 2 * math.pi * k / 14; g.dot(math.cos(a) * cell * .235, math.sin(a) * cell * .325, cell * .013, 'cream')
            star(g, cell * .20, 8, 'light', 'gold', .34); g.dot(0, 0, cell * .045, 'rust'); g.pop(); X = x + cell * .5
            for a in range(4): q, rb = leaf((X, y), 45 + 90 * a, cell * .22, cell * .045, 0, 2); g.fill(q, 'slate'); g.line(rb, 'tealp', cell * .008)
            for a in range(4): drop(g, X, y, cell * .15, 90 * a, 'gold')
            rosette(g, X, y, cell * .085, 'gold', n=5, petal='tealp')
def b_lace(g, L, h, bg='blue', **k):
    """black lace points with small blossoms"""
    g.rect(-h * 2, 0, L + h * 2, h, bg); n, p = fit(L, h * 1.15); Z = lambda y0, y1: smooth([q for i in range(-1, n + 2) for q in ((i * p, y0), ((i + .25) * p, (y0 + y1) / 2 + h * .06), ((i + .5) * p, y1), ((i + .75) * p, (y0 + y1) / 2 + h * .06))], False)
    q = Z(h * .22, h * .74); q.lineTo(L + 4 * p, -h); q.lineTo(-4 * p, -h); q.close(); g.fill(q, 'black'); g.line(Z(h * .22, h * .74), 'light', h * .030); g.line(Z(h * .33, h * .85), 'black', h * .035); g.line(Z(h * .12, h * .62), 'gold', h * .022)
    for i in range(-1, n + 2):
        rosette(g, (i + .5) * p, h * .40, h * .125, 'gold', n=5, petal='tealp'); rosette(g, i * p, h * .78, h * .10, 'rust', n=5, petal='cream')
        for s in (1, -1): q, rb = leaf(((i + .5) * p, h * .24), -90 + s * 62, h * .27, h * .055, s * 40, 2); g.fill(q, 'slate')
def b_stripes(g, L, h, cs=(('light', .10), ('gold', .30), ('light', .10), ('blued', .06), ('blue', .34), ('light', .10)), **k):
    y = 0.
    for c, f in cs: g.rect(-h * 2, y * h, L + h * 2, (y + f) * h + 1e-4, c); y += f
    for y in (.10, .40, .50, .90): g.line(polyg([(-h, y * h), (L + h, y * h)], False), 'shade', h * .018, cap=False)
BANDS.update(lace=b_lace, stripes=b_stripes)
def star(g, R, n=8, c1='light', c2='shade', inner=.36, rot=0, o='out'):
    for i in range(n):
        a = 2 * math.pi * i / n + math.radians(rot + 90); L = R * (1 if i % 2 == 0 else .66); b = math.pi / n; ri = R * inner; T = (L * math.cos(a), L * math.sin(a))
        for s, cc in ((1, c1), (-1, c2)): p = polyg([(0, 0), T, (ri * math.cos(a + s * b), ri * math.sin(a + s * b))]); g.line(p, o, R * .012); g.fill(p, cc)
def medallion(g, R, ground='navy', ringbg='teald', out=('rope', 'eggs', 'wave')):
    g.dot(0, 0, R, 'out'); r = R; hs = [.105, .125, .120]
    for k, (kd, h) in enumerate(zip(out, hs)):
        h *= R; ring(g, r - h, h, kd, **(dict(bg=ringbg, c='tealp') if kd == 'wave' else {})); g.line(skia.Path().addCircle(0, 0, r - h), 'out', R * .020); g.line(skia.Path().addCircle(0, 0, r - h), 'light', R * .010); r -= h + R * .012
    g.dot(0, 0, r, ground)
    for i in range(8): g.push(0, 0, i * 45 + 22.5); drop(g, r * .55, 0, r * .36, 0, 'tealp'); [drop(g, r * .62, 0, r * .30, s * 24, 'gold') for s in (1, -1)]; g.pop()
    star(g, r * .86); g.dot(0, 0, r * .27, 'out'); rosette(g, 0, 0, r * .24, 'rust', n=8)
def corner_scrolls(g, d, R, eye='blue'):
    """four mirrored pairs of large volutes around the origin at distance d"""
    for q in range(4):
        g.push(0, 0, 45 + 90 * q)
        for s in (1, -1):
            g.push(0, 0, 0, 1, s); scroll(g, d, R * 1.15, R, 250, 1.55, 1, leaves=5, eye=eye, lead=(d + R * 1.3, R * .10)); g.pop()
        acanth(g, (d - R * .3, 0), 0, R * 2.1, R * .46, 0, lobes=4); g.pop()
R_, P_, O_ = (.010, 'rope', {}), (.0040, 'plain', dict(c='light')), (.0035, 'plain', dict(c='out'))
def hemband(g, x0, x1, y):
    """plain dark edge - light piping - meander - rope above the hem"""
    g.rect(x0, y - .06, x1, y + .011, 'black'); band(g, x0, y + .0062, x1, y + .0062, .0022, 'plain', c='gold'); band(g, x0, y + .011, x1, y + .011, .035, 'meander'); band(g, x0, y + .046, x1, y + .046, .010, 'rope'); band(g, x0, y + .056, x1, y + .056, .0035, 'plain', c='out')
def panel(g, x, y, rot, w, h, bands, f): g.push(x, y, rot); frame(g, w, h, bands, f); g.pop()
F = lambda f, **k: (lambda g, w, h: f(g, w, h, **k))
DARK = dict(bg='gold', c='deep', eye='tealp', hi='shade', lo='black', o='light', drops='navy', eye2='light')
GOLDP = lambda cell=.118, **k: F(f_engraved, cell=cell * .92, **k)
STR, EGG, LAU, MEA, LAC = (.026, 'stripes', {}), (.021, 'eggs', {}), (.017, 'laurel', dict(bg='navy')), (.022, 'meander', {}), (.040, 'lace', {})
def back(g):
    g.push(0, 1.2); f_acanthus(g, .66, .80, cell=.170, oy=.055); g.pop()
    panel(g, .225, 1.350, -17, .30, .40, [MEA, R_, P_], GOLDP(.125))
    panel(g, -.225, 1.010, -22, .32, .38, [R_, EGG, P_, O_], F(f_filigree, oy=.02))
    panel(g, .235, .985, 15, .33, .30, [STR, R_, O_], F(f_ovals))
    panel(g, -.245, 1.400, 13, .27, .30, [LAC, R_, P_], F(f_filigree))
    g.push(0, 1.185); panel(g, 0, 0, 45, .305, .305, [R_, (.020, 'laurel', dict(bg='rust')), P_, O_], F(f_filigree, cell=.070)); corner_scrolls(g, .150, .050); medallion(g, .134); g.pop()
    hemband(g, -.32, .32, .826)
def edge_(g, sd):
    """narrow rope along the front opening"""
    a, b = ((1.60, .80) if sd > 0 else (.80, 1.60)); x = .012 * sd; X = lambda d: x + sd * d; band(g, X(0), a, X(0), b, .0145, 'plain', c='black'); band(g, X(.0085), a, X(.0085), b, .009, 'rope'); band(g, X(.0175), a, X(.0175), b, .0030, 'plain', c='light'); band(g, X(.0205), a, X(.0205), b, .0022, 'plain', c='out')
def front(g, sd):
    if sd > 0:
        g.push(.165, 1.2); f_acanthus(g, .42, .80, cell=.160, oy=.075); g.pop()
        panel(g, .245, 1.385, 14, .20, .28, [LAC, R_, P_], F(f_filigree))
        panel(g, .165, .940, 12, .36, .20, [STR, R_, O_], F(f_ovals))
        panel(g, .255, 1.110, 26, .22, .22, [MEA, R_, P_], GOLDP(.112))
        panel(g, .130, 1.165, -23, .200, .250, [R_, EGG, P_, O_], F(f_filigree, oy=.03))
    else:
        g.push(-.165, 1.2); f_acanthus(g, .42, .80, cell=.155, oy=.01); g.pop()
        panel(g, -.200, 1.415, -19, .30, .24, [MEA, R_, P_], GOLDP(.118))
        panel(g, -.180, .960, -15, .36, .25, [R_, EGG, P_, O_], F(f_filigree, oy=.01))
        panel(g, -.060, 1.265, -15, .055, .30, [(.019, 'stripes', dict(cs=(('light', .12), ('gold', .40), ('light', .12), ('blue', .36))))], F(b_dummy)); g.push(-.180, 1.165); medallion(g, .092, 'black', 'slate'); g.pop()
    hemband(g, *((.0, .33) if sd > 0 else (-.33, 0.)), .826); edge_(g, sd)
def b_dummy(g, w, h): g.rect(-w, -h, w, h, 'gold'); band(g, -w / 2, -h / 2, -w / 2, h / 2, w, 'laurel')
def sleeve(g, sd):
    """sleeve hem at y = -SLEEVE"""
    if sd > 0: g.push(0, -.12); f_acanthus(g, .50, .34, cell=.150, oy=.035); g.pop(); panel(g, -.170, -.09, 12, .17, .30, [R_, EGG, P_], F(f_filigree)); panel(g, .175, -.09, -14, .17, .30, [MEA, R_, P_], GOLDP(.115)); g.push(0, -.060); medallion(g, .058, 'navy', 'slate'); g.pop()
    else: g.push(0, -.12); f_acanthus(g, .50, .34, cell=.150, oy=.035); g.pop(); panel(g, -.175, -.09, -12, .17, .30, [STR, R_, O_], F(f_ovals)); panel(g, .005, -.050, 17, .165, .170, [R_, EGG, P_, O_], F(f_filigree, oy=.01)); panel(g, .180, -.09, 10, .17, .30, [MEA, R_, P_], GOLDP(.115))
    hemband(g, -.24, .24, -SLEEVE)
def collar(g, L, h0, h1, fold=None):
    """fall: gold ground on the left, black with scrolls at the back, mint on the right. the stand (inside of the neck) below the fold line in mint. fold: points of the fold line in collar coordinates"""
    clip = lambda x0, x1, s0, s1: (g.cv.save(), g.cv.clipPath(polyg([(x0, -.03), (x1, -.03), (x1 + s1, h1 + .03), (x0 + s0, h1 + .03)]), True)); c0, c1 = L / 2 - .088, L / 2 + .088
    g.rect(-.03, -.02, L + .03, h1 + .03, 'black'); g.push(L / 2, h0 + .030); f_acanthus(g, L + .1, .075, cell=.098, oy=.004, drops='blue'); g.pop()
    clip(-.04, c0, 0, -.030); g.push(.085, h0 + .032, 8); f_engraved(g, .36, .12, cell=.080, oy=.004); g.pop(); g.cv.restore()
    clip(c1, L + .04, .030, 0); g.push(L - .085, h0 + .034, -8); f_filigree(g, .36, .12, cell=.052); g.pop(); g.cv.restore()
    for x, k in ((c0, -1), (c1, 1)): p0, p1 = np.array([x + k * .030 * (h0 - .01) / (h1 + .06), h0 - .01]), np.array([x + k * .030, h1 + .03]); a_, b_ = (p0, p1) if k > 0 else (p1, p0); band(g, *a_, *b_, .0090, 'rope'); n = np.array([-(b_ - a_)[1], (b_ - a_)[0]]) / np.linalg.norm(b_ - a_); band(g, *(a_ + n * .0092), *(b_ + n * .0092), .0022, 'plain', c='light')
    E = np.array([(-.03, h0), (L + .03, h0)]) if fold is None else np.concatenate([[[-.03, fold[0][1]]], np.asarray(fold), [[L + .03, fold[-1][1]]]]); E = E - [0, .0015]
    g.cv.save(); g.cv.clipPath(polyg(np.concatenate([E, [[L + .03, -.03], [-.03, -.03]]])), True); g.push(L / 2, h0 / 2 - .004); f_filigree(g, L + .1, h0 + .02, cell=.050, oy=-.004); g.pop(); g.cv.restore(); g.line(polyg(E, False), 'gold', .0022, cap=False)
def paint(R=2048, LN=.47, edge=None, fold=None):
    sf = skia.Surface(R, R); cv = sf.getCanvas(); cv.clear(col('navy')); cv.scale(R / SZ, -R / SZ); cv.translate(0, -SZ); g = A(cv)
    def piece(name, box, f, shift=(0, 0)):
        o = OFF[name]; cv.save(); cv.translate(o[0] + shift[0], o[1] + shift[1]); cv.clipRect(skia.Rect.MakeLTRB(box[0], box[1], box[2], box[3])); f(); cv.restore()
    piece('Bl', BOX['B'], lambda: back(g), (1.3, 0)); piece('Fl', BOX['Fl'], lambda: front(g, 1)); piece('Fr', BOX['Fr'], lambda: front(g, -1)); piece('Sl', BOX['Sl'], lambda: sleeve(g, 1), (2.4, 1.2)); piece('Sr', BOX['Sr'], lambda: sleeve(g, -1), (2.95, 1.2))
    def col_():
        collar(g, LN, .030, .100, None if fold is None else np.asarray(fold) - [0, 2.0])
        if edge is not None:                # rope along the slanted outer edge of the collar
            for a, b in zip(edge[:-1], edge[1:]): pass
            E = np.asarray(edge) - [0, 2.0]; T = np.gradient(E, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.stack([T[:, 1], -T[:, 0]], 1); q = arcl(E); n = int(q[-1] / .0052); pt = lambda s, d: np.array([np.interp(s, q, (E + N * d)[:, k]) for k in (0, 1)])
            g.line(smooth((E + N * .002)[::3], False), 'out', .0110, cap=False); g.line(smooth((E + N * .0082)[::3], False), 'light', .0016, cap=False)
            for i in range(-1, n + 1): s = i * q[-1] / n; a, b, c, d = pt(s, .0062), pt(s + .0030, .0058), pt(s + .0072, .0006), pt(s + .0044, .0006); g.fill(smooth([a, b, c, d]), 'gold'); g.line(polyg([pt(s + .0016, .0050), pt(s + .0056, .0014)], False), 'light', .0009)
    piece('C', (-.02, -.008, LN + .03, .120), col_, (0, 2.0)); return sf
def arcl(P): return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
if __name__ == '__main__':
    import time; t = time.time(); sf = paint(int(sys.argv[1]) if len(sys.argv) > 1 else 2048); sf.makeImageSnapshot().save('tmp/art.png', skia.kPNG); print('painted', round(time.time() - t, 1))
