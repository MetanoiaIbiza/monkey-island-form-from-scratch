# eyes.py: eyeballs that can turn. The picture of the balls gets clean (no shadow, no red corner, no glint painted on it): tex() -> out/hero_A_39.webp.
# What belongs to the lids and not to the ball sits on a thin shell in front of it, shade(): shadow of the upper lid, red corner, glint. At rest ball and shell together look like the old picture. The shell follows the lids in the face shapes.
from lids import *; from PIL import Image, ImageDraw; from scipy.ndimage import gaussian_filter
K = 3.30; ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); mixc = lambda a, b, m: a + (np.asarray(b, 'f4') / 255 - a) * np.clip(m, 0, 1)[..., None]
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
def paint(inner, N=1024):
    """one eye, looking straight ahead, radius of the iris = 1, half width 3.30 (sources/hero/heads/A/src/tex_eyes.py without everything that the lids do)"""
    v, u = np.mgrid[0:N, 0:N]; X = (u + .5) / N * 2 * K - K; Y = K - (v + .5) / N * 2 * K; r = np.hypot(X, Y); th = np.arctan2(Y, X); rng = np.random.default_rng(5)
    def ring(n, seed, sm): w = np.random.default_rng(seed).normal(0, 1, n); f = np.fft.rfft(w); k = np.arange(len(f)); f *= np.exp(-(k / sm) ** 2); w = np.fft.irfft(f, n); w /= w.std(); return np.interp((th / (2 * np.pi) % 1) * n, np.arange(n + 1), np.r_[w, w[0]])
    im = np.ones((N, N, 3), 'f4') * np.array((146, 127, 118), 'f4') / 255; im = mixc(im, (170, 134, 121), ss(1.5, 2.9, r) * .55); im = mixc(im, (170, 110, 98), ss(1.9, 3.1, X * inner) * .50); ve = Image.new('L', (N * 2, N * 2), 0); d = ImageDraw.Draw(ve)
    for k in range(46):      # fine vessels from the corners
        a = rng.choice([0, np.pi]) + rng.normal(0, .5); rr = 3.2; pts = []
        for j in range(22): pts.append((rr * np.cos(a), rr * np.sin(a))); rr -= rng.uniform(.03, .09); a += rng.normal(0, .035)
        d.line([((x + K) / (2 * K) * N * 2, (K - y) / (2 * K) * N * 2) for x, y in pts], fill=int(255 * rng.uniform(.3, .8)), width=2)
    im = mixc(im, (186, 88, 78), gaussian_filter(np.asarray(ve.resize((N, N), Image.BOX)).astype('f4') / 255, .8) * .42)
    f1, f2, f3 = ring(720, 1, 60), ring(720, 2, 150), ring(360, 3, 9); fib = .5 * f1 + .4 * f2; iris = np.ones((N, N, 3), 'f4') * np.array((85, 82, 68), 'f4') / 255
    iris = mixc(iris, (101, 97, 80), ss(.95, .55, r) * (.50 + .18 * fib)); iris = mixc(iris, (80, 79, 67), ss(.0, 1.3, -fib + .35 * f3) * ss(.32, .6, r) * .52); iris = mixc(iris, (110, 90, 64), ss(.58, .34, r + .045 * f1) * .45); iris = mixc(iris, (113, 109, 91), ss(.8, 2.1, fib) * ss(.42, .62, r) * ss(.92, .72, r) * .55)
    iris = mixc(iris, (40, 41, 35), ss(.74, 1.0, r + .012 * f1) * .82); iris = mixc(iris, (10, 9, 10), ss(.268, .232, r + .006 * f1)); m = ss(1.035, .965, r); im = im * (1 - m[..., None]) + iris * m[..., None]; im = mixc(im, (92, 72, 66), ss(1.35, 1.0, r) * (1 - m) * .42)
    g = np.exp(-(((X - .33) / .22) ** 2 + ((Y + .50) / .10) ** 2) ** 1.2); im = mixc(im, (214, 222, 206), g * .22); im = np.clip(im, 0, 1); return im.reshape(512, 2, 512, 2, 3).mean((1, 3))
def tex(out): Image.fromarray((np.concatenate([paint(-1), paint(1)], 1) * 255 + .5).astype('u1')).save(out, quality=90, method=6)
def where(e, p):
    """place on the picture (units of the iris) for points on the ball: x towards the own left"""
    d = p - e.c; d = d / np.linalg.norm(d, axis=1)[:, None]; th = np.degrees(np.arccos(np.clip(d[:, 2], -1, 1))); q = np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9); return .0443 * th * d[:, 0] / q + .027 * e.sg, .0443 * th * d[:, 1] / q + .025
def lid_look(e, x, y):
    """what the lids do to the look of the ball at such a place: colour and cover of the shell (linear light)"""
    X = -x; i = 1 if e.sg > 0 else -1; t, c = np.ones(len(x)), np.zeros((len(x), 3))
    for rgb, m in (((168, 100, 88), ss(1.05, 1.75, X * i) * .80), ((150, 74, 64), ss(1.5, 2.0, X * i) * .8), ((158, 104, 92), ss(1.8, 2.4, -X * i) * .65)): c = c * (1 - m)[:, None] + lin(np.array(rgb) / 255.) * m[:, None]; t = t * (1 - m)
    s = (1 - ss(-.62, .10, y - (.38 - .12 * x ** 2))[:, None] * np.array((.70, .76, .78))) * (1 - ss(.30, -.1, y + .92 - .035 * x ** 2)[:, None] * np.array((.16, .22, .24))); s = s ** 2.2; m = s.mean(1); cover = 1 - m * t; return np.clip((s * c) / np.maximum(cover, .02)[:, None], 0, 1), cover
SHELL = .42e-3      # the ball is no perfect sphere: iris and cornea stand out to 15.5 mm, the edges of the lids begin at 15.7 mm
ROWS = ((0, -9.), (0, -3.5), (0, 0), (.22, 0), (.42, 0), (.60, 0), (.76, 0), (.90, 0), (1, 1.2), (1, 4.5), (1, 11.)); ROWS_M = ((0, -9.), (0, -2.), (.30, 0), (.56, 0), (.80, 0), (1, .5), (1, 5.), (1, 11.))      # between lower (0) and upper lid (1), and degrees beyond the edge
def shade(shapes, names, nx=15, rows=ROWS):
    """shapes[name]['lid'][side] = (upper, lower) turn of the lid edges. -> points, triangles, normals, colours with cover (linear), {name: way of the points}, number of triangles of the shadow (the glints come after them)"""
    P, T, C, N = [], [], [], []; ways = {n: [] for n in names}; G = []; n0 = 0
    for e in (L_, R_):
        lo_, hi = max(e.xi, -.985 * e.r) + .0001, min(e.xo + .0007, .985 * e.r); xs = lo_ + (hi - lo_) * (.5 - .5 * np.cos(np.pi * np.linspace(0, 1, nx))) * .55 + (hi - lo_) * np.linspace(0, 1, nx) * .45; f, g = np.array([r[0] for r in rows]), np.array([r[1] for r in rows]); X, Fr = np.meshgrid(xs, f, indexing='ij'); Gr = np.tile(g, (nx, 1)); X, Fr, Gr = X.ravel(), Fr.ravel(), Gr.ravel(); R = np.sqrt(np.maximum((e.r + SHELL) ** 2 - X ** 2, 1e-8)); al = e.fL(X) + (e.fU(X) - e.fL(X)) * Fr + Gr; p = e.point(X, al, R); col, cover = lid_look(e, *where(e, p)); k = len(rows)
        for i in range(nx - 1):
            for j in range(k - 1): v = n0 + i * k + j; T += [[v, v + k, v + k + 1], [v, v + k + 1, v + 1]] if e.sg > 0 else [[v, v + k + 1, v + k], [v, v + 1, v + k + 1]]
        P.append(p); C.append(np.c_[col, cover]); N.append((p - e.c) / np.linalg.norm(p - e.c, axis=1)[:, None]); n0 += len(p)
        for n in names:
            lid = shapes[n]['lid'].get(e.side)
            if not lid: ways[n].append(np.zeros_like(p)); continue
            up, dn = lid; da = dn(X) * (1 - Fr) + up(X) * Fr; lift = .55e-3 * np.clip(np.abs(da) / 25, 0, 1) ** 2; ways[n].append(e.point(X, al + da, R + lift) - p)
    split = len(T)
    for e in (L_, R_):      # glint
        r = np.array([0, .6, 1, 1.3, 1.6]); q = [(0, 0)] + [(k, 2 * np.pi * j / 10) for k in r[1:] for j in range(10)]; X = np.array([.27 + .155 * k * np.cos(t) for k, t in q]); Y = np.array([.16 + .13 * k * np.sin(t) for k, t in q]); tx, ty = (X - .027 * e.sg) / .0443, (Y - .025) / .0443; th = np.radians(np.hypot(tx, ty)); h = np.arctan2(ty, tx); d = np.stack([np.sin(th) * np.cos(h), np.sin(th) * np.sin(h), np.cos(th)], 1); P.append(e.c + d * (e.r + SHELL + .06e-3)); N.append(d); cover = np.array([.88 * np.exp(-(k ** 2) ** 1.7) if k < 1.5 else 0 for k, _ in q]); C.append(np.c_[np.full((len(q), 3), .97), cover])
        for j in range(10):
            b = (j + 1) % 10; T.append([n0, n0 + 1 + j, n0 + 1 + b])
            for k in range(3): s0, s1 = n0 + 1 + k * 10, n0 + 11 + k * 10; T += [[s0 + j, s1 + j, s1 + b], [s0 + j, s1 + b, s0 + b]]
        n0 += len(q)
        for n in names: ways[n].append(np.zeros((len(q), 3)))
    return np.concatenate(P), np.array(T), np.concatenate(N), np.clip(np.concatenate(C), 0, 1), {n: np.concatenate(w) for n, w in ways.items()}, split
if __name__ == '__main__':
    os.makedirs(A + '/out', exist_ok=True); tex(A + '/out/hero_A_39.webp'); print(os.path.getsize(A + '/out/hero_A_39.webp'), 'bytes')
