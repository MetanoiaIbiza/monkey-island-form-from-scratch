# puts the pictures of bake.js together: gx_far_trees.webp, 4 x 2 trees in the upper half (colour, outline), the same trees below (r, g: which way the leaves look, b: how much sky they see), and half the size for phones
import sys, os
from PIL import Image
import numpy as np
src = sys.argv[1]; A = os.path.join(os.path.dirname(__file__), '../../../game/assets/'); C = 256; out = np.zeros((C * 4, C * 4, 4), np.float32)
def small(im, a):      # averages only what is covered, so no dark rim appears
    k = im.shape[0] // C; w = a[..., None]; s = (im * w).reshape(C, k, C, k, 3).sum((1, 3)); n = w.reshape(C, k, C, k, 1).sum((1, 3)); return s / np.maximum(n, 1e-3), n[..., 0] / (k * k)
def blur(v, r):        # mean over a square of 2 r + 1
    for axis in (0, 1): p = np.pad(v, [(r + 1, r) if i == axis else (0, 0) for i in range(2)]).cumsum(axis); v = np.take(p, np.arange(2 * r + 1, p.shape[axis]), axis) - np.take(p, np.arange(0, p.shape[axis] - 2 * r - 1), axis)
    return v / (2 * r + 1) ** 2
def spread(c, a):      # colour runs out into the empty part, for the small pictures of the distance
    cov = (a > .02).astype(np.float32); acc = c * cov[..., None]; w = cov.copy(); full = np.where(cov[..., None] > 0, c, 0); have = cov > 0
    for r in (1, 2, 4, 8, 16, 32, 64, 128):
        b = np.stack([blur(full[..., i], r) for i in range(3)], -1); bw = blur(have.astype(np.float32), r); new = (~have) & (bw > 1e-3); full[new] = b[new] / bw[new][..., None]; have = have | new
    return full
for k in range(8):
    c = np.asarray(Image.open(f'{src}/{k}_c.png').convert('RGBA')).astype(np.float32) / 255; n = np.asarray(Image.open(f'{src}/{k}_n.png').convert('RGBA')).astype(np.float32) / 255
    col, a = small(c[..., :3] ** 2.2, c[..., 3]); nor, _ = small(n[..., :3], n[..., 3]); col = spread(col, a) ** (1 / 2.2); nor = spread(nor, a); x, y = k % 4 * C, k // 4 * C
    out[y:y + C, x:x + C, :3] = col; out[y:y + C, x:x + C, 3] = np.clip(a * 1.05, 0, 1); out[y + 2 * C:y + 3 * C, x:x + C, :3] = nor; out[y + 2 * C:y + 3 * C, x:x + C, 3] = 1
im = Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA')
im.save(A + 'gx_far_trees.webp', quality=78, alpha_quality=75, method=6, exact=True); im.resize((512, 512), Image.LANCZOS).save(A + 'gx_far_trees_m.webp', quality=78, alpha_quality=75, method=6, exact=True)
for f in ('gx_far_trees', 'gx_far_trees_m'): print(f, os.path.getsize(A + f + '.webp'))
