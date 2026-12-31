# python3 pack.py <folder with the .npy of grow.py> <folder with pine_bark: diff.jpg, nor_gl.jpg (polyhaven.com, CC0)>: puts the boughs together
# gx_crowns.webp: colour and outline, 2048 x 1024, eight cells of 512 | _m: half of it for phones | gx_crowns_r.webp, 1024 x 512: slope of the leaf (r, g) and what it is (b: 0 wood, .25 to .75 leaf, thick to thin, 1 flower)
import sys, os, numpy as np
from PIL import Image
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../game/assets/'); C = 512
CELLS = ['pine_a', 'pine_b', 'pine_c', 'pine_d', 'savin', 'mastic', 'rosemary']
def srgb(x): x = np.clip(x, 0, 1); return np.where(x < .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)
def bleed(c, a):      # colours go on under the outline, so that the small pictures in the distance do not get dark rims
    w = np.clip(a * 1.5 - .1, 0, 1)[..., None]; out = c * w; W = w.copy(); lv = [(c * w, w)]
    while lv[-1][0].shape[0] > 1: x, y = lv[-1]; n = x.shape[0] // 2; lv.append((x.reshape(n, 2, n, 2, -1).mean((1, 3)), y.reshape(n, 2, n, 2, 1).mean((1, 3))))
    v = lv[-1][0] / np.maximum(lv[-1][1], 1e-6)
    for x, y in lv[-2::-1]: v = np.repeat(np.repeat(v, 2, 0), 2, 1); k = np.clip(y * 4, 0, 1); v = v * (1 - k) + k * x / np.maximum(y, 1e-6)
    return v
def main(D, BARK):
    col, al, rel = np.zeros((2 * C, 4 * C, 3)), np.zeros((2 * C, 4 * C)), np.zeros((2 * C, 4 * C, 3))
    for i, n in enumerate(CELLS):
        P = np.load(f'{D}/{n}.npy').astype(np.float64); a = P[..., 8].copy(); e = 5; a[:e] = a[-e:] = 0; a[:, :e] = a[:, -e:] = 0; s = (slice(i // 4 * C, (i // 4 + 1) * C), slice(i % 4 * C, (i % 4 + 1) * C)); kind = P[..., 7]
        b = np.where(kind > 1.4, 1., np.where(kind < .5, 0., .25 + .5 * np.clip(P[..., 6], 0, 1))); q = bleed(np.dstack([P[..., :3], P[..., 3:5] * .5 + .5, b]), a); col[s] = q[..., :3]; rel[s] = q[..., 3:]; al[s] = a
    b = lambda f: np.asarray(Image.open(f'{BARK}/{f}.jpg').convert('RGB').resize((C, C), Image.LANCZOS)) / 255.
    s = (slice(C, 2 * C), slice(3 * C, 4 * C)); d = b('diff') ** 2.2; d = d * 1.25; g = d.mean(2, keepdims=True); col[s] = g + (d - g) * .85; n = b('nor_gl'); rel[s] = np.dstack([n[..., 0], n[..., 1], n[..., 2] * 0]); al[s] = 1
    c = Image.fromarray((np.dstack([srgb(col), al]) * 255 + .5).astype(np.uint8), 'RGBA'); r = Image.fromarray((np.clip(rel, 0, 1) * 255 + .5).astype(np.uint8)).resize((1024, 512), Image.LANCZOS)
    half = Image.merge('RGBA', [x.resize((1024, 512), Image.LANCZOS) for x in c.split()])
    c.save(O + 'gx_crowns.webp', quality=84, alpha_quality=85, method=6, exact=True); half.save(O + 'gx_crowns_m.webp', quality=82, alpha_quality=85, method=6, exact=True); r.save(O + 'gx_crowns_r.webp', quality=80, method=6)
    for f in ('gx_crowns', 'gx_crowns_m', 'gx_crowns_r'): print(f, os.path.getsize(O + f + '.webp'))
    A = al[:C]      # how much stays above the limit when the picture gets smaller, for the shader
    for l in range(6): print(l, [round(float((al[(slice(i // 4 * C, (i // 4 + 1) * C), slice(i % 4 * C, (i % 4 + 1) * C))].reshape(C >> l, 1 << l, C >> l, 1 << l).mean((1, 3)) > .45).mean()), 3) for i in range(7)])
if __name__ == '__main__': main(*sys.argv[1:3])
