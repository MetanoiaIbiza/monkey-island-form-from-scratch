# the files for the game: two sizes of pictures and of the mesh. out.py <pickle> <folder>
import numpy as np, sys, pickle, base64, json, os
import fast_simplification as fs
from scipy.ndimage import zoom, gaussian_filter as gf, distance_transform_edt as edt
from scipy.spatial import cKDTree
from PIL import Image
from shape import ISLES
from look import tris
L = pickle.load(open(sys.argv[1], 'rb')); out = sys.argv[2]; S = 2048; H1 = 2048; T = L[0][0].shape[1] / 2048; S = int(2048 * T); q8 = lambda a: np.clip(np.round(a * 255), 0, 255).astype(np.uint8)
skin = np.full((S, S, 3), .3, np.float32); form = np.zeros((S, S, 4), np.float32); form[..., 1] = 1; form[..., 3] = 1; shade = np.ones((S // 2, S // 2, 4), np.float32); has = np.zeros((S, S), bool); hs = np.zeros((S // 2, S // 2), bool)
for I, l in zip(ISLES, L):
    P, N, C, V, cave, ao, sun = l; x, y, w, h = [int(round(v * T)) for v in I['px']]; skin[y:y+h, x:x+w] = C * [1.03, 1., .96] * (1 - .38 * np.clip(V, 0, 1)[..., None] * [1.1, .85, 1.1]); form[y:y+h, x:x+w, :3] = N; form[y:y+h, x:x+w, 3] = ao; has[y:y+h, x:x+w] = 1; a, b = sun.shape[:2]; shade[y//2:y//2+a, x//2:x//2+b] = sun; hs[y//2:y//2+a, x//2:x//2+b] = 1
def spread(a, m): i = edt(~m, return_distances=False, return_indices=True); return a[i[0], i[1]]
skin, form, shade = spread(skin, has), spread(form, has), spread(shade, hs)
def half(a): return (a[::2, ::2] + a[1::2, ::2] + a[::2, 1::2] + a[1::2, 1::2]) / 4
def save(name, a, q): Image.fromarray(a).save(f'{out}/{name}.webp', quality=q, method=6); print(name, a.shape, os.path.getsize(f'{out}/{name}.webp') // 1024, 'KB', flush=True)
def pictures(sk, fo, sh, tag, q):
    save('gx_vedra_skin' + tag, q8(np.sqrt(np.clip(sk, 0, 1))), q[0])
    n = fo[..., :3] / (np.linalg.norm(fo[..., :3], axis=2, keepdims=True) + 1e-6); save('gx_vedra_form' + tag, q8(np.hstack([n[..., 0], n[..., 2]]) * .5 + .5), q[1]); s = zoom(fo[..., 3], .5, order=1)
    save('gx_vedra_light' + tag, q8(np.vstack([np.hstack([s, sh[..., 0]]), np.hstack([sh[..., 1], sh[..., 2]]), np.hstack([sh[..., 3], sh[..., 3] * 0])])), q[2])
if len(sys.argv) < 4: pictures(skin, form, shade, '', (78, 44, 44))
if T == 1 and len(sys.argv) < 4: pictures(half(skin), half(form), half(shade), '_m', (78, 50, 48))
def mesh(count, tag):
    VP, VU, VI = [], [], []; base = 0; area = [np.linalg.norm(np.cross(np.gradient(l[0], axis=1), np.gradient(l[0], axis=0)), axis=2).sum() for l in L]; share = np.array([1, .8, 1.5, 1.5, 1.5])[:len(L)] * area; share /= share.sum()
    for I, l, k in zip(ISLES, L, share):
        P = l[0]; st = max(1, int(round(2 * T))); p = np.dstack([gf(P[..., i], st * .4) for i in range(3)])[::st, ::st]; H, W = p.shape[:2]; f = tris(H, W); flat = p.reshape(-1, 3); use = flat[f][:, :, 1].max(1) > -4; f = f[use]; u, inv = np.unique(f, return_inverse=True); f = inv.reshape(-1, 3); pts = flat[u]
        n = int(count * k); v, fa = pts.astype(np.float32), f.astype(np.int32)
        for ag in (5, 7, 8):
            if len(fa) > n * 1.03: v, fa = fs.simplify(v, fa, target_count=n, agg=ag); fa = fa.astype(np.int32); print('    ', ag, len(fa))
        d, at = cKDTree(pts).query(v); g = u[at]; j, i = g // W, g % W; o = P.reshape(-1, 3)[(np.minimum(j * st, P.shape[0]-1)) * P.shape[1] + np.minimum(i * st, P.shape[1]-1)]
        keep = (fa[:, 0] != fa[:, 1]) & (fa[:, 1] != fa[:, 2]) & (fa[:, 2] != fa[:, 0]); fa = fa[keep]; x, y, w, h = [round(q * T) for q in I['px']]; c = v[fa].mean(1); key = (np.floor(c[:, 0] / 8).astype(int) * 1000 + np.floor(c[:, 1] / 8).astype(int)); fa = fa[np.argsort(key, kind='stable')]
        order, first = np.unique(fa.ravel(), return_index=True); order = order[np.argsort(first)]; new = np.zeros(len(v), int); new[order] = np.arange(len(order)); VP.append(v[order]); VU.append(np.stack([(x + i * st + .5) / S, (y + j * st + .5) / S], 1)[order]); VI.append(new[fa][:, ::-1] + base); base += len(order); print('  ', I['name'], len(fa), len(order), 'moved', d.max().round(2))
    P, U, F = np.vstack(VP), np.vstack(VU), np.vstack(VI); assert len(P) < 65536
    raw = np.round((P - [20, 0, -480]) * 100).astype('<i2').tobytes() + np.round(U * 65535).astype('<u2').tobytes() + F.astype('<u2').tobytes(); json.dump(dict(v=len(P), f=len(F), at=[20, 0, -480], unit=.01, b=base64.b64encode(raw).decode()), open(f'{out}/gx_vedra{tag}.json', 'w')); print('mesh' + tag, len(P), len(F), os.path.getsize(f'{out}/gx_vedra{tag}.json') // 1024, 'KB')
mesh(46000, ''); mesh(15000, '_m')
