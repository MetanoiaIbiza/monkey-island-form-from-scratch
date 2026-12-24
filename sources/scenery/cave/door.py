# Makes the relief of the slab that closes the niche: frame with a rope, four sockets, a band of diamonds like lizard skin and a round field with a lizard. Old and worn.
# Red and green: slope for the light, blue: height (bright) with dirt in the corners (dark).   door.py <out.webp> [preview.png] [quality 76]
import sys, numpy as np
from PIL import Image
N = 512; SS = 2; W, H = 4.8, 6.8                                           # the picture covers x -2.4 .. 2.4 (0 is the middle of the niche) and y 0 .. 6.8 metres
n = N * SS; X, Y = np.meshgrid((np.arange(n) + .5) / n * W - W / 2, H - (np.arange(n) + .5) / n * H)
R, AY = 2.3, 4.4
rng = np.random.default_rng(4)
def step(a, b, x): k = np.clip((x - a) / (b - a), 0, 1); return k * k * (3 - 2 * k)
def blur(a, s):
    f = np.fft.fftfreq(n) * n; g = np.exp(-2 * (np.pi * s / n) ** 2 * (f[:, None] ** 2 + f[None] ** 2)); return np.real(np.fft.ifft2(np.fft.fft2(a) * g))
def noise(cells, seed, oct=4):
    r = np.random.default_rng(seed); f = np.fft.fftfreq(n) * n; k = np.hypot(f[:, None], f[None]); a = np.fft.fft2(r.normal(size=(n, n))) * np.exp(-(k / (cells * 2.2)) ** 2) / np.maximum(k, cells) ** 1.4; a = np.real(np.fft.ifft2(a)); return a / a.std()
def seg(ax, ay, bx, by, ra, rb):                                           # distance to a rod that gets thinner
    vx, vy = bx - ax, by - ay; k = np.clip(((X - ax) * vx + (Y - ay) * vy) / (vx * vx + vy * vy + 1e-9), 0, 1); return np.hypot(X - ax - vx * k, Y - ay - vy * k) - (ra + (rb - ra) * k)
def smin(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)
def dome(d, r): return np.sqrt(np.clip(1 - np.clip(1 + d / r, 0, 1) ** 2, 0, 1))          # d < 0 inside, rounded edge of width r

edge = np.where(Y < AY, R - np.abs(X), R - np.hypot(X, Y - AY))            # distance to the rim of the slab
h = np.zeros_like(X)
# frame: two fillets with a rope between them
def band(d, c, w, k=.02): return step(w + k, w - k, np.abs(d - c))
along = np.where(Y < AY, Y, AY + np.arctan2(Y - AY, np.abs(X) + 1e-6) * R)
h += .035 * band(edge, .13, .035) + .035 * band(edge, .44, .035); rope = np.abs(np.sin((along * 5.2 + (edge - .285) * 9 * np.sign(X)) * np.pi / 2)); h += band(edge, .285, .085, .03) * (.018 + .035 * rope ** .6)
inner = step(.5, .56, edge)
# mouldings above and below the row of stones, small bosses between them
for y, w in ((2.52, .05), (2.66, .028), (3.74, .028), (3.88, .05)): h += inner * .036 * band(Y, y, w)
for x in (-1.35, -.45, .45, 1.35):
    d = np.hypot(X - x, Y - 3.2); h -= .05 * step(.425, .405, d); h += .036 * band(d, .455, .028, .012)
for x in (-.9, 0, .9):
    for y in (2.86, 3.54): h += inner * .03 * dome(np.hypot(X - x, Y - y) - .055, .055)
# below: skin of a lizard, rows of diamonds that get flatter towards the floor
u, v = X / .30, (Y - .12) / .36; a, b = (u + v), (u - v); fa, fb = np.abs((a % 1) - .5), np.abs((b % 1) - .5); d = np.maximum(fa, fb); lower = inner * step(2.40, 2.34, Y) * step(.42, .5, Y)
h += lower * (.034 * step(.47, .30, d) + .014 * step(.18, .10, d)) * (.55 + .45 * step(.3, 2., Y))
h += inner * .034 * band(Y, .36, .045)
# above: round field with a lizard seen from above
CY = 5.08; dc = np.hypot(X, Y - CY); h += .036 * band(dc, 1.12, .035) + .028 * band(dc, 1.0, .02, .012); ang = np.arctan2(Y - CY, X); h += band(dc, 1.06, .03, .012) * .02 * step(.25, .6, np.abs(np.sin(ang * 22)))
t = np.linspace(0, 1, 30); px = .30 * np.sin(t * 7.4 - 1.15) * step(.02, .5, t) * (.55 + .75 * t) + .10 * (1 - t); py = CY + .80 - 1.62 * t + .22 * step(.75, 1, t); wd = np.interp(t, [0, .05, .10, .15, .21, .32, .43, .50, .60, 1], [.045, .105, .125, .092, .125, .170, .140, .092, .062, .012])
L = np.full_like(X, 9.)
for i in range(29): L = np.minimum(L, seg(px[i], py[i], px[i + 1], py[i + 1], wd[i], wd[i + 1]))
for t0, sgn, reach, bend in ((.215, 1, .30, .62), (.215, -1, .30, .50), (.44, 1, .30, -.62), (.44, -1, .32, -.55)):   # legs: out to the elbow, then along the body, three toes
    i = t0 * 29; k = int(i); f = i - k; x0, y0 = px[k] * (1 - f) + px[k + 1] * f, py[k] * (1 - f) + py[k + 1] * f
    kx, ky = x0 + sgn * reach, y0 - bend * .10; fx, fy = kx + sgn * .07, ky + bend * .34; L = smin(L, seg(x0, y0, kx, ky, .075, .050), .06); L = smin(L, seg(kx, ky, fx, fy, .050, .034), .03)
    wx, wy = fx - kx, fy - ky; m = np.hypot(wx, wy); wx, wy = wx / m, wy / m
    for q in (-.75, 0, .75): c, s = np.cos(q), np.sin(q); L = smin(L, seg(fx, fy, fx + (wx * c - wy * s) * .11, fy + (wx * s + wy * c) * .11, .024, .013), .015)
h += .075 * dome(L, .11) * step(1.0, .95, dc); h -= .018 * step(.05, .0, np.abs(L - .03)) * step(.97, .94, dc)
hx, hy = px[1], py[1]; nx, ny = -(py[2] - py[0]), px[2] - px[0]; m = np.hypot(nx, ny); nx, ny = nx / m, ny / m
for s in (-1, 1): h += .02 * dome(np.hypot(X - hx - nx * .062 * s, Y - hy - ny * .062 * s) - .028, .028)                                        # eyes
# small signs of age: worn high parts, chips along the edges, cracks, pits
wear = np.clip(.78 + .20 * noise(5, 1), .25, 1.05); h *= wear; soft = blur(h, 5); h = h * .72 + soft * .28
rough = noise(26, 2); chips = step(1.35, 1.9, noise(14, 3)) * step(.004, .03, np.abs(h - blur(h, 9)) + .0); h -= chips * .022; h += .0035 * rough + .012 * noise(4, 5) * .5
def crack(pts, w):
    d = np.full_like(X, 9.); wob = noise(9, 7) * .035 + noise(24, 8) * .012
    for (ax, ay), (bx, by) in zip(pts, pts[1:]): vx, vy = bx - ax, by - ay; k = np.clip(((X - ax) * vx + (Y - ay) * vy) / (vx * vx + vy * vy), 0, 1); d = np.minimum(d, np.hypot(X + wob - ax - vx * k, Y + np.roll(wob, 90, 1) - ay - vy * k))
    return step(w, 0, d)
c = np.maximum(crack([(-2.35, 2.2), (-1.7, 2.5), (-1.25, 2.3), (-.8, 1.4), (-.35, .9), (-.3, 0)], .017), np.maximum(crack([(1.5, 6.3), (1.2, 5.6), (1.45, 4.9), (1.2, 4.3), (1.75, 3.9), (2.4, 3.7)], .015), crack([(-.8, 1.4), (-1.3, .8), (-1.5, 0)], .010))); h -= .035 * c
h = blur(h, 1.1)
px_m = W / n; gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px_m); gy = -(np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * H / n)
dirt = np.clip(.5 + (h - blur(h, 13)) * 9 + (h - blur(h, 34)) * 5, 0, 1) * (1 - .6 * c)
def small(a): return a.reshape(N, SS, N, SS).mean((1, 3))
k = .62; im = np.stack([.5 - small(gx) * k, .5 - small(gy) * k, .12 + .88 * small(dirt)], -1); im = (np.clip(im, 0, 1) * 255).round().astype(np.uint8); Image.fromarray(im).save(sys.argv[1], quality=int(sys.argv[3]) if len(sys.argv) > 3 else 76, method=6)
if len(sys.argv) > 2:
    q = np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(float) / 255; nn = np.dstack([(q[..., 0] - .5) / k, (q[..., 1] - .5) / k, np.ones((N, N))]); nn /= np.linalg.norm(nn, axis=2, keepdims=True); l = np.array([-.75, .1, .5]); l /= np.linalg.norm(l); s = np.clip(nn @ l, 0, 1) * (.35 + .8 * q[..., 2]); s[small(edge) < 0] = 0
    Image.fromarray((np.clip(s * 1.25, 0, 1) ** .6 * 255).astype(np.uint8)).resize((600, 850), Image.LANCZOS).save(sys.argv[2])
