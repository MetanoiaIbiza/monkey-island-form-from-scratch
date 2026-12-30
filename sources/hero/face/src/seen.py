# seen.py: which triangles of the clothes can anybody ever see? Looks at the figure in poses out of all clips from many sides (depth buffer), both outfits, all hats. Writes wip/seen.npz: part number -> per triangle the share of its area that an average look sees (0 = nobody ever sees it, .25 = open to all sides).
# phone.py drops lining that is hardly ever seen and has the cloth right behind it, so nothing can poke through and the triangles go where they are looked at
import sys, numpy as np; from rig import *; from gl import Model; from figure import WEAR; from ras import _c, P; import ctypes
def main(per=3, views=18, near=8, W=420, H=560):
    M = Model(A + '/wip/new'); G = Model(A + '/wip/game'); PL = Played(M); rng = np.random.default_rng(5); names = [c['name'] for c in M.j['clips']]; seen = {p.id: np.zeros(len(p.tri)) for p in M.parts}; out = {}; count = 0
    for n in names:
        L = np.linspace(0, PL.dur[n], per + 2)[1:-1] if n not in ('hang', 'cling', 'dive') else [PL.dur[n] / 2]
        for p in L:
            f = PL.at(n, p)
            for wear in ('island', 'gala'):
                hat = [None, 'cap', 'black'][count % 3]; count += 1; ps = [q for q in M.parts if WEAR(q.material, wear, hat, False) and not any(k in q.material for k in ('_shade', 'brows', 'lashes', 'beard', 'soft', 'eyes', 'teeth', 'hair'))]; pos = [f(q, q.pos, q.nor)[0].astype('f4') for q in ps]; al = np.concatenate(pos); base = np.cumsum([0] + [len(x) for x in pos]); tri = np.ascontiguousarray(np.concatenate([q.tri + b for q, b in zip(ps, base)]), 'i4'); tb = np.cumsum([0] + [len(q.tri) for q in ps]); lo, hi = al.min(0), al.max(0); mid = (lo + hi) / 2; hit = np.zeros(len(tri))
                for v in range(views + near):
                    az = rng.uniform(0, 2 * np.pi); el = np.radians(rng.uniform(-35, 75)); d = np.array([np.sin(az) * np.cos(el), np.sin(el), np.cos(az) * np.cos(el)])
                    if v < views: t = mid; dist = 6.; k = H * .5 / (np.linalg.norm(hi - lo) / 2 / dist)
                    else: t = np.array([rng.uniform(-.25, .25) + mid[0], lo[1] + (hi[1] - lo[1]) * rng.uniform(.35, .9), mid[2]]); dist = rng.uniform(.7, 1.4); k = H * 1.2
                    c = t + d * dist; fw = -d; r = np.cross(fw, (0, 1, 0)); r /= np.linalg.norm(r); u = np.cross(r, fw); e = al - c; z = e @ fw; s = np.stack([W / 2 + (e @ r) / np.maximum(z, 1e-6) * k, H / 2 - (e @ u) / np.maximum(z, 1e-6) * k, z], 1).astype('f4'); ID = np.full(W * H, -1, 'i4'); IZ = np.zeros(W * H, 'f4'); b1 = np.zeros(W * H, 'f4'); b2 = np.zeros(W * H, 'f4')
                    _c.ras(W, H, P(s), P(tri), len(tri), 0, None, None, 0, 0, ctypes.c_float(0), 0, P(ID), P(IZ), P(b1), P(b2)); hit += np.bincount(ID[ID >= 0], minlength=len(tri)) * ((dist / k) ** 2 * 1e6)
                for q, a, b in zip(ps, tb[:-1], tb[1:]): seen[q.id] += hit[a:b]
    by = {}
    for p in M.parts: by.setdefault(p.node, []).append(p)
    for g in G.parts:
        c = by.get(g.node, []); 
        if len(c) == 1 and np.array_equal(c[0].tri, g.tri): out[str(g.id)] = seen[c[0].id]; ar = np.linalg.norm(np.cross(g.pos[g.tri[:, 1]] - g.pos[g.tri[:, 0]], g.pos[g.tri[:, 2]] - g.pos[g.tri[:, 0]]), axis=1) * .5e6; share = seen[c[0].id] / np.maximum(ar, .5) / (count * (views + near) / (1 if g.name in ('hero_trousers', 'hero_boots', 'hero_skin') else 2)); out[str(g.id)] = share.astype('f4'); print(g.name.ljust(22), len(g.tri), 'share of its area an average look sees, percentiles 5 20 50 80:', np.round(np.percentile(share, [5, 20, 50, 80]), 3))
    np.savez_compressed(A + '/wip/seen.npz', **out); print('poses x outfits', count)
if __name__ == '__main__': main()
