# leather harness: taut band paths around the chest, ribbon geometry, rings, rivets, texture. runs before the tee and the shirt (they are pressed under it)
from fin import *
t0 = time.time(); C = Ctx(); B = C.B; body = smooth_body(B, C.posed); tb = B.tri[(C.wa[B.tri] < .62).all(1)]; sdf = make_sdf(body, tb, LO, HI, HH).blur(.007); OFF = .0118       # distance of the lower side of the strap from the body (tee and shirt fit below)
def onto(p, off=OFF, it=12):
    p = np.atleast_2d(np.asarray(p, float)).copy()
    for _ in range(it): D, n = sdf(p); p += n * (off - D)[:, None] * .8
    return p
def relax(ctrl, m, it=500, slack=0.):
    global LASTEX
    P = at(np.array(ctrl), np.linspace(0, arclen(np.array(ctrl))[-1], m + 1)); t_ = np.linspace(0, 1, m + 1); ex = slack * sstep(.10, .32, t_) * sstep(.98, .72, t_); LASTEX = ex; P = onto(P); a, b = P[0].copy(), P[-1].copy()
    for k in range(it):
        P[1:-1] = P[1:-1] * .3 + (P[:-2] + P[2:]) * .35; D, n = sdf(P); P += n * (np.maximum(OFF + ex - D, 0) - .6 * np.maximum(D - OFF - ex - .0022, 0))[:, None]; P[0], P[-1] = a, b
    return P
RF, RB, TU_ = .0275, .0185, .0026                                       # ring radii (centre of the tube), tube radius
rings, paths = [], []
cb = onto([[0, .12, 1.372]])[0]; nb = sdf(cb[None])[1][0]; rings.append((cb, nb, RB))
for sd in (1, -1):
    c = onto([[sd * .110, -.12, 1.318]])[0]; n = sdf(c[None])[1][0]; rings.append((c, n, RF)); dirv = lambda p, q, n: nrm((q - p) - ((q - p) @ n) * n)
    s1 = onto([[sd * .122, -.10, 1.40], [sd * .136, -.05, 1.52], [sd * .137, -.005, 1.56], [sd * .125, .05, 1.51], [sd * .08, .10, 1.43]]); d0 = dirv(c, s1[0], n); d1 = dirv(cb, s1[-1], nb); up = relax([c + d0 * RF] + list(s1) + [cb + d1 * RB], 44)
    s2 = onto([[sd * .116, -.13, 1.225], [sd * .134, -.12, 1.165], [sd * .168, -.07, 1.120], [sd * .18, -.02, 1.115], [sd * .155, .06, 1.150], [sd * .085, .12, 1.26]]); d2 = dirv(c, s2[0], n); d3 = dirv(cb, s2[-1], nb); lo = relax([c + d2 * RF] + list(s2) + [cb + d3 * RB], 44, slack=.026); paths += [(up, .0225, .0190, .0108, 0 * LASTEX), (lo, .0170, .0165, .0100, LASTEX)]
def frames(P):
    T = nrm(np.gradient(P, axis=0)); N = sdf(P)[1]
    for _ in range(4): N[1:-1] = nrm(.4 * N[1:-1] + .3 * (N[:-2] + N[2:]))
    N = nrm(N - (N * T).sum(1, keepdims=True) * T); return T, N, np.cross(T, N)
np.savez('tmp/straps_path.npz', n=len(paths), **{f'P{i}': p[0] for i, p in enumerate(paths)}, **{f'w{i}': np.interp(np.linspace(0, 1, len(p[0])), [0, .10, .42, .70, 1], [p[2], p[1], p[1], p[3], p[3]]) for i, p in enumerate(paths)}, **{f'e{i}': p[4] for i, p in enumerate(paths)}, off=OFF)
# ---------------------------------------------------------------- geometry
V, T, TT, TN, part = [], [], [], [], []; NRV = -1
def add(P, U, closed_a=False, smooth_=.6, pid=0, out=None):
    a, b = P.shape[:2]; o = sum(len(v) for v in V); g = np.arange(a * b).reshape(a, b); q = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4); Uq = np.stack([U[:-1, :-1], U[1:, :-1], U[1:, 1:], U[:-1, 1:]], 2).reshape(-1, 4, 2); p = P.reshape(-1, 3); t = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); tu = np.concatenate([Uq[:, [0, 1, 2]], Uq[:, [0, 2, 3]]]); f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]); ok = np.linalg.norm(f, axis=1) > 1e-10; t, tu, f = t[ok], tu[ok], f[ok]
    if (f * (p[t].mean(1) - out[t].mean(1) if out is not None else 0)).sum() < 0: t, tu, f = t[:, ::-1], tu[:, ::-1], -f
    key = np.unique(np.round(p, 6), axis=0, return_inverse=True)[1].ravel(); N = np.zeros((key.max() + 1, 3)); np.add.at(N, key[t].ravel(), np.repeat(f, 3, 0)); vn = nrm(N)[key]; nc = vn[t]; fn = nrm(f); sh = (nc * fn[:, None]).sum(-1) < smooth_; nc[sh] = np.repeat(fn[:, None], 3, 1)[sh]; V.append(p); T.append(t + o); TT.append(tu); TN.append(nc); part.append(np.full(len(p), pid))
VA, VB, VC, VD = (.004, .356), (.374, .726), (.745, .79), (.83, .99); PER = .20; TH = .0032
def ribbon(P, w0, wr, we, pid):
    L = arclen(P)[-1]; s = np.concatenate([[0, .004, .010, .020, .034, .050, .066], np.linspace(.085, L - .040, 11), [L - .026, L - .014, L - .006, L]]); Q = at(P, s); T_, N, Bn = frames(Q); w = np.interp(s, [0, .012, .06, L * .42, L * .72, L], [wr, wr, w0, w0, we, we]); lift = np.interp(s, [0, .004, .010, .020, .034], [.0052, .0056, .0042, .0018, .0004]) + np.interp(L - s, [0, .006, .014, .026], [.0052, .0050, .0024, 0]); th = np.interp(s, [0, .060, .066], [.0052, .0052, TH]) * 1.
    # the ends turn around the ring: two extra rows behind the tube
    def row(q, n, b, w, lf, th):
        X = []
        for a, h in ((-1, 0), (-1 + .0016 / w, th), (0, th * 1.06), (1 - .0016 / w, th), (1, 0)):
            p = q + b * a * w; D, g = sdf(p[None]); D0 = sdf(q[None])[0][0]; p = p + n * np.clip(D0 - .0004 - D[0], -.0075, .012) * (abs(a) > .5); X.append(p + n * (lf + h))
        return X
    R = [row(Q[k], N[k], Bn[k], w[k], lift[k], th[k]) for k in range(len(s))]; e0 = [np.array(R[0]) - T_[0] * .0042 - N[0] * .0022, np.array(R[0]) - T_[0] * .0046 - N[0] * .0062]; e1 = [np.array(R[-1]) + T_[-1] * .0040 - N[-1] * .0020, np.array(R[-1]) + T_[-1] * .0044 - N[-1] * .0058]; X = np.array(e0[::-1] + [np.array(r_) for r_ in R] + e1); sx = np.concatenate([[-.009, -.0045], s, [L + .0045, L + .009]]); vv = np.array([0, .035, .5, .965, 1.])
    # texture: tab with rivets next to the ring, repeating leather elsewhere
    k1 = 2 + 7; inn = np.array([np.repeat(X[k].mean(0)[None] - (N[np.clip(k - 2, 0, len(s) - 1)] * .02), 5, 0) for k in range(len(X))]).reshape(-1, 3); U = lambda sel, row_: np.stack(np.broadcast_arrays((sx[sel] / PER)[:, None], (row_[0] + (row_[1] - row_[0]) * vv)[None]), -1)
    i0, i1 = np.arange(0, k1), np.arange(k1 - 1, len(X)); add(X[i0], U(i0, VB) + [.05, 0], pid=pid, out=inn.reshape(len(X), 5, 3)[i0].reshape(-1, 3)); add(X[i1], U(i1, VA), pid=pid, out=inn.reshape(len(X), 5, 3)[i1].reshape(-1, 3)); return Q, T_, N, Bn, s, th, lift
def torus(c, n, Rr, r, na, nb, pid):
    x = nrm(np.cross(n, [0, 0, 1.]) if abs(n[2]) < .9 else np.cross(n, [1., 0, 0])); y = np.cross(n, x); a = np.arange(na + 1) / na * 2 * np.pi; b = np.arange(nb + 1) / nb * 2 * np.pi; cd = np.cos(a)[:, None] * x + np.sin(a)[:, None] * y; P = c + cd[:, None] * (Rr + r * np.cos(b))[None, :, None] + n * (r * np.sin(b))[None, :, None]; U = np.stack(np.broadcast_arrays((a / 2 / np.pi)[:, None], (VD[0] + (VD[1] - VD[0]) * np.arange(nb + 1) / nb)[None]), -1); add(P, U, pid=pid, smooth_=-1, out=np.repeat((c + cd * Rr)[:, None], nb + 1, 1).reshape(-1, 3))
def rivet(p, n, r, pid, k=7):
    global NRV; NRV += 1; pid = 100 + NRV
    x = nrm(np.cross(n, [.3, .2, 1.])); y = np.cross(n, x); a = np.arange(k + 1) / k * 2 * np.pi; cd = np.cos(a)[:, None] * x + np.sin(a)[:, None] * y; P = np.stack([p + cd * r - n * .0004, p + cd * r * .80 + n * r * .36, np.repeat((p + n * r * .55)[None], k + 1, 0)], 1); U = np.stack(np.broadcast_arrays((.3 + .1 * np.cos(a))[:, None], np.array([.85, .90, .95])[None]), -1); add(P, U, pid=pid, smooth_=-1, out=np.repeat((p - n * r)[None], 3 * (k + 1), 0))
for k, (P, w0, wr, we, _e) in enumerate(paths):
    Q, T_, N, Bn, s, th, lf = ribbon(P, w0, wr, we, k); pt = lambda x: (at(Q, np.array([x]))[0], N[np.argmin(np.abs(s - x))], np.interp(x, s, th + lf)); up = k % 2 == 0
    for x in ((.0245, .0490) if up else (.026,)): p, n, h = pt(x); rivet(p + n * h * 1.05, n, .0058, k)
    p, n, h = pt(s[-1] - .020); rivet(p + n * h * 1.05, n, .0040, k)
for i, (c, n, Rr) in enumerate(rings): torus(c + n * .0030, n, Rr, TU_ if i else .0022, 20 if i else 16, 5, 10 + i)
V, T, TT, TN, part = [np.concatenate(z) for z in (V, T, TT, TN, part)]; print('straps verts', len(V), 'tris', len(T), round(time.time() - t0, 1))
# ---------------------------------------------------------------- texture 512 (painted at 4x)
SS = 4; R = 512 * SS; yy, xx = np.meshgrid((np.arange(R) + .5) / R, (np.arange(R) + .5) / R, indexing='ij'); v = 1 - yy; rg = np.random.default_rng(6); pu, pv = PER / R, .045 / .352 / R
def ns1(sx, sy=None): z = gaussian_filter(rg.standard_normal((R, R)), ((sy or sx) / pv, sx / pu), mode='wrap'); return z / z.std()
g1 = lambda x, c, w: np.exp(-((x - c) / w) ** 2); gr = np.abs(ns1(.0007)) * .55 + np.abs(ns1(.0014)) * .45; gr = gr / gr.std(); fine_ = ns1(.0006); cl = ns1(.012); H = np.zeros((R, R)); Cc = np.empty((R, R, 3)); base = np.array([.046, .046, .051]); Cc[:] = base; ro = np.full((R, R), .62); mt = np.zeros((R, R)); dash = lambda t, p: sstep(0, .18, (t / p) % 1) * sstep(.78, .60, (t / p) % 1)
for (a, b), tab in ((VA, 0), (VB, 1)):
    m = (v >= a - .012) & (v <= b + .012); t = (v - a) / (b - a) * .045; u = xx * PER - (.05 * PER if tab else 0); e = np.minimum(t, .045 - t); st = g1(e, .0040, .00050) * dash(u, PER / 46); gv = g1(e, .0040, .0011); wear = sstep(.0022, .0004, e); h = .000045 * gr + .00002 * fine_ + .0004 * st - .00035 * gv - .0008 * sstep(.0018, .0, e); c = base * (1 + .16 * cl + .07 * gr)[..., None]
    if tab:                                                        # folded tab with a round end 5.8 cm behind the ring
        d = np.where(u > .040, np.hypot(u - .040, (t - .0225) * .95) - .0195, np.abs(t - .0225) - .0198); st2 = g1(d, -.0030, .00050) * dash(u + t, PER / 46); h += .0011 * sstep(.0004, -.0004, d) + .0004 * st2 - .00035 * g1(d, -.0030, .0011); c = c * (1 - .55 * g1(d, .0007, .0012))[..., None] + (g1(d, -.0006, .0007) * .06)[..., None]; st = np.maximum(st * (d > .001), st2); wear = np.maximum(wear, .6 * g1(d, -.0005, .0006))
        for x_ in (.0245, .0490): h -= .0006 * g1(np.hypot(u - x_, t - .0225), .0066, .0014); c = c * (1 - .55 * g1(np.hypot(u - x_, t - .0225), .0066, .0018))[..., None]
    c = c * (1 - .30 * gv)[..., None]; c = c * (1 - st[..., None] * .85) + np.array([.17, .17, .175]) * st[..., None] * .85; c = c + (wear * .060 * (1 + .4 * cl))[..., None]; H[m] = h[m]; Cc[m] = c[m]; ro[m] = (.60 + .05 * gr + .12 * wear)[m]
m = (v > VC[0] - .01) & (v < VC[1] + .01); Cc[m] = (np.array([.10, .085, .075]) * (1 + .2 * ns1(.002))[..., None])[m]; ro[m] = .8; m = v > VD[0] - .012; sc = ns1(.0004, .010); Cc[m] = (np.array([.72, .80, .91]) * (1 + .018 * sc + .02 * cl)[..., None])[m]; mt[m] = .88; ro[m] = (.26 + .03 * np.abs(sc))[m]; H[m] = 0
gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / (2 * pu); gy = (np.roll(H, 1, 0) - np.roll(H, -1, 0)) / (2 * pv); nm = nrm(np.dstack([-gx, -gy, np.ones((R, R))])); dn = lambda a: a.reshape(512, SS, 512, SS, -1).mean((1, 3)); os.makedirs('tex', exist_ok=True); save_img(dn(Cc), 'tex/straps_c.png'); save_normal(nm, 'tex/straps_n.png', 512); save_img(dn(np.dstack([np.ones((R, R)), np.clip(ro, 0, 1), mt])), 'tex/straps_orm.png')
np.savez_compressed('tmp/pose_straps.npz', V=V, T=T, TU=TT, TN=TN, part=part); VV = V[T].reshape(-1, 3); write_gltf('tmp/straps.gltf', [dict(name='straps', V=VV, T=np.arange(len(VV)).reshape(-1, 3), N=TN.reshape(-1, 3), UV=TT.reshape(-1, 2), tex='tex/straps_c.png', ntex='tex/straps_n.png', ormtex='tex/straps_orm.png', rough=1., metal=1.)]); print('done', round(time.time() - t0, 1))
