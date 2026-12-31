#!/usr/bin/env python3
"""leather.py <folder with old_straps_c.webp> : wear on the black harness of the player: rubbed edges, patches bleached by the sun -> game/assets/hero_A_29.webp"""
import os, sys
import numpy as np, cv2
from PIL import Image
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../game/assets/hero_A_29.webp')
a = np.asarray(Image.open(os.path.join(sys.argv[1], 'old_straps_c.webp')).convert('RGB')).astype(np.float32); S = a.shape[0]; Y, X = np.mgrid[0:S, 0:S].astype(np.float32); rng = np.random.default_rng(3)
def noise(fx, fy, seed):      # repeats from left to right, the strap runs round
    r = np.random.default_rng(seed); g = r.random((fy + 3, fx)).astype(np.float32); g = np.concatenate([g, g, g], 1); n = cv2.resize(g, (S * 3, S * (fy + 3) // fy), interpolation=cv2.INTER_CUBIC)[:S, S:2 * S]; return (n - n.mean()) / n.std()
ss = lambda p, q, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - p) / (q - p), 0, 1))
leather = (Y > 134).astype(np.float32); edge = np.zeros((S, S), np.float32)
for y in (146, 316, 333, 496): edge = np.maximum(edge, np.exp(-((Y - y) / 5.) ** 2))
d = np.where(X < 128, np.abs(np.abs(Y - 230) - 81), np.abs(np.hypot((X - 128) * 1.6, Y - 230) - 81)); edge = np.maximum(edge, np.exp(-(d / 3.5) ** 2) * (X < 182))      # the tongue with its rounded end
rub = edge * ss(-.6, 1.1, noise(22, 40, 1)) * (.6 + .4 * ss(-.5, 1, noise(90, 120, 2)))
pale = ss(.3, 2, noise(7, 9, 6)) * .35      # patches the sun has bleached
grain = rng.standard_normal((S, S)).astype(np.float32); k = np.clip(rub * .62 + pale * .3, 0, 1) * leather
out = a * (1 - k[..., None]) + np.array([92, 74, 58], np.float32) * k[..., None]; out *= (1 + .06 * grain * leather)[..., None]
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(OUT, quality=82, method=6); print(os.path.getsize(OUT))
