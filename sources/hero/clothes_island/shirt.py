# open short-sleeve shirt with collar: pattern + drape over the T-shirt
from torso import *
t0 = time.time(); r = int(sys.argv[1]) if len(sys.argv) > 1 else 3; OUT = sys.argv[2] if len(sys.argv) > 2 else 'tmp/shirt_hi.npz'
B = load(); M = sim_pose(B); body = smooth_body(B, lbs(B.co, B.W, M)); sdf = armpit(make_sdf(body, B.tri, LO, HI, HH)).union(trousers_sdf(.0035))
te = np.load('tmp/tee_hi.npz'); tx, tq = te['x'], te['vid'][te['qn']]; tT = np.concatenate([tq[:, [0, 1, 2]], tq[:, [0, 2, 3]]]); st = make_sdf(tx, tT, LO, HI, HH); ax_ = np.abs(st.org[0] + np.arange(st.g.shape[0]) * st.h); k_ = np.clip((ax_ - .135) / .03, 0, 1); st.g = (st.g + (k_ * k_ * (3 - 2 * k_) * .06)[:, None, None]).astype('f4'); gap = gap_field(B, body); col = sdf.offset(.002).union(st); print('sdf', round(time.time() - t0, 1))
# ---- pattern
HEM = .832; HPS = (.090, 1.552); TIP = (.246, 1.480); UA = (.300, 1.248); HS = .286; CFN, CBN = 1.452, 1.522; X0 = 0.
nuf = nub = 13; ns, na = 17, 11; nv = ns + na; kf, kb = 7, 5
hemf = bez((0, HEM - .004), (.12, HEM - .004), (.22, HEM), (HS, HEM + .016), n=40); hemb = bez((0, HEM - .006), (.12, HEM - .006), (.22, HEM), (HS, HEM + .016), n=40)
side = bez((HS, HEM + .016), (.286, 1.05), UA, n=40); arm_f = bez(UA, (.244, 1.254), (.212, 1.365), TIP, n=60); arm_b = bez(UA, (.250, 1.254), (.224, 1.365), TIP, n=60)
neck_f = bez((0, CFN), (.045, CFN + .002), (.082, CFN + .035), HPS, n=50); neck_b = bez((0, CBN), (.05, CBN), (.080, CBN + .004), HPS, n=50)
def half(front):
    neck, cn, k, nu, hem = (neck_f, CFN, kf, nuf, hemf) if front else (neck_b, CBN, kb, nub, hemb)
    L = join(resample(poly((0, hem[0, 1]), (0, cn)), nv - k), resample(neck, k)); R = join(resample(side, ns), resample(arm_f if front else arm_b, na)); return resample(hem, nu), resample(poly(HPS, TIP), nu), L, R
m = Mesh2(); I = {}; A, BF, BB = .262, .215, .185; GAP = .046
for sd in (1, -1):
    for fr in (1, 0):
        bo, to, L, R = [fine(c, r) for c in half(fr)]; P = coons(bo, to, L, R)
        if fr: ph0 = np.arcsin(GAP / A) / (np.pi / 2) * .30; X = dome(ph0 + P[..., 0] * (.30 - ph0) / .30, P[..., 1], 1, .30, A, BF, BB, tip=(.246, 1.50))
        else: X = dome(P[..., 0], P[..., 1], 0, .30, A, BF, BB, tip=(.246, 1.50))
        X[..., 0] *= sd; P = P * [sd, 1.] + ([.02 * sd, 0] if fr else [1.3, 0]); I[sd, fr] = m.add(('F' if fr else 'B') + ('l' if sd > 0 else 'r'), P, X, flip=(sd > 0) ^ (not fr))
kk = (nv - kb) * r + 1; m.seam(I[1, 0][1, :kk], I[1, 0][0, :kk], I[-1, 0][0, :kk], I[-1, 0][1, :kk])
alen = arclen(arm_f)[-1] + arclen(arm_b)[-1]; WU, WH, CAP, SL = .444, .424, .106, SLEEVE; nsl = 7
from scipy.optimize import brentq
def cap(c): return join(bez((-WU / 2, -CAP), (-WU / 2 + .09, -CAP + .012), (-.095, 0 + c), (0, 0), n=60), bez((0, 0), (.095, 0 + c), (WU / 2 - .085, -CAP + .008), (WU / 2, -CAP), n=60))
print('armhole', round(alen, 3), 'cap', [arclen(cap(c))[-1].round(3) for c in (-.05, 0, .05)]); c0 = brentq(lambda c: arclen(cap(c))[-1] - alen * 1.01, -.12, .15); CC = cap(c0)
for sd in (1, -1):
    top = join(resample(CC[:60], na), resample(CC[59:], na)); bo = resample(poly((-WH / 2, -SL), (WH / 2, -SL)), 2 * na); L = resample(poly((-WH / 2, -SL), (-WU / 2, -CAP)), nsl); R = resample(poly((WH / 2, -SL), (WU / 2, -CAP)), nsl); bo, top, L, R = [fine(c, r) for c in (bo, top, L, R)]; P = coons(bo, top, L, R)
    A0, d, f, lat = arm_frame(M, B, sd); b, fr_ = I[sd, 0], I[sd, 1]; k = ns * r; xa = np.concatenate([p['x'].reshape(-1, 3) for p in m.p]); hole = np.concatenate([xa[b[-1, k:]], xa[fr_[-1, k:][::-1]][1:]]); X = sleeve_start(A0, d, f, lat, hole, P.shape[1] - 1, .225, .30, .080)
    P2 = P + [2.4 + (0 if sd > 0 else .55), 1.2]; i = I['S', sd] = m.add('S' + ('l' if sd > 0 else 'r'), P2, X, flip=sd < 0)
    m.seam(i[1], i[0], i[-1], i[-2]); m.seam(i[:na * r + 1, -2], i[:na * r + 1, -1], b[-1, k:], b[-2, k:]); m.seam(i[na * r:, -2], i[na * r:, -1], fr_[-1, k:][::-1], fr_[-2, k:][::-1])
    m.seam(b[-2, :k + 1], b[-1, :k + 1], fr_[-1, :k + 1], fr_[-2, :k + 1])
    m.seam(b[:, -2], b[:, -1], fr_[:, -1], fr_[:, -2])
# ---- collar: stand + fall as one strip along the neck line, start shape already folded
pth = lambda fr, sd: I[sd, fr][0, (nv - (kf if fr else kb)) * r:]
ring = np.concatenate([pth(1, 1), pth(0, 1)[::-1][1:], pth(0, -1)[1:], pth(1, -1)[::-1][1:]]); pn = np.concatenate([p['uv'].reshape(-1, 2) for p in m.p]); xn = np.concatenate([p['x'].reshape(-1, 3) for p in m.p])
pc = np.concatenate([np.full(p['ids'].size, k) for k, p in enumerate(m.p)]); s_ = np.linalg.norm(np.diff(pn[ring], axis=0), axis=1); 
for k in range(len(s_)):                          # segments that cross a seam: measure inside one piece
    if pc[ring[k]] != pc[ring[k + 1]]: s_[k] = s_[k + 1] if k + 1 < len(s_) and pc[ring[k + 1]] == pc[ring[min(k + 2, len(ring) - 1)]] else s_[k - 1]
s_ = np.concatenate([[0], np.cumsum(s_)]); LN = s_[-1]; q = np.abs(s_ / LN * 2 - 1); print('neck line', round(LN, 3)); nc = (2, 4)
hs_ = .031 - .027 * (lambda t: t * t * (3 - 2 * t))(np.clip((q - .60) / .38, 0, 1)); hf_ = .046 + .030 * np.clip((q - .45) / .55, 0, 1) ** 1.5; rows = np.concatenate([np.linspace(0, 1, nc[0] * r + 1), 1 + np.linspace(0, 1, nc[1] * r + 1)[1:]])
U = np.array([0, -.22, .97]); P = np.zeros((len(ring), len(rows), 2)); X = np.zeros((len(ring), len(rows), 3)); xrc = X.copy()
for a in range(len(ring)):
    b0 = xn[ring[a]]; o = np.array([b0[0], b0[1] + .02, 0]); o /= np.linalg.norm(o); fw = np.clip((q[a] - .5) / .5, 0, 1); dn = o * (.80 - .35 * fw) - np.array([0, 0, 1]) * (.60 + .30 * fw); dn /= np.linalg.norm(dn)
    for c, v in enumerate(rows):
        if v <= 1: h = v * hs_[a]; X[a, c] = b0 + U * h; P[a, c] = (s_[a], h)
        else: h = (v - 1) * hf_[a]; X[a, c] = b0 + U * hs_[a] + o * min(h, .008) + dn * max(h - .008, 0) + U * (.004 * np.sin(min(h / .008, 1) * np.pi)); P[a, c] = (s_[a] + np.sign(s_[a] - LN / 2) * fw * .016 * (v - 1), hs_[a] + h)
        xrc[a, c] = b0 + U * (h if v <= 1 else hs_[a] + h) * 1.
iC = I['C'] = m.add('C', P + [0, 2.0], X, flip=False); m.weld(iC[:, 0], ring); m.p[-1].update(bend=1.2e-6, stretch=1e-8, shear=1e-7, far=(0, 0))
m.build(); print('verts', m.n, 'quads', len(m.q))
def scale(name, uv, d):
    if name != 'C': return 1.
    h = np.clip((uv[..., 1] - 2.0 - .028) / .05, 0, 1.5); return np.where(d == 1, 1., .975 + .11 * h) if d == 0 else 1. + .08 * h
# rest lengths of the body: taken in at the sides (the print keeps its place on the cloth)
TAKE = float(os.environ.get('TAKE', .13)); MT = m.uvn.copy()
for (key, ids) in I.items():
    if key in ('C',) or key[0] == 'S': continue
    j = ids.ravel(); x_ = m.uvn[j, 0] - (0 if not key[1] else 0); off_ = 1.3 if not key[1] else .02 * key[0]; z_ = m.uvn[j, 1]; k_ = np.interp(z_, [HEM, .98, 1.10, 1.32, 1.46], [.50, .70, 1., 1., .1]); MT[j, 0] = off_ + (x_ - off_) * (1 - TAKE * k_)
E = m.edges(stretch=2e-8, shear=9e-7, bend=1.2e-5, seam_bend=1.2e-5, scale=scale, metric=MT, far=(2 * r, 1.5e-4))
# the fold line of the collar keeps its crease: no bending resistance across it
fold = nc[0] * r; cr = {(int(a), int(b)) for a, b in zip(m.vid[iC[:, fold - 1]], m.vid[iC[:, fold + 1]])}; keep = np.array([(int(a), int(b)) not in cr for a, b in zip(E[0], E[1])]); E = tuple(e[keep] for e in E)
x0 = m.x0.copy()
for k in range(40): D, n = col(x0); o = np.maximum(.006 - D, 0); x0 += n * np.minimum(o, .02)[:, None]
s = Sim(x0, E, col, thick=.0035); s.xr[m.vid[iC]] = xrc; s.rex = .024; s.pr = .8 * .0245 / r; s.mu = .4
edge = np.unique(np.concatenate([m.vid[I[sd, 1][0, :(nv - kf) * r + 1]] for sd in (1, -1)])); zz = x0[edge, 2]; s.sg[edge] = np.sign(x0[edge, 0]); s.lim[edge] = np.interp(zz, [.85, 1.1, 1.3, 1.46], [.058, .046, .043, .050]); s.lim2[edge] = s.lim[edge] + np.interp(zz, [.85, 1.1, 1.46], [.018, .013, .010])
# body cloth stays on the torso side of the gap below the armhole, sleeve cloth on the arm side
sg_, sv_, sw_ = np.zeros(m.n), np.zeros(m.n, int), np.zeros(m.n)
for key, ids in I.items():
    if key == 'C': continue
    j = ids.reshape(-1); seam = ids[:, -1] if key[0] == 'S' else ids[-1, ns * r:]; d_, k_ = cKDTree(m.uvn[seam]).query(m.uvn[j]); t_ = np.clip(d_ / .045, 0, 1); v_ = m.vid[j]; sg_[v_] = 1 if key[0] == 'S' else -1; sv_[v_] = m.vid[seam[k_]]; sw_[v_] = t_ * t_ * (3 - 2 * t_)
s.separate(gap, sg_, sv_, sw_, .004)
s.run(.35, k0=0, k1=1, damp=.97, grav=1.); print('ramp', s.strain(), round(time.time() - t0, 1)); s.run(1.3, damp=.994); print(s.strain(), round(time.time() - t0, 1)); inC = np.zeros(m.n, bool); inC[m.vid[iC]] = True; inC[m.vid[iC[:, 0]]] = False
for k in range(5): ins, ex = corridor(s.x, .003); s.maxd = np.where((ins > 0) & ~inC, .0040 + ex, 9.); ic, _ = corridor(s.x, .012, .10); s.thick[:] = np.where(inC, .0035 + .0125 * ic * min(1, (k + 1) / 3), .0030); s.run(.28, damp=.985)
s.run(.25, damp=.95); x = s.x; sp = np.linalg.norm(s.v, axis=1); k_ = np.argsort(-sp)[:400:40]; print('fast', (sp > .3).sum(), np.c_[x[k_], sp[k_]].round(2).tolist(), [m.p[int(np.searchsorted([p['ids'].max() for p in m.p], np.where(m.vid == k)[0][0]))]['name'] for k in k_]); print(s.strain(), 'speed', np.abs(s.v).max().round(3), 'min dist', col(x)[0].min().round(4), round(time.time() - t0, 1))
for nm, k in (('hem CF', I[1, 1][0, 0]), ('hem CB', I[1, 0][0, 0]), ('hem side', I[1, 1][-1, 0]), ('CF neck', I[1, 1][0, (nv - kf) * r]), ('CB neck', I[1, 0][0, (nv - kb) * r]), ('HPS', I[1, 1][0, -1]), ('tip', I[1, 1][-1, -1]), ('collar tip', iC[0, -1]), ('sleeve hem top', I['S', 1][na * r, 0])): print(nm, x[m.vid[k]].round(3), end=' | ')
# small loops beside the front armhole: relaxed to one soft fold (finer than the final mesh can show)
wl_ = np.zeros(m.n)
for sd in (1, -1):
    for fr in (1, 0):
        ids = I[sd, fr]; j = ids.reshape(-1); d_ = cKDTree(m.uvn[ids[-1, ns * r - 9:]]).query(m.uvn[j])[0]; v_ = m.vid[j]; z_ = m.uvn[j, 1]; wl_[v_] = np.clip(d_ / .012, 0, 1) * np.clip((.095 - d_) / .035, 0, 1) * np.clip((z_ - 1.12) / .05, 0, 1) * np.clip((1.42 - z_) / .05, 0, 1) * (1. if fr else .6)
st_ = s.comp < 1e-7; EA, EB = s.ei[st_], s.ej[st_]; Al = sparse.csr_matrix((np.ones(2 * len(EA)), (np.r_[EA, EB], np.r_[EB, EA])), shape=(m.n, m.n)); dg = np.maximum(np.asarray(Al.sum(1)).ravel(), 1)[:, None]
for k in range(60):
    x += .6 * wl_[:, None] * ((Al @ x) / dg - x)
    if k % 5 == 4: D_, n_ = col(x); x += (n_ * np.clip(.0035 - D_, 0, .01)[:, None])
# single vertices that still oscillate: average of their neighbours
bad = sp > .25; EI, EJ = s.ei[s.comp < 1e-7], s.ej[s.comp < 1e-7]
for _ in range(25):
    acc = np.zeros_like(x); c_ = np.zeros(len(x)); np.add.at(acc, EI, x[EJ]); np.add.at(acc, EJ, x[EI]); np.add.at(c_, EI, 1); np.add.at(c_, EJ, 1); x[bad] = (acc / np.maximum(c_, 1)[:, None])[bad]
# the right half of the collar gets the shape of the left one (that one lies flat; in the drape one side tends to roll up), then settles
ci = m.vid[iC]; n_ = len(ci); q_ = np.arange(n_) / (n_ - 1) * 2 - 1; w_ = np.clip((q_ - .08) / .30, 0, 1); w_ = (w_ * w_ * (3 - 2 * w_))[:, None, None]; Xc = x[ci]; Xm = Xc[::-1] * [-1, 1, 1]; tc = np.linspace(0, 1, ci.shape[1])[None, :, None]; Xm = Xm + (Xc[:, :1] - Xm[:, :1]) * (1 - tc); x[ci[:, 1:]] = (Xc * (1 - w_) + Xm * w_)[:, 1:]
s.x[:] = x; s.v[:] = 0; s.run(.10, damp=.90); s.run(.10, damp=.85); x = s.x
# low part of the stand at the front: straight between neck seam and fold line
fs = np.clip((.016 - hs_) / .008, 0, 1)[:, None]
for _ in range(6): F_ = x[ci[:, fold]]; G_ = F_.copy(); G_[1:-1] = .5 * F_[1:-1] + .25 * (F_[:-2] + F_[2:]); x[ci[:, fold]] = F_ * (1 - fs) + G_ * fs
for c in range(1, fold): t = c / fold; x[ci[:, c]] = x[ci[:, c]] * (1 - fs) + (x[ci[:, 0]] * (1 - t) + x[ci[:, fold]] * t) * fs
for _ in range(4):
    for c in range(fold + 1, ci.shape[1] - 1): Y = x[ci[:, c]]; Z_ = .25 * (x[ci[:, c - 1]] + x[ci[:, c + 1]]) + .5 * Y; x[ci[:, c]] = Y * (1 - fs) + Z_ * fs
# the sleeves are gathered in the crook of the elbow: there the forearm pushes the hem up as soon as the arm is bent
for sd in (1, -1):
    A0, d, f, lat = arm_frame(M, B, sd); v_ = np.unique(m.vid[I['S', sd]]); q_ = x[v_] - A0; a_ = q_ @ d; rr = q_ - a_[:, None] * d; t_ = np.clip((a_ - .115) / .115, 0, 1); x[v_] -= d * (CROOK * crook(np.arctan2(rr @ f, rr @ lat)) * t_ * t_ * (3 - 2 * t_))[:, None]
    for k in range(8): D_, n_ = col(x[v_]); x[v_] += n_ * np.clip(.0035 - D_, 0, .01)[:, None]
print(); save_hi(OUT, m, x, r, na=na, ns=ns, kf=kf, kb=kb, nc=nc, fold=fold); sx, sk = skin_parts(B, M)
write_gltf(OUT.replace('.npz', '.gltf'), [hi_part(m, x, 'shirt', (.55, .42, .16), double=True), hi_part(type('m', (), dict(vid=te['vid'], qn=te['qn'], uvn=te['uvn'])), tx, 'tee', (.17, .29, .42)), dict(name='skin', V=sx, T=sk, color=(.75, .5, .38), rough=.6)])
