# game mesh, weights and textures of the shirt
from fin import *
import shirt_art as ART, skia
t0 = time.time(); C = Ctx(); B = C.B; hi = load_hi('tmp/shirt_hi.npz'); r = hi.r; d = hi.d; na, ns, kf, kb = [int(d[k]) for k in ('na', 'ns', 'kf', 'kb')]; nv = na + ns; L = Low2(hi); nb0 = len(L.V); names = [p['name'] for p in hi.p]
# keep the coarse mesh clear of the layers below
te = load_hi('tmp/tee_hi.npz'); body = smooth_body(B, C.posed); col = make_sdf(te.x, hi_tris(te), LO, HI, HH).union(armpit(make_sdf(body, B.tri, LO, HI, HH))).union(trousers_sdf(.0035))
own = np.zeros(nb0, bool); own[L.id[hi.vid[hi.I['C']]][L.id[hi.vid[hi.I['C']]] >= 0]] = True
for _ in range(4): D, n = col(L.V); L.V += n * np.clip(.0052 - D, 0, .008)[:, None] * ~own[:, None]
L.N = vert_normals(L.V, quads_to_tris(L.Q))
# ---- weights (sim pose)
P = L.V; W = np.zeros((nb0, len(B.bones))); cn = np.zeros(nb0); ids = lambda nm: np.unique(L.id[hi.vid[coarse(hi, nm)]]); tor = np.unique(np.concatenate([ids(n) for n in ('Fl', 'Fr', 'Bl', 'Br')])); sl = np.unique(np.concatenate([ids('Sl'), ids('Sr')]))
w, _ = body_weights(B, C.posed, P[tor], B.isbody & (C.wa < .55) & (C.wh < .3)); W[tor] += w; cn[tor] += 1; w, _ = body_weights(B, C.posed, P[sl], B.isbody & (C.wa > .25)); W[sl] += w; cn[sl] += 1; ci = L.id[hi.vid[coarse(hi, 'C')]]; W[:] /= np.maximum(cn, 1)[:, None]
A_ = graph(nb0, L.Q[(L.kind == 0) & (np.array([names[k] for k in L.pc]) != 'C')]); W = smooth_w(W, A_, 9, fix=(cn == 0)); th = [B.bi['thigh_l'], B.bi['thigh_r']]; mv = W[:, th] * .75; W[:, th] -= mv; W[:, B.bi['pelvis']] += mv.sum(1)
if os.path.exists('tmp/fin_trousers.npz'):
    q = np.load('tmp/fin_trousers.npz'); w, dd = near_w(q['V'], q['T'], q['W'], P[tor]); k = (.55 * sstep(1.0, .88, P[tor, 2]))[:, None]; W[tor] = W[tor] * (1 - k) + w * k
# beside the collar seam the shirt moves like the skin (and the T-shirt) under it, otherwise the T-shirt comes through when the neck bends
k = sstep(.085, .024, cKDTree(P[ci[:, 0]]).query(P[tor])[0])[:, None]; W[tor] = W[tor] * (1 - k) + near_w(C.posed, B.tri[((C.wa < .62) & B.isbody)[B.tri].all(1)], B.W, P[tor])[0] * k; W = smooth_w(W, A_, 2, fix=(cn == 0))
ring = ci[:, 0]; front = near_w(L.V[:nb0], quads_to_tris(L.Q[np.isin(L.pc, [names.index('Fl'), names.index('Fr')])]), W, P[ci.ravel()])[0].reshape(*ci.shape, -1)
nst = int(np.load('tmp/shirt_hi.npz')['nc'][0]); kf_ = lambda c: .55 * sstep(2, ci.shape[1] - 1, c) * sstep(.55, 1., np.abs(np.arange(len(ci)) / (len(ci) - 1) * 2 - 1))[:, None]; nk, hd = B.bi['neck_01'], B.bi['head']; skn = B.tri[((C.wa < .62) & B.isbody)[B.tri].all(1)]
for c in range(1, ci.shape[1]):          # the stand moves with the neck inside it, the fall hangs from the stand and lies on the fronts
    if c <= nst:
        w = near_w(C.posed, skn, B.W, P[ci[:, c]])[0]; w[:, nk] += w[:, hd]; w[:, hd] = 0
        for _ in range(3): w[1:-1] = .5 * w[1:-1] + .25 * (w[:-2] + w[2:])
        h_ = .75 * c / nst; W[ci[:, c]] = W[ring] * (1 - h_) + w * h_
    else: h_ = (c - nst) / (ci.shape[1] - 1 - nst); k = kf_(c); b_ = W[ci[:, nst]] * (1 - h_) + W[ring] * h_; W[ci[:, c]] = b_ * (1 - k) + front[:, c] * k
W = limit4(W)
# ---- folded hems
c = {n: coarse(hi, n) for n in names}
for n in ('Fl', 'Fr', 'Bl', 'Br', 'Sl', 'Sr'): L.fold(c[n][:, 0], c[n][:, 1], w=1., lift=.0022)
for n in ('Fl', 'Fr'): L.fold(c[n][0, :nv - kf + 1], c[n][1, :nv - kf + 1], w=1., lift=.0010)
L.fold(c['C'][:, -1], c['C'][:, -2], w=.6, t=.0022); L.fold(c['C'][0], c['C'][1], w=.5, t=.0022); L.fold(c['C'][-1], c['C'][-2], w=.5, t=.0022)
L.tuck(); L.final(); L.keep_kind('shirt'); W = base_w(L, W); uvf = lambda p, nm: ART.uv(nm, p); TU = np.stack([ART.uv(names[L.TP[k]], L.TU[k]) for k in range(len(L.T))])
print('low', len(L.V), len(L.T), round(time.time() - t0, 1))
# ---- textures
R = 2048; px = ART.SZ / R; LN = float(hi.uvn[hi.I['C']][..., 0].max()); art = np.frombuffer(ART.paint(R, LN, edge=hi.uvn[hi.I['C'][:, -1]], fold=hi.uvn[hi.I['C'][:, int(d['fold'])]]).makeImageSnapshot().tobytes(), 'u1').reshape(R, R, 4)[..., [2, 1, 0]].astype('f4') / 255
hq = hi.qn; ht = np.concatenate([hq[:, [0, 1, 2]], hq[:, [0, 2, 3]]]); hp = np.r_[hi.qpiece, hi.qpiece]; Tw = hi.vid[ht]; HN = vert_normals(hi.x, Tw); hUV = np.stack([ART.uv(names[hp[k]], hi.uvn[ht[k]]) for k in range(len(ht))])
stp = np.load('tmp/pose_straps.npz'); occ = [(hi.x, Tw), (te.x, hi_tris(te)), (body, B.tri), (stp['V'], stp['T'])]; a = ao(hi.x, HN, occ); a = hi_smooth(hi, a, 2); G = graph(hi.n, hi.vid[hi.qn]); lap = ((G @ hi.x - hi.x) * HN).sum(1); cur = hi_smooth(hi, lap, 2); print('ao', a.min().round(2), a.mean().round(2), 'curv', np.percentile(cur, [2, 98]).round(5), round(time.time() - t0, 1))
IM, cov, _ = raster(hUV, np.stack([a[Tw], cur[Tw]], -1), R); IM, cv2 = dilate(IM, cov, 14); AO, CU = gaussian_filter(IM[..., 0], 1.2), gaussian_filter(IM[..., 1], 1.0)
o = L.TK == 0; nm, ok = bake_normal(hi.x[Tw], HN[Tw], hUV, L.V[L.T[o]], L.TN[o], TU[o], R); nm, _ = dilate(nm, ok, 12); nm[~cv2] = [0, 0, 1]
# underarm: a slim plain black crescent with a light piping along the lower armhole. the cloth is pulled long there when an arm is raised, a print would look smeared
gx = (np.arange(R) + .5) * px; GX, GY = np.meshgrid(gx, ART.SZ - gx); fld = np.full((R, R), 9.); k0 = ns * r
def crescent(nm_, line, r0, r1, L_):
    q = ART.uv(nm_, line) * ART.SZ; s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); t_ = np.linspace(0, L_, 60); c_ = np.stack([np.interp(t_, s_, q[:, i]) for i in (0, 1)], 1); rr = r1 + (r0 - r1) * (1 - (t_ / L_) ** 1.6); x0, y0 = c_.min(0) - .08; x1, y1 = c_.max(0) + .08; lo_, hi_ = dict(B=(.319, .931), Fl=(.931, 1.241), Fr=(.009, .319), Sl=(.004, .460), Sr=(.466, .922))[nm_ if nm_[0] != 'B' else 'B']; m_ = (GX > max(x0, lo_)) & (GX < min(x1, hi_)) & (GY > y0) & (GY < y1); X_ = np.stack([GX[m_], GY[m_]], 1); v = np.full(len(X_), 9.)
    for c1, r_ in zip(c_, rr): v = np.minimum(v, np.hypot(*(X_ - c1).T) - r_)
    fld[m_] = np.minimum(fld[m_], v)
for n in ('Fl', 'Fr', 'Bl', 'Br'): crescent(n, hi.uvn[hi.I[n][-1, k0:]], .030, .006, .115)
for n in ('Sl', 'Sr'):
    for l_ in (hi.uvn[hi.I[n][:, -1]], hi.uvn[hi.I[n][::-1, -1]]): crescent(n, l_, .030, .006, .120)
dg = -fld; mix = lambda k_, c_: art * (1 - k_[..., None]) + np.array(c_) / 255. * k_[..., None]; aa = lambda lo, hi_: np.clip((dg - lo) / px + .5, 0, 1) * np.clip((hi_ - dg) / px + .5, 0, 1)       # inset with a light piping and a rope-gold edge
art = mix(aa(-.0045, 9.), [0x26, 0x21, 0x16]); art = mix(aa(-.0036, -.0006), [0xC3, 0x9F, 0x45]); art = mix(aa(-.0030, -.0021), [0xEB, 0xD8, 0x93]); art = mix(aa(.0004, 9.), [0x15, 0x18, 0x1F]); fl = np.clip(dg / .012, 0, 1)[..., None]; nm = nrm(nm * (1 - fl) + np.array([0, 0, 1.]) * fl)
u = hi.uvn; I = hi.I; k = ns * r; seams, stitch, hems = [], [], []
def ln(nm, ids): return (nm, u[ids])
SE = [ln(n, I[n][:, -1]) for n in ('Fl', 'Fr', 'Bl', 'Br')] + [ln(n, I[n][-1, k:]) for n in ('Fl', 'Fr', 'Bl', 'Br')] + [ln(n, I[n][-1, :k + 1]) for n in ('Fl', 'Fr', 'Bl', 'Br')] + [ln(n, I[n][:, -1]) for n in ('Sl', 'Sr')] + [ln(n, I[n][j]) for n in ('Sl', 'Sr') for j in (0, -1)] + [ln('C', I['C'][:, 0])] + [ln(n, I[n][0, (nv - (kf if n[0] == 'F' else kb)) * r:]) for n in ('Fl', 'Fr', 'Bl', 'Br')]
HE = [ln(n, I[n][:, 0]) for n in ('Fl', 'Fr', 'Bl', 'Br', 'Sl', 'Sr')]; FE = [ln(n, I[n][0, :(nv - kf) * r + 1]) for n in ('Fl', 'Fr')]; CE = [ln('C', I['C'][:, -1]), ln('C', I['C'][0]), ln('C', I['C'][-1])]
dist = lambda ls: linedist(R, px, [ART.uv(n, p) for n, p in ls], lambda p: p); dS, dH, dF, dC = dist(SE), dist(HE), dist(FE), dist(CE); rg = np.random.default_rng(4); ns1 = lambda s: (lambda z: z / z.std())(gaussian_filter(rg.standard_normal((R, R)), s / px)); g1 = lambda x, c, w: np.exp(-((x - c) / w) ** 2)
puck = ns1(.0032); h = -.0007 * g1(dS, 0, .0013) + .00028 * puck * np.exp(-dS / .007); h += .00020 * puck * (g1(dH, .021, .006) + .7 * g1(dF, .027, .005) + .7 * g1(dC, .006, .004)); h -= .0005 * g1(dH, .021, .0010) + .0005 * g1(dF, .027, .0010) + .0005 * g1(dC, .0055, .0009) + .0004 * g1(dS, .0035, .0009); h += .0006 * (sstep(.0235, .021, dH) + sstep(.0285, .027, dF)) + .00005 * ns1(.0030) + .00030 * ns1(.014)
nm = add_height(nm, gaussian_filter(h, .8) * (1 - fl[..., 0]), px); line = np.clip(.55 * g1(dS, 0, .0012) + .28 * (g1(dH, .021, .0011) + g1(dF, .027, .0011) + g1(dC, .0055, .001)) + .25 * g1(dS, .0035, .0009), 0, .7)
shade = (1 - .36 * (1 - np.exp(-1.65 * (1 - np.clip(AO * 1.06, 0, 1))))) * (1 + np.clip(-CU * 260, -.16, .10)) * (1 - line); col_ = art * shade[..., None]; g_ = col_.mean(-1, keepdims=True); col_ = g_ + (col_ - g_) * .94      # printed viscose: a little softer than pure ink
# buttons in the free corner of the sheet (mother of pearl)
bx, by, br = .90, .90, .040; yy, xx = np.meshgrid((np.arange(R) + .5) / R, (np.arange(R) + .5) / R, indexing='ij'); q = np.hypot(xx - bx, (1 - yy) - by) / br; m = q < 1.35; bc = np.array([.86, .82, .74]) * (1 - .22 * g1(q, .78, .07) + .05 * np.sin(xx * 160 + yy * 90))[..., None]
for sx in (-1, 1):
    for sy in (-1, 1): hole = np.hypot(xx - bx - sx * br * .24, (1 - yy) - by - sy * br * .24) / br; bc = bc * (1 - .80 * sstep(.15, .10, hole))[..., None]
col_[m] = bc[m]; nm[m] = [0, 0, 1]; os.makedirs('tex', exist_ok=True); save_img(col_, 'tex/shirt_c.png'); save_normal(nm, 'tex/shirt_n.png', 1024); print('textures', round(time.time() - t0, 1))
# ---- buttons along the edge of the right front
V, T, TT, TN = L.V, L.T, TU, L.TN; bv = bvh_of(L.V[:nb0], quads_to_tris(L.Q[(L.kind == 0) & (L.pc == names.index('Fr'))])); fr = hi.I['Fr']; Vb, Tb, Ub, Nb, Wb = [], [], [], [], []; K = 10; nb_ = len(V)
for zc in np.linspace(.985, 1.425, 6):
    j = int(np.argmin(np.abs(u[fr[0, :(nv - kf) * r + 1], 1] - zc))); e = hi.x[hi.vid[fr[0, j]]]; i_ = hi.x[hi.vid[fr[2, j]]]; inn = nrm(i_ - e); p = e + inn * .013; loc, nn, f, _ = bv.find_nearest(tuple(p)); loc = np.array(loc); nn = np.array(nn); nn = nn if nn @ HN[hi.vid[fr[0, j]]] > 0 else -nn; X = nrm(inn - (inn @ nn) * nn); Y = np.cross(nn, X); a_ = np.arange(K) / K * 2 * np.pi; cs = np.cos(a_)[:, None] * X + np.sin(a_)[:, None] * Y; o0 = nb_ + len(Vb) * (2 * K + 1); Vb.append(np.concatenate([loc + cs * .0055 - nn * .001, loc + cs * .0052 + nn * .0024, [loc + nn * .0021]])); cu = np.stack([bx + br * np.cos(a_), by + br * np.sin(a_)], 1); w = closest(bv, quads_to_tris(L.Q[(L.kind == 0) & (L.pc == names.index('Fr'))]), L.V, loc[None], W)[0]; Wb.append(np.repeat(w, 2 * K + 1, 0))
    for q_ in range(K):
        s_ = (q_ + 1) % K; Tb += [[o0 + q_, o0 + s_, o0 + K + s_], [o0 + q_, o0 + K + s_, o0 + K + q_], [o0 + K + q_, o0 + K + s_, o0 + 2 * K]]; Ub += [[cu[q_], cu[s_], cu[s_]], [cu[q_], cu[s_], cu[q_]], [cu[q_], cu[s_], [bx, by]]]; Nb += [[cs[q_], cs[s_], nrm(cs[s_] + nn * .5)], [cs[q_], nrm(cs[s_] + nn * .5), nrm(cs[q_] + nn * .5)], [nn, nn, nn]]
V = np.concatenate([V] + Vb); W = np.concatenate([W] + Wb); T = np.concatenate([T, np.array(Tb)]); TT = np.concatenate([TT, np.array(Ub)]); TN = np.concatenate([TN, np.array(Nb)]); W = limit4(W); RV, RN = unpose(C, V, W, TN, T); save_fin('shirt', RV, T, TT, RN, W); np.savez_compressed('tmp/pose_shirt.npz', V=V, T=T, W=W, TU=TT, TN=TN, nb0=nb0, outer=len(L.T), nv=len(L.V), kind=L.TK, piece=L.TP, names=np.array(names), **L.links())
VV = V[T].reshape(-1, 3); write_gltf('tmp/shirt.gltf', [dict(name='shirt', V=VV, T=np.arange(len(VV)).reshape(-1, 3), N=TN.reshape(-1, 3), UV=TT.reshape(-1, 2), tex='tex/shirt_c.png', ntex='tex/shirt_n.png', rough=.82, double=True)]); print('done', round(time.time() - t0, 1))
