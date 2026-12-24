# Makes the tiling net of light that small waves throw on rock: light rays are bent by a wavy water surface and counted where they land.
# Two patterns, red and green, so that two moving layers never look the same.   net.py <out.webp> [preview.png]
import sys, numpy as np
from PIL import Image
N, G = 256, 1400

def pattern(seed, depth):
    r = np.random.default_rng(seed); u = (np.arange(G) + .5) / G; X, Y = np.meshgrid(u, u); dx = np.zeros((G, G)); dy = np.zeros((G, G))
    for _ in range(46):                                                     # waves that fit exactly into the tile
        kx, ky = r.integers(-7, 8, 2); k = np.hypot(kx, ky)
        if k < 1.5 or k > 7.6: continue
        a, p = r.uniform(.5, 1) / k ** 1.25, r.uniform(0, 2 * np.pi); s = np.cos(2 * np.pi * (kx * X + ky * Y) + p) * a; dx += s * kx; dy += s * ky
    k = depth / np.sqrt((dx ** 2 + dy ** 2).mean()); px, py = (X + dx * k) % 1 * N, (Y + dy * k) % 1 * N                                      # where each ray lands
    out = np.zeros(N * N); x0, y0 = np.floor(px).astype(int), np.floor(py).astype(int); fx, fy = px - x0, py - y0
    for ox, oy, w in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)): out += np.bincount((((y0 + oy) % N) * N + (x0 + ox) % N).ravel(), w.ravel(), N * N)
    out = out.reshape(N, N) / out.mean() * 1.0
    F = np.fft.fft2(out); f = np.fft.fftfreq(N) * N; out = np.real(np.fft.ifft2(F * np.exp(-(f[:, None] ** 2 + f[None] ** 2) / (2 * 62. ** 2))))        # a little soft
    return np.clip(out / 4.2, 0, 1) ** .62

a, b = pattern(3, .034), pattern(5, .036); im = (np.stack([a, b, np.zeros_like(a)], -1) * 255).round().astype(np.uint8)
Image.fromarray(im).save(sys.argv[1], quality=82, method=6)
if len(sys.argv) > 2: m = np.minimum(a, np.roll(b, (40, 90), (0, 1))); Image.fromarray((np.concatenate([np.tile(a, (2, 2)), np.tile(m, (2, 2))], 1) * 255).astype(np.uint8)).save(sys.argv[2])
