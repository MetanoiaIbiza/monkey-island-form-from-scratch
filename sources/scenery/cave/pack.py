# Packs the calculated light into a picture without loss: two points per corner of the rock, (sea, beam, lamp) and (passage, open 3 m, open .5 m).   pack.py <shape.bin> <light.bin> <out.webp>
import sys, numpy as np
from PIL import Image
sh = np.fromfile(sys.argv[1], np.uint8); nP, nT = np.frombuffer(sh[:8].tobytes(), np.int32); o = 12 + 60; P = np.frombuffer(sh[o:o + nP * 12].tobytes(), np.float32).reshape(-1, 3); I = np.frombuffer(sh[o + nP * 24:].tobytes(), np.int32).reshape(-1, 4)
L = np.fromfile(sys.argv[2], np.float32).reshape(-1, 6).copy()
# one gentle round of smoothing along the edges of the triangles
e = np.concatenate([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]); s = np.zeros_like(L); c = np.zeros(nP)
for a, b in ((0, 1), (1, 0)): np.add.at(s, e[:, a], L[e[:, b]]); np.add.at(c, e[:, a], 1)
L = L * .72 + .28 * s / np.maximum(c, 1)[:, None]
scale = [np.percentile(L[:, k], q) for k, q in enumerate((99.3, 99.8, 99.7, 98.6))]; print('scale', [round(float(x), 3) for x in scale])
for k in range(4): L[:, k] = np.sqrt(np.clip(L[:, k] / scale[k], 0, 1))
B = np.clip(np.round(L * 255), 0, 255).astype(np.uint8); W = 512; n = nP + 1; H = int(np.ceil(n * 2 / W)); im = np.zeros((H * W, 3), np.uint8)
im[0] = (nP & 255, nP >> 8 & 255, nP >> 16); q = P.astype(np.float64); im[1] = [int(abs(q[:, k]).sum() * 10) & 255 for k in range(3)]     # first two points: how many corners and a check sum of their places
im[2:2 + nP * 2:2] = B[:, :3]; im[3:3 + nP * 2:2] = B[:, 3:]
Image.fromarray(im.reshape(H, W, 3)).save(sys.argv[3], lossless=True, quality=100, method=6); print('picture', W, H, 'means', B.mean(0).round(1))
