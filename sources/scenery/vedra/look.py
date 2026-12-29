# quick pictures of the raw form by casting rays, to judge it before it goes into the game
import numpy as np, sys, time, pickle
import embreex.rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
from PIL import Image
def tris(H, W):
    i = np.arange((H - 1) * (W - 1)).reshape(H - 1, W - 1); a = (np.arange(H - 1)[:, None] * W + np.arange(W - 1)).ravel(); return np.stack([a, a + W, a + 1, a + 1, a + W, a + W + 1], 1).reshape(-1, 3).astype(np.int32)
def scene(Ps):
    S = rs.EmbreeScene(); 
    for P in Ps: TriangleMesh(S, P.reshape(-1, 3).astype(np.float32), tris(*P.shape[:2]))
    return S
def view(S, Ps, eye, at, fov, w, h, sun, N=None, C=None, AO=None):
    eye = np.array(eye, float); f = np.array(at, float) - eye; f /= np.linalg.norm(f); r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, f); k = np.tan(np.radians(fov / 2))
    x, y = np.meshgrid((np.arange(w) + .5 - w / 2) / (h / 2) * k, (h / 2 - np.arange(h) - .5) / (h / 2) * k); D = (f + x[..., None] * r + y[..., None] * u).reshape(-1, 3).astype(np.float32); O = np.broadcast_to(eye, D.shape).astype(np.float32).copy()
    R = S.run(O, D, output=1); hit = R['geomID'] >= 0; img = np.zeros((w * h, 3)); img[:] = (.62, .74, .88); water = (~hit) & (D[:, 1] < 0); img[water] = (.12, .22, .32)
    idx = np.where(hit)[0]; pos = O[idx] + D[idx] * R['tfar'][idx][:, None]; n = np.zeros((len(idx), 3)); col = np.full((len(idx), 3), .5); ao = np.ones(len(idx))
    for g, P in enumerate(Ps):
        m = R['geomID'][idx] == g; H, W = P.shape[:2]; p = R['primID'][idx][m] // 2; j, i = p // (W - 1), p % (W - 1); NN = N[g] if N else None; n[m] = NN[j, i]
        if C: col[m] = C[g][j, i]
        if AO: ao[m] = AO[g][j, i]
    sun = np.array(sun, float); sun /= np.linalg.norm(sun); sh = S.run((pos + n * .15).astype(np.float32), np.broadcast_to(sun, pos.shape).astype(np.float32).copy(), output=0) if False else S.run((pos + n * .15).astype(np.float32), np.broadcast_to(sun, pos.shape).astype(np.float32).copy())
    lit = np.maximum(n @ sun, 0) * (sh < 0); L = lit[:, None] * np.array([1.9, 1.8, 1.6]) + ((.5 + .5 * n[:, 1:2]) * np.array([.45, .55, .7]) + (.5 - .5 * n[:, 1:2]) * np.array([.25, .25, .24])) * ao[:, None]
    c = col * L; d = np.linalg.norm(pos - eye, axis=1)[:, None]; k2 = np.exp(-d * .00022); c = c * k2 + (1 - k2) * np.array([.62, .74, .88]); under = pos[:, 1] < 0; c[under] = (.12, .22, .32); img[idx] = c
    img = img / (1 + img * .25); return Image.fromarray((np.clip(img, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).reshape(h, w, 3))
def sundir(up, turn): a, b = np.radians(90 - up), np.radians(turn); return (np.sin(a) * np.sin(b), np.cos(a), np.sin(a) * np.cos(b))
if __name__ == '__main__':
    from shape import *
    sc = float(sys.argv[1]) if len(sys.argv) > 1 else .5; t0 = time.time(); Ps = []; Ns = []
    for I in ISLES[:int(sys.argv[2]) if len(sys.argv) > 2 else 5]:
        F = field(I); P = surface(I, F, sc); Q, M = detail(I, F, P); Ps.append(Q); Ns.append(normals(Q)); print(I['name'], Q[..., 1].max(), round(time.time() - t0, 1), flush=True)
    S = scene(Ps); out = 'build/raw_'
    for n, e, a, fv, w, h, sn in [('beach', (8, 3, 9), (-10, 70, -510), 30, 1100, 700, sundir(48, 302)), ('gold', (8, 3, 9), (-10, 70, -510), 30, 1100, 700, sundir(16, 240))]: view(S, Ps, e, a, fv, w, h, sn, Ns).save(out + n + '.png')
    print(round(time.time() - t0, 1))
