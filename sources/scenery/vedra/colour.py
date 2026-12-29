# Colours of the rock: limestone, rust, water marks, scree, and every single bush on the ledges
import numpy as np
from numba import njit
from scipy.ndimage import gaussian_filter as gf, map_coordinates
from noise import fbm, worley
from shape import ss, normals
@njit
def plant(P, N, G, cov, tone, seeds, rad, ton, win):
    # half balls of leaves: height above the ground and tone, the higher one wins
    H, W = G.shape
    for q in range(len(seeds)):
        j0, i0 = seeds[q]; r = rad[q]; c = P[j0, i0]; w = win[q]
        for j in range(max(0, j0 - w), min(H, j0 + w + 1)):
            for i in range(max(0, i0 - w), min(W, i0 + w + 1)):
                dx = P[j, i, 0] - c[0]; dy = P[j, i, 1] - c[1]; dz = P[j, i, 2] - c[2]; d = (dx*dx + dy*dy*.8 + dz*dz) / (r*r)
                if d < 1:
                    h = r * np.sqrt(1 - d) * .8
                    if h > G[j, i]: G[j, i] = h; tone[j, i] = ton[q]
                    cov[j, i] = max(cov[j, i], min(1., (1 - d) * 3))
def lerp(a, b, t): return a + (np.asarray(b, np.float32) - a) * t[..., None]
def paint(I, F, P, M, scale):
    s = I['seed'] * 100 + 70; n = normals(P); X, Y, Z = [P[..., i].astype(np.float32) for i in range(3)]; big = np.dstack([gf(n[..., i], 5 * scale) for i in range(3)]); ny = big[..., 1]; d = M['d']; H, W = Y.shape; O = np.zeros_like(X)
    crisp = n[..., 1]; m1 = fbm(X / 30, Y / 22, Z / 30, s, 4); m2 = fbm(X / 8, Y / 8, Z / 8, s + 1, 4); m3 = fbm(X / 1.6, Y / 1.6, Z / 1.6, s + 2, 4); fine = fbm(X / .45, Y / .45, Z / .45, s + 3, 2); steep = 1 - ss(.38, .62, ny)
    lay = fbm(d / 7, O, O, s + 4, 4) * 2; lay2 = fbm(d / 1.5, X / 60, Z / 60, s + 5, 3) * 2
    c = np.empty((H, W, 3), np.float32); c[:] = (.440, .405, .350)
    c = lerp(c, (.545, .510, .450), ss(-.1, .7, lay + .8 * m2 + .3 * lay2) * .8); c = lerp(c, (.300, .285, .262), ss(.05, .6, m2 * 1.2 - lay * .5 + .5 * m1) * .7)      # pale beds, grey weathered skin
    rust = ss(.02, .42, m1 + .45 * m2 + .3 * lay) * steep; c = lerp(c, (.470, .315, .190), rust * .62); c = lerp(c, (.500, .285, .150), ss(.25, .6, m1 + .6 * m2 + .2 * lay2) * steep * .5)      # fresh breaks are ochre
    c = lerp(c, (.33, .27, .20), ss(.2, .7, lay2 * 1.1 - .5 * lay + .3 * m3) * .35)
    run = fbm(X / 1.5 + .3 * m2, Y / 34, Z / 1.5, s + 6, 3) * 1.6 + .5 * m2; c *= 1 - (.42 * ss(.12, .75, run) * steep)[..., None]; c = lerp(c, (.60, .57, .51), ss(.2, .8, -run) * steep * .35)      # dark and pale marks of running water
    c *= (1 + .55 * m3 + .35 * fine)[..., None]; c *= (1 - .36 * M['joint'] * steep - .35 * M['crack'])[..., None]; c *= (1 + .16 * (M['blk'] - .5) + .20 * (M['bed'] - .5))[..., None]
    # rubble and thin soil where the slope is gentle
    soil = ss(.46, .68, ny + .10 * m2); c = lerp(c, (.385, .330, .245), soil * .75); scree = ss(.50, .66, ny) * ss(.0, .35, fbm(X / 14, Y / 40, Z / 14, s + 8, 3) + .1); c = lerp(c, (.53, .485, .405), scree * .7); c *= (1 + soil * .5 * fine)[..., None]
    # bushes
    salt = ss(5, 13, Y + 5 * m2); wetA = map_coordinates(F['A'], [(Z - F['z0']) / F['G'], (X - F['x0']) / F['G']], order=1, mode='nearest'); wetA = np.clip((wetA - 1.5) / 5, 0, 1); high = 1 - .55 * ss(60, 150, Y)
    want = np.clip(ss(.24, .56, ny + .08 * m2) * (.45 + 1.3 * ss(-.35, .35, fbm(X / 17, Y / 17, Z / 17, s + 9, 3))) + .25 * wetA * ss(.2, .45, ny) + .10 * M['joint'], 0, 1.2) * salt * high * (1 - .55 * scree) * (1 - M['cave'])
    r = np.random.default_rng(I['seed'] + 77); a = np.linalg.norm(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0)), axis=2); pr = want * a * 1.05; k = r.random(pr.shape) < pr; js, is_ = np.where(k); o = r.permutation(len(js)); js, is_ = js[o], is_[o]; q = r.random(len(js)); rad = .24 + .62 * q ** 2 + .75 * (r.random(len(js)) < .05); step = np.sqrt(a[js, is_]) + 1e-4
    G = np.zeros((H, W)); cov = np.zeros((H, W)); tone = np.zeros((H, W)); plant(P, n, G, cov, tone, np.stack([js, is_], 1), rad, r.random(len(js)), np.minimum(40, (rad / np.maximum(step * .55, .03)).astype(int) + 2)); print('  bushes', len(js), flush=True)
    turf = ss(.25, .8, want) * (1 - cov); c = lerp(c, (.215, .200, .110), turf * .55)
    lf = fbm(X / .5, Y / .5, Z / .5, s + 10, 3); leaf = np.empty_like(c); leaf[:] = (.052, .068, .030); leaf = lerp(leaf, (.105, .110, .050), ss(.45, 1, tone)); leaf = lerp(leaf, (.032, .048, .024), ss(.35, .0, tone)); leaf *= (1 + 1.1 * lf)[..., None]; c = c + (leaf - c) * (cov * .95)[..., None]
    # the sea: dark weed, then black crust, then a pale bleached band
    e = Y + 1.2 * m2 + .5 * m3; c = lerp(c, (.56, .52, .45), ss(11, 4, e) * ss(1.5, 3.5, e) * .45 * steep); c = lerp(c, (.085, .078, .066), ss(2.6, 1.2, e)); c = lerp(c, (.060, .058, .035), ss(.9, .1, e)); c *= (1 - .90 * M['cave'])[..., None]
    up = n * .5 + np.array([0, .6, 0]); up /= np.linalg.norm(up, axis=2, keepdims=True); Q = P + up * (G * (1 + .5 * lf))[..., None]
    return Q, np.clip(c, .012, .9), cov
