# game mesh, belt, weights and textures of the trousers. the left half is mirrored, both halves share the texture
from fin import *
t0 = time.time(); C = Ctx(); B = C.B; hi = load_hi('tmp/trousers_hi.npz'); r = hi.r; I = hi.I
for n in ('T', 'O', 'IF', 'IB'): hi.x[hi.vid[I[n + 'r']]] = hi.x[hi.vid[I[n + 'l']]] * [-1, 1, 1]; hi.uvn[I[n + 'r']] = hi.uvn[I[n + 'l']]
cs = np.unique(np.concatenate([hi.vid[I['Tl'][0]], hi.vid[I['Tl'][-1]], hi.vid[I['IFl'][:, -1]], hi.vid[I['IBl'][:, -1]]])); 
for _ in range(1): hi.x[cs, 0] = 0
umin, umax = hi.uvn[:, 0].min(), hi.uvn[:, 0].max(); vmin, vmax = hi.uvn[:, 1].min(), hi.uvn[:, 1].max(); SZ = max(vmax - vmin + .016, .90); OF = np.array([.006 - umin, .008 - vmin]); print('chart', (umax - umin).round(3), (vmax - vmin).round(3), 'atlas', round(SZ, 3)); uv = lambda p: (np.asarray(p) + OF) / SZ
L = Low2(hi); nb0 = len(L.V); names = [p['name'] for p in hi.p]; c = {n: coarse(hi, n) for n in names}; L.V[np.abs(L.V[:, 0]) < 1e-4, 0] = 0
# ---- weights
P = L.V; W = np.zeros((nb0, len(B.bones))); ok = B.isbody & (C.wa < .3) & (B.co[:, 2] < 1.2)
for sd in (1, -1):
    m = P[:, 0] * sd > .001; W[m] = body_weights(B, B.co, P[m], ok & (B.co[:, 0] * sd > -.012))[0]
m = np.abs(P[:, 0]) <= .001; W[m] = body_weights(B, B.co, P[m], ok)[0]; A_ = graph(nb0, L.Q); W = smooth_w(W, A_, 7)
bt = np.load('tmp/fin_boots.npz'); w, dd = near_w(bt['V'], bt['T'], bt['W'], P); k = (.7 * sstep(.24, .15, P[:, 2]))[:, None]; W = W * (1 - k) + w * k; W = limit4(W)
# ---- the cloth stays clear of boot and laces in every clip (needs tmp/clips.npz)
if os.path.exists('tmp/clips.npz'):
    from layers import Clips, skin, signed
    from check_boots import above_hem, outer_faces
    CL = Clips(); Ms = [np.repeat(np.eye(4)[None], len(B.bones), 0)] + list(CL.M); Ta_ = quads_to_tris(L.Q); Tq = Ta_[L.V[Ta_][:, :, 2].max(1) < .36]; of_ = outer_faces(L.V, Tq); sd_ = L.V[Tq].mean(1)[:, 0] > 0; print('faces outward left / right', of_[sd_].mean().round(2), of_[~sd_].mean().round(2)); fl_ = np.where(sd_, of_[sd_].mean() < .5, of_[~sd_].mean() < .5); Tq[fl_] = Tq[fl_][:, ::-1]; bT = bt['T']; bP = np.concatenate([bt['V'], bt['V'][bT].mean(1)]); bW = limit4(np.concatenate([bt['W'], bt['W'][bT].mean(1)])); h_ = above_hem(bP, L.V, Tq); m_ = (h_ > .0015) & (h_ < .16); bP, bW = bP[m_], bW[m_]; V0_ = L.V.copy(); vm = np.unique(Tq)
    Dn = vert_normals(L.V, Tq); Dn[~np.isfinite(Dn).all(1)] = 0
    for _ in range(3): Dn = nrm(.5 * Dn + .5 * (A_ @ Dn))
    g_ = np.zeros(nb0); As = (A_ > 0).astype(float)
    for it in range(7):          # the cloth moves along fixed smooth directions by a smooth amount
        mag = np.zeros(nb0); n_out = 0
        for M_ in Ms:
            P_ = skin(L.V, W, M_); Q_ = skin(bP, bW, M_); b_ = bvh_of(P_, Tq)
            for q_ in Q_:
                loc, n_, f_, d_ = b_.find_nearest(tuple(q_), .012)
                if loc is None: continue
                v_ = q_ - np.array(loc); s_ = v_ @ np.array(n_)
                if s_ < -.0012 or (d_ > 1e-5 and abs(s_) < .6 * d_): continue
                n_out += 1; mag[Tq[f_]] = np.maximum(mag[Tq[f_]], s_ + .0014)
        g_ = np.minimum(g_ + mag, .0085); nb_max = np.asarray(As.multiply(g_[None]).max(1).todense()).ravel(); g_ = np.maximum(g_, .55 * nb_max); g_ = np.maximum(g_, A_ @ g_); L.V = V0_ + Dn * g_[:, None]; print('  round', it, 'outside', n_out, 'max mm', (mag.max() * 1000).round(1), 'moved', (g_.max() * 1000).round(1))
        if n_out < 5: break
    mv = g_ > 1e-5; Nn = vert_normals(L.V, Tq); L.N[mv] = nrm(L.N[mv] * .35 + Nn[mv] * .65); print('hem clear of the boots', round(time.time() - t0, 1))
for s_ in 'lr':
    for n in ('O', 'IF', 'IB'): L.fold(c[n + s_][:, 0], c[n + s_][:, 1], w=1., t=.0030, lift=.0022)
    L.fold(c['T' + s_][:, -1], c['T' + s_][:, -2], w=1., t=.0030, lift=.0022)
if len(sys.argv) > 1: sys.exit()
L.tuck(gap=.0014); L.final(); L.keep_kind('trousers'); W = base_w(L, W); TU = uv(L.TU); print('low', len(L.V), len(L.T), round(time.time() - t0, 1))
# ---- belt, loops, buckle
V, T, TT, TN, WW, MT = [L.V], [L.T], [TU], [L.TN], [W], []; nv0 = len(L.V); surf = (L.V[:nb0], quads_to_tris(L.Q[L.kind == 0])); bv = bvh_of(*surf); xh = hi.x
def addg(P, U, w_from, closed=False, nor=None):
    """grid of quads (a,b,3) with uv (a,b,2)"""
    a, b = P.shape[:2]; o = sum(len(v) for v in V); g = o + np.arange(a * b).reshape(a, b); q = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:], g[:-1, 1:]], -1).reshape(-1, 4); Uq = np.stack([U[:-1, :-1], U[1:, :-1], U[1:, 1:], U[:-1, 1:]], 2).reshape(-1, 4, 2); p = P.reshape(-1, 3); t = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]) - o; tu = np.concatenate([Uq[:, [0, 1, 2]], Uq[:, [0, 2, 3]]]); f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]); cen = p[t].mean(1); ref = cen - w_from
    if (f * ref).sum() < 0: t, tu = t[:, ::-1], tu[:, ::-1]
    f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]); fn = nrm(f); key = np.unique(np.round(p, 5), axis=0, return_inverse=True)[1].ravel(); N = np.zeros((key.max() + 1, 3)); np.add.at(N, key[t].ravel(), np.repeat(f, 3, 0)); vn = nrm(N)[key]; nc = vn[t]; sharp = (nc * fn[:, None]).sum(-1) < .75; nc[sharp] = np.repeat(fn[:, None], 3, 1)[sharp]; V.append(p); T.append(t + o); TT.append(tu); TN.append(nc); WW.append(closest(bv, surf[1], surf[0], p, W[:nb0])[0])
half = xh[hi.vid[I['Tl']]]; vrow = hi.uvn[I['Tl']][0, :, 1]; tb, bb = vmax - .0050, vmax - .0385                        # belt between these heights
def beltline(v): X = np.stack([np.stack([np.interp(v, vrow, half[k, :, a]) for a in range(3)]) for k in range(len(half))]); X = np.concatenate([X, (X[::-1] * [-1, 1, 1])[1:]]); return X          # front centre -> left -> back -> right -> front
NB = 40; cz = np.array([0, -.02, 0]); BL = []
for v, o in ((bb, .0008), (bb + .0012, .0042), ((tb + bb) / 2, .0050), (tb - .0012, .0042), (tb, .0008)):
    X = beltline(v); X = at(X, np.linspace(0, arclen(X)[-1], NB + 1)); X[-1] = X[0]; 
    for _ in range(2): X[1:-1] = X[1:-1] * .5 + (X[:-2] + X[2:]) * .25
    d = nrm((X - cz) * [1, 1, 0]); tg = nrm(np.gradient(X, axis=0) * [1, 1, 0]); n_ = np.stack([tg[:, 1], -tg[:, 0], 0 * tg[:, 0]], 1); n_ *= np.sign((n_ * d).sum(1, keepdims=True)); BL.append(X + n_ * (o + .0030))
BL = np.stack(BL, 1); UB0, UB1, VB0 = .665, .995, .02; s = np.linspace(0, 1, NB + 1) * 4 % 2; s = np.where(s > 1, 2 - s, s); ub = (UB0 + (UB1 - UB0) * s); vb = VB0 + np.array([0, .003, .5 * .0375, .0345, .0375]) / SZ; addg(BL, np.stack(np.broadcast_arrays(ub[:, None], vb[None]), -1), np.array([0, -.02, 1.02])); Lb = arclen(BL[:, 2])[-1]
def frame_at(s): p = at(BL[:, 2], np.array([s % Lb]))[0]; q = at(BL[:, 2], np.array([(s + .004) % Lb]))[0]; t = nrm(q - p); n = nrm(np.cross(t, [0, 0, 1.])); n = n if n @ (p - [0, -.02, p[2]]) > 0 else -n; return p, t, nrm(np.cross(n, t)) * np.sign(nrm(np.cross(n, t))[2]), n
def box(s, w, h, dz, d0, d1, u0, v0, u1, v1, bev=.0008):
    """thin plate on the belt: front and four sides"""
    p, t, u, n = frame_at(s); p = p + u * dz; q = lambda a, b, d: p + t * a + u * b + n * d; X = np.array([[q(-w, -h, d0), q(-w, h, d0)], [q(-w + bev, -h + bev, d1), q(-w + bev, h - bev, d1)], [q(w - bev, -h + bev, d1), q(w - bev, h - bev, d1)], [q(w, -h, d0), q(w, h, d0)]]); U = np.array([[[u0, v0], [u0, v1]], [[u0, v0], [u0, v1]], [[u1, v0], [u1, v1]], [[u1, v0], [u1, v1]]], float); addg(X, U, p - n * .05)
LU = (.665, .13, .70, .195)
for s_ in (.085, .235, .40): [box(q, .0062, .0225, -.001, -.004, .0046 if q < .13 else .0022, *LU) for q in (s_, Lb - s_)]
box(Lb / 2, .0062, .0225, -.001, -.004, .0022, *LU); box(.052, .0065, .0185, 0, -.002, .0046, .665, .13, .70, .17)      # keeper loop
# tail of the belt lies on top, buckle frame and prong
Q = []; 
for s_ in np.linspace(-.005, .118, 9): p, t, u, n = frame_at(s_); g = .0166 * (1 if s_ < .108 else .55); lo_, hi_ = (.0002, .0032) if s_ > .03 else (-.0005, .0024); Q.append([p + u * -g + n * lo_, p + u * -g + n * hi_, p + u * g + n * hi_, p + u * g + n * lo_])
Q = np.array(Q); addg(Q, np.stack(np.broadcast_arrays((UB0 + np.linspace(0, .123 / .245, 9) * (UB1 - UB0) * .99)[:, None], (VB0 + np.array([0, .002, .0355, .0375]) / SZ)[None]), -1), np.array([0, 0, 1.02]))
p, t, u, n = frame_at(0.); bu = lambda a, b, d: p + t * a + u * b + n * d; K = []; w_, h_, r_ = .0235, .0225, .0042
for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)): K.append([bu(a * w_, b * h_, .001), bu(a * (w_ + .0006), b * (h_ + .0006), .0042), bu(a * (w_ - r_), b * (h_ - r_), .0046), bu(a * (w_ - r_ - .0004), b * (h_ - r_ - .0004), .001)])
MU = np.array([[.72, .13], [.76, .13], [.80, .13], [.84, .13]]); addg(np.array(K), np.stack([MU + [0, .012 * k] for k in range(5)]), p - n * .02); Pr = np.array([[bu(a, b, d) for b, d in ((-.0017, .001), (-.0014, .0062), (.0014, .0062), (.0017, .001))] for a in (-w_ + .001, 0, w_ + .002)]); addg(Pr, np.stack([MU + [0, .02 * k] for k in range(3)]), p - n * .02)
# ---- textures (painted at double size)
SS = 2; R = 1024 * SS; px = SZ / R; sel = np.array([n.endswith('l') for n in names]); hq = hi.qn[sel[hi.qpiece]]; ht = np.concatenate([hq[:, [0, 1, 2]], hq[:, [0, 2, 3]]]); Tw = hi.vid[ht]; Ta = hi_tris(hi); HN = vert_normals(hi.x, Ta); a = np.ones(hi.n); sub = np.unique(Tw)
bs = np.load('tmp/boot_surface.npz')['X']; nb_, kb_ = bs.shape[:2]; ib = np.arange(nb_ * kb_).reshape(nb_, kb_); jb = (np.arange(nb_) + 1) % nb_; qb = np.stack([ib[:, :-1], ib[:, 1:], ib[jb][:, 1:], ib[jb][:, :-1]], -1).reshape(-1, 4); bo = (bs.reshape(-1, 3), quads_to_tris(qb)); a[sub] = ao(hi.x[sub], HN[sub], [(hi.x, Ta), bo], n=40, far=.14); a = hi_smooth(hi, a, 2); G = graph(hi.n, hi.vid[hi.qn]); cur = hi_smooth(hi, ((G @ hi.x - hi.x) * HN).sum(1), 2); print('ao', a[sub].mean().round(2), 'curv', np.percentile(cur, [2, 98]).round(5), round(time.time() - t0, 1))
hUV = uv(hi.uvn[ht]); IM, cov, _ = raster(hUV, np.concatenate([a[Tw][..., None], cur[Tw][..., None], hi.x[Tw], hi.uvn[ht]], -1), R); IM, cv2 = dilate(IM, cov, 20); AO, CU = gaussian_filter(IM[..., 0], 2), gaussian_filter(IM[..., 1], 2); X3, PU = IM[..., 2:5], IM[..., 5:7]
o = (L.TK == 0) & np.array([sel[k] for k in L.TP]); nm, okk = bake_normal(hi.x[Tw], HN[Tw], hUV, L.V[L.T[o]], L.TN[o], TU[o], R); nm, _ = dilate(nm, okk, 16); nm[~cv2] = [0, 0, 1]
U_ = hi.uvn; dist = lambda ls: linedist(R, px, [uv(l) for l in ls], lambda p: p); uf, ub_ = U_[I['Tl']][0], U_[I['Tl']][-1]; ring_u = lambda n, j: U_[I[n]][j]; vt = vmax
dSide = dist([np.array([[0, vmin], [0, vt - .041]])]); dIn = dist([ring_u('IFl', 0), ring_u('IBl', -1)]); dCen = dist([uf, ub_, U_[I['IFl']][:, -1], U_[I['IBl']][:, -1]]); dBand = dist([np.stack([U_[I['Tl']][:, 0, 0] * 1., np.full(len(I['Tl']), vt - .041)], 1)]); dHem = dist([U_[I[n + 'l']][:, 0] for n in ('IF', 'O', 'IB')]); pk = np.array([[-.118, vt - .041], [-.090, vt - .085], [-.050, vt - .140], [-.012, vt - .178], [0, vt - .186]]); dPk = dist([bez(*pk, n=30)]); bpk = np.array([[.075, vt - .100], [.195, vt - .096]]); dBp = dist([bpk]); dBp2 = dist([np.concatenate([bpk[:1], bpk[:1] - [0, .012], bpk[1:] - [0, .012], bpk[1:], bpk[:1]])])
rg = np.random.default_rng(8); ns1 = lambda s: (lambda z: z / z.std())(gaussian_filter(rg.standard_normal((R, R)), s / px)); g1 = lambda x, c, w: np.exp(-((x - c) / w) ** 2); yy, xx = np.meshgrid((np.arange(R) + .5) / R, (np.arange(R) + .5) / R, indexing='ij'); mu, mv_ = xx * SZ - OF[0], (1 - yy) * SZ - OF[1]
seam = np.maximum.reduce([g1(dSide, 0, .0010), g1(dIn, 0, .0010), g1(dCen, 0, .0010), g1(dBand, 0, .0011), g1(dPk, 0, .0010), .9 * g1(dBp2, 0, .0009)]); top_ = np.maximum.reduce([g1(dPk, .0060, .0007) * (mu < 0), g1(dBand, .0030, .0006), g1(dIn, .003, .0006) * .5, g1(dCen, .003, .0006) * (mv_ > -.02)]); dash = lambda t, p: sstep(0, .15, (t / p) % 1) * sstep(.75, .60, (t / p) % 1); st = top_ * dash(mu + mv_, .0034); hs = g1(dHem, .024, .0007) * dash(mu, .0036)
n1 = ns1(.0030); h = -.0006 * seam + .00030 * n1 * (np.exp(-np.minimum(np.minimum(dSide, dIn), dPk) / .006) + .8 * g1(dHem, .024, .006)) + .0004 * st + .0004 * hs - .0004 * g1(dHem, .024, .0012) + .0006 * sstep(.0255, .0235, dHem) + .0007 * sstep(0, .0012, dBand) * (mv_ > vt - .041) + .00012 * ns1(.0009) + .0004 * ns1(.010) * .6; tw = np.sin((mu * .62 + mv_) / .0022 * np.pi); h += .000035 * tw; nm = add_height(nm, gaussian_filter(h, .8), px)
base = np.array([.142, .170, .262]); wear = np.clip(ns1(.03) * .5 + ns1(.012) * .3, -1.5, 1.5); kn = np.exp(-((X3[..., 2] - .50) / .13) ** 2) * sstep(.0, -.05, X3[..., 1]); th_ = np.exp(-((X3[..., 2] - .76) / .12) ** 2) * sstep(-.03, -.10, X3[..., 1]); k = (1 - .66 * (1 - np.clip(AO * 1.05, 0, 1))) * (1 + np.clip(-CU * 300, -.16, .16)) * (1 + .045 * wear) * (1 + .20 * kn + .15 * th_) * (1 - .52 * seam) * (1 + .03 * tw) * (1 + .16 * np.maximum.reduce([g1(dSide, .002, .0012), g1(dIn, .002, .0012), g1(dHem, .001, .002), g1(dPk, .0015, .0012)])); col_ = base * k[..., None]; col_ = col_ * (1 - (st + hs)[..., None] * .8) + np.array([.24, .28, .40]) * (st + hs)[..., None] * .8; rough = np.full((R, R), .86)
# waist inside, belt leather, loops, metal
mt = np.zeros((R, R)); V1 = 1 - yy; ar = lambda u0, u1, v0, v1: (xx >= u0) & (xx < u1) & (V1 >= v0) & (V1 < v1); bz = ar(.655, 1, 0, .11); tt = (V1 - VB0) * SZ / .0375; lea = np.array([.300, .195, .128]) * (1 + .045 * ns1(.004) + .05 * ns1(.0011))[..., None]; lea *= (1 - .45 * (g1(tt, 0, .07) + g1(tt, 1, .07)))[..., None]; e = np.maximum(g1(tt, .10, .012), g1(tt, .90, .012)); sd = e * dash(xx * SZ * 1.0, .0050 * .62); lea = lea * (1 - .30 * np.maximum(g1(tt, .10, .035), g1(tt, .90, .035)))[..., None]; lea = lea * (1 - sd[..., None]) + np.array([.60, .45, .30]) * sd[..., None]
for q in np.linspace(.70, .95, 5): dh = np.hypot((xx - q) * SZ, (V1 - VB0) * SZ - .5 * .0375); lea *= (1 - .85 * sstep(.0021, .0015, dh))[..., None]
col_[bz] = lea[bz]; h2 = np.zeros((R, R)); h2[bz] = (.0004 * sd - .0003 * np.maximum(g1(tt, .10, .02), g1(tt, .90, .02)) + .00008 * ns1(.0011))[bz]; nb2 = add_height(np.dstack([np.zeros((R, R, 2)), np.ones((R, R))]), h2, px); nm[bz] = nb2[bz]; rough[bz] = .50; lz = ar(.655, .712, .11, .22); col_[lz] = (base * 1.05 * (1 - .4 * (g1(xx, .665, .004) + g1(xx, .70, .004)))[..., None])[lz]; nm[lz] = [0, 0, 1]; mz = ar(.712, .86, .11, .22); col_[mz] = np.array([.62, .57, .47]); mt[mz] = 1; rough[mz] = .33; nm[mz] = [0, 0, 1]
col_[(~cv2) & ~bz & ~lz & ~mz] = base * .8
dn = lambda a: a.reshape(1024, SS, 1024, SS, -1).mean((1, 3)); save_img(dn(col_), 'tex/trousers_c.png'); save_normal(nm, 'tex/trousers_n.png', 1024); orm = dn(np.dstack([np.ones((R, R)), rough, mt])); save_img(orm, 'tex/trousers_orm.png', 512); print('textures', round(time.time() - t0, 1))
V, T, TT, TN, W = [np.concatenate(z) for z in (V, T, TT, TN, WW)]; W = limit4(W); save_fin('trousers', V, T, TT, TN, W); VV = V[T].reshape(-1, 3); write_gltf('tmp/trousers_l.gltf', [dict(name='trousers', V=VV, T=np.arange(len(VV)).reshape(-1, 3), N=TN.reshape(-1, 3), UV=TT.reshape(-1, 2), tex='tex/trousers_c.png', ntex='tex/trousers_n.png', ormtex='tex/trousers_orm.png', rough=1., metal=1.)]); print('done', round(time.time() - t0, 1))
