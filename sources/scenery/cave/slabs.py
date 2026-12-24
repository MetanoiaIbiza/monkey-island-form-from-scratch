# Old paving for the way to the niche: irregular stone slabs, tile of 4 x 4 m. R distance to the next joint (0 .. 16 cm), G and B way from the middle of the slab to this place (-80 .. 80 cm)
# slabs.py <out.webp>
import sys
import numpy as np
from PIL import Image
S, M, N = 384, 4.0, 34
rng = np.random.default_rng(12)
g = (np.arange(S) + .5) / S * M; X, Z = np.meshgrid(g, g)


def noise(cells, seed):   # smooth noise that repeats at the border of the tile
    r = np.random.default_rng(seed).random((cells, cells)); u = np.arange(S) / S * cells; i = u.astype(int); f = u - i; f = f * f * (3 - 2 * f); j = (i + 1) % cells
    a = r[np.ix_(i, i)] * (1 - f)[None] + r[np.ix_(i, j)] * f[None]; b = r[np.ix_(j, i)] * (1 - f)[None] + r[np.ix_(j, j)] * f[None]; return a * (1 - f)[:, None] + b * f[:, None]


wrap = lambda d: (d + M / 2) % M - M / 2
P = rng.random((N, 2)) * M
for _ in range(3):   # push the middles apart, so the slabs are of similar size but never regular
    d = np.stack([wrap(X[..., None] - P[:, 0]), wrap(Z[..., None] - P[:, 1])], -1); own = (d ** 2).sum(-1).argmin(-1)
    for k in range(N):
        if (own == k).any(): P[k] = (P[k] + .8 * d[own == k][:, k].mean(0)) % M
P = (np.floor(P * 4) + .5) / 4   # every middle sits in a cell of 25 cm, so the shader can find it again exactly
wx, wz = (noise(9, 3) - .5) * .20, (noise(9, 4) - .5) * .20   # joints are not straight
d = np.stack([wrap(X[..., None] + wx[..., None] - P[:, 0]), wrap(Z[..., None] + wz[..., None] - P[:, 1])], -1); q = (d ** 2).sum(-1); own = q.argmin(-1)
a = np.take_along_axis(d, own[..., None, None], 2)[:, :, 0]   # from the middle of the own slab to this place
e = np.full((S, S, N), 9.)
for k in range(N):
    v = wrap(P[k] - P[own]); l = np.hypot(v[..., 0], v[..., 1]); with_ = l > 1e-6; e[..., k][with_] = (l / 2 - (a * v).sum(-1) / np.maximum(l, 1e-6))[with_]
edge = -np.log(np.exp(-e * 34).sum(-1)) / 34   # smallest distance to a neighbour, corners rounded
edge += (noise(40, 5) - .5) * .022 + (noise(90, 6) - .5) * .010   # chipped
off = np.stack([wrap(X - P[own][..., 0]), wrap(Z - P[own][..., 1])], -1)
out = np.concatenate([np.clip(edge / .16, 0, 1)[..., None], off / 1.6 + .5], -1); im = Image.fromarray((out * 255).round().clip(0, 255).astype(np.uint8)); im.save(sys.argv[1], quality=86, method=6, use_sharp_yuv=True)
b = np.asarray(Image.open(sys.argv[1]).convert('RGB')) / 255.; inside = edge > .03
print('joints cover %.0f %%, middle is wrong by %.1f cm (95 %% of all places %.1f cm)' % (100 * (edge < .02).mean(), 160 * np.abs(b - out)[inside][:, 1:].mean(), 160 * np.percentile(np.abs(b - out)[inside][:, 1:], 95)))
