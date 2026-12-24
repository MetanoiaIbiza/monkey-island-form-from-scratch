"""step 2: low-poly meshes (coat, claws, nose) from the cached grids, region labels, seam edges -> cache/mesh.npz"""
import time; from surf import *; from remesh import *; from scipy.spatial import cKDTree; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import dijkstra
t0 = time.time(); SF = Surf(); K = float(os.environ.get('DENS', '.992'))
NECK_C = np.array([0, -.302, .598]); NECK_T = np.array([0, -.828, .561])                                   # plane of the collar (and of the seam below it)

def dense(P, n=200): return catmull(P, n)[0]
CR, JD = mouth(); lipL = SF.proj(catmull(CR[::4], 420)[0], 8)                                                # line of the mouth on the finished surface
G, _r = ear_grid(40, 60); EG = [np.stack(H(G[..., 0] * s, G[..., 1], G[..., 2]), -1) for s in S2]; ENT = [np.cross(np.gradient(g, axis=0), np.gradient(g, axis=1)) for g in EG]; ENT = [n / (np.linalg.norm(n, axis=-1, keepdims=True) + 1e-12) for n in ENT]
for i, s in enumerate(S2):                                                                                  # sheet normal points to the hairy outside
    if (ENT[i][:, 45, 0] * s).mean() < 0: ENT[i] = -ENT[i]
edge = np.concatenate([np.concatenate([g[0, 14:], g[-1, 14:], g[:, -1]]) for g in EG]); kl = cKDTree(lipL); ke = cKDTree(edge); kg = [cKDTree(g.reshape(-1, 3)) for g in EG]; kt = cKDTree(np.array([g[g.shape[0] // 2, -1] for g in EG]))
RIM = []                                                                                                    # outermost line of the ear leather, for a clean outline
for i in (0, 1):
    g = EG[i]; r = _r * HS; o = lambda a, b: (a - b) / (np.linalg.norm(a - b, axis=-1, keepdims=True) + 1e-12); f_ = g[0, 19:-1] + o(g[0, 19:-1], g[3, 19:-1]) * r[0, 19:-1, None]; b_ = g[-1, 19:-1] + o(g[-1, 19:-1], g[-4, 19:-1]) * r[-1, 19:-1, None]; t_ = g[2:-2, -1] + o(g[2:-2, -1], g[2:-2, -4]) * r[2:-2, -1, None]; c_ = np.concatenate([f_, t_, b_[::-1]]); q_ = catmull([tuple(q) for q in c_[::3]], 700)[0]; q_ = q_[np.abs(SF.d(q_)) < .0024]; q_ = SF.proj(q_, 4); l_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q_, axis=0), axis=1))]); n_ = int(l_[-1] / .0037); RIM.append(np.stack([np.interp(np.linspace(0, l_[-1], 2 * n_), l_, q_[:, a_]) for a_ in range(3)], 1))      # two targets per edge length
RIM = np.concatenate(RIM); kr = cKDTree(RIM); TV = np.concatenate(toe_valleys()); kv_ = cKDTree(TV)
def onrim(P, tol=.0026):
    d, j = kr.query(P, distance_upper_bound=.05); w = np.flatnonzero(d < tol); w = w[np.argsort(d[w])]; w = w[np.unique(j[w] // 2, return_index=True)[1]]; P = P.copy(); P[w] = RIM[j[w]]; return P
def onlip(P, tol=.0016): d, j = kl.query(P); k = d < tol; P = P.copy(); P[k] = lipL[j[k]]; return P
def ontoe(P, tol=.0019):
    d, j = kv_.query(P, distance_upper_bound=.05); w = np.flatnonzero(d < tol); w = w[np.argsort(d[w])]; w = w[np.unique(j[w] // 2, return_index=True)[1]]; P = P.copy(); P[w] = TV[j[w]]; return P         # never two vertices on one place
def snap(P): return ontoe(onlip(onrim(P)))
def ear_t(P):
    """for each point: distance to the ear leather, side index, position root 0 ... tip 1, sign (outside +)"""
    best = np.full(len(P), 9.); T = np.zeros(len(P)); sg = np.zeros(len(P)); sd = np.zeros(len(P), int)
    for i in (0, 1):
        d, j = kg[i].query(P); k = d < best; v = ((P - EG[i].reshape(-1, 3)[j]) * ENT[i].reshape(-1, 3)[j]).sum(1); best[k] = d[k]; T[k] = ((j % G.shape[1]) / (G.shape[1] - 1))[k]; sg[k] = v[k]; sd[k] = i
    return best, sd, T, sg
def size(P):
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; s = np.full(len(P), .0190)
    head = sstep(-.300, -.400, y) * (z > .5); s = s * (1 - head) + .0088 * head; s = np.where(y < -.45, np.minimum(s, .0074), s)
    leg = sstep(.31, .25, z); s = s * (1 - leg) + .0125 * leg; s = np.minimum(s, np.where(z < .33, .0125 + np.maximum(0, z - .30) * .3, 1))
    paw = sstep(.075, .050, z); s = s * (1 - paw) + .0078 * paw; dl = np.minimum(kv_.query(P, distance_upper_bound=.06)[0], .06); s = np.where(z < .07, np.minimum(s, .0042 + .42 * np.maximum(0, dl - .0065)), s); s = np.where(z < .0045, np.maximum(s, .0068), s)
    s = np.where(y > .33, np.minimum(s, .0125), s); s = np.where(y > .55, np.minimum(s, .0095), s)
    s = np.minimum(s, .0036 + .42 * kl.query(P)[0]); s = np.minimum(s, .0037 + .45 * ke.query(P)[0]); s = np.minimum(s, .0027 + .14 * kt.query(P)[0]); s = np.minimum(s, .0140 + .30 * np.linalg.norm((P - [0, -.270, .355]) * [.55, 1, .8], axis=1).clip(.05) - .015); de = np.minimum(kg[0].query(P)[0], kg[1].query(P)[0]); s = np.minimum(s, .0082 + .4 * np.maximum(0, de - .004))
    for q in S2:
        a, b, r = eye_angles(P, q); k = r < .06
        if k.any(): rim = np.abs(np.radians(almond_sd(a[k], b[k])) * r[k]); s[k] = np.minimum(s[k], .0023 + .28 * np.maximum(0, np.hypot(rim, np.maximum(0, r[k] - .017)) - .002))
    return s / K
F0 = Field.__new__(Field); g = grid_all(.0025)                                                             # start mesh at 2.5 mm from both grids
X, Y, Z = np.meshgrid(g.ax(0), g.ax(1), g.ax(2), indexing='ij'); q = np.stack([X, Y, Z], -1).reshape(-1, 3); near = SF.B.f.reshape(-1) < .02; val = SF.B.f.reshape(-1).copy(); k = near & (((q[:, 1] < -.315) & (q[:, 2] > .52)) | (q[:, 2] < .072)); val[k] = SF.d(q[k]); g.f = val.reshape(g.f.shape); v, f = march(g)
print('start', len(v), round(time.time() - t0, 1), flush=True)
from scipy.sparse.csgraph import connected_components
E, fe, c = edges(f); n, lab = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (len(v), len(v))), False); big = np.bincount(lab).argmax(); f = f[lab[f[:, 0]] == big]; v, f = compact(v, f)
ck = A + '/cache/rm.npz'
if 'reuse' in sys.argv and os.path.exists(ck): z = np.load(ck); V, T = z['V'], z['T']
else: V, T = remesh(v, f, size, lambda P: snap(SF.proj(P, 2)), iters=16); np.savez(ck, V=V, T=T)
print('coat', len(V), len(T), 'quality', quality(V, T).min().round(3), quality(V, T).mean().round(3), round(time.time() - t0, 1), flush=True)
V0 = SF.proj(V, 4); V = snap(V0)
def tq(V, T): a, b, c = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; return 2 * math.sqrt(3) * np.linalg.norm(np.cross(b - a, c - a), axis=1) / (((b - a) ** 2).sum(1) + ((c - b) ** 2).sum(1) + ((a - c) ** 2).sum(1) + 1e-15)
for _ in range(6):                                                                                          # a snapped vertex that spoils its triangle goes back
    bad = np.unique(T[tq(V, T) < .22].ravel()); bad = bad[(V[bad] != V0[bad]).any(1)]
    if not len(bad): break
    V[bad] = V0[bad]
print('worst triangle', tq(V, T).min().round(3))
# hidden faces behind the eyeballs go away
c = V[T].mean(1); kill = np.zeros(len(T), bool)
for s in S2: a, b, r = eye_angles(c, s); kill |= (r < ER * HS * .93) & (almond_sd(a, b) < 14)
xh, fh, uh = Hinv(c); q = (fh > .20) & (np.abs(xh) < .05) & (c[:, 2] > .55); dn_ = np.full(len(c), 9.); Nf0 = load('nose'); inb = q & ((c > Nf0.lo + .001) & (c < Nf0.hi - .001)).all(1); dn_[inb] = sample(Nf0, c[inb]); kill |= dn_ < -.0045                    # and those under the nose leather
T = T[~kill]; V, T = compact(V, T); E, _, _ = edges(T); n, lab = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), (len(V), len(V))), False); big = np.bincount(lab).argmax(); T = T[lab[T[:, 0]] == big]; V, T = compact(V, T); print('hidden faces removed', kill.sum(), 'loose parts', n - 1)

# ---- region labels per face
P = V[T].mean(1); N = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); N /= np.linalg.norm(N, axis=1, keepdims=True); L = np.zeros(len(T), int)          # 0 trunk
R = dict(trunk=0, head=1, earL_out=2, earL_in=3, earR_out=4, earR_in=5, legFL=6, legFR=7, legHL=8, legHR=9, tail=10, soleFL=11, soleFR=12, soleHL=13, soleHR=14)
L[((P - NECK_C) @ NECK_T > 0) & (P[:, 2] > .45)] = 1
d, sd, tt, sg = ear_t(P); nn = np.zeros(len(P))
for i in (0, 1): dd, j = kg[i].query(P); m = sd == i; nn[m] = (N * ENT[i].reshape(-1, 3)[j]).sum(1)[m]
ear = (d < .0062) & (tt > .20) & (L == 1); L[ear] = 2 + 2 * sd[ear] + (nn[ear] < 0)
zc = {6: .268, 8: .318}
for lab, sgn, front in ((6, 1, 1), (7, -1, 1), (8, 1, 0), (9, -1, 0)): L[(P[:, 0] * sgn > .022) & ((P[:, 1] < 0) == bool(front)) & (P[:, 2] < (zc[6] if front else zc[8] - .10 * (P[:, 1] - .20)))] = lab
L[(P[:, 1] > .352) & (P[:, 2] > .3)] = 10
for a, b in ((6, 11), (7, 12), (8, 13), (9, 14)): L[(L == a) & (P[:, 2] < .0105) & (N[:, 2] < -.45)] = b
print('sole faces before cleaning', [(int((L == b).sum())) for b in (11, 12, 13, 14)], 'lowest z', V[:, 2].min().round(4), 'leg faces with z < .0105', int(((L == 6) & (P[:, 2] < .0105)).sum()), 'normals out', float((N * SF.n(P)).sum(1).mean().round(2)))
def clean(L, T, rounds=6):
    """a face takes the label of its neighbours when it is alone or makes a jag"""
    E, fe, cnt = edges(T); f1 = np.full(len(E), -1); f2 = np.full(len(E), -1); fi = np.repeat(np.arange(len(T)), 3); e = fe.ravel(); f1[e[::-1]] = fi[::-1]; f2[e] = fi; f2[cnt != 2] = -1; ot = np.where(f1[fe] == np.arange(len(T))[:, None], f2[fe], f1[fe])
    for _ in range(rounds):
        o = np.where(ot >= 0, L[ot], -1); same = (o == L[:, None]).sum(1); M = L.copy()
        for j in range(3): k = (same <= 1) & (o[:, j] >= 0) & ((o == o[:, [j]]).sum(1) >= 2); M[k] = o[k, j]
        if (M == L).all(): break
        L = M
    # keep only the biggest connected part of every label
    for l in np.unique(L):
        m = L == l; ij = [(a, b) for a, b in zip(f1, f2) if b >= 0 and m[a] and m[b]]
        if not ij: continue
        ij = np.array(ij); n, comp = connected_components(coo_matrix((np.ones(len(ij)), (ij[:, 0], ij[:, 1])), (len(L), len(L))), False); cc = np.bincount(comp[m]); bad = m & (comp != cc.argmax())
        for q in np.flatnonzero(bad): r = [L[z] for z in ot[q] if z >= 0 and L[z] != l]; L[q] = r[0] if r else L[q]
    return L, f1, f2
for _ in range(3): L, f1, f2 = clean(L, T)
print({k: int((L == v_).sum()) for k, v_ in R.items()})
# ---- seams: borders between regions + cuts that open the tubes
E, fe, cnt = edges(T); seam = np.zeros(len(E), bool); two = f2 >= 0; seam[two] = L[f1[two]] != L[f2[two]]; el = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1); mid = .5 * (V[E[:, 0]] + V[E[:, 1]]); VN = SF.n(V); en = VN[E].mean(1)
def inside(l): m = np.zeros(len(E), bool); m[two] = (L[f1[two]] == l) & (L[f2[two]] == l); return m
def path(l, a, b, cost):
    m = inside(l) | (seam & np.isin(np.where(f1 >= 0, L[f1], -1), [l])) | (seam & two & (np.where(two, L[f2], -1) == l)); w = el[m] * cost(mid[m], en[m]); g = coo_matrix((w, (E[m, 0], E[m, 1])), (len(V), len(V))).tocsr(); dist, pr = dijkstra(g, False, a, return_predecessors=True); b = b[np.argmin(dist[b])]; q = [b]
    while pr[q[-1]] >= 0: q.append(pr[q[-1]])
    return np.array(q)
key = {(int(a), int(b)): i for i, (a, b) in enumerate(E)}
def cut(q):
    for a, b in zip(q[:-1], q[1:]): seam[key[(min(a, b), max(a, b))]] = True
def loop(l1, l2): m = np.zeros(len(E), bool); m[two] = ((L[f1[two]] == l1) & (L[f2[two]] == l2)) | ((L[f1[two]] == l2) & (L[f2[two]] == l1)); return np.unique(E[m].ravel())
low = lambda P, N: 1 + (np.abs(P[:, 0]) / .006) ** 1.0 + 60 * (N[:, 2] > .35)
ring = loop(0, 1); nb_ = ring[np.argmin(V[ring, 2] + 3 * np.abs(V[ring, 0]))]; tl = loop(0, 10); tb = tl[np.argmin(V[tl, 2] + 3 * np.abs(V[tl, 0]))]
belly = path(0, nb_, np.array([tb]), low); cut(belly)
for l, sgn in ((6, 1), (7, -1), (8, 1), (9, -1)):                                                          # leg ring -> belly line, leg ring -> sole along the inside
    r = loop(0, l); inn = lambda P, N, s=sgn: 1 + 5 * (1 + N[:, 0] * s) ** 2; a = r[np.argmin(V[r, 0] * sgn)]; cut(path(0, a, belly, lambda P, N: 1 + 8 * (N[:, 2] > .2))); so = loop(l, l + 5); cut(path(l, a, so, inn))
und = lambda P, N: 1 + 6 * (1 + N[:, 2]) ** 2 + np.abs(P[:, 0]) / .004; tip = np.flatnonzero(np.isin(np.arange(len(V)), T[L == 10])); tip = tip[np.argmax(V[tip, 1])]; cut(path(10, tb, np.array([tip]), und))
bv = np.unique(E[cnt == 1]); bx, bf, bu = Hinv(V[bv]); bv = bv[(bf > .20) & (np.abs(bx) < .03)]; nose_v = bv[np.argmin(V[bv, 2] + 3 * np.abs(V[bv, 0]))]          # lowest point of the hole behind the nose
near = lambda p: int(np.argmin(((V - p) ** 2).sum(1))); lf_ = near(lipL[len(lipL) // 2]); mid_ = lambda P, N: 1 + np.abs(P[:, 0]) / .002; lp_ = lambda P, N: 1 + kl.query(P)[0] / .0003
for a_, b_, c_ in ((lf_, nose_v, mid_), (nb_, lf_, lambda P, N: 1 + (np.abs(P[:, 0]) / .003) + 40 * (N[:, 2] > .3)), (lf_, near(lipL[6]), lp_), (lf_, near(lipL[-7]), lp_)):
    q_ = path(1, a_, np.array([b_]), c_); assert len(q_) > 2, 'seam of the head is broken'; cut(q_)
print('seam edges', seam.sum(), 'length', el[seam].sum().round(2))
# ---- nose leather
Nf = load('nose'); v, f = march(Nf)
def nsize(P): x, ff, u = Hinv(P); d = np.min([np.sqrt((x - s * .0095) ** 2 + (u - .0024) ** 2) for s in S2], 0); return np.minimum(.0040, .0020 + .17 * np.maximum(0, d - .004)) * np.where(ff < .235, 1.6, 1.)
NV, NT = remesh(v, f, nsize, lambda P: project(Nf, P, 2, .0008), iters=12); x, ff, u = Hinv(NV[NT].mean(1)); keep = SF.d(NV[NT].mean(1)) > -.0036; NV, NT = compact(NV, NT[keep]); print('nose', len(NV), len(NT), 'euler', len(NV) - len(edges(NT)[0]) + len(NT))
# ---- claws
CV, CT, CB = [], [], []; n = 0
for p, bone in (('fpaw', 'fpaw'), ('hpaw', 'hpaw')):
    for s in S2:
        for cv, ct in claws(s, p): CV.append(cv); CT.append(ct + n); CB += [f'{bone}.{"L" if s > 0 else "R"}'] * len(cv); n += len(cv)
CV = np.concatenate(CV); CT = np.concatenate(CT); print('claws', len(CV), len(CT))
np.savez(A + '/cache/mesh.npz', V=V, T=T, L=L, E=E, seam=seam, N=VN, NV=NV, NT=NT, NN=normal(Nf, NV, .0008)[0], CV=CV, CT=CT, CB=np.array(CB), RIM=RIM); print('total coat+nose+claws', len(T) + len(NT) + len(CT), round(time.time() - t0, 1), 's')
if len(sys.argv) > 1 and sys.argv[1] != 'reuse':                                                                                       # preview: flat shaded triangles, seams red
    pal = np.array([[.55, .5, .45], [.45, .55, .5], [.6, .4, .3], [.3, .4, .6], [.6, .45, .3], [.3, .45, .6], [.5, .6, .4], [.6, .5, .6], [.4, .5, .6], [.6, .6, .4], [.4, .6, .6], [.3, .3, .3], [.3, .3, .3], [.3, .3, .3], [.3, .3, .3]]); FV = V[T].reshape(-1, 3); FT = np.arange(len(FV)).reshape(-1, 3); fn = np.repeat(N if len(N) == len(T) else np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), 3, 0); fn = fn / np.linalg.norm(fn, axis=1, keepdims=True); col = np.repeat(pal[L], 3, 0)
    se = E[seam]; a, b = V[se[:, 0]], V[se[:, 1]]; na = VN[se].mean(1) * .0006; w = np.cross(b - a, na); w = w / (np.linalg.norm(w, axis=1, keepdims=True) + 1e-12) * .0008; Q = np.stack([a - w + na, a + w + na, b + w + na, b - w + na], 1).reshape(-1, 3); qi = np.arange(len(se))[:, None] * 4; QT = np.concatenate([qi + [0, 1, 2], qi + [0, 2, 3]]); M = [(FV, FT, fn, col), (Q, QT, np.repeat(na / .0006, 4, 0), (.9, .02, .02)), (NV, NT, normal(Nf, NV, .0008)[0], (.05, .05, .05)), (CV, CT, vnormals(CV, CT), (.1, .09, .08))]
    c = H(0, .125, .035); cams = [(H(.42, .80, .10), H(.02, .14, .035), 15), (H(0, .95, .10), c, 17), ((1.55, -1.75, .75), (0, -.05, .36), 27), ((.05, -.9, .25), (.05, -.2, .06), 24), ((-1.5, 1.7, .5), (0, 0, .33), 27), ((.6, -.3, -.9), (0, 0, .35), 45)]
    montage([render(M, q, 640, 640) for q in cams], 3, sys.argv[1]); print(round(time.time() - t0, 1), 's')
