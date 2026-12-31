#!/usr/bin/env python3
"""paint.py <garment> <folder with the numbers of fold.mjs> : turns folds into the pictures of the game
colour (with wear, seams, dust), directions of the surface (red, green) with the shade of the folds in blue, and gloss with the folds of the bent joint in red and blue"""
import json, sys, os
import numpy as np, cv2
from PIL import Image
what, src = sys.argv[1:3]
GAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../game/assets/')
info = json.load(open(f'{src}/{what}.json')); S = info['size']
rd = lambda n, N, c: np.fromfile(f'{src}/{what}_{n}.f32', np.float32).reshape(N, N, c).squeeze()
mask, place, look = rd('mask', S, 1), rd('place', S, 3), rd('look', S, 3)
rng = np.random.default_rng(5)
blur = lambda a, s: cv2.GaussianBlur(a.astype(np.float32), (0, 0), s)
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def spread(a, m):
    """fills everything outside of the pieces of cloth with the colour of the nearest edge, so that no foreign colour creeps in when the picture gets smaller"""
    a = a.astype(np.float32); m = m.astype(np.float32); out = a * (m[..., None] if a.ndim == 3 else m); w = m.copy(); lv = []
    while min(w.shape) > 2: lv.append((out, w)); h = (max(1, w.shape[0] // 2), max(1, w.shape[1] // 2)); out = cv2.resize(out, h[::-1], interpolation=cv2.INTER_AREA); w = cv2.resize(w, h[::-1], interpolation=cv2.INTER_AREA)
    res = out / np.maximum(w[..., None] if a.ndim == 3 else w, 1e-6)
    for o, w in reversed(lv): res = cv2.resize(res, w.shape[::-1], interpolation=cv2.INTER_LINEAR); k = np.clip(w, 0, 1); k = k[..., None] if a.ndim == 3 else k; res = np.where(k > 1e-4, o / np.maximum(k, 1e-6) * k + res * (1 - k), res)
    return res
def big(name, c, smooth=1.0):
    N = info['nets'][name.split('_')[0]]; a = spread(rd(name, N, c), rd(name.split('_')[0] + '_m', N, 1)); a = blur(a, .55 * smooth); return cv2.resize(a, (S, S), interpolation=cv2.INTER_CUBIC)
def noise(f, seed=0, stretch=(1, 1)):
    r = np.random.default_rng(seed); g = r.random((max(2, int(f * stretch[1])) + 3, max(2, int(f * stretch[0])) + 3)).astype(np.float32); a = cv2.resize(g, (S + 60, S + 60), interpolation=cv2.INTER_CUBIC)[30:30 + S, 30:30 + S]; return (a - a.mean()) / a.std()
Y, Xp = np.mgrid[0:S, 0:S].astype(np.float32)
def line(pts, dash=None, w=1.0, off=0.0):
    """distance (texels) to a line of points, and how far along it"""
    d = np.full((S, S), 1e3, np.float32); t = np.zeros((S, S), np.float32); L = 0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = x1 - x0, y1 - y0; l = np.hypot(dx, dy); u = np.clip(((Xp - x0) * dx + (Y - y0) * dy) / l / l, 0, 1); e = np.hypot(Xp - x0 - u * dx, Y - y0 - u * dy); s = np.sign((Xp - x0) * dy - (Y - y0) * dx); k = e < np.abs(d); d = np.where(k, e * np.where(s == 0, 1, s), d); t = np.where(k, L + u * l, t); L += l
    return d, t
def normal(h): return np.stack([-cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 8], -1)
def put(name, a, q, small=None):
    a = np.clip(a, 0, 255).round().astype(np.uint8); Image.fromarray(a).save(GAME + name + '.webp', quality=q, method=6, exact=True); s = [name, os.path.getsize(GAME + name + '.webp')]
    if small: Image.fromarray(cv2.resize(a, (small[0], small[0]), interpolation=cv2.INTER_AREA)).save(GAME + name + '_m.webp', quality=small[1], method=6); s.append(os.path.getsize(GAME + name + '_m.webp'))
    print(*s)
code = lambda n: n * 127.5 + 127.5
def trousers():
    old = np.asarray(Image.open(os.path.join(src, 'old_trousers_c.webp')).convert('RGB')).astype(np.float32); keep = ((Xp > 668) & (Y > 785)).astype(np.float32)      # belt and buckle stay
    y, front = place[..., 1], ss(-.2, .6, spread(look, mask)[..., 2]); y = spread(y, mask)
    n0, n1, h0, h1 = big('rest_n', 3), big('bent_n', 3), big('rest_h', 1), big('bent_h', 1)
    # a leg that stands: the cloth lies quiet on thigh and calf and gathers above the boot, behind the knee and under the seat. Long folds hang down from there
    quiet = .16 + .84 * np.clip(ss(.34, .1, y) + .55 * np.exp(-((y - .5) / .06) ** 2) * (1 - .5 * front) + .75 * np.exp(-((y - .82) / .055) ** 2) * (1 - .45 * front), 0, 1)
    lean_ = Xp + 34 * np.sin(Y / 170) + 26 * noise(5, 20); rid = lambda f, seed: cv2.remap(np.exp(-(noise(f, seed, (1, .16)) / .62) ** 2), lean_, Y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    long_ = blur((rid(11, 21) * 7.5 + rid(19, 22) * 3.2) * (.3 + .7 * ss(.78, .3, y)) * ss(1., .9, y) * ss(.045, .1, y) * (1 - .55 * front * np.exp(-((y - .53) / .1) ** 2)), 3.5); nl = normal(long_)
    n0 = n0 * quiet[..., None]; n0[..., :2] += nl * 1.25; h0 = h0 * quiet + long_ / 1000
    n1 = n1 * (.34 + .66 * np.clip(np.exp(-((y - .53) / .13) ** 2) + np.exp(-((y - .88) / .09) ** 2) + .4 * ss(.26, .1, y), 0, 1))[..., None]; n1[..., :2] += nl * .75
    # seams: a ridge of cloth folded over itself, a groove beside it, two rows of stitches, and the small waves the thread pulls into the cloth
    relief = np.zeros((S, S), np.float32); groove = relief.copy(); thread = relief.copy(); pull = relief.copy(); edge = relief.copy()
    pockets = [(282, 46), (300, 82), (326, 122), (356, 160), (386, 194), (411, 214)]
    left = [(160, 0), (143, 90), (131, 200)], [(66, 262), (92, 350), (120, 432), (152, 520), (163, 610), (165, 740), (172, 860), (180, 1023)]; right = [(664, 0), (681, 90), (697, 200)], [(786, 262), (764, 350), (734, 432), (700, 520), (682, 610), (677, 740), (672, 860), (662, 1023)]
    for pts, w, side, rows in [([(411, 54), (411, 1023)], 7, 1, (2.6,)), (pockets, 9, -1, (3, 8)), ([(120, 53), (700, 53)], 5, 1, (3,)), (left[0], 6, 1, (3,)), (left[1], 6, -1, (3,)), (right[0], 6, -1, (3,)), (right[1], 6, 1, (3,)), ([(150, 989), (690, 989)], 3, -1, (1.5,))]:
        d, t = line(pts); d = d * side; relief += .9 * ss(w, w - 2.5, d) * ss(-.6, .8, d); groove += np.exp(-(d / 1.1) ** 2); edge = np.maximum(edge, np.exp(-((d - 1.2) / 2.2) ** 2))
        for r in rows: thread = np.maximum(thread, np.exp(-((d - r) / .7) ** 2) * (np.abs((t / 4.2) % 1 - .5) < .34))
        pull += np.exp(-(np.abs(d) / 13) ** 1.3) * np.sin(t / 2.9 + 2.2 * noise(26, 3)) * (.25 + .75 * ss(-.4, 1.2, noise(14, 4)))
    # the slit of the pocket at the back
    d, t = line([(493, 124), (627, 121)]); a = np.abs(d); relief += .8 * ss(9, 7, a); groove += np.exp(-((a - 8) / 1.) ** 2) + 1.4 * np.exp(-(a / 1.) ** 2); thread = np.maximum(thread, np.exp(-((a - 6) / .7) ** 2) * (np.abs((t / 4.2) % 1 - .5) < .34))
    # crumpled cloth: small broken creases, strongest where the trousers fold most
    c1, c2, c3 = noise(26, 7, (1, .8)), noise(48, 8, (1, .8)), noise(90, 9); crease = 1 - np.abs(np.tanh(c1 * 1.1)) ; crease2 = 1 - np.abs(np.tanh(c2 * 1.1)); live = .35 + .65 * np.clip(blur(np.abs(n0[..., 0]) + np.abs(n0[..., 1]), 14) * 5, 0, 1)
    small = live * (1.5 * crease + .7 * crease2 + .12 * c3) * ss(1.05, .97, y) + relief * .9 - groove * .8 + pull * .55 + thread * .35
    fine = normal(blur(small, .8)); n = np.stack([n0[..., 0] * 1.05 + fine[..., 0], n0[..., 1] * 1.05 + fine[..., 1]], -1); lng = np.maximum(1, np.hypot(n[..., 0], n[..., 1]) / .85); n = n / lng[..., None]
    b = np.stack([n1[..., 0] + fine[..., 0], n1[..., 1] + fine[..., 1]], -1); b = b / np.maximum(1, np.hypot(b[..., 0], b[..., 1]) / .9)[..., None]
    mm = h0 * 1000; hollow = np.clip((blur(mm, 13) - mm) * .16 + (blur(mm, 5) - mm) * .3, -.5, 1); shade = np.clip(1 - np.clip(hollow, 0, 1) * .75 - .2 * np.clip(groove, 0, 1) - .1 * np.clip(crease * live, 0, 1) ** 4, .12, 1)
    # less light arrives under the shirt and between the legs
    x = np.abs(spread(place[..., 0], mask)); shade *= (1 - .55 * ss(.79, .87, y)) * (1 - .42 * np.exp(-(x / .06) ** 2) * ss(.45, .78, y))
    # colour: dyed yarn, a little uneven, lighter where knees, seat and edges rub, darker in the folds, sand at the hem
    yarn = blur(rng.standard_normal((S, S)), .1); yarn = cv2.resize(rng.standard_normal((S // 40, S)).astype(np.float32), (S, S), interpolation=cv2.INTER_CUBIC) * .6 + cv2.resize(rng.standard_normal((S, S // 40)).astype(np.float32), (S, S), interpolation=cv2.INTER_CUBIC) * .4
    knee = front * np.exp(-((y - .55) / .1) ** 2); thigh = front * np.exp(-((y - .76) / .14) ** 2) * .55; seat = (1 - front) * np.exp(-((y - .87) / .075) ** 2) * .8; heel = (1 - front) * ss(.16, .07, y) * .6; mid = np.exp(-((Xp - np.where(Xp < 411, 268, 555)) / 95) ** 2)
    rub = np.clip((knee + thigh + seat) * mid * (.75 + .25 * noise(20, 11)) + heel * .5, 0, 1); high = np.clip(-hollow * 1.2 + (blur(-crease * live, 1.5) + .5) * .25, 0, 1)
    wear = np.clip(rub * (.24 + .76 * high) + .2 * high * live + .5 * edge * (.5 + .5 * ss(-.5, 1, noise(60, 12))), 0, 1)
    base = np.array([49, 56, 82], np.float32); pale = np.array([106, 114, 138], np.float32); col = base * (1 + .028 * noise(9, 13) + .035 * noise(30, 14))[..., None] * (1 + .05 * yarn)[..., None]; col = col * (1 - .6 * wear[..., None]) + pale * (.6 * wear[..., None]); col *= (1 + .05 * rng.standard_normal((S, S)).astype(np.float32))[..., None]
    col *= (1 - .16 * np.clip(hollow, 0, 1) - .3 * np.clip(groove, 0, 1))[..., None]; col = col * (1 - .55 * thread[..., None]) + np.array([126, 132, 148]) * .55 * thread[..., None]
    sand = np.clip(ss(.27, .06, y) * (.62 + .1 * noise(24, 15) + .1 * noise(70, 16)), 0, .8) * .42; col = col * (1 - sand[..., None]) + np.array([168, 150, 122]) * sand[..., None]
    rough = np.clip(.86 - .1 * rub + .06 * sand - .03 * yarn, .5, 1)
    m = np.clip(mask + 0, 0, 1); col = spread(col, m); col = col * (1 - keep[..., None]) + old * keep[..., None]
    old_n = np.asarray(Image.open(os.path.join(src, 'old_trousers_n.webp')).convert('RGB')).astype(np.float32); old_r = cv2.resize(np.asarray(Image.open(os.path.join(src, 'old_trousers_r.webp')).convert('RGB')).astype(np.float32), (S, S), interpolation=cv2.INTER_LINEAR)
    nr = np.dstack([code(spread(n, m)), spread(shade, m) * 255]); on = old_n.copy(); on[..., 2] = 255; nr = nr * (1 - keep[..., None]) + on * keep[..., None]
    # gloss picture: red and blue hold the folds of the bent leg; belt and buckle: no folds, metal in blue
    g = np.dstack([code(spread(b[..., 0], m)), spread(rough, m) * 255, code(spread(b[..., 1], m))]); og = np.dstack([np.full((S, S), 127.5), old_r[..., 1], old_r[..., 2]]); g = g * (1 - keep[..., None]) + og * keep[..., None]
    put('hero_A_34', col, 84); put('hero_A_35', nr, 90, (512, 86)); put('hero_A_36', cv2.resize(g, (512, 512), interpolation=cv2.INTER_AREA), 88)
def shirt():
    y = spread(place[..., 1], mask); n0, h0 = big('rest_n', 3), big('rest_h', 1); old = np.asarray(Image.open(os.path.join(src, 'old_shirt_n.webp')).convert('RGB')).astype(np.float32) / 127.5 - 1
    # hems, seams and buttons of the first version stay, its folds go
    keep = np.stack([old[..., i] - blur(old[..., i], 5) for i in (0, 1)], -1) * np.exp(-(np.hypot(*[old[..., i] - blur(old[..., i], 5) for i in (0, 1)]) / .5) ** 4)[..., None]
    c1, c2 = noise(30, 7, (1, .8)), noise(58, 8, (1, .8)); crease = 1 - np.abs(np.tanh(c1 * 1.2)); crease2 = 1 - np.abs(np.tanh(c2 * 1.2)); live = .25 + .75 * np.clip(blur(np.abs(n0[..., 0]) + np.abs(n0[..., 1]), 12) * 4, 0, 1)
    m = np.clip(mask, 0, 1); outer = np.ones_like(m); fine = normal(blur(live * (.9 * crease + .5 * crease2), .9) * outer)
    n = np.stack([n0[..., 0] + fine[..., 0] + keep[..., 0], n0[..., 1] + fine[..., 1] + keep[..., 1]], -1); n /= np.maximum(1, np.hypot(n[..., 0], n[..., 1]) / .85)[..., None]
    mm = h0 * 1000; hollow = np.clip((blur(mm, 14) - mm) * .13 + (blur(mm, 5) - mm) * .3, -.5, 1); shade = np.clip(1 - np.clip(hollow, 0, 1) * .7 - .08 * np.clip(crease * live, 0, 1) ** 4, .15, 1)
    # and under the harness, in the armpits and under the collar
    over = np.fromfile(f'{src}/{what}_over.f32', np.float32).reshape(-1, 3); pos = np.stack([spread(place[..., k], mask) for k in range(3)], -1); q = pos[::4, ::4].reshape(-1, 3); d = np.concatenate([np.sqrt(((a[:, None] - over[None, ::2]) ** 2).sum(-1).min(1)) for a in np.array_split(q, 512)]).reshape(S // 4, S // 4); d = cv2.resize(np.minimum(d, .06).astype(np.float32), (S, S), interpolation=cv2.INTER_LINEAR)
    x = np.abs(pos[..., 0]); shade *= (.45 + .55 * ss(.004, .026, d)) * (1 - .45 * np.exp(-((x - .185) / .035) ** 2 - ((y - 1.33) / .09) ** 2))
    put('hero_A_25', np.dstack([code(spread(n, m)), spread(shade, m) * 255]), 88)
def islander(n_file, q, qm):
    n0, h0 = big('rest_n', 3), big('rest_h', 1); im = Image.open(os.path.join(src, 'old_' + n_file + '.webp')).convert('RGB'); old = np.asarray(im.resize((S, S), Image.BICUBIC)).astype(np.float32) / 127.5 - 1; m = np.clip(mask, 0, 1)
    c1 = noise(34, 7); crease = 1 - np.abs(np.tanh(c1 * 1.2)); live = np.clip(blur(np.abs(n0[..., 0]) + np.abs(n0[..., 1]), 10) * 4, 0, 1); fine = normal(blur(live * .7 * crease, .9))
    y = spread(place[..., 1], mask); soft = 1 - .85 * ss(.98, 1.02, y) * ss(1.26, 1.2, y) if what == 'pepa_clothes' else np.ones_like(m)      # bodice and bib are laced tight: cross folds would look like dirt there
    n = np.stack([old[..., c] + (n0[..., c] * .42 + fine[..., c] * .7) * soft for c in (0, 1)], -1); n /= np.maximum(1, np.hypot(n[..., 0], n[..., 1]) / .88)[..., None]
    mm = h0 * 1000; hollow = np.clip((blur(mm, 9) - mm) * .13 + (blur(mm, 4) - mm) * .3, 0, 1); steep = np.clip(np.hypot(old[..., 0], old[..., 1]) - .15, 0, 1); shade = np.clip(1 - (hollow * .26 + blur(steep, 1.5) * .3) * (.35 + .65 * soft), .3, 1)
    put(n_file, np.dstack([code(spread(n, m)), spread(shade, m) * 255]), q, (512, qm))
{'hero_trousers': trousers, 'hero_shirt': shirt, 'tomeu_clothes': lambda: islander('tomeu_6', 84, 84), 'pepa_clothes': lambda: islander('pepa_7', 84, 84), 'bruno_clothes': lambda: islander('bruno_5', 84, 84)}[what]()
