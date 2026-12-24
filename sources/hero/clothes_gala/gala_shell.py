# Complete outer shell of the jacket: left half + sleeve, relaxed off the body, mirrored to the right. Gives the welded cage and its block tables.
from gala_cage import *
import time
def relax_all(V, F, fix, sym, it, ease, keep, bvh, lam=.5, every=4, skip=None):
    n = len(V); e = np.concatenate([F[:, [k, (k + 1) % 4]] for k in range(4)]); s = np.sort(e, 1); u, cnt = np.unique(s, axis=0, return_counts=True); e = u; deg = np.maximum(np.bincount(e.ravel(), minlength=n), 1)[:, None]; bd = np.zeros(n, bool); bd[u[cnt == 1].ravel()] = True; X0 = V.copy(); V = V.copy(); hold = fix | bd
    avg = lambda A: np.stack([np.bincount(e[:, 0], A[e[:, 1], d], n) + np.bincount(e[:, 1], A[e[:, 0], d], n) for d in range(3)], 1) / deg
    for k in range(it):
        l = avg(V) - V; l[hold] = 0; W = V + lam * l; m = avg(W) - W; m[hold] = 0; V = W - lam * 1.03 * m; V = V + keep[:, None] * (X0 - V); V[sym, 0] = 0
        if bvh is not None and (k % every == every - 1 or k == it - 1):
            i = np.where(~hold & (ease != 0))[0]; d, dr = sdist(V[i], bvh); V[i] += dr * np.clip(ease[i] - d, 0, .02)[:, None]; V[sym, 0] = 0
    return V
def shell():
    """returns dict: V (left half + left sleeve, design pose), F, tables L (lower), FR (front above), BK (back above), SL (sleeve rings x columns)"""
    c, prm = build(); c = smooth_cage(c, it=50, ease=.0115, keep=.05); V = c.V; lp = V[c.loop]; inner = np.concatenate([c.F[:, JF - 1], c.B[NU - 1::-1, 1], c.L[NA - 1, JB - 1:JF:-1]]); tang = nrm(lp - V[inner]); tang[NU] = nrm(np.array([1., 0, -.20]))
    for k in (1, 2): tang[NU - k] = nrm(tang[NU - k] + np.array([.5 / k, 0, 0])); tang[NU + k] = nrm(tang[NU + k] + np.array([.5 / k, 0, 0]))
    tang[2 * NU + 1:] = nrm(np.array([.5, 0, -1.])); R, info = sleeve(lp, tang); ns = R.shape[1]; o = len(V); SL = np.concatenate([c.loop[None], o + np.arange((len(R) - 1) * ns).reshape(-1, ns)]); V = np.concatenate([V, R[1:].reshape(-1, 3)])
    q = lambda I: np.stack([I[:-1, :], np.roll(I, -1, 1)[:-1, :], np.roll(I, -1, 1)[1:, :], I[1:, :]], -1).reshape(-1, 4); Fs = q(SL); F = np.concatenate([c.faces, Fs]); n = len(V)
    # orientation: outward
    def orient(F, V): nn = vnormals(V, F); return nn
    used = np.zeros(n, bool); used[F.ravel()] = True
    sym = np.concatenate([c.L[:, JC], c.B[1:, -1]]); fix = np.zeros(n, bool); fix[c.F[NU]] = True; fix[~used] = True; keep = np.full(n, .05); keep[o:] = .06; ez = np.zeros(n); ez[:o] = np.interp(V[:o, 2], [.8, 1.36, 1.5, 1.6], [.012, .0115, .0105, .0095]); rr = np.arange(len(V) - o) // ns; ez[o:] = np.interp(rr, [0, 5, 10, 14, len(R)], [-.004, -.002, .005, .010, .010]); ez[o + (len(R) - 1) * ns - 2 * ns:] = 0
    ez[SL[:, 2 * NU:].ravel()] = 0; V = relax_all(V, F, fix, sym, 40, ez, keep, bvh_all)
    return dict(V=V, F=F, nT=len(c.faces), L=c.L, FR=c.F, BK=c.B, SL=SL, loop=c.loop, info=info, sym=sym, prm=prm)
def outward(V, F):
    n = vnormals(V, F); return n
if __name__ == '__main__':
    from gala_sub import *
    t0 = time.time(); s = shell(); V, F = s['V'], s['F']; print('shell', len(V), len(F), round(time.time() - t0, 1)); sub = Sub(F, len(V), 2); C = sub.fit(V); H = sub.apply(C); print('sub', sub.n, round(time.time() - t0, 1)); mir = lambda P: P * [-1, 1, 1]
    nT = s['nT']; parts = []; col = dict(color=(.86, .87, .88), rough=.65)
    HF = sub.F; nn = vnormals(H, HF); a = HF[sub.par < nT]; b = HF[sub.par >= nT]
    for nm, Q in (('jt', a), ('js', b)):
        cen = H[np.unique(Q)].mean(0); sg = np.sum(nn[np.unique(Q)] * (H[np.unique(Q)] - cen)); print(nm, 'orientation', sg > 0); Q = Q if sg > 0 else Q[:, ::-1]; parts += [dict(name=nm, V=H, F=Q, **col), dict(name=nm + 'r', V=mir(H), F=Q[:, ::-1], **col)]
    bn = vnormals(D, bodyF); hd = BWN[:, [BI['head'], BI['neck_01']]].sum(1) + WH; shead = bodyF[(hd[bodyF] > .5).all(1)]; dark = bodyF[~(hd[bodyF] > .5).all(1)]
    parts += [dict(name='skin', V=D, F=shead, color=(.75, .5, .38)), dict(name='under', V=D + bn * .004, F=dark, color=(.015, .016, .025), rough=.8)]
    write_gltf(T + '/shell.gltf', parts)
