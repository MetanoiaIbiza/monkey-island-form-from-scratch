# Grows the boughs of the pines, savins and bushes of the island from rules, needle by needle, and draws them from the side.
# python3 grow.py <folder> [name ...]: needs numpy, Pillow and gcc. Every bough becomes <folder>/<name>.npy, 512 x 512 points: colour (linear, shade of the needles in it), normal, thin, kind, outline. pack.py puts them together
import sys, os, subprocess, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); S, C = 4, 512      # four points of the drawing for each point of the picture
class Heap:      # triangles that wait to be drawn
    def __init__(s, seed): s.R = np.random.default_rng(seed); s.T = []
    def strips(s, P, W, N, col, ao, kind, thin):      # P: n x k x 3 middle lines, W: n x k half widths, N: n x k x 3 which way the thing around looks (mixed in), col: n x k x 3. Every line is a ribbon that faces the eye and is round
        n, k = P.shape[:2]; d = np.gradient(P, axis=1); q = np.dstack([-d[..., 1], d[..., 0]]); q /= np.linalg.norm(q, axis=2, keepdims=True) + 1e-6; side = np.dstack([q, np.zeros((n, k, 1))])
        def corner(e):
            m = side * e * .8 + np.array([0, 0, .6 if e else 1.]); m = m * .55 + N; v = P + side * (W * e)[..., None]; v = v + np.array([0, 0, 1.]) * (W * (0 if e else .8))[..., None]
            return np.concatenate([v, m, col, ao[..., None], np.full((n, k, 1), kind, float), thin[..., None]], 2)
        L, M, Q = corner(-1.), corner(0.), corner(1.)
        for A, B in ((L, M), (M, Q)):
            a, b, c, d_ = A[:, :-1], B[:, :-1], A[:, 1:], B[:, 1:]; s.T += [np.stack([a, b, c], 2).reshape(-1, 3, 12), np.stack([b, d_, c], 2).reshape(-1, 3, 12)]
    def twig(s, P, r0, r1, col, ao=.8, foot=1.):      # foot: how thick its lower end is, a bough grows out of the limb in a point
        P = np.asarray(P, float)[None]; k = P.shape[1]; W = np.linspace(r0, r1, k)[None]; W[:, 0] *= foot; c = np.array(col)[None, None] * (1 + .25 * (s.R.random((1, k, 1)) - .5)); s.strips(P, W, np.zeros_like(P), np.repeat(c, 1, 0) * np.ones((1, k, 3)), np.full((1, k), ao), 0, np.zeros((1, k)))
    def leaf(s, P, D, U, l, w, col, ao, thin, fold=.35, kind=1, ends=(.0, .75, 1., .8, 0.)):      # flat leaves: P foot, D way, U upper side, all n x 3
        n = len(P); D = D / np.linalg.norm(D, axis=1, keepdims=True); X = np.cross(D, U); X /= np.linalg.norm(X, axis=1, keepdims=True) + 1e-6; Z = np.cross(X, D); t = np.linspace(0, 1, len(ends)); l = np.broadcast_to(l, n)[:, None]; w = np.broadcast_to(w, n)[:, None]; ao = np.broadcast_to(ao, n)
        def line(e):
            o = []
            for a, b in zip(t, ends):
                v = P + D * l * a + X * w * b * e + Z * w * abs(e) * b * fold - Z * l * .12 * a * a; m = Z - X * e * fold * 1.3; m = np.where(m[:, 2:] < 0, -m, m); o.append(np.concatenate([v, m, col * (1.12 if e == 0 else 1.), (ao * (.8 + .2 * a))[:, None], np.full((n, 1), kind, float), np.full((n, 1), thin)], 1))
            return np.stack(o, 1)
        L, M, Q = line(-1), line(0), line(1)
        for A, B in ((L, M), (M, Q)): a, b, c, d = A[:, :-1], B[:, :-1], A[:, 1:], B[:, 1:]; s.T += [np.stack([a, b, c], 2).reshape(-1, 3, 12), np.stack([b, d, c], 2).reshape(-1, 3, 12)]
    def draw(s, name, folder, half, foot=0.):
        T = np.concatenate(s.T).astype(np.float32); x = T[..., 0]; low = x[T[..., 1] < .03]; x -= low.mean() if len(low) and foot < 0 else 0; x *= min(1, half * .965 / np.abs(x).max()); y = T[..., 1]; y *= min(1, half * 1.95 / y.max()) if foot <= 0 else 1      # all of it has to fit into its cell, its foot in the middle
        m, o = f'{folder}/{name}.mesh', f'{folder}/{name}.raw'; open(m, 'wb').write(np.int32(len(T)).tobytes() + T.tobytes()); exe = f'{folder}/raster'
        if not os.path.exists(exe): subprocess.check_call(['gcc', '-O3', '-o', exe, f'{H}/raster.c', '-lm'])
        subprocess.check_call([exe, m, o, str(C * S), str(half), str(foot), str(half * 2)]); A = np.fromfile(o, np.float32).reshape(C * S, C * S, 12); os.remove(m); os.remove(o); return A
def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)
def cone(R, axis, a):      # n ways that stand at the angles a round the axis
    axis = unit(axis); x = unit(np.cross(axis, [.3, .2, .93])); y = np.cross(axis, x); f = R.random(len(a)) * 6.2832; return axis * np.cos(a)[:, None] + (x * np.cos(f)[:, None] + y * np.sin(f)[:, None]) * np.sin(a)[:, None]
def box(a, r):
    p = np.pad(a, ((r + 1, r), (r + 1, r)), mode='edge').cumsum(0).cumsum(1); n = 2 * r + 1; return (p[n:, n:] - p[:-n, n:] - p[n:, :-n] + p[:-n, :-n]) / (n * n)
def finish(A, deep, dark):      # shade from depth, then down to the size of the picture
    a = A[..., 11].astype(np.float64); z = np.where(a > 0, A[..., 6], 0).astype(np.float64); occ = 0
    for r, s, k in ((5, .06, .35), (16, .13, .6), (52, .3, .7)): b = box(a, r); m = box(z * a, r) / np.maximum(b, .02); occ = occ + k * np.clip((m - z) / (s * deep) + .1 * (b - .5), 0, 1) * np.clip(b * 1.7, 0, 1)
    ao = (dark + (1 - dark) * np.clip(1 - occ, 0, 1)) * A[..., 7]; thick = np.clip(1.25 - .11 * A[..., 10], .3, 1)
    Q = np.dstack([A[..., :3] * ao[..., None], A[..., 3:6], A[..., 9] * thick, A[..., 8]]) * a[..., None]; Q = np.dstack([Q, a]); Q = Q.reshape(C, S, C, S, -1).mean((1, 3)); al = Q[..., -1:]; return np.dstack([np.where(al > .002, Q[..., :-1] / np.maximum(al, .002), 0), al]).astype(np.float32)

# ---------------- Aleppo pine ----------------
GREEN = np.array([.112, .143, .050]); WOOD = [.235, .19, .155]
def tuft(h, tip, way, size=1., old=.0, count=54):      # the end of a shoot: fine needles, two by two, that stand close round its last ten centimetres
    R = h.R; way = unit(way); L = .13 * size; n = int(count * (.8 + .4 * R.random())); t = R.random(n) ** .75; foot = tip - way * (L * (1 - t))[:, None]; ang = np.radians(66 - 46 * t + 15 * (R.random(n) - .5) * 2)
    d = cone(R, way, ang); d = np.repeat(d, 2, 0) + R.normal(0, .075, (2 * n, 3)); d = unit(d + np.array([0, .10, .06])); foot = np.repeat(foot, 2, 0); t = np.repeat(t, 2); l = size * (.074 + .036 * R.random(2 * n)) * (.8 + .25 * t); u = np.linspace(0, 1, 5)[None, :, None]
    P = foot[:, None] + d[:, None] * l[:, None, None] * u + np.array([0, -1., 0]) * (l * (.05 + .16 * R.random(2 * n)))[:, None, None] * u * u; mid = tip - way * L * .35; N = unit(P - mid) * .85 + np.array([0, .1, .1]); W = np.full(P.shape[:2], .00138) * np.array([1., 1., .95, .75, .3]) * (.85 + .3 * R.random((2 * n, 1)))
    c = GREEN * (.78 + .44 * R.random((2 * n, 1))) * (1 + .22 * (R.random((2 * n, 1)) - .5) * np.array([1.6, 0, -1.])); dry = R.random(2 * n) < .012 + old; c[dry] = np.array([.24, .13, .05]) * (.7 + .5 * R.random((dry.sum(), 1))); g = np.array([.72, .86, 1., 1.12, 1.25]); col = c[:, None] * g[None, :, None]
    h.strips(P, W, N, col, np.broadcast_to(np.array([.42, .66, .85, .97, 1.]), P.shape[:2]) * (.7 + .3 * t)[:, None], 1, np.broadcast_to(np.array([.35, .55, .8, .95, 1.]), P.shape[:2]))
def limb(h, p, way, l, r, level, up=.5, spread=.6, steps=9, bare=.35, kids=(8, 3), size=1.):      # a branch with its side branches. Pines lift the ends of their twigs to the light
    R = h.R; p = np.asarray(p, float); way = unit(way); P = [p]; d = way
    for i in range(steps): d = unit(d + np.array([0, up * .16, 0]) + R.normal(0, .065, 3) * [1, 1, .8]); P.append(P[-1] + d * l / steps)
    P = np.array(P); h.twig(P, r, max(r * .35, .0022), np.array(WOOD) * (1.0 + .3 * (level == 0)), .5 + .12 * level, .12 if level == 0 else 1.); n = kids[level] if level < len(kids) else 0
    for i in range(n):
        t = bare + (1 - bare) * (i + R.random() * .7) / n; k = min(int(t * steps), steps - 1); q = P[k] + (P[k + 1] - P[k]) * (t * steps - k); a = unit(P[k + 1] - P[k]); s = 1 if (i + level) % 2 else -1; o = unit(np.array([-a[1] * s, a[0] * s, R.normal(0, .75)])); w = unit(a * (1 - spread * .55) + o * spread * (.8 + .5 * R.random())); m = l * (.62 - .34 * t) * (.75 + .5 * R.random())
        limb(h, q, w, m, r * .55, level + 1, up, spread, max(4, steps - 3), .4, kids, size)
    tuft(h, P[-1], P[-1] - P[-2] + [0, .004, 0], size); 
    if level >= len(kids) - 1 and l > .12:
        for t in ((.62,) if l < .2 else (.5, .74)): k = int(t * steps); a = unit(P[k + 1] - P[k]); s = R.choice([-1, 1]); w = unit(a + np.array([-a[1] * s, a[0] * s, R.normal(0, .9)]) * .75 + [0, .3, 0]); q = P[k] + w * .06; h.twig([P[k], q], .0026, .0022, WOOD, .6); tuft(h, q + w * .03, w, size * .95)
def cone_(h, p, way, l=.075):      # a closed cone: shiny brown scales
    R = h.R; way = unit(way); n = 70; t = (np.arange(n) + .5) / n; a = t * 60; x = unit(np.cross(way, [.3, .2, .93])); y = np.cross(way, x); r = l * .3 * np.sin(np.pi * (t * .86 + .12)) ** .8; o = x * np.cos(a)[:, None] + y * np.sin(a)[:, None]; P = p + way * (t * l)[:, None] + o * r[:, None] * .7
    h.leaf(P, way * .7 + o * .6, o, l * .17, l * .1, np.array([.26, .15, .085]) * (.7 + .6 * R.random((n, 1))), .55 + .45 * np.sin(t * 3.1), 0., .2, 0, (.7, 1., .9, .5, .1))
def pine_a(folder):      # a bough from the side, full
    h = Heap(11); limb(h, [0, 0, 0], [.10, 1, 0], .96, .011, 0, .42, .82, 10, .16, (13, 4), .74); return h.draw('pine_a', folder, .64, -.015), .5
def pine_b(folder):      # a loose one, that leans, with cones and dead twigs
    h = Heap(29); R = h.R; limb(h, [-.12, 0, 0], [.42, 1, .1], .95, .0115, 0, .3, .78, 10, .30, (9, 4), .74); limb(h, [-.10, .02, 0], [-.6, .8, -.1], .74, .008, 0, .5, .75, 8, .34, (7, 4), .74)
    for x, y, a in ((-.02, .30, -1), (.08, .46, 1), (-.22, .33, -1)): cone_(h, np.array([x, y, .10]), [a * .7, -.55, .2])
    for i in range(5): y = .08 + .07 * i; s = -1 if i % 2 else 1; p = np.array([-.10 + .30 * y, y, 0]); w = np.array([s * .8, .5, .3]); q = p + w * (.10 + .08 * R.random()); h.twig([p, (p + q) / 2 + [0, .012, 0], q], .003, .001, [.27, .24, .21], .8); h.twig([(p + q) / 2, q + [s * -.03, .05, 0]], .002, .0008, [.27, .24, .21], .8)
    return h.draw('pine_b', folder, .64, -.015), .5
def pine_c(folder):      # the end of a bough, seen from in front: tufts that look at us from a loose round pad with holes in it
    h = Heap(47); R = h.R; spots = []
    for i in range(1500):
        a, r = R.random() * 6.2832, .50 * np.sqrt(R.random()); r *= 1 + .2 * np.sin(a * 3 + 1) + .1 * np.sin(a * 7); p = np.array([np.cos(a) * r, .64 + np.sin(a) * r * .9])
        if all(np.hypot(*(p - q)) > .066 + .05 * (np.sin(p[0] * 9) * np.sin(p[1] * 11) > .5) for q in spots): spots.append(p)
    for p in spots:
        o = np.array([p[0], p[1] - .64]); r = np.hypot(*o) / .55; z = .24 * (1 - r * r) + .05 * R.normal(); w = np.array([o[0] * 1.5, o[1] * 1.3 + .25, .75 - .45 * r]) + R.normal(0, .22, 3); tip = np.array([p[0], p[1], z]); f = np.array([o[0] * .25, .60 + o[1] * .2, z - .32]); m = (tip * .6 + f * .4) - [0, .02, .05]; q = tip - unit(w) * .05; h.twig([q + (m - q) * .62, q + (m - q) * .3, q], .0042, .0022, WOOD, .4); tuft(h, tip, w, .82)
    return h.draw('pine_c', folder, .64, 0.), .55
def pine_d(folder):      # a long flat spray: the rim of a pad, tufts to both sides
    h = Heap(83); R = h.R; limb(h, [-.02, 0, 0], [-.05, 1, .1], .98, .010, 0, .2, 1.0, 12, .06, (17, 4), .72); return h.draw('pine_d', folder, .64, -.015), .4
# ---------------- savin (juniper with scales) ----------------
def savin(folder):
    h = Heap(5); R = h.R; G = np.array([.070, .108, .040]); lines = []
    def grow(p, d, l, level, tone=.8, mid=None):      # tone: dark where a spray begins, bright at its tips. mid: the middle of the spray it belongs to, so that every spray is round in the light
        n = max(3, int(l / .028)); P = [np.array(p)]; d = unit(d)
        for i in range(n): d = unit(d + [0, .10, 0] + R.normal(0, .07, 3) * [1, 1, .7]); P.append(P[-1] + d * l / n)
        P = np.array(P); 
        if level < 2: h.twig(P, [.009, .0045][level], .0022, [.22, .165, .125], .6)
        lines.append((P, level, tone, mid)); 
        if level < 4:
            m = [11, 8, 6, 4][level]
            for i in range(m):
                t = [.12, .12, .15, .2][level] + .84 * (i + R.random() * .6) / m; t = min(t, .97); k = min(int(t * n), n - 1); q = P[k] + (P[k + 1] - P[k]) * (t * n - k); a = unit(P[k + 1] - P[k]); s = 1 if i % 2 else -1; w = a * .82 + unit(np.array([-a[1] * s, a[0] * s, R.normal(0, .9)])) * (.62 + .2 * R.random()); grow(q, w, max(l * (.5 - .26 * t) * (.8 + .5 * R.random()), .035), level + 1, tone * (.62 + .62 * t) * (.88 + .24 * R.random()) if level else .8 * (.8 + .4 * R.random()), q + unit(w) * l * .16 - [0, .02, .07] if level < 2 else mid)
    grow([0, 0, 0], [.03, 1, 0], .95, 0); grow([.02, .02, .05], [.42, 1, .3], .7, 1, .9); grow([-.02, .02, .05], [-.46, 1, .25], .62, 1, .85)
    for P, lv, tone, mid in lines:
        if lv < 2 and lv != 1: continue
        k = len(P); u = np.linspace(0, k - 1, k * 2); Q = np.stack([np.interp(u, np.arange(k), P[:, i]) for i in range(3)], 1); t = np.linspace(0, 1, len(Q)); w = .0034 * (1 - .5 * t) * (1 + .25 * np.sin(np.arange(len(Q)) * 2.6)); g = G * tone * 1.3 * (.8 + .4 * R.random()) * (1 + .5 * t[:, None] * (lv > 2)); g = g * (1 + .25 * (R.random() - .5) * np.array([1.5, 0, -1])); c = np.array([P[k // 2][0], P[k // 2][1], P[k // 2][2] - .06]) if mid is None else mid; h.strips(Q[None], w[None], unit(Q - c)[None] * 1.1, g[None], (.55 + .45 * t)[None] * (.8 if lv < 3 else 1.), 1, (.25 + .6 * t)[None])
    return h.draw('savin', folder, .56, -.01), .4
# ---------------- mastic ----------------
def mastic(folder):
    h = Heap(21); R = h.R; G = np.array([.062, .104, .030]); feet = []
    def grow(p, d, l, r, level):
        n = 7; P = [np.array(p, float)]; d = unit(d)
        for i in range(n): d = unit(d + [0, .07, 0] + R.normal(0, .11, 3) * [1, 1, .8]); P.append(P[-1] + d * l / n)
        P = np.array(P); h.twig(P, r, r * .4, [.24, .185, .15] if level < 2 else [.22, .12, .08], .6 + .1 * level); m = [6, 5, 0][level]
        for i in range(m): t = .28 + .7 * (i + R.random() * .7) / m; k = min(int(t * n), n - 1); a = unit(P[k + 1] - P[k]); s = 1 if i % 2 else -1; grow(P[k] + (P[k + 1] - P[k]) * (t * n - k), a * .8 + unit(np.array([-a[1] * s, a[0] * s, R.normal(0, .8)])) * .75, l * (.62 - .25 * t) * (.8 + .4 * R.random()), r * .55, level + 1)
        light = R.random()
        if level: 
            for i in range(6 if level == 1 else 7): t = .3 + .7 * (i + .5) / 6.5; t = min(t, .995); k = min(int(t * n), n - 1); feet.append((P[k] + (P[k + 1] - P[k]) * (t * n - k), unit(P[k + 1] - P[k]), (.5 + .62 * t) * (.85 + .3 * light), P[-1] * .5 + P[0] * .5 - [0, .03, .08]))
    for x, w in ((0, [.05, 1, 0]), (-.02, [-.55, .9, .15]), (.02, [.6, .85, .15]), (.0, [.22, 1, -.3]), (0, [-.25, 1, .3])): grow([x, 0, 0], w, .56 + .14 * R.random(), .0075, 0)
    for p, a, tone, mid in feet:      # a leaf: a stem with four or five pairs of leathery leaflets
        w = unit(a * .45 + cone(R, a, np.array([1.05]))[0] + [0, .15, .15]); l = .058 + .03 * R.random(); m = int(R.integers(4, 6)); up = unit(np.cross(np.cross(w, [0, 1, .5]), w) + R.normal(0, .3, 3)); x = unit(np.cross(w, up)); q = p + w * l; h.twig([p, (p + q) / 2 + up * .004, q], .0011, .0008, [.15, .09, .04], .7)
        t = np.repeat((np.arange(m) + 1.) / m, 2) * .94; s = np.tile([1., -1.], m)[:, None]; P = p + w * (l * t)[:, None]; D = x * s * .85 + w * .55 + up * .12; g = G * 1.12 * tone * (.8 + .4 * R.random()) * (1 + .3 * (R.random((2 * m, 1)) - .5)); up = up * .6 + unit(q - mid) * .9
        if R.random() < .16: g = g * [1.5, 1.35, .9]
        h.leaf(P, D + R.normal(0, .13, (2 * m, 3)), np.tile(up, (2 * m, 1)) + R.normal(0, .22, (2 * m, 3)), .027 + .008 * R.random(2 * m), .0058, g, .82 + .18 * t, .6, .3)
    return h.draw('mastic', folder, .5, -.005), .35
# ---------------- rosemary and heath ----------------
def rosemary(folder):
    h = Heap(64); R = h.R; G = np.array([.085, .112, .060]); n = 46
    for i in range(n):
        a = (i + R.random()) / n * 2 - 1; l = .34 + .30 * R.random() * (1 - .4 * a * a) + .10 * (1 - a * a); d = unit([a * .95 + .15 * R.normal(), 1, R.normal(0, .38)]); k = 12; P = [np.array([a * .05, 0, R.normal(0, .04)])]
        for j in range(k): d = unit(d + [-.02 * a, .09, 0] + R.normal(0, .05, 3)); P.append(P[-1] + d * l / k)
        P = np.array(P); h.twig(P, .0034, .0012, [.22, .17, .13], .6); m = int(l / .0042); t = .22 + .78 * (np.arange(m) + R.random(m)) / m; t = np.minimum(t, .999); u = t * k; j = np.minimum(u.astype(int), k - 1); Q = P[j] + (P[j + 1] - P[j]) * (u - j)[:, None]; A = unit(P[j + 1] - P[j]); f = R.random(m) * 6.2832; x = unit(np.cross(A, [.1, .2, 1.])); y = np.cross(A, x); o = x * np.cos(f)[:, None] + y * np.sin(f)[:, None]; w = unit(A * (.75 + .5 * t)[:, None] + o * .85)
        g = G * (.78 + .44 * R.random((m, 1))) * (.75 + .45 * t)[:, None]; h.leaf(Q, w, o * .3 + A + [0, 0, .5], (.024 + .008 * R.random(m)) * (1.1 - .45 * t), .0020, g, .55 + .45 * t, .55, .25, 1, (.6, 1., .9, .3))
        if i % 3 != 1:
            q = np.where((t > .55) & (t < .95) & (R.random(m) < .2))[0]
            if len(q): e = np.repeat(q, 3); h.leaf(Q[e] + o[e] * .008, unit(o[e] + R.normal(0, .5, (len(e), 3)) + [0, .2, .5]), R.normal(0, .3, (len(e), 3)) + [0, .3, 1.], .010, .0036, np.array([.34, .34, .62]) * (.8 + .4 * R.random((len(e), 1))), .95, .5, .2, 2, (.4, 1., .8, .3))
    return h.draw('rosemary', folder, .36, 0.), .22
ALL = dict(pine_a=pine_a, pine_b=pine_b, pine_c=pine_c, pine_d=pine_d, savin=savin, mastic=mastic, rosemary=rosemary)
if __name__ == '__main__':
    d = sys.argv[1]; os.makedirs(d, exist_ok=True)
    for n in sys.argv[2:] or ALL: A, deep = ALL[n](d); P = finish(A, deep, .30); np.save(f'{d}/{n}.npy', P); a = P[..., -1]; print(n, 'cover', round(float(a.mean()), 3), 'colour', [round(float((P[..., i] * a).sum() / a.sum()), 3) for i in range(3)])
