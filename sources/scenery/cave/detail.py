# Makes gx_cave_rock.webp: wet limestone that tiles. Red, green: slope of the surface (normal map), blue: height and cracks.
# detail.py <out.webp> [preview.png]
import sys, numpy as np
from PIL import Image
N = 512; rng = np.random.default_rng(12)
yy, xx = np.mgrid[0:N, 0:N] / N

def perlin(px, py, u=None, v=None, seed=0):            # gradient noise with px * py cells per tile
    u = xx if u is None else u; v = yy if v is None else v
    r = np.random.default_rng(1000 + seed); a = r.random((py, px)) * 2 * np.pi; gx, gy = np.cos(a), np.sin(a)
    x = u * px; y = v * py; i = np.floor(x).astype(int); j = np.floor(y).astype(int); f = x - i; g = y - j
    def d(a, b): I = (i + a) % px; J = (j + b) % py; return gx[J, I] * (f - a) + gy[J, I] * (g - b)
    s = f ** 3 * (f * (f * 6 - 15) + 10); t = g ** 3 * (g * (g * 6 - 15) + 10)
    return (d(0, 0) * (1 - s) + d(1, 0) * s) * (1 - t) + (d(0, 1) * (1 - s) + d(1, 1) * s) * t
def fbm(p, q, o, seed, u=None, v=None): return sum(perlin(p * 2 ** k, q * 2 ** k, u, v, seed + k) * .55 ** k for k in range(o))
def cells(px, py, u, v, seed):                          # distance to the nearest and second nearest of random points
    r = np.random.default_rng(2000 + seed); jx = r.random((py, px)); jy = r.random((py, px)); x = u * px; y = v * py; i = np.floor(x).astype(int); j = np.floor(y).astype(int)
    a = np.full(x.shape, 9.); b = a.copy()
    for m in range(-1, 2):
        for n in range(-1, 2):
            I = (i + m) % px; J = (j + n) % py; d = np.hypot(i + m + jx[J, I] - x, j + n + jy[J, I] - y); b = np.where(d < a, a, np.minimum(b, d)); a = np.minimum(a, d)
    return a, b

# bent coordinates, so nothing looks like a grid
wu = xx + .035 * fbm(4, 4, 3, 1); wv = yy + .035 * fbm(4, 4, 3, 11)
h = .55 * fbm(3, 4, 6, 20, wu, wv)                                                      # big lumps
f1, f2 = cells(7, 11, wu, wv, 1); h += .34 * np.minimum(f1, .8) ** 2                      # scallops the water has licked out: hollow dishes with sharp rims
g1, g2 = cells(17, 26, wu, wv, 2); h += .13 * np.minimum(g1, .8) ** 2
r = 1 - np.abs(fbm(5, 9, 4, 40, wu, wv)) * 2.2; h += .10 * np.clip(r, 0, 1) ** 3           # small ridges
c1, c2 = cells(4, 5, xx + .06 * fbm(5, 5, 4, 60), yy + .06 * fbm(5, 5, 4, 70), 5); crack = np.exp(-((c2 - c1) / .035) ** 2) * np.clip(.35 + 1.6 * perlin(3, 3, seed=80), 0, 1)
h -= .20 * crack                                                                        # cracks
p1, _ = cells(40, 40, wu, wv, 8); pit = np.clip(1 - p1 / .33, 0, 1) * (perlin(6, 6, seed=81) > .08); h -= .055 * pit   # little holes
h += .030 * fbm(48, 48, 3, 90)                                                          # grain
h -= h.mean(); K = 17.                                                                  # how steep
dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * K; dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * K; l = np.sqrt(dx * dx + dy * dy + 1)
lo, hi = np.percentile(h, [1, 99]); hh = np.clip((h - lo) / (hi - lo), 0, 1); blur = sum(np.roll(np.roll(hh, a, 0), b, 1) for a in range(-6, 7, 3) for b in range(-6, 7, 3)) / 25
cav = np.clip(.5 + (hh - .5) * .55 + (hh - blur) * 1.6 - crack * .25, 0, 1)
im = np.stack([-dx / l * .5 + .5, -dy / l * .5 + .5, cav], -1); im = Image.fromarray((im * 255 + .5).astype(np.uint8))
im.save(sys.argv[1], quality=86, method=6)
if len(sys.argv) > 2:
    n = np.stack([-dx / l, -dy / l, 1 / l], -1); L = np.array([-.55, -.6, .58]); s = np.clip((n * L).sum(-1), 0, 1) * (.35 + .65 * cav); s = np.tile(s, (2, 2)); Image.fromarray((np.clip(s, 0, 1) ** .6 * 255).astype(np.uint8)).save(sys.argv[2])
