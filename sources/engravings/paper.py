# paper.py: the old sheet all plates are printed on -> plate_paper.webp (1400 x 1400). Everything that darkens the paper is added up as absorption, then one exp at the end
import os, io, math, numpy as np
from PIL import Image, ImageDraw
import scipy.ndimage as ND
W = 1400; OUT = os.environ.get('PLATE_OUT', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')); LIMIT = 90 * 1000
yy, xx = np.mgrid[0:W, 0:W] / (W - 1.)
def noise(cell, seed):      # smooth noise, mean 0, spread 1; cell in pixels
    g = np.random.RandomState(seed); n = int(W / cell) + 4; a = ND.zoom(g.randn(n, n), W / (n - 3.), order=3)[:W, :W]; return (a - a.mean()) / a.std()
def fractal(cell, seed, o=4): return sum(noise(max(cell / 2 ** i, 1.2), seed + i) * .55 ** i for i in range(o)) / 1.3
sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def strokes(n, l0, l1, seed, w=1, bend=1.2):      # single fibres of the felt, drawn at double size
    g = np.random.RandomState(seed); im = Image.new('L', (W * 2, W * 2)); d = ImageDraw.Draw(im)
    for _ in range(n):
        c = g.rand(2) * W * 2; a = g.rand() * 6.283; L = (l0 + (l1 - l0) * g.rand() ** 2) * 2; k = g.randn() * bend; s = np.linspace(-.5, .5, 9); p = c + np.stack([np.cos(a + k * s) * s, np.sin(a + k * s) * s], 1) * L; d.line([tuple(q) for q in p], fill=int(110 + 145 * g.rand()), width=w)
    return np.asarray(im.resize((W, W), Image.BOX), float) / 255
A = np.zeros((W, W, 3)); add = lambda k, v: A.__iadd__(np.asarray(k)[..., None] * np.array(v))
felt = strokes(26000, 8, 34, 1); felt = ND.gaussian_filter(felt, .6); felt = (felt - felt.mean()) / felt.std(); cloud = fractal(330, 11, 5)
add(-(.020 * cloud + .015 * fractal(60, 21, 3) + .020 * felt + .013 * noise(2.6, 31) + .010 * noise(7, 32)), (1., 1.2, 1.6))
# the sieve of the paper maker: chain lines and, between them, the hair-thin laid lines
u = xx * W + 3 * noise(500, 41); add(.012 * np.exp(-((u % 92 - 46) / 2.6) ** 2) * (1 + .4 * noise(40, 42)), (1, 1.1, 1.3)); add(.0045 * np.cos((yy * W + 2 * noise(420, 43)) * 2 * math.pi / 5.2), (1, 1, 1.1))
# brown towards the edges, and from thumbs that held it
e = np.minimum(np.minimum(xx, 1 - xx), np.minimum(yy, 1 - yy)) * W; add(np.exp(-np.clip(e + 60 * cloud, 0, None) / 150) * .16 + np.exp(-np.clip(e + 14 * fractal(40, 51, 3), 0, None) / 26) * .20, (.36, .56, .80))
for x, y, r, k in ((.93, .90, 90, .10), (.06, .55, 80, .07), (.55, .985, 110, .08)): add(k * np.exp(-(np.hypot((xx - x) * W, (yy - y) * W * 1.25) / r) ** 2) * (1 + .3 * felt), (.7, .85, 1.))
# water stains: the water carries the brown to its rim and leaves it there
def stain(x, y, r, seed, k, ring=.8):
    d = np.hypot((xx - x) * W, (yy - y) * W) + r * .13 * fractal(r * .9, seed, 3) + r * .02 * noise(max(3., r * .06), seed + 9); add(k * (.34 * sm(r, r * .80, d) + ring * np.exp(-((d - r * .985) / (.010 * r + 1.6)) ** 2) * (.6 + .4 * sm(-1, 1, noise(70, seed + 5))) + .22 * ring * np.exp(-((d - r * .88) / (.05 * r)) ** 2)), (.50, .78, 1.08))
stain(.80, .24, 210, 61, .27); stain(.13, .83, 260, 71, .24); stain(.33, .10, 90, 81, .20); stain(.70, .95, 130, 91, .22); stain(.615, .70, 46, 101, .17)
# the foot of a cup that somebody put down on it
d = np.hypot((xx - .30) * W, (yy - .885) * W * 1.02); add(.17 * np.exp(-((d - 104) / 3.2) ** 2) * sm(-.7, 1.1, noise(120, 111) + .5 * noise(30, 112)) + .035 * np.exp(-((d - 98) / 9.) ** 2), (.6, .95, 1.3))
# fox marks and specks of bran
g = np.random.RandomState(121); fox = np.zeros((W, W))
for n, lo, hi, k0, k1 in ((90, 3, 17, .06, .26), (620, .7, 1.7, .10, .55)):
    for _ in range(n): r = lo + (hi - lo) * g.rand() ** 3; x, y = g.rand(2) * W; q = int(r * 3) + 2; a0, a1, b0, b1 = max(int(y) - q, 0), min(int(y) + q, W), max(int(x) - q, 0), min(int(x) + q, W); Y, X = np.mgrid[a0:a1, b0:b1]; fox[a0:a1, b0:b1] += (k0 + (k1 - k0) * g.rand()) * np.exp(-(np.hypot((X - x) * (.8 + .4 * g.rand()), Y - y) / r) ** 2)
add(np.clip(fox, 0, .8), (.55, .90, 1.25)); add(strokes(340, 22, 90, 131, 2, 1.6) * .16 - strokes(260, 22, 80, 132, 2, 1.6) * .10, (.8, 1.05, 1.4))
# two folds: a dark and a light side, worn white where the sheet was opened a hundred times; plates.js knows where they are (FOLD)
fx, fy = (xx - .36 - .0008 * np.sin(yy * 37)) * W, (yy - .62 - .0010 * np.sin(xx * 31)) * W; n1, n2 = noise(9, 141) * .5 + noise(46, 142) * .6, noise(9, 143) * .5 + noise(46, 144) * .6
relief = 0
for f, n_, k in ((fx, n1, 1.), (fy, n2, .72)): relief = relief + k * (.050 * np.exp(-np.abs(f + 1.8) / 4.2) * (f < 1) - .034 * np.exp(-np.abs(f - 2.2) / 5.) * (f > -1) + .030 * np.exp(-(np.clip(-f, 0, None) / 70)) * (f < 0) - .012 * np.exp(-(np.clip(f, 0, None) / 60)) * (f > 0)); add(.20 * k * np.exp(-(f / .85) ** 2) * sm(-1.2, .6, n_), (.7, .85, 1.))
add(relief * 1.75, (1, 1.06, 1.15)); worn = np.maximum(np.exp(-(fx / 2.3) ** 2) * sm(.25, 1.3, n1 + .2), .8 * np.exp(-(fy / 2.0) ** 2) * sm(.35, 1.3, n2 + .1))
# soft waves of a sheet that never lies flat
h = noise(300, 151) + .5 * noise(150, 152); s = ND.sobel(ND.gaussian_filter(h, 14), 1) + ND.sobel(ND.gaussian_filter(h, 14), 0); add(.016 * s / s.std(), (1, 1.04, 1.1))
c = np.exp(-A) * np.array([.800, .696, .505]); c = c * (1 - worn[..., None] * .7) + np.array([.80, .74, .62]) * worn[..., None] * .7; c = np.clip(c, 0, 1); c = np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055); im = Image.fromarray((c * 255 + np.random.RandomState(7).rand(W, W, 1)).clip(0, 255).astype(np.uint8))
for q in range(94, 20, -2):
    b = io.BytesIO(); im.save(b, 'WEBP', quality=q, method=6)
    if b.tell() < LIMIT: break
os.makedirs(OUT, exist_ok=True); open(os.path.join(OUT, 'plate_paper.webp'), 'wb').write(b.getvalue()); print('plate_paper.webp', b.tell(), 'bytes, quality', q, 'mean', np.asarray(im).reshape(-1, 3).mean(0).round())
