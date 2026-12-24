# leaves.py <out.webp> <out.png to look at>     paints the leaf picture of the plants: 512 x 512, four cells of 256 x 256, all upright and lit from above
#   top left pine | top right juniper | bottom left mastic | bottom right: 128 px rosemary stems, 128 px bark
# R = brightness, G = flowers and twigs, B = how much light goes through, A = shape; all multiplied by A
import sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
SS = 4; N = 256 * SS
class Cell:
    def __init__(s, w=N, h=N): s.w, s.h = w, h; s.im = [Image.new('F', (w, h), 0) for _ in range(4)]; s.d = [ImageDraw.Draw(i) for i in s.im]
    def poly(s, pts, bright, accent=0., thin=1.):
        for d, v in zip(s.d, (min(1., max(0., bright)), accent, thin, 1.)): d.polygon(pts, fill=v)
    def arr(s): return np.stack([np.asarray(i, dtype=np.float32) for i in s.im], -1)
rng = np.random.default_rng(5)
R = lambda a=0., b=1.: float(rng.uniform(a, b))
def leaf(c, x, y, ang, L, W, bright, accent=0., thin=1., point=1., bend=0., half=.16):
    n = 7; dx, dy = math.cos(ang), math.sin(ang); mid = []; lft = []; rgt = []
    for i in range(n + 1):
        t = i / n; w = W * math.sin(math.pi * min(1, t ** .8)) ** point; b = bend * t * t * L
        px, py = x + dx * L * t - dy * b, y + dy * L * t + dx * b; mid.append((px, py)); lft.append((px - dy * w, py + dx * w)); rgt.append((px + dy * w, py - dx * w))
    c.poly(lft + mid[::-1], bright, accent, thin); c.poly(rgt + mid[::-1], bright - half, accent, thin * .9)
def needle(c, x, y, ang, L, W, b0, b1, thin=.85):   # dark at its foot, light at its tip
    dx, dy = math.cos(ang), math.sin(ang); P = lambda t, w: (x + dx * L * t - dy * w, y + dy * L * t + dx * w)
    c.poly([P(0, W * .7), P(.45, W), P(1, 0), P(.45, -W), P(0, -W * .7)], b0, 0, thin); c.poly([P(.38, W), P(1, 0), P(.38, -W)], b1, 0, thin)
def stick(c, x0, y0, x1, y1, w0, w1, bright, accent=.0, thin=.0):
    a = math.atan2(y1 - y0, x1 - x0); s, k = math.sin(a), math.cos(a); c.poly([(x0 - s * w0, y0 + k * w0), (x1 - s * w1, y1 + k * w1), (x1 + s * w1, y1 - k * w1), (x0 + s * w0, y0 - k * w0)], bright, accent, thin)
UP = -math.pi / 2
YY, XX = np.mgrid[0:N, 0:N].astype(np.float32)
def behind(c, x, y, r, k):   # the clump that comes next throws a soft shadow on what is already there
    a = np.asarray(c.im[0]) * (1 - k * np.clip(1.25 - np.hypot(XX - x, (YY - y) * 1.1) / r, 0, 1) ** .8); c.im[0] = Image.fromarray(a.astype(np.float32)); c.d[0] = ImageDraw.Draw(c.im[0])
def clumps(n_ring, rx, ry, inner, wob=.12):
    # places of the clumps: a ring with gaps and a few in the middle, drawn from the top (behind) to the bottom (in front)
    C = N / 2; out = []
    for i in range(n_ring): a = (i + R(-.22, .22)) / n_ring * 6.283 + .3; k = 1 + R(-wob, wob); out.append((C + math.cos(a) * rx * N * k, C + math.sin(a) * ry * N * k))
    for x, y in inner: out.append((C + x * N, C + y * N))
    return sorted(out, key=lambda p: p[1])

def pine():
    c = Cell(); C = N / 2
    for q, (gx, gy) in enumerate(clumps(8, .285, .27, [(-.1, -.12), (.12, -.07), (-.13, .08), (.08, .12), (0, 0)])):
        g = N * R(.105, .135); lift = .06 * (C - gy) / C; behind(c, gx, gy - g * .25, g * 1.55, .8); stick(c, C + (gx - C) * .3, C + (gy - C) * .3 + 20, gx, gy, 6, 4, .22, .35)
        spots = [(R(-1, 1), R(-.8, .8)) for _ in range(9)] + [(math.sin(k * 1.05 - 2.6) * .8, -.55 - .25 * math.cos(k * 1.05 - 2.6)) for k in range(6)]
        for sx, sy in sorted(spots, key=lambda s: -s[1]):   # low and dark first, the light tops over them
            x, y = gx + sx * g * .85, gy + sy * g * .8; h = (1 - sy) / 2; out = math.atan2(sy * .8 - .75, sx * .95) + R(-.25, .25); base = .06 + .52 * h ** 1.3 + lift + R(-.05, .05); m = 19; L0 = N * R(.058, .08)
            for k in range(m): na = out + (k / (m - 1) - .5) * 4.3 + R(-.12, .12); L = L0 * R(.72, 1.08) * (1.12 - .34 * abs(na - out) / 2.1); needle(c, x, y, na, L, 5.4, base * .55, base + .06 + .34 * h + R(-.05, .1))
    return c.arr()
def juniper():
    c = Cell(); C = N / 2
    for q, (gx, gy) in enumerate(clumps(8, .25, .22, [(-.09, -.1), (.1, -.05), (-.1, .09), (.09, .13), (0, .02)])):   # sprays that rise like small flames
        behind(c, gx, gy - N * .03, N * .15, .75)
        for s in sorted(range(5), key=lambda s: -abs(s - 2)):
            lean = (s - 2) * .42 + (gx - C) / C * .5 + R(-.1, .1); out = UP + lean; L = N * R(.15, .2) * (1 - .12 * abs(s - 2)); x, y = gx + (s - 2) * N * .012, gy + N * .07; base = .04 + .08 * (2 - abs(s - 2)) + .05 * (C - gy) / C
            stick(c, x, y, x + math.cos(out) * L * .85, y + math.sin(out) * L * .85, 5, 2, .2, .25)
            for k in range(17):
                t = k / 16; bx, by = x + math.cos(out) * L * t, y + math.sin(out) * L * t; side = -1 if k % 2 else 1; w = L * .34 * (1 - t) ** .8 * min(1, .5 + t * 2) + L * .1; na = out + side * R(.4, .75)
                for j in range(3): leaf(c, bx + math.cos(na) * w * j / 3, by + math.sin(na) * w * j / 3, na + R(-.3, .3), w * .62, 7.6, base + .62 * t ** 1.2 + .07 * j + R(-.06, .08), 0, .55, .8, 0, .1)
    return c.arr()
def mastic():
    c = Cell(); C = N / 2
    for q, (gx, gy) in enumerate(clumps(8, .27, .255, [(-.1, -.11), (.11, -.06), (-.12, .08), (.08, .12), (0, 0)])):
        g = N * R(.11, .135); behind(c, gx, gy - g * .1, g * 1.6, .8)
        for s in sorted([(R(-1, 1), R(-.5, 1)) for _ in range(5)] + [(-.85, -.1), (-.45, -.6), (0, -.8), (.5, -.6), (.9, -.1)], key=lambda s: -s[1]):
            sx, sy = s; h = min(1, max(0, (1 - sy) / 2)); x, y = gx + sx * g * .4, gy + sy * g * .4 + g * .25; out = math.atan2(sy * .8 - .5, sx) + R(-.25, .25); L = N * R(.12, .155); base = .04 + .62 * h ** 1.3 + .05 * (C - gy) / C
            stick(c, x, y, x + math.cos(out) * L, y + math.sin(out) * L, 4, 2, base * .8, .5, .2)
            for k in range(5):
                t = .16 + .84 * k / 4; bx, by = x + math.cos(out) * L * t, y + math.sin(out) * L * t
                for side in ((-1, 1) if k < 4 else (0,)): na = out + side * R(.7, 1.05); leaf(c, bx, by, na, L * R(.4, .52), L * .105, base + .2 * t * h + R(-.07, .13), 0, 1., .75, R(-.1, .1), .15)
    return c.arr()
def rosemary():
    c = Cell(N // 2, N); w = N // 2; stems = []
    for i in range(16): stems.append((i, (i / 15 - .5) * .84 + R(-.06, .06), R(.58, .97)))
    stems.sort(key=lambda s: -abs(s[1]) + s[2] * .4)
    for q, (i, lean, high) in enumerate(stems):
        base = .2 + .42 * q / 15; n = 34; x0 = w / 2 + lean * w * .3; bend = lean * w * .95
        P = lambda t: (x0 + bend * t * (.5 + .5 * t), N * .985 - N * .93 * high * t)
        for k in range(n): a, b = P(k / n), P((k + 1) / n); stick(c, *a, *b, 4.5 * (1 - .6 * k / n), 4.5 * (1 - .6 * k / n), base * .75, .3)
        for k in range(n):
            t = .06 + .94 * k / n; x, y = P(t); a = math.atan2(-N * .93 * high, bend)
            for side in (-1, 1): leaf(c, x, y, a + side * R(.35, .85), N * .05 * (1.15 - .5 * t) * R(.8, 1.2), 5., base + .42 * t + R(-.08, .12), 0, .8, .9, 0, .12)
        for k in range(8):
            t = R(.52, .97); x, y = P(t); f = N * .0115 * R(.8, 1.25); x += R(-1.8, 1.8) * f; v = R(.7, 1.)
            for p in range(4): b = p * math.pi / 2 + R(0, .6); leaf(c, x, y, b, f * 1.5, f * .62, v, 1., 1., .8, 0, .1)
    return c.arr()
def bark():
    # long plates between dark cracks, repeats in both directions
    h, w = N, N // 2; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); u, v = xx / w, yy / h; cols, rows = 9, 6
    pts = [((i + .5 + R(-.3, .3)) / cols, (j + .5 * (i % 2) + R(.1, .9)) / rows) for i in range(cols) for j in range(rows)]; d1 = np.full((h, w), 9., np.float32); d2 = d1.copy(); tone = d1 * 0
    for k, (a, b) in enumerate(pts):
        for oa in (-1, 0, 1):
            for ob in (-1, 0, 1):
                wob = .018 * np.sin(v * 6.283 * 4 + k) + .008 * np.sin(v * 6.283 * 11 + k * 2); d = np.hypot((u - a - oa + wob) * cols, (v - b - ob + .01 * np.sin(u * 6.283 * 7 + k)) * rows * .8); near = d < d1; d2 = np.where(near, d1, np.minimum(d2, d)); d1 = np.where(near, d, d1); tone = np.where(near, (k * .618) % 1, tone)
    crack = np.clip((d2 - d1) / .42, 0, 1); grain = .5 + .5 * np.sin(u * 6.283 * 26 + 2.5 * np.sin(v * 6.283 * 3) + tone * 20); out = (.3 + .7 * crack ** .7) * (.62 + .26 * tone + .12 * grain)
    return np.stack([out, tone * .45, out * 0, out * 0 + 1], -1)
A = np.zeros((2 * N, 2 * N, 4), np.float32); A[:N, :N] = pine(); A[:N, N:] = juniper(); A[N:, :N] = mastic(); A[N:, N:N + N // 2] = rosemary(); A[N:, N + N // 2:] = bark()
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); inside = (np.hypot(xx / N - .5, yy / N - .5) < .492)[..., None]
for a, b in ((0, 0), (0, N), (N, 0)): A[a:a + N, b:b + N] *= inside   # nothing touches the neighbour
A[..., :3] *= A[..., 3:]
size = 512; small = np.stack([np.asarray(Image.fromarray(A[..., k]).resize((size, size), Image.BOX)) for k in range(4)], -1)
for (x, y, w, h) in ((0, 0, 256, 256), (256, 0, 256, 256), (0, 256, 256, 256)):   # the thick middle lets less light through than the rim
    a = small[y:y + h, x:x + w, 3]; soft = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(11)), np.float32) / 255; small[y:y + h, x:x + w, 2] *= np.clip(1.3 - soft * 1.05, .14, 1)
out = np.clip(small * 255 + .5, 0, 255).astype(np.uint8); im = Image.fromarray(out, 'RGBA'); im.save(sys.argv[1], 'WEBP', lossless=True, quality=100, exact=True, method=6)
# a look at it: as large as it is, and small as it is seen from afar
def look(r):
    a = r[..., 3:]; k = r[..., :1] / np.maximum(a, .01); g = r[..., 1:2] / np.maximum(a, .01); d, l = np.array([.03, .062, .02]), np.array([.3, .44, .095]); col = (d + (l - d) * k) * (1 - g) + np.array([.42, .3, .6]) * g * (.4 + .6 * k); return np.clip(col * a + (1 - a) * np.array([.55, .38, .3]), 0, 1) ** (1 / 2.2)
W = np.full((512, 512 + 300, 3), .3); W[:, :512] = look(small); y = 0
for s in (64, 32, 16):
    t = np.stack([np.asarray(Image.fromarray(small[..., k].astype(np.float32)).resize((s * 2, s * 2), Image.BOX)) for k in range(4)], -1); t[..., 3] = (t[..., 3] > .42); t[..., :3] *= t[..., 3:]; p = look(t); p = np.kron(p, np.ones((128 // s, 128 // s, 1)))[:160 if s < 64 else 192, :300 if s < 64 else 256]; W[y:y + p.shape[0], 512:512 + p.shape[1]] = p; y += p.shape[0]
Image.fromarray((W * 255).astype(np.uint8)).save(sys.argv[2])
