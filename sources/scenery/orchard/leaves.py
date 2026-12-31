"""Twigs and fruit of the orchard, calculated: orange, fig, vine, pomegranate. python leaves.py [output folder]
Writes gx_orchard_leaves.webp (colour and outline) and gx_orchard_relief.webp (red, green: how the surface is turned, blue: 0 wood, .5 leaf), for the leaf shader in game/gfx/flora.js.
Grass, dry grass and rosemary are taken over from gx_flora_cards and gx_flora_relief, so that the whole orchard needs only one set of pictures.
Every leaf is a bent sheet of points, laid over the ones behind it. The places in the picture are CELLS in game/gfx/orchard.js."""
import os, sys
import numpy as np
from PIL import Image
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)) + '/tmp'; os.makedirs(OUT, exist_ok=True)
GAME = os.path.dirname(os.path.abspath(__file__)) + '/../../../game/assets/'
N, S = 1024, 2                                     # size of the pictures, points per pixel
R = np.random.default_rng(1712); PI = np.pi
sst = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def lin(h): c = np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]); return c ** 2.2
def leafy(h): c = lin(h); m = c @ [.3, .55, .15]; return (m + (c - m) * .80) * .60      # as dull and dark as leaves are when one takes the light away
def rot(a, b, c):                                  # roll about its own length, tip towards the eye, turned in the picture
    ca, sa, cb, sb, cc, sc = np.cos(a), np.sin(a), np.cos(b), np.sin(b), np.cos(c), np.sin(c)
    return np.array([[cc, -sc, 0], [sc, cc, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, cb, -sb], [0, sb, cb]]) @ np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]])

class Card:
    def __init__(s, px): s.n = n = px * S; s.c = np.zeros((n, n, 3)); s.nm = np.zeros((n, n, 3)); s.z = np.full((n, n), -9.); s.k = np.zeros((n, n))
    def put(s, P, C, kind):                        # P: rows x columns x 3, x 0..1 to the right, y 0..1 up, z to the eye
        du, dv = np.gradient(P, axis=1), np.gradient(P, axis=0); m = np.cross(du, dv); m /= np.linalg.norm(m, axis=2, keepdims=True) + 1e-12; m *= np.where(m[..., 2:] < 0, -1, 1)
        x, y, z = P.reshape(-1, 3).T; i, j = (x * s.n).astype(int), ((1 - y) * s.n).astype(int); ok = (i > 1) & (i < s.n - 2) & (j > 1) & (j < s.n - 2); o = np.argsort(z); o = o[ok[o]]; o = o[z[o] > s.z[j[o], i[o]]]
        s.c[j[o], i[o]] = np.broadcast_to(C, P.shape).reshape(-1, 3)[o]; s.nm[j[o], i[o]] = m.reshape(-1, 3)[o]; s.z[j[o], i[o]] = z[o]; s.k[j[o], i[o]] = kind
    def twig(s, pts, r0, r1, col):
        pts = np.array(pts, float); n = max(2, int(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum() * s.n * 1.4)); t = np.linspace(0, len(pts) - 1, n); i = np.minimum(t.astype(int), len(pts) - 2); f = (t - i)[:, None]; p = pts[i] * (1 - f) + pts[i + 1] * f
        d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; e = np.stack([d[:, 1], -d[:, 0], 0 * d[:, 0]], 1); r = np.linspace(r0, r1, n); a = np.linspace(-PI / 2, PI / 2, max(4, int(r0 * s.n * 4)))
        P = p[:, None] + (e[:, None] * np.sin(a)[None, :, None] + np.array([0, 0, 1.])[None, None] * np.cos(a)[None, :, None]) * r[:, None, None]; s.put(P, lin(col) * (.8 + .35 * R.random((n, 1, 1))), 0)
    # a long leaf: outline, folded along its middle, bent back at the tip, side veins that run forward
    def leaf(s, at, l, w, roll, tip, turn, col, fold=.35, curl=.5, wide=.42, veins=9, vein='#a9bd6a', wave=.03):
        nv, nu = int(l * s.n * 1.7) + 8, int(w * s.n * 1.9) + 8; v = np.linspace(0, 1, nv)[:, None]; u = np.linspace(-1, 1, nu)[None]; W = w * np.maximum(np.sin(PI * v ** (np.log(.5) / np.log(wide))), 0) ** .72 / 2 * (1 - .25 * v ** 6)
        y = np.sin(curl * v) / max(curl, .01) * l; z = -(1 - np.cos(curl * v)) / max(curl, .01) * l; f = np.abs(u); X = u * W * np.cos(fold); Z = z + f * W * np.sin(fold) + wave * W * np.sin(v * 19 + u * 2) * f ** 2; side = np.sin((v * veins - f * 1.5) * 2 * PI); Z = Z + .02 * W * side * (1 - f)
        P = np.stack([X, np.broadcast_to(y, X.shape), Z], 2) @ rot(roll, tip, turn).T + np.array(at); c = leafy(col) * (1 + .13 * R.standard_normal())
        mid = np.exp(-(f * W / (l * .016)) ** 2); rib = sst(.72, 1, side) * (1 - f) * .10; C = c * (1 - .12 * f[..., None] + .16 * v[..., None] ** 2); C = C * (1 - (.46 * mid + rib)[..., None]) + leafy(vein) * (.46 * mid + rib)[..., None]; s.put(P, C * (1 + .05 * R.standard_normal(X.shape + (1,))), 1)
    # a leaf like a hand: lobes round the end of its stalk
    def hand(s, at, r, lobes, roll, tip, turn, col, teeth=0, bowl=.25, vein='#b7c67c', base=.42, stalk='#7f8f4a', back=.10):
        nt, nr = int(r * s.n * 7) + 20, int(r * s.n * 1.7) + 10; a = np.linspace(-2.72, 2.72, nt)[:, None]; q = np.linspace(0, 1, nr)[None]; L = np.full_like(a, base); near = np.full_like(a, 9.)
        for t, h, w in lobes: L = np.maximum(L, base + (h - base) * np.exp(-np.abs((a - t) / w) ** 1.8)); near = np.minimum(near, np.abs(a - t))
        L = L * (1 + teeth * (np.abs(((a * 7.5) % 1) - .5) * 2 - .5)); d = q * L * r; X, Y = np.sin(a) * d, np.cos(a) * d; e = d / r; Z = -bowl * e ** 2 * r + .10 * r * np.minimum(near / .30, 1) * e * (1 - .3 * e) + .035 * r * np.sin(e * 16 - near * 5) * e
        P = np.stack([X, Y, Z], 2) @ rot(roll, tip, turn).T; P = P + np.array(at); c = leafy(col) * (1 + .13 * R.standard_normal()); main = np.exp(-(near * d / (r * .017)) ** 2) * sst(1.02, .7, q); rib = sst(.80, 1, np.sin((e * 5 - near * 2.2) * 2 * PI)) * .10 * sst(.02, .12, near) * (1 - q)
        k = np.clip(.50 * main + rib, 0, 1)[..., None]; C = c * (.90 + .20 * e[..., None]) * (1 - k) + leafy(vein) * k; s.put(P, C * (1 + .05 * R.standard_normal(X.shape + (1,))), 1); at = np.array(at); s.twig([at + rot(roll, tip, turn) @ np.array([0, -back * 3 * r, -.25 * r]), at], .0035, .0028, stalk)
    def ball(s, r, colour, ay=1.):
        n = int(s.n * 2.2); a = np.linspace(-1, 1, n); x, y = np.meshgrid(a, a); q = np.hypot(x, y); k = np.minimum(1, .999 / np.maximum(q, 1e-9)); x, y = x * k, y * k; z = np.sqrt(np.maximum(1 - x * x - y * y, 0)); s.put(np.stack([.5 + x * r, .5 + y * r * ay, z * r], 2), colour(x, y, z), .24)
        g = s.k > 0; j, i = np.mgrid[0:s.n, 0:s.n]; X, Y = (i / s.n - .5) / r, (.5 - j / s.n) / r / ay; s.nm[g] = np.stack([X, Y, np.sqrt(np.maximum(1 - X * X - Y * Y, 0))], 2)[g]
    def done(s, ao=1.):                            # shade between the leaves, then smaller, with colour beyond the edges
        full = s.k + (s.z > -8) > 0
        if ao:
            z = np.where(full, s.z, -.25); b = z
            for w in (5, 11, 23): b = np.maximum(b, box(z, w * S)); s.c *= (1 - .55 * ao * sst(.0, .10, b - z))[..., None]
        a = full.astype(float); m = lambda x: x.reshape(s.n // S, S, s.n // S, S, -1).mean((1, 3)); A = m(a)[..., 0]; c, n, k = (m(q * a[..., None]) / np.maximum(A, 1e-6)[..., None] for q in (s.c, s.nm, s.k[..., None])); have = A > .001
        for w in (1, 2, 4, 8, 16, 32, 64, 128): h = have.astype(float); g = np.maximum(box(h, w), 1e-9); fill = ~have & (g > 1e-6); c, n, k = (np.where(fill[..., None], np.stack([box(q[..., i] * h, w) for i in range(q.shape[2])], 2) / g[..., None], q) for q in (c, n, k)); have |= fill
        return A, c, n, k[..., 0]
def box(z, w): p = np.pad(z, w, mode='edge'); c = np.cumsum(np.cumsum(np.pad(p, ((1, 0), (1, 0))), 0), 1); d = 2 * w + 1; return (c[d:, d:] - c[:-d, d:] - c[d:, :-d] + c[:-d, :-d]) / d / d

ang = lambda a, l: np.array([np.sin(a) * l, np.cos(a) * l, 0])
def orange():                                      # stiff, shining, dark leaves; the young ones at the tips are light. They stand round the twig and hide it
    c = Card(512); root = np.array([.5, .05, -.12])
    for i, a in enumerate((-1.45, -1.05, -.68, -.33, 0, .31, .66, 1.02, 1.42)):
        L = .60 - .16 * abs(a) + R.normal(0, .02); z = R.uniform(-.05, .06); p = [root, root + ang(a * .75, L * .45) + [0, .03, .05], root + ang(a, L) + [0, .05, .10 + z]]; c.twig(p, .007, .003, '#54522f')
        for k in range(19):
            t = .08 + .92 * k / 18; q = p[0] * (1 - t) ** 2 + 2 * p[1] * t * (1 - t) + p[2] * t * t if 0 else (p[0] + (p[1] - p[0]) * t * 2 if t < .5 else p[1] + (p[2] - p[1]) * (t * 2 - 1)); s = -1 if k % 2 else 1; young = sst(.72, 1, t) * R.random(); l = R.uniform(.115, .160) * (1 - .25 * young)
            col = ['#4c7a30', '#54843a', '#47702f', '#5b8a3c'][R.integers(4)] if young < .45 else ['#86a944', '#94b64e'][R.integers(2)]
            c.leaf(q + [0, 0, .02 * k / 16], l, l * R.uniform(.44, .52), R.normal(0, .55), R.uniform(-.35, .75), -(a + s * R.uniform(.35, 1.15)), col, fold=R.uniform(.15, .45), curl=R.uniform(.2, .9))
    return c.done()
def pomegranate():
    c = Card(256); root = np.array([.5, .04, -.12])
    for a in (-1.3, -.85, -.45, -.1, .28, .66, 1.05, 1.4):
        L = .64 - .20 * abs(a) + R.normal(0, .03); p1 = root + ang(a * .7, L * .5) + [0, .02, .04]; p2 = root + ang(a, L) + [0, .06, .10]; c.twig([root, p1, p2], .007, .004, '#6e4a36')
        for k in range(20):
            t = .2 + .8 * k / 19; q = root + (p1 - root) * t * 2 if t < .5 else p1 + (p2 - p1) * (t * 2 - 1); s = -1 if k % 2 else 1; l = R.uniform(.11, .155); c.leaf(q, l, l * .34, R.normal(0, .5), R.uniform(-.3, .6), -(a + s * R.uniform(.3, .95)), ['#6b9a3c', '#5e8c35', '#7fab48', '#a08a44'][R.choice(4, p=[.36, .34, .24, .06])], wide=.55, veins=6)
    return c.done()
FIG = [(0, 1.0, .30), (.80, .90, .27), (-.80, .90, .27), (1.68, .62, .32), (-1.68, .62, .32)]; VINE = [(0, 1.0, .42), (.95, .88, .40), (-.95, .88, .40), (1.95, .74, .42), (-1.95, .74, .42)]
def fig():
    c = Card(512); root = np.array([.5, .06, -.15])
    for a, L in ((-1.42, .34), (-1.0, .40), (-.6, .46), (-.2, .54), (.2, .55), (.6, .47), (1.0, .40), (1.42, .34)):
        p = root + ang(a, L) + [0, .04, .06]; c.twig([root, root + ang(a * .8, L * .5) + [0, .02, .03], p], .009, .004, '#77705c')
        for k in range(9):
            t = .06 + .94 * k / 8; q = root + (p - root) * t; s = -1 if k % 2 else 1; r = R.uniform(.105, .140) * (1.05 - .25 * (k == 8)); b = a + s * R.uniform(.3, 1.2) * (k < 8); at = q + ang(b, r * .75) + [0, 0, .05 * t + R.uniform(-.02, .05)]
            c.hand(at, r, FIG, R.normal(0, .35), R.uniform(-.2, .6), -(b + R.normal(0, .25)), ['#5d8436', '#688f3d', '#547a31', '#7a9c48'][R.integers(4)], bowl=.30)
    return c.done()
def vine():
    c = Card(512); root = np.array([.5, .10, -.15])
    for a, L in ((-1.5, .35), (-1.1, .40), (-.7, .45), (-.3, .52), (.08, .55), (.46, .50), (.85, .43), (1.2, .39), (1.55, .34)):
        p = root + ang(a, L) + [0, .04, .06]; c.twig([root, root + ang(a * .8, L * .5) + [0, .02, .03], p], .006, .003, '#6f6238')
        for k in range(7):
            t = .06 + .94 * k / 6; q = root + (p - root) * t; s = -1 if k % 2 else 1; r = R.uniform(.085, .118) * (1 - .35 * (k == 6)); b = a + s * R.uniform(.3, 1.2) * (k < 6); at = q + ang(b, r * .8) + [0, 0, .05 * t + R.uniform(-.02, .05)]
            c.hand(at, r, VINE, R.normal(0, .35), R.uniform(-.2, .6), -(b + R.normal(0, .3)), ['#79a03a', '#86ac44', '#6d9436', '#97b850', '#b3b04e'][R.choice(5, p=[.27, .27, .22, .18, .06])], teeth=.12, bowl=.28)
    return c.done()
def noise(x, y, f): return (np.sin(x * f * 1.7 + 2 * np.sin(y * f * 1.3 + 1)) + np.sin(y * f * 1.9 + 2 * np.sin(x * f * 1.1 + 4))) / 4
def fruit(kind):
    def skin(x, y, z):
        t = y * .5 + .5; pores = R.standard_normal(x.shape)[..., None] * .05
        if kind == 0: c = lin('#f58a12') * (1 - .10 * noise(x, y, 3.)[..., None]) + lin('#ffb02e') * .10 * t[..., None]; hole = np.exp(-((x - .12) ** 2 + (y - .74) ** 2) / .012)[..., None]; c = c * (1 - hole) + lin('#6e7a2e') * hole
        elif kind == 1: c = lin('#f7d32a') * (1 - .08 * noise(x, y, 3.)[..., None]) + lin('#b9c93a') * .22 * sst(.55, 1., np.abs(y))[..., None]
        else: c = lin('#c0492f') * (1 - .18 * noise(x, y, 2.4)[..., None]) + lin('#d9964a') * .16 * sst(.1, .8, noise(x + 3, y, 2.))[..., None]
        return c * (1 + pores) * (.80 + .22 * t)[..., None]
    c = Card(128); c.ball(.40 if kind == 1 else .45, skin, 1.16 if kind == 1 else .97)
    if kind == 2: c.twig([[.5, .10, .1], [.5, .02, .1]], .07, .10, '#8f3326')
    return c.done(0)
colour, relief = np.zeros((N, N, 4)), np.zeros((N, N, 3))
def lay(x, y, card):
    A, c, n, k = card; h = len(A); g = (slice(y, y + h), slice(x, x + h)); colour[g] = np.concatenate([np.clip(c, 0, 1) ** (1 / 2.2), A[..., None]], 2); relief[g] = np.stack([n[..., 0] * .5 + .5, n[..., 1] * .5 + .5, np.where(k > .4, .5, np.where(k > .1, .24, 0))], 2)
lay(0, 0, orange()); lay(512, 0, fig()); lay(0, 512, vine()); lay(512, 512, pomegranate())
old, oldr = Image.open(GAME + 'gx_flora_cards.webp').convert('RGBA'), Image.open(GAME + 'gx_flora_relief.webp').convert('RGB').resize((2048, 1024))
for n, x, y, w in ((2, 768, 512, 256), (0, 768, 768, 256), (1, 512, 768, 128)):
    b = (n * 512, 512, n * 512 + 512, 1024); colour[y:y + w, x:x + w] = np.asarray(old.crop(b).resize((w, w), Image.LANCZOS)) / 255; relief[y:y + w, x:x + w] = np.asarray(oldr.crop(b).resize((w, w), Image.LANCZOS)) / 255
for i, (x, y) in enumerate(((640, 768), (640, 896), (512, 896))): lay(x, y, fruit(i))
im = Image.fromarray((np.clip(colour, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA'); im.save(OUT + '/gx_orchard_leaves.webp', quality=82, alpha_quality=80, method=6, exact=True)
Image.fromarray((np.clip(relief, 0, 1) * 255 + .5).astype(np.uint8)).resize((512, 512), Image.LANCZOS).save(OUT + '/gx_orchard_relief.webp', quality=84, method=6)
bg = Image.new('RGBA', im.size, (150, 170, 200, 255)); bg.alpha_composite(im); bg.convert('RGB').save(OUT + '/look.jpg', quality=88); print([(f, os.path.getsize(OUT + '/' + f) // 1024) for f in sorted(os.listdir(OUT))])
