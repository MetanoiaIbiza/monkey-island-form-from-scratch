# everything together: form, colours, light. bake.py <scale of the pictures> <isles> [final]
import numpy as np, sys, time, pickle
from scipy.ndimage import gaussian_filter as gf, zoom
from shape import *; from colour import paint; from look import scene, view, sundir
SUNS = [sundir(47, 301), sundir(35, 283), sundir(26, 266), sundir(14, 262)]
def rays(S, p, n, dirs): return S.run((p + n * .12).astype(np.float32), dirs.astype(np.float32)) < 0
def light(S, P, N, rn, count, step):
    p = P[::step, ::step].reshape(-1, 3); n = N[::step, ::step].reshape(-1, 3); ao = np.zeros(len(p)); t = np.where(np.abs(n[:, 1:2]) < .9, [[0, 1, 0]], [[1, 0, 0]]); a = np.cross(n, t) + 1e-9; a /= np.linalg.norm(a, axis=1, keepdims=True); b = np.cross(n, a)
    for i in range(count):
        u, v = (i + rn.random(len(p))) / count, rn.random(len(p)); r, f = np.sqrt(u), v * 2 * np.pi; d = a * (r * np.cos(f))[:, None] + b * (r * np.sin(f))[:, None] + n * np.sqrt(1 - u)[:, None]; hit = ~rays(S, p, n, d); ao += np.where(hit, .12, 1.)      # what the stone opposite throws back
    sun = []
    for s in SUNS:
        l = 0
        for i in range(4): e = np.array(s) + rn.normal(0, .010, 3); e /= np.linalg.norm(e); l = l + rays(S, p, n, np.broadcast_to(e, p.shape))
        sun.append((l / 4).reshape(P[::step, ::step].shape[:2]))
    return (ao / count).reshape(P[::step, ::step].shape[:2]), np.dstack(sun)
if __name__ == '__main__':
    sc = float(sys.argv[1]); k = int(sys.argv[2]); final = len(sys.argv) > 3; t0 = time.time(); say = lambda *a: print(*a, round(time.time() - t0, 1), flush=True); L = []
    for I in ISLES[:k]: F = field(I); P = surface(I, F, sc); Q, M = detail(I, F, P); Q, C, V = paint(I, F, Q, M, sc); L.append([Q, normals(Q), C, V, M['cave']]); say(I['name'], Q[..., 1].max())
    S = scene([l[0] for l in L]); rn = np.random.default_rng(1); A = []
    st = 2 if final else 2
    for l in L: ao, sun = light(S, l[0], l[1], rn, 40 if final else 10, st); H, W = l[0].shape[:2]; up = lambda a: np.clip(zoom(a, (H / a.shape[0], W / a.shape[1]), order=1), 0, 1); l.append(up(ao if final else gf(ao, 1))); l.append(sun)
    say('light')
    pickle.dump(L, open('build/L%s.pkl' % ('_final' if final else ''), 'wb'), 4)
    for n, e, a, fv, w, h, sn in [('beach', (8, 3, 9), (-10, 70, -510), 28, 1200, 750, sundir(47, 301)), ('gold', (8, 3, 9), (-10, 70, -510), 28, 1200, 750, SUNS[3]), ('tight', (8, 3, 9), (-30, 50, -480), 11, 1200, 750, sundir(47, 301))]: view(S, [l[0] for l in L], e, a, fv, w, h, sn, [l[1] for l in L], [l[2] for l in L], [l[5] for l in L]).save('build/raw_%s.png' % n)
    say('done')
