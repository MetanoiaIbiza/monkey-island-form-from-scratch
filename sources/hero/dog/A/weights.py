"""step 5: skin weights from distances measured THROUGH the body (voxel geodesics), soft at the joints -> cache/weights.npz"""
import time; from surf import *; from remesh import edges; from scipy.sparse import coo_matrix, diags; from scipy.sparse.csgraph import dijkstra; from scipy.sparse.linalg import spsolve; from scipy.spatial import cKDTree
t0 = time.time(); z = np.load(A + '/cache/mesh.npz'); V, T, L, N = z['V'], z['T'], z['L'], z['N']; J = np.load(A + '/cache/joints.npz'); NM = [str(n) for n in J['names']]; HD = dict(zip(NM, J['head'])); TL = dict(zip(NM, J['tail'])); B = load('body')
# bone axis (as a poly line inside the body) and the radius of the body part that belongs to it
SEG = dict(hips=([(0, .27, .47), (0, .16, .475)], .098), spine=([(0, .07, .47), (0, -.03, .465)], .112), chest=([(0, -.11, .46), (0, -.225, .455)], .118), neck=([(0, -.255, .535), (0, -.345, .612)], .074), head=([(0, -.385, .650), (0, -.47, .665), (0, -.57, .645)], .070), tail1=([(0, .335, .497), (0, .425, .479)], .030), tail2=([(0, .43, .478), (0, .52, .444)], .022), tail3=([(0, .53, .44), (0, .60, .385)], .018))
for s, k in ((1, 'L'), (-1, 'R')):
    q = lambda *p: [(s * a, b, c) for a, b, c in p]
    SEG[f'scap.{k}'] = (q((.068, -.150, .515), (.080, -.215, .395)), .030); SEG[f'humer.{k}'] = (q((.081, -.218, .375), (.079, -.196, .280)), .036); SEG[f'fore.{k}'] = (q((.078, -.192, .255), (.074, -.205, .095)), .027); SEG[f'pastern.{k}'] = (q((.074, -.206, .080), (.074, -.224, .042)), .021); SEG[f'fpaw.{k}'] = (q((.074, -.232, .030), (.074, -.285, .016)), .020)
    SEG[f'thigh.{k}'] = (q((.080, .240, .445), (.086, .190, .312)), .050); SEG[f'shin.{k}'] = (q((.086, .192, .288), (.081, .280, .158)), .032); SEG[f'meta.{k}'] = (q((.080, .288, .138), (.078, .269, .050)), .020); SEG[f'hpaw.{k}'] = (q((.078, .258, .028), (.078, .205, .016)), .021)
# a second axis for bones that own two separate parts: the breast bone between the front legs belongs to the chest, not to the upper arms
QX, QR, QS = [float(q) for q in os.environ.get('BREAST', '0,.042,.012').split(',')]; SEG2 = dict(chest=([(QX, -.285, .430), (QX, -.232, .372), (QX * .6, -.110, .325), (0, -.040, .325), (-QX * .6, -.110, .325), (-QX, -.232, .372), (-QX, -.285, .430)], QR))
sub = 2; f = B.f[::sub, ::sub, ::sub]; h = B.h * sub; sh = f.shape; inside = f < .0025; idx = np.full(sh, -1); idx[inside] = np.arange(inside.sum()); ijk = np.argwhere(inside); X = B.lo + ijk * h; n = len(X); I, K, W = [], [], []
for d in [(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) if (a, b, c) > (0, 0, 0)]:
    q = ijk + d; ok = ((q >= 0) & (q < sh)).all(1); j = np.full(n, -1); j[ok] = idx[tuple(q[ok].T)]; k = j >= 0; I.append(np.flatnonzero(k)); K.append(j[k]); W.append(np.full(k.sum(), h * math.sqrt(sum(x * x for x in d))))
G = coo_matrix((np.concatenate(W), (np.concatenate(I), np.concatenate(K))), (n, n)).tocsr(); kt = cKDTree(X); dv, iv = kt.query(V, 4); wv = 1 / (dv + .3 * h); wv /= wv.sum(1, keepdims=True); names = [k for k in NM if not k.startswith('ear')]; DD = np.zeros((len(V), len(names)), np.float32)
def far(pts): pts = np.array(pts, float); q = np.concatenate([np.linspace(pts[i], pts[i + 1], 14) for i in range(len(pts) - 1)]); seed = np.unique(kt.query(q)[1]); d = dijkstra(G, False, seed, min_only=True, limit=.62); d = np.where(np.isfinite(d), d, 1.); return (d[iv] * wv).sum(1)
E_ = np.zeros_like(DD)
for c, b in enumerate(names):
    DD[:, c] = far(SEG[b][0]); E_[:, c] = DD[:, c] - SEG[b][1]
    if b in SEG2: d = far(SEG2[b][0]); e = d - SEG2[b][1]; k = e < E_[:, c]; DD[k, c] = d[k]; E_[k, c] = e[k]
print('voxels', n, 'geodesics', round(time.time() - t0, 1), 's')
m = E_.min(1, keepdims=True); rad = np.take_along_axis(DD, E_.argmin(1)[:, None], 1); tau = .22 * rad + .0025; w = np.exp(-(E_ - m) / tau); w /= w.sum(1, keepdims=True)
# ears: along the leather from the root to the tip
Gd, _ = ear_grid(40, 60); W2 = np.zeros((len(V), len(NM)))
for c, b in enumerate(names): W2[:, NM.index(b)] = w[:, c]
for s, k in ((1, 'L'), (-1, 'R')):
    g = np.stack(H(Gd[..., 0] * s, Gd[..., 1], Gd[..., 2]), -1); d, j = cKDTree(g.reshape(-1, 3)).query(V); t = (j % 60) / 59; e = sstep(.10, .42, t) * sstep(.0135, .0060, d) * (V[:, 0] * s > .03); i = NM.index(f'ear.{k}'); W2 *= (1 - e)[:, None]; W2[:, i] += e
# diffusion on the surface: stronger on the trunk, weak at paws and head
E, fe, cnt = edges(T); el = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1); nv = len(V); a = 1 / el ** 1.0; A_ = coo_matrix((np.r_[a, a], (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), (nv, nv)).tocsr(); dg = np.asarray(A_.sum(1)).ravel(); Lp = diags(dg) - A_; vol = np.bincount(E.ravel(), np.r_[el, el], nv) / 6
zz, yy = V[:, 2], V[:, 1]; sig = np.where(zz > .30, .020, .0085); sig = np.where((zz > .24) & (yy < .02) & (np.abs(V[:, 0]) < .13), sig + (QS - sig) * sstep(.42, .36, zz), sig); sig = np.where((yy < -.40) & (zz > .5), .006, sig); sig = np.where(zz < .06, .004, sig); M = diags(vol / np.maximum(sig, 1e-4) ** 2 * .5)
W2 = np.asarray(spsolve((M + Lp).tocsc(), M @ W2)); W2 = np.clip(W2, 0, None)
# trunk: the bend between chest, loin and hips is spread over a long stretch of the belly (its skin is far from the spine and would be squeezed into a fold when the dog lowers the chest), shorter on the back
if 'notrunk' not in sys.argv:
    ic, isp, ih = [NM.index(q) for q in ('chest', 'spine', 'hips')]; S_ = W2[:, ic] + W2[:, isp] + W2[:, ih]; dp = sstep(.50, .32, zz); ramp = lambda y, c, hw: (lambda t: np.where(t < .2, t * t / .32, np.where(t > .8, 1 - (1 - t) ** 2 / .32, (t - .1) / .8)))(np.clip((y - c + hw) / (2 * hw), 0, 1))
    uc = 1 - np.clip(ramp(yy, -.095 + .020 * dp, .075 + .125 * dp), 0, 1); uh = np.clip(ramp(yy, .085 + .035 * dp, .075 + .045 * dp), 0, 1) * (1 - uc); us = 1 - uc - uh; W2[:, ic], W2[:, isp], W2[:, ih] = S_ * uc, S_ * us, S_ * uh
# head: the face is rigid; the change to the neck is short on the skull (3 cm) and long under the jaw (10 cm), so that the throat follows without a step
i_h, i_e = NM.index('head'), [NM.index('ear.L'), NM.index('ear.R')]; ha = sstep(-.398, -.430 - .075 * sstep(.605, .560, zz), yy) * sstep(.50, .53, zz)
def stiff(W, a): W = W / W.sum(1, keepdims=True); R = np.zeros_like(W); R[:, i_e] = W[:, i_e]; R[:, i_h] = 1 - R[:, i_e].sum(1); return W * (1 - a)[:, None] + R * a[:, None]
W2 = stiff(W2, ha)
# the skin of the breast between the front legs follows the trunk only: when the dog sits it runs smoothly from the breast bone to the brisket, the crease lies in the armpit
import shape as SH_; Fl = SH_.Field((-.15, -.36, .20), (.15, .02, .62), .004); [SH_.fore(Fl, q) for q in (1, -1)]; dl = np.where((zz > .21) & (yy < .01) & (yy > -.355), SH_.sample(Fl, V), 0.)
Q0, Q1, Q2, Q3 = [float(q) for q in os.environ.get('QUIET', '.8,.5,0,.040').split(',')]; bm = sstep(.002, Q3, dl) * sstep(.090, .050, np.abs(V[:, 0])) * sstep(.47, .41, zz) * sstep(-.02, -.07, yy); ia = [k for k, q in enumerate(NM) if q.split('.')[0] in ('scap', 'humer', 'fore', 'pastern', 'fpaw')]
def quiet(W, k): W = W.copy(); W[:, ia] *= (1 - k * bm)[:, None]; return W / W.sum(1, keepdims=True)
W2 = quiet(W2 / W2.sum(1, keepdims=True), Q0); fr_ = np.maximum(ha, Q1 * bm)
# relaxed in all clips
if 'plain' not in sys.argv:
    from relax import relax; Bz = np.load(A + '/cache/bones.npz'); BN_ = [str(q) for q in Bz['names']]; PK = [k for k in Bz.files if k != 'names']; pw = [dict(sit=5., idle=2., pet=3., sniff=.7, walk=1., run=.5)[k.split('_')[0]] for k in PK]
    sg = np.where(zz > .30, .022, .010 + .012 * sstep(.22, .30, zz)); sg = np.where(zz < .16, .004 + .006 * sstep(.06, .16, zz), sg); sg = sg * (1 - ha) + .005 * ha; sg = np.where(yy > .36, .009, sg); W2 = relax(V, T, W2 / W2.sum(1, keepdims=True), [Bz[k][[BN_.index(q) for q in NM]] for k in PK], sg, 1 - .98 * fr_, pw, int(os.environ.get('ROUNDS', '1')))
W2 = quiet(stiff(W2, sstep(.75, 1., ha)), Q2)
# the pull of the front legs ends smoothly beside the breast bone: nothing in the middle, unchanged on the leg, between them the smoothest possible curve (thin plate on the surface)
ax = np.abs(V[:, 0]); X0, X1, X2 = [float(q) for q in os.environ.get('MID', '.030,.070,.002').split(',')]
def plate(W2, free, zero, stiffness=.05, len_=.012):
    """new shares of the front leg bones on the free vertices: as smooth as possible between the vertices that keep their values and those that get zero"""
    w_ = np.where(free, 1e-6, 1e4) * vol; t_ = W2[:, ia] * (1 - zero)[:, None]; n_ = np.asarray(spsolve(((Lp @ diags(1 / vol) @ Lp) * .012 ** 2 + Lp * stiffness + diags(w_ / len_ ** 2)).tocsc(), (w_ / len_ ** 2)[:, None] * t_)); n_ = np.clip(n_, 0, 1); o_ = np.setdiff1d(np.arange(len(NM)), ia); ch = NM.index('chest'); rest = W2[:, o_].copy(); rs = rest.sum(1, keepdims=True); rest = np.where(rs > 1e-3, rest / np.maximum(rs, 1e-9), (o_ == ch)[None, :]); k = free | (zero > 0)
    print('  smooth shares of the front legs: free', int(free.sum()), 'zero', int((zero > 0).sum()), 'mean before / after', W2[free][:, ia].sum(1).mean().round(3), n_[free].sum(1).mean().round(3)); W = W2.copy(); W[np.ix_(k, ia)] = n_[k]; W[np.ix_(k, o_)] = rest[k] * (1 - np.minimum(n_[k].sum(1), 1))[:, None]; return W
if X0 > 0: reg = sstep(-.345, -.325, yy) * sstep(.01, -.03, yy) * sstep(.225, .245, zz) * sstep(.49, .455, zz); mid = (ax < X0) & (reg > .02); W2 = plate(W2, ~mid & (ax < X1) & (reg > .02) & (dl > X2), np.where(mid, reg, 0))
# the skin of the flank slides along with the elbow: its pull fades over a hand's breadth behind the upper arm, measured in the side view and not along the groove behind the elbow (otherwise only a thin tube follows when the legs gather in the gallop)
FS, FK = [float(q) for q in os.environ.get('FLANK', '.045,1').split(',')]
if FK > 0:
    win = FK * sstep(-.155, -.120, yy) * sstep(.080, .020, yy) * sstep(.262, .295, zz) * sstep(.52, .43, zz) * sstep(.040, .060, ax)
    for sd in (1, -1):
        src = np.flatnonzero((V[:, 0] * sd > .050) & (N[:, 0] * sd > .10) & (zz > .20) & (yy > -.36) & (yy < .22)); k = np.flatnonzero((win > 0) & (V[:, 0] * sd > 0)); D2 = ((V[k][:, None, 1:] - V[src][None, :, 1:]) ** 2).sum(2); Kr = np.exp(-.5 * D2 / FS ** 2) * vol[src]; Kr /= Kr.sum(1, keepdims=True); W2[k] = W2[k] * (1 - win[k])[:, None] + (Kr @ W2[src]) * win[k][:, None]
W2[W2 < .012] = 0; o = np.argsort(-W2, 1); 
for r_ in range(4, len(NM)): W2[np.arange(nv), o[:, r_]] = 0
W2 /= W2.sum(1, keepdims=True); np.savez(A + os.environ.get('WOUT', '/cache/weights.npz'), W=W2, names=np.array(NM)); print('weights', round(time.time() - t0, 1), 's; share of vertices with 1-4 bones', np.bincount((W2 > 0).sum(1))[1:])
if len(sys.argv) > 1:
    rs = np.random.RandomState(4); pal = rs.rand(len(NM), 3) * .8 + .1; col = W2 @ pal; M_ = [(V, T, N, col)]; montage([render(M_, q, 640, 640) for q in (((1.7, -1.1, .7), (0, 0, .36), 27), ((-1.5, 1.6, .5), (0, 0, .33), 27), ((.6, -.3, -.9), (0, 0, .35), 45), ((.55, -1.1, .80), (0, -.42, .62), 22))], 4, sys.argv[1])
