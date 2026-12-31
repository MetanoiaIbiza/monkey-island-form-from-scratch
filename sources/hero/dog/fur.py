#!/usr/bin/env python3
"""fur.py <folder with the numbers of fur.mjs> : paints the strands of the coat into dog_3.webp: directions in red and green, light between the strands in blue. Noise is drawn out along the hairs"""
import os, sys
import numpy as np, cv2
from PIL import Image
src = sys.argv[1]; GAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../game/assets/'); S = 2048
rd = lambda n, c: np.fromfile(f'{src}/fur_{n}.f32', np.float32).reshape(S, S, c).squeeze()
flow, mask, long, place = rd('flow', 2), rd('mask', 1), rd('long', 1), rd('place', 3); blur = lambda a, s: cv2.GaussianBlur(a.astype(np.float32), (0, 0), s); rng = np.random.default_rng(3)
grow = blur(mask, 3); grow8 = blur(mask, 10)
for c in (0, 1): f = flow[..., c]; flow[..., c] = np.where(mask > 0, f, blur(f, 10) / np.maximum(grow8, 1e-3))
flow *= S * .001                                      # texels for one millimetre along the hair
size = np.maximum(np.hypot(flow[..., 0], flow[..., 1]), 1e-4); flow = np.where((size > 6)[..., None], flow / size[..., None] * 6, flow)
Y, X = np.mgrid[0:S, 0:S].astype(np.float32)
def comb(a, mm, step=.8):
    """mean of a along the hair: a strand starts bright at its root and gets thin at its tip"""
    x, y = X.copy(), Y.copy(); s = np.zeros((S, S), np.float32); w = 0; n = int(mm / step)
    for i in range(n):
        k = 1 - i / n; s += k * cv2.remap(a, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); w += k
        fx = cv2.remap(flow[..., 0], x, y, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REFLECT); fy = cv2.remap(flow[..., 1], x, y, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REFLECT); x -= fx * step; y -= fy * step
    return s / w
def even(a, r): m = blur(a, r); d = np.sqrt(np.maximum(blur((a - m) ** 2, r), 1e-9)); return np.clip((a - m) / d, -2.5, 2.5)
dots = lambda s, k: blur((rng.random((S, S)) < k).astype(np.float32), s)
fine = even(comb(dots(.75, .12), 14), 20); mid = even(comb(dots(1.7, .03), 22), 30); lock = even(comb(dots(5, .004), 34), 60)
h = .6 * fine + .6 * mid + .34 * lock * np.clip(long, .3, 1.3); h = blur(h, .5)
gx, gy = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 8; n = np.stack([-gx, gy], -1) * 1.15; n /= np.maximum(1, np.hypot(n[..., 0], n[..., 1]) / .8)[..., None]
light = np.clip(.7 + .13 * fine + .11 * mid + .06 * lock, .2, 1)
old = np.asarray(Image.open(src + '/old_dog_n.webp').convert('RGB').resize((S, S), Image.BICUBIC)).astype(np.float32) / 127.5 - 1; old = np.stack([blur(old[..., c], 7) for c in (0, 1)], -1)      # larger shapes of the sculpture stay
bare = np.clip((long - .1) / .15, 0, 1)[..., None]; n = n * (.35 + .65 * np.clip(long, .3, 1)[..., None]) * bare + old
a = np.dstack([n * 127.5 + 127.5, light * 255]); a = np.where(grow[..., None] > .02, a, np.array([127.5, 127.5, 185])); a = np.clip(a, 0, 255).round().astype(np.uint8)
def put(name, size, q): Image.fromarray(cv2.resize(a, (size, size), interpolation=cv2.INTER_AREA) if size != S else a).save(GAME + name, quality=q, method=6); print(name, os.path.getsize(GAME + name))
put('dog_3.webp', 1536, 82); put('dog_3_m.webp', 768, 82)
