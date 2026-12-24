# silver rope chain with a round medallion, lying on the T-shirt
from fin import *
import skia
from ornament import A, col as kcol, leaf, smooth
t0 = time.time(); C = Ctx(); B = C.B; body = smooth_body(B, C.posed); te = load_hi('tmp/tee_hi.npz'); sdf = make_sdf(body, B.tri, LO, HI, HH).offset(.003).union(make_sdf(te.x, hi_tris(te), LO, HI, HH)); RC = .0024
def relax(ctrl, m, off, it=600):
    P = at(np.array(ctrl), np.linspace(0, arclen(np.array(ctrl))[-1], m + 1))
    for _ in range(12): D, n = sdf(P); P += n * (off - D)[:, None] * .8
    a, b = P[0].copy(), P[-1].copy()
    for k in range(it): P[1:-1] = P[1:-1] * .3 + (P[:-2] + P[2:]) * .35 - [0, 0, .00005]; D, n = sdf(P); P += n * np.maximum(off - D, 0)[:, None]; P[0], P[-1] = a, b
    return P
zc = 1.232; cen = np.array([0, -.2, zc])
for _ in range(20): D, n = sdf(cen[None]); cen = cen + n[0] * (.0012 - D[0]) * .8
cen[0] = 0.; cen = cen + [0, sdf(cen[None])[0][0] - .0012, 0]; nm_ = np.mean([sdf(cen[None] + np.array([[dx, 0, dz]]))[1][0] for dx in (-.02, 0, .02) for dz in (-.02, 0, .02)], 0); nm_ /= np.linalg.norm(nm_); up = nrm(np.array([0, 0, 1.]) - nm_[2] * nm_); side = np.cross(up, nm_); RM = .0225; bail = cen + up * (RM + .0045) + nm_ * .0022
S1 = relax([[.066, .020, 1.556], [.075, -.030, 1.545], [.062, -.10, 1.44], bail + [.002, 0, .002]], 40, RC + .0004); S2 = relax([[-.066, .020, 1.556], [-.075, -.030, 1.545], [-.062, -.10, 1.44], bail + [-.002, 0, .002]], 40, RC + .0004); V, T, TT, TN, part = [], [], [], [], []
def add(P, U, out, smooth_=-1.):
    a, b = P.shape[:2]; o = sum(len(v) for v in V); g = np.arange(a * b).reshape(a, b); q = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4); Uq = np.stack([U[:-1, :-1], U[1:, :-1], U[1:, 1:], U[:-1, 1:]], 2).reshape(-1, 4, 2); p = P.reshape(-1, 3); t = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); tu = np.concatenate([Uq[:, [0, 1, 2]], Uq[:, [0, 2, 3]]]); f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]); ok = np.linalg.norm(f, axis=1) > 1e-11; t, tu, f = t[ok], tu[ok], f[ok]
    if (f * (p[t].mean(1) - out.reshape(-1, 3)[t].mean(1))).sum() < 0: t, tu, f = t[:, ::-1], tu[:, ::-1], -f
    key = np.unique(np.round(p, 6), axis=0, return_inverse=True)[1].ravel(); N = np.zeros((key.max() + 1, 3)); np.add.at(N, key[t].ravel(), np.repeat(f, 3, 0)); vn = nrm(N)[key]; nc = vn[t]; fn = nrm(f); sh = (nc * fn[:, None]).sum(-1) < smooth_; nc[sh] = np.repeat(fn[:, None], 3, 1)[sh]; V.append(p); T.append(t + o); TT.append(tu); TN.append(nc); part.append(np.full(len(p), len(part)))
PU, VCH = .064, (.008, .118); K = 5
for P in (S1, S2):
    s = np.linspace(0, arclen(P)[-1], 36); Q = at(P, s); Tg = nrm(np.gradient(Q, axis=0)); n = sdf(Q)[1]; n = nrm(n - (n * Tg).sum(1, keepdims=True) * Tg); b = np.cross(Tg, n); a = np.arange(K + 1) / K * 2 * np.pi; X = Q[:, None] + RC * (np.cos(a)[None, :, None] * n[:, None] + np.sin(a)[None, :, None] * b[:, None]); U = np.stack(np.broadcast_arrays((s / PU)[:, None], (VCH[0] + (VCH[1] - VCH[0]) * np.arange(K + 1) / K)[None]), -1); add(X, U, np.repeat(Q[:, None], K + 1, 1))
# bail ring and medallion: rim, bevel, domed face
na = 8; a = np.arange(na + 1) / na * 2 * np.pi; b_ = np.arange(5) / 4 * 2 * np.pi; cd = np.cos(a)[:, None] * up + np.sin(a)[:, None] * nrm(nm_ * .8 + side * .6); add(bail + cd[:, None] * (.0036 + .0011 * np.cos(b_))[None, :, None] + np.cross(up, nrm(nm_ * .8 + side * .6)) * (.0011 * np.sin(b_))[None, :, None], np.stack(np.broadcast_arrays((a / 9)[:, None], (.93 + .012 * np.arange(5))[None]), -1), np.repeat((bail + cd * .0036)[:, None], 5, 1))
cu, cv_, ru = .43, .545, .395; k = 24; a = np.arange(k + 1) / k * 2 * np.pi; cd = np.cos(a)[:, None] * side + np.sin(a)[:, None] * up; cs = np.stack([np.cos(a), np.sin(a)], 1); X = np.stack([cen + cd * RM * .985 - nm_ * .0002, cen + cd * RM + nm_ * .0020, cen + cd * RM * .93 + nm_ * .0029, cen + cd * RM * .55 + nm_ * .0033, np.repeat((cen + nm_ * .0037)[None], k + 1, 0)], 1); U = np.stack([np.array([cu, cv_]) + cs * ru * f for f in (1.07, 1.02, .93, .55, 0.)], 1); add(X, U, np.repeat((cen - nm_ * .01)[None, None], k + 1, 0).repeat(5, 1), .5)
V, T, TT, TN, part = [np.concatenate(z) for z in (V, T, TT, TN, part)]; print('chain verts', len(V), 'tris', len(T))
# ---- texture 512: rope on the lower stripe, medallion relief above
SS = 4; R = 512 * SS; sf = skia.Surface(R, R); cv = sf.getCanvas(); cv.clear(kcol('#3a3a3a')); cv.translate(cu * R, (1 - cv_) * R); cv.scale(ru * R, -ru * R); g = A(cv); Hx = lambda v: '#' + ('%02x' % int(v)) * 3
for r_, c in ((1.10, 150), (1.0, 225), (.955, 95)): g.dot(0, 0, r_, Hx(c))
for i in range(44): t = 2 * math.pi * i / 44; g.dot(.905 * math.cos(t), .905 * math.sin(t), .044, Hx(215))
for r_, c in ((.845, 200), (.815, 80)): g.dot(0, 0, r_, Hx(c))
for i in range(18):                    # ring of small waves
    cv.save(); cv.rotate(360 / 18 * i); P = np.array([[.80 * math.cos(q) * 1. , .80 * math.sin(q)] for q in np.linspace(0, .27, 5)]); g.line(smooth([(.625, .00), (.72, .05), (.775, .16), (.715, .235), (.665, .175), (.70, .135)], False), Hx(205), .036); g.dot(.655, .085, .020, Hx(170)); cv.restore()
for r_, c in ((.585, 210), (.550, 105)): g.dot(0, 0, r_, Hx(c))
for i in range(8): cv.save(); cv.rotate(45 * i + 22.5); q, rb = leaf((.16, 0), 0, .37, .085, 0, 2); g.fill(q, Hx(165)); g.line(rb, Hx(90), .014); cv.restore()
for i in range(8):
    t = 2 * math.pi * i / 8; L = .53 if i % 2 == 0 else .36; bb = math.pi / 8
    for s_, c in ((1, 235), (-1, 175)): p = skia.Path(); p.moveTo(0, 0); p.lineTo(L * math.cos(t), L * math.sin(t)); p.lineTo(.17 * math.cos(t + s_ * bb), .17 * math.sin(t + s_ * bb)); p.close(); g.fill(p, Hx(c))
g.dot(0, 0, .125, Hx(90)); g.dot(0, 0, .098, Hx(240))
H = np.frombuffer(sf.makeImageSnapshot().tobytes(), 'u1').reshape(R, R, 4)[..., 0].astype(float) / 255; yy, xx = np.meshgrid((np.arange(R) + .5) / R, (np.arange(R) + .5) / R, indexing='ij'); v = 1 - yy; H = gaussian_filter(H, 1.6); pat = H.copy(); px = .0225 / (ru * R); Hm = H * .00055
m = v < .125; w = (v - VCH[0]) / (VCH[1] - VCH[0]); ph = xx * PU / .0068 + w * 1.0; tw = np.abs(np.sin(np.pi * ph)) ** .55; ph2 = xx * PU / .0068 * 4 + w * 6; st = np.abs(np.sin(np.pi * ph2)) ** .6; rp = tw * (.72 + .28 * st); pat[m] = (.10 + .9 * rp)[m]; pu, pv_ = PU / R, 2 * np.pi * RC / (.11 * R); Hr = rp * .0011; hx = np.where(m, Hr, Hm); gx = (np.roll(hx, -1, 1) - np.roll(hx, 1, 1)) / (2 * np.where(m, pu, px)); gy = (np.roll(hx, 1, 0) - np.roll(hx, -1, 0)) / (2 * np.where(m, pv_, px)); nm = nrm(np.dstack([-gx, -gy, np.ones((R, R))])); nm[v > .92] = [0, 0, 1]; pat[v > .92] = .8
pt = sstep(.12, .75, pat); base = np.array([.83, .87, .91])[None, None] * (.17 + .83 * pt)[..., None]; rg = np.random.default_rng(1); sc = gaussian_filter(rg.standard_normal((R, R)), 2); sc /= sc.std(); base *= (1 + .02 * sc)[..., None]; dn = lambda a: a.reshape(512, SS, 512, SS, -1).mean((1, 3)); save_img(dn(base), 'tex/chain_c.png'); save_normal(nm, 'tex/chain_n.png', 512); save_img(dn(np.dstack([np.ones((R, R)), np.clip(.52 - .20 * pt + .02 * sc, 0, 1), np.clip(.35 + .30 * pt, 0, 1)])), 'tex/chain_orm.png')
np.savez_compressed('tmp/pose_chain.npz', V=V, T=T, TU=TT, TN=TN, part=part); VV = V[T].reshape(-1, 3); write_gltf('tmp/chain.gltf', [dict(name='chain', V=VV, T=np.arange(len(VV)).reshape(-1, 3), N=TN.reshape(-1, 3), UV=TT.reshape(-1, 2), tex='tex/chain_c.png', ntex='tex/chain_n.png', ormtex='tex/chain_orm.png', rough=1., metal=1.)]); print('done', round(time.time() - t0, 1), 'medallion centre', cen.round(3))
