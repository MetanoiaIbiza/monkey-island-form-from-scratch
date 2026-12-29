# Makes the scans of the ground (game/assets/gx_ground_*.webp) out of the scanned materials of Poly Haven (CC0).
#   python3 prep.py <folder with <name>_diff.jpg, <name>_nor.jpg> <folder with <name>_disp_1k.png> <out folder>
# Every material becomes two pictures: <n>_c colour (square root of linear light), <n>_r relief: slope to the right | slope down, below them the height at half the size.
# The small _m pictures are for phones.
import sys, os, json
import numpy as np
from PIL import Image
src, disp, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
# name of the layer: source, size in metres, mean colour it gets (linear), contrast of the colour, saturation, how much the large stains are flattened, height goes upwards in the picture
SCANS = {
    'sand':  ('damp_sand',        2.04, (.545, .475, .372), .80, .45, .75, False),
    'trod':  ('playground_sand',  2.07, (.520, .452, .352), .72, .30, .75, False),
    'soil':  ('dry_ground_rocks', 4.00, (.330, .262, .190), .88, .72, .65, False),
    'path':  ('rocky_trail',      2.00, (.375, .318, .250), .95, .85, .45, False),
    'lime':  ('rock_boulder_dry', 2.40, (.425, .382, .320), 1.0, .70, .50, False),
    'crag':  ('marble_cliff_05', 24.00, (.455, .400, .325), 1.10, .80, .35, True),
    'stony': ('rocks_ground_06',  3.00, (.385, .342, .282), .95, .85, .45, False),
}
def soft(a, px):        # blur that goes round the edges, by Fourier
    n = a.shape[0]; f = np.fft.fftfreq(n); g = np.exp(-2 * (np.pi * px) ** 2 * (f[:, None] ** 2 + f[None, :] ** 2))
    return np.stack([np.fft.ifft2(np.fft.fft2(a[..., k]) * g).real for k in range(a.shape[2])], 2) if a.ndim == 3 else np.fft.ifft2(np.fft.fft2(a) * g).real
def small(a, n):        # by averages of squares
    k = a.shape[0] // n; return a.reshape(n, k, n, k, -1).mean((1, 3)).squeeze()
def save(a, name, q): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('uint8')).save(f'{out}/{name}.webp', quality=q, method=6); return os.path.getsize(f'{out}/{name}.webp')
SOFTEN = {'trod': .7, 'path': .75}
info, total = {}, [0, 0]
for name, (n, size, mean, contrast, sat, flat, up) in SCANS.items():
    soften = SOFTEN.get(name, 1)
    c = (np.asarray(Image.open(f'{src}/{n}_diff.jpg').convert('RGB')) / 255.) ** 2.2; N = np.asarray(Image.open(f'{src}/{n}_nor.jpg').convert('RGB')) / 127.5 - 1
    D = np.asarray(Image.open(f'{disp}/{n}_disp_1k.png')).astype(float); D = (D[..., 0] if D.ndim == 3 else D); D /= max(D.max(), 1)
    c, N = small(c, 1024), small(N, 1024); nz = np.maximum(N[..., 2], .25); sx, sy = -N[..., 0] / nz, N[..., 1] / nz
    sx -= sx.mean(); sy -= sy.mean(); sx, sy = sx * soften, sy * soften
    # how many metres the height picture stands for: the factor with which its slopes fit the slopes of the normals
    S = soft(D, 2.5); m = size / 1024; gx, gy = (np.roll(S, -1, 1) - np.roll(S, 1, 1)) / (2 * m), (np.roll(S, -1, 0) - np.roll(S, 1, 0)) / (2 * m); a, b = soft(sx, 2.5), soft(sy, 2.5)
    k = ((gx * a).sum() + (gy * b).sum()) / ((gx ** 2).sum() + (gy ** 2).sum()); fit = ((gx * a).sum() + (gy * b).sum()) / np.sqrt(((gx ** 2).sum() + (gy ** 2).sum()) * ((a ** 2).sum() + (b ** 2).sum()))
    h = D * k; h -= soft(h, 1024 * .22); h = soft(h, .8)
    # leaves and litter: whatever is far more colourful than the rest takes on the colour around it
    if name in ('sand', 'trod'):
        s = (c.max(2) - c.min(2)) / (c.max(2) + 1e-3); odd = np.clip((np.abs(s - np.median(s)) - .16) * 9, 0, 1); odd = np.clip(soft(odd, 1.6) * 2.2, 0, 1)[..., None]; c = c * (1 - odd) + soft(c * (1 - odd), 14) / np.maximum(soft(1 - odd[..., 0], 14), .05)[..., None] * odd
    L = (c * [.3, .59, .11]).sum(2, keepdims=True); c = L + (c - L) * sat; big = soft(c, 1024 * .10); c = c / np.maximum(big, 1e-3) ** flat; c = c / c.mean((0, 1)); c = np.maximum(c, 1e-3) ** contrast; c *= np.array(mean) / c.mean((0, 1))
    if up: c, h, sx, sy = c[::-1], h[::-1], sx[::-1], -sy[::-1]
    lo, hi = np.percentile(h, .3), np.percentile(h, 99.7); lo, hi = lo - .06 * (hi - lo), hi + .06 * (hi - lo)
    sizes = []
    for tail, W, qc, qr in (('', 1024, 60, 26), ('_m', 512, 70, 62)):
        f = 1024 // W; C = c if f == 1 else small(c, W); X, Y = (sx, sy) if f == 1 else (small(sx, W), small(sy, W)); HH = small(h, W // 2)
        r = np.full((W + W // 2, 2 * W), .5); r[:W, :W] = .5 + X * .4; r[:W, W:] = .5 + Y * .4; r[W:, :W // 2] = (HH - lo) / (hi - lo)
        sizes += [save(np.sqrt(np.clip(C, 0, 1)), f'gx_ground_{name}_c{tail}', qc), save(r, f'gx_ground_{name}_r{tail}', qr)]
    total[0] += sizes[0] + sizes[1]; total[1] += sizes[2] + sizes[3]; info[name] = [size, round(float(lo), 4), round(float(hi), 4)]
    print(name, n, 'm per unit %.4f fit %.2f' % (k, fit), 'range', info[name], 'KB', [s // 1024 for s in sizes], 'slope', sx.std().round(3), flush=True)
print('KB computer / phone', total[0] // 1024, total[1] // 1024); print(json.dumps(info))
