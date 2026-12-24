# game mesh, neck band, weights and textures of the T-shirt (only the parts that can be seen under the open shirt)
from fin import *
t0 = time.time(); C = Ctx(); B = C.B; hi = load_hi('tmp/tee_hi.npz'); r = hi.r; I = hi.I; nu, nv = 7, 16; L = Low2(hi); names = [p['name'] for p in hi.p]; KC, KB = 4, 3
q0 = np.load('tmp/pose_shirt.npz'); sV, sT, sW = q0['V'], q0['T'][:int(q0['outer'])][(q0['kind'] == 0) & (q0['piece'] != list(q0['names']).index('C'))], q0['W']; keep = np.zeros(len(L.Q), bool); o = 0
for k, p in enumerate(hi.p):
    a, b = (np.array(p['ids'].shape) - 1) // r; m = np.zeros((a, b), bool)
    if p['name'] in ('Fl', 'Fr'): m[:KC] = True
    if p['name'] in ('Bl', 'Br'): m[:KC, b - KB:] = True
    keep[o:o + a * b] = m.ravel(); o += a * b
L.Q, L.UV, L.pc, L.kind, L.QN = L.Q[keep], L.UV[keep], L.pc[keep], L.kind[keep], L.QN[keep]; nb0 = len(L.V); sh = load_hi('tmp/shirt_hi.npz'); fe = {s: sh.x[sh.vid[sh.I[n][0]]] for s, n in ((1, 'Fl'), (-1, 'Fr'))}
def xedge(P):
    """x of the front edge of the shirt at the height of P"""
    out = np.zeros(len(P))
    for s in (1, -1): m = P[:, 0] * s >= 0; e = fe[s]; e = e[np.argsort(e[:, 2])]; out[m] = np.interp(P[m, 2], e[:, 2], np.abs(e[:, 0]))
    return out
P = L.V.copy(); inside = np.abs(P[:, 0]) - xedge(P); cover = sstep(.008, .032, inside); back = P[:, 1] > 0; ring = np.concatenate([I['Fl'][0, (nv - 4) * r:], I['Bl'][0, (nv - 3) * r:][::-1][1:], I['Br'][0, (nv - 3) * r:][1:], I['Fr'][0, (nv - 4) * r:][::-1][1:-1]]); rx = hi.x[hi.vid[ring]]; dn = cKDTree(rx).query(P)[0]; cover = np.maximum(cover * sstep(.015, .045, dn), sstep(.02, .05, dn) * back)
seam = sh.x[sh.vid[sh.I['C'][:, 0]]]; bey = dn - cKDTree(rx).query(seam)[0][cKDTree(seam).query(P)[1]]; under = cover * sstep(-.004, .008, bey) * (P[:, 2] > 1.42)      # under: beyond the collar seam, covered by yoke or fronts
far = (inside > .040) & (dn > .036) & ~back | back & (dn > .036); vis = (~far[L.Q]).any(1); L.Q, L.UV, L.pc, L.kind, L.QN = [q[vis] for q in (L.Q, L.UV, L.pc, L.kind, L.QN)]        # drop what nobody can see
# ---- smooth neck line; the cloth ends a little way under the band
body = smooth_body(B, C.posed); sdf = make_sdf(body, B.tri, LO, HI, HH); HNt = vert_normals(hi.x, hi_tris(hi)); NS = 32; cl = np.concatenate([rx, rx[:1]]); nn = HNt[hi.vid[ring]]; nn = np.concatenate([nn, nn[:1]]); s = np.linspace(0, arclen(cl)[-1], NS + 1); R0 = at(cl, s); a_ = arclen(cl); N0 = nrm(np.stack([np.interp(s, a_, nn[:, k]) for k in range(3)], 1)); 
for _ in range(12): R0 = .5 * R0 + .25 * (np.roll(R0[:-1], 1, 0)[np.r_[0:NS, 0]] + np.roll(R0[:-1], -1, 0)[np.r_[0:NS, 0]])
R0[-1] = R0[0]; tg = nrm(np.roll(R0[:-1], -1, 0) - np.roll(R0[:-1], 1, 0)); tg = np.concatenate([tg, tg[:1]]); inn = nrm(np.cross(N0, tg)); cen = R0[:-1].mean(0); inn *= np.sign(((cen - R0) * inn).sum(1).mean()); 
nl = np.unique(L.id[hi.vid[np.concatenate([I[n][0, (nv - (4 if n[0] == 'F' else 3)) * r::r] for n in ('Fl', 'Fr', 'Bl', 'Br')])]]); tgt = R0 + inn * .0055
for _ in range(6): D, g_ = sdf(tgt); tgt = tgt + g_ * (.0026 - D)[:, None]
Dq, iq = cKDTree(at(tgt, np.linspace(0, arclen(tgt)[-1], 600))).query(L.V[nl]); L.V[nl] = at(tgt, np.linspace(0, arclen(tgt)[-1], 600))[iq]; print('neck line moved', Dq.max().round(4)); L.N = vert_normals(L.V, quads_to_tris(L.Q)); P = L.V.copy()
# ---- weights: like the shirt where it is covered, like the body at the neck line
skT = B.tri[((C.wa < .62) & B.isbody)[B.tri].all(1)]; skin_w = lambda p: near_w(C.posed, skT, B.W, p)[0]; wk = dict(wP=P, wcover=cover, wdn=dn, wQ=L.Q.copy()); W = tee_weights(C, q0, wk)      # fix_w.py repeats this and corrects the hem
L.V = L.V - L.N * (cover * .0065 + under * .0080)[:, None]; cl_ = sdf.offset(.0008).union(trousers_sdf(.0008)); fq = L.Q.copy(); fT = quads_to_tris(fq); sees = np.maximum(sstep(.030, .012, inside), sstep(.045, .030, dn)) * (1 - under)      # covered cloth lies closer; where it can be seen never below skin, belt or buckle
for _ in range(6): D, g_ = cl_(L.V); L.V = L.V + g_ * (np.clip(.0022 - D, 0, .006) * sees)[:, None]
for _ in range(6): c_ = L.V[fq].mean(1); D, g_ = cl_(c_); o_ = (np.clip(.0022 - D, 0, .004) * sees[fq].mean(1))[:, None] * g_; acc = np.zeros_like(L.V); cn_ = np.zeros(len(L.V)); np.add.at(acc, fq.ravel(), np.repeat(o_, 4, 0)); np.add.at(cn_, fq.ravel(), np.repeat((D < .0022) * 1., 4)); L.V = L.V + acc / np.maximum(cn_, 1)[:, None]
# near the neck line the real (not the smoothed) skin counts
nkT = B.tri[((C.wa < .75) & B.isbody & (C.posed[:, 2] > 1.34) & (C.posed[:, 2] < 1.68))[B.tri].all(1)]; bK = bvh_of(C.posed, nkT)
def above(p, need):
    """how far the points must move (vectors) to lie at least need above the skin"""
    o = np.zeros_like(p)
    for k in range(len(p)):
        loc, n_, f, dd = bK.find_nearest(tuple(p[k]), .05)
        if loc is not None: n_ = np.array(n_); o[k] = n_ * max(0., need - (p[k] - np.array(loc)) @ n_)
    return o
nT = quads_to_tris(fq[(dn[fq] < .036).any(1)]); BD = np.array([(i / 5, j / 5, 1 - i / 5 - j / 5) for i in range(6) for j in range(6 - i)])
for _ in range(10):
    p_ = np.einsum('kc,tcx->tkx', BD, L.V[nT]).reshape(-1, 3); o_ = above(p_, .0013).reshape(len(nT), len(BD), 3); a_ = np.linalg.norm(o_, axis=2) * (cKDTree(at(rx, np.linspace(0, arclen(rx)[-1], 400))).query(p_)[0] < .024).reshape(len(nT), len(BD)); push = np.zeros(len(L.V)); dr = np.zeros_like(L.V)
    for t in np.where(a_.max(1) > 1e-5)[0]:
        k = int(a_[t].argmax())
        for c_, w_ in zip(nT[t], BD[k]):
            if w_ > .12 and a_[t, k] > push[c_]: push[c_] = a_[t, k]; dr[c_] = o_[t, k]
    L.V = L.V + dr
# ... and stays below the shirt, also between the vertices of both meshes
bS = bvh_of(sV, sT); BC = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [.5, .5, 0], [0, .5, .5], [.5, 0, .5], [1 / 3] * 3]); sP = np.concatenate([np.einsum('kc,tcx->tkx', BC, sV[sT]).reshape(-1, 3)]); sP = sP[(np.abs(sP[:, 0]) < .20) & (sP[:, 1] < .02)]; may = sstep(.001, .006, inside) * sstep(.026, .036, dn) * ~back; GAPT = .0016
for it in range(14):
    push = np.zeros(len(L.V)); dr = np.zeros_like(L.V); p_ = np.einsum('kc,tcx->tkx', BC, L.V[fT]).reshape(-1, 3); hits = 0
    for k, p in enumerate(p_.tolist()):
        loc, n_, f, dd = bS.find_nearest(p, .05)
        if loc is None: continue
        v_ = np.array(p) - np.array(loc); s_ = v_ @ np.array(n_)
        if abs(s_) > .7 * dd or dd < 2e-5:
            if s_ > -GAPT:
                hits += 1
                for c_ in fT[k // 7]:
                    if s_ + GAPT > push[c_]: push[c_] = s_ + GAPT; dr[c_] = -np.array(n_)
    bT = bvh_of(L.V, fT)
    for p in sP.tolist():
        loc, n_, f, dd = bT.find_nearest(p, .03)
        if loc is None: continue
        v_ = np.array(p) - np.array(loc); s_ = v_ @ np.array(n_)
        if (abs(s_) > .7 * dd or dd < 2e-5) and s_ < GAPT:
            hits += 1
            for c_ in fT[f]:
                if GAPT - s_ > push[c_]: push[c_] = GAPT - s_; dr[c_] = -np.array(n_)
    L.V = L.V + dr * (np.minimum(push, .004) * may)[:, None]
print('tee under the shirt: open contacts', hits)
c = {n: coarse(hi, n) for n in names}
for n in ('Fl', 'Fr'): L.fold(c[n][:KC + 1, 0], c[n][:KC + 1, 1], w=1., t=.0022, lift=.0016)
L.tuck(); L.final(); L.keep_kind('tee'); W = base_w(L, W)
# ---- texture chart
SZ = .82; OFX = dict(Fl=(.21, .010 - .872), Fr=(.21, .010 - .872), Bl=(.62 - 1.2, .012 - 1.36), Br=(.62 - 1.2, .012 - 1.36)); uv = lambda n, p: (np.asarray(p) + OFX[n]) / SZ; TU = np.stack([uv(names[L.TP[k]], L.TU[k]) for k in range(len(L.T))])
# ---- neck band
rows = []
def onskin(X, dist):
    for k in range(len(X)):
        loc, n_, f, dd = bK.find_nearest(tuple(X[k]), .05); n_ = np.array(n_); v_ = X[k] - np.array(loc); X[k] = X[k] + (n_ if abs(v_ @ n_) > .6 * dd or dd < 1e-5 else nrm(v_)) * (dist - v_ @ n_) * .9
    return X
for h, dist in ((-.0015, .0032), (.0008, .0046), (.0075, .0050), (.0150, .0044), (.0178, .0034), (.0182, .0020), (.0120, .0008)):
    X = R0 + inn * h
    for _ in range(6): D, g = sdf(X); X = X + g * (dist - D)[:, None]
    for _ in range(4):
        X = onskin(X, dist); X = .5 * X + .25 * (np.roll(X[:-1], 1, 0)[np.r_[0:NS, 0]] + np.roll(X[:-1], -1, 0)[np.r_[0:NS, 0]]); X[-1] = X[0]
    X[:-1] += above(X[:-1], dist * .8); X[-1] = X[0]; rows.append(X)
Rw = np.stack(rows, 1); print('band CF top', Rw[0, 4].round(3), 'CB top', Rw[np.argmax(Rw[:, 4, 1]), 4].round(3)); hv = np.array([0, .0025, .009, .0165, .0195, .0215, .028]); sb = np.linspace(0, 1, NS + 1) * 2; fr = np.where(sb > 1, 2 - sb, sb) * .243; UB = np.stack(np.broadcast_arrays((.425 + fr)[:, None], (.225 + hv)[None]), -1) / SZ; nbv = len(L.V); g = nbv + np.arange((NS + 1) * 7).reshape(NS + 1, 7); q = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4); uq = np.stack([UB[:-1, :-1], UB[1:, :-1], UB[1:, 1:], UB[:-1, 1:]], 2).reshape(-1, 4, 2); T2 = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); U2 = np.concatenate([uq[:, [0, 1, 2]], uq[:, [0, 2, 3]]]); V2 = Rw.reshape(-1, 3); key = np.unique(np.round(V2, 5), axis=0, return_inverse=True)[1].ravel(); Vk = np.zeros((key.max() + 1, 3)); Vk[key] = V2; VN = vert_normals(Vk, key[T2 - nbv])[key]
mid = VN.reshape(NS + 1, 7, 3)[:, 2]; 
if (mid * N0).sum() < 0: T2, U2, VN = T2[:, ::-1], U2[:, ::-1], -VN
wB = skin_w(V2); rk = np.arange(len(V2)).reshape(NS + 1, 7); wB = wB.reshape(NS + 1, 7, -1); wB[:, 0] = wB[:, 1]; wB[:, 5] = wB[:, 6] = wB[:, 4]; wB[1:-1] = .7 * wB[1:-1] + .15 * (wB[:-2] + wB[2:]); wB = wB.reshape(len(V2), -1); V = np.concatenate([L.V, V2]); W = limit4(np.concatenate([W, wB])); T = np.concatenate([L.T, T2]); TT = np.concatenate([TU, U2]); TN = np.concatenate([L.TN, VN[T2 - nbv]])
# ---- textures
SS = 2; R = 1024 * SS; px = SZ / R; sel = np.array([n[0] in 'FB' for n in names]); hq = hi.qn[sel[hi.qpiece]]; hp = np.r_[hi.qpiece[sel[hi.qpiece]], hi.qpiece[sel[hi.qpiece]]]; ht = np.concatenate([hq[:, [0, 1, 2]], hq[:, [0, 2, 3]]]); xc = hi.uvn[ht].mean(1); kp = (np.abs(xc[:, 0] - np.where(np.isin(hp, [names.index('Bl'), names.index('Br')]), 1.2, 0)) < .205) & (np.isin(hp, [names.index('Fl'), names.index('Fr')]) | (xc[:, 1] > 1.355)); ht, hp = ht[kp], hp[kp]; Tw = hi.vid[ht]; hUV = np.stack([uv(names[hp[k]], hi.uvn[ht[k]]) for k in range(len(ht))]); su = np.unique(Tw); a = np.ones(hi.n)
stp = np.load('tmp/pose_straps.npz'); occ = [(sh.x, hi_tris(sh)), (body, B.tri), (V2, T2 - nbv), (stp['V'], stp['T'])] + ([(lambda q: (q['V'], q['T']))(np.load('tmp/pose_chain.npz'))] if os.path.exists('tmp/pose_chain.npz') else []); a[su] = ao(hi.x[su], HNt[su], occ, n=44, far=.10); a = hi_smooth(hi, a, 2); G = graph(hi.n, hi.vid[hi.qn]); cur = hi_smooth(hi, ((G @ hi.x - hi.x) * HNt).sum(1), 2); IM, cov, _ = raster(hUV, np.stack([a[Tw], cur[Tw]], -1), R); IM, cv2 = dilate(IM, cov, 16); AO, CU = gaussian_filter(IM[..., 0], 2), gaussian_filter(IM[..., 1], 2); m0 = L.TK == 0; nm, ok = bake_normal(hi.x[Tw], HNt[Tw], hUV, L.V[L.T[m0]], L.TN[m0], TU[m0], R); nm, _ = dilate(nm, ok, 16); nm[~cv2] = [0, 0, 1]
dl = lambda ls: linedist(R, px, [uv(n, p) for n, p in ls], lambda p: p); u = hi.uvn; dH = dl([(n, u[I[n][:, 0]]) for n in ('Fl', 'Fr')]); dN = dl([(n, u[I[n][0, (nv - (4 if n[0] == 'F' else 3)) * r:]]) for n in ('Fl', 'Fr', 'Bl', 'Br')]); dSh = dl([(n, u[I[n][:, -1]]) for n in ('Fl', 'Fr', 'Bl', 'Br')]); rg = np.random.default_rng(2); ns1 = lambda s: (lambda z: z / z.std())(gaussian_filter(rg.standard_normal((R, R)), s / px)); g1 = lambda x, c, w: np.exp(-((x - c) / w) ** 2); yy, xx = np.meshgrid((np.arange(R) + .5) / R, (np.arange(R) + .5) / R, indexing='ij'); mu, mv = xx * SZ, (1 - yy) * SZ; dash = lambda t, p: sstep(0, .15, (t / p) % 1) * sstep(.78, .62, (t / p) % 1)
st = np.maximum(g1(dH, .0200, .0006), g1(dH, .0245, .0006)) * dash(mu, .0034) + np.maximum(g1(dN, .0035, .0006), g1(dN, .0075, .0006)) * dash(mu + mv, .0034); st = np.clip(st, 0, 1); knit = np.sin(mu / .0011 * 2 * np.pi); h = .0004 * st - .0004 * (g1(dH, .022, .002) + .8 * g1(dN, .0055, .002)) - .0005 * g1(dSh, 0, .0012) + .00026 * ns1(.003) * (g1(dH, .018, .010) + g1(dN, .008, .009)) + .0005 * sstep(.0205, .0185, dH) + .00003 * ns1(.0009) + .0004 * ns1(.011) * .6 + .000025 * knit; nm = add_height(nm, gaussian_filter(h, .8), px)
base = np.array([.318, .418, .515]); mott = np.clip(ns1(.030) * .6 + ns1(.009) * .25 + ns1(.0010) * .22, -2, 2); k = (1 - .40 * (1 - np.exp(-1.65 * (1 - np.clip(AO * 1.08, 0, 1))))) * (1 + np.clip(-CU * 220, -.08, .06)) * (1 + .055 * mott) * (1 + .014 * knit); fade = np.maximum.reduce([g1(dH, .001, .003), g1(dN, .001, .002), .6 * g1(dH, .022, .002), .6 * g1(dN, .0055, .002)]); col = base * k[..., None]; col = col * (1 - .22 * fade[..., None]) + np.array([.55, .66, .76]) * .22 * fade[..., None]; col = col * (1 - .55 * st[..., None]) + np.array([.40, .53, .67]) * .55 * st[..., None]
bz = (mv > .216) & (mv < .262) & (mu > .415); rib = np.cos((mu - .425) / .0030 * 2 * np.pi); t_ = (mv - .225) / .0195; cb = base * .97 * (1 + .10 * rib + .05 * mott)[..., None]; cb = cb * (1 - .50 * (g1(t_, .02, .07) + .25 * g1(t_, 1.0, .10)))[..., None]; cb = np.where((mv > .2455)[..., None], cb * .55, cb); col[bz] = cb[bz]; hb = .00022 * rib + .00008 * ns1(.0009); nb = add_height(np.dstack([np.zeros((R, R, 2)), np.ones((R, R))]), hb, px); nm[bz] = nb[bz]; fr_ = ~cv2 & ~bz; col[fr_] = base * .8; dn2 = lambda a: a.reshape(1024, SS, 1024, SS, -1).mean((1, 3)); save_img(dn2(col), 'tex/tee_c.png'); save_normal(nm, 'tex/tee_n.png', 1024); print('ao', a[su].mean().round(2), 'textures', round(time.time() - t0, 1))
RV, RN = unpose(C, V, W, TN, T); save_fin('tee', RV, T, TT, RN, W); np.savez_compressed('tmp/pose_tee.npz', V=V, T=T, W=W, TU=TT, TN=TN, ring=Rw[:, 4], inn=inn, band=np.array([nbv, NS + 1, 7]), **L.links(), **wk); VV = V[T].reshape(-1, 3); write_gltf('tmp/tee_l.gltf', [dict(name='tee', V=VV, T=np.arange(len(VV)).reshape(-1, 3), N=TN.reshape(-1, 3), UV=TT.reshape(-1, 2), tex='tex/tee_c.png', ntex='tex/tee_n.png', rough=.88, double=True)]); print('done', round(time.time() - t0, 1))
