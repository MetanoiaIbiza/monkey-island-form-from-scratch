"""step 6: eyes, eyelids, collar with fittings, bow tie; all fitted to the sculpture -> cache/parts.npz, tex/collar_*.png, tex/bow_*.png"""
import time; from surf import *; from kit import _raster; from remesh import edges, vnormals; from scipy.spatial import cKDTree; from PIL import Image
t0 = time.time(); SF = Surf(); z = np.load(A + '/cache/mesh.npz'); V, T, L, N = z['V'], z['T'], z['L'], z['N']; uv = np.load(A + '/cache/uv.npz')['uv']; Wz = np.load(A + '/cache/weights.npz'); WW, NM = Wz['W'], [str(n) for n in Wz['names']]; kv = cKDTree(V); OUT = {}
nrm = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12); dot = lambda a, b: (a * b).sum(-1)
def tri(nu, nv, closed_u=False, closed_v=False, flip=False):
    F = []
    for i in range(nu if closed_u else nu - 1):
        for j in range(nv if closed_v else nv - 1): a, b, c, d = i * nv + j, ((i + 1) % nu) * nv + j, ((i + 1) % nu) * nv + (j + 1) % nv, i * nv + (j + 1) % nv; F += [(a, b, c), (a, c, d)]
    F = np.array(F); return F[:, ::-1] if flip else F
def skinw(P, k=6): d, i = kv.query(P, k); w = 1 / (d + .002); w /= w.sum(-1, keepdims=True); W = (WW[i] * w[..., None]).sum(1); W[W < .02] = 0; return W / W.sum(1, keepdims=True)
class Part:
    def __init__(s, name, mat): s.name, s.mat = name, mat; s.V, s.T, s.UV, s.N, s.W = [], [], [], [], []; s.n = 0
    def add(s, V_, T_, UV_, N_, W_):
        """UV per vertex; W_ (n x bones) or one row for a rigid piece"""
        V_ = np.asarray(V_, float); W_ = np.asarray(W_, float); W_ = np.tile(W_, (len(V_), 1)) if W_.ndim == 1 else W_; s.V.append(V_); s.T.append(np.asarray(T_) + s.n); s.UV.append(np.asarray(UV_, float)); s.N.append(np.asarray(N_, float)); s.W.append(W_); s.n += len(V_)
    def done(s):
        d = dict(V=np.concatenate(s.V), T=np.concatenate(s.T), UV=np.concatenate(s.UV), N=nrm(np.concatenate(s.N)), W=np.concatenate(s.W)); [OUT.__setitem__(f'{s.name}|{s.mat}|{k}', v) for k, v in d.items()]; print(f'{s.name:10s} {s.mat:12s} triangles', len(d['T'])); return d
BN = NM + ['lid.L', 'lid.R']; nb = len(BN); WW = np.concatenate([WW, np.zeros((len(WW), 2))], 1)
def one(b): w = np.zeros(nb); w[BN.index(b)] = 1; return w

# ================================================================ eyes
p = Part('eyes', 'dog_eye'); RT = np.array([0, 13, 25, 34, 41, 52, 70, 98.])
for s in S2:
    c, M, g = eye(s); gz = nrm(np.array(g, float)); rgt = nrm(np.cross((0, 0, 1.), gz)); up = np.cross(gz, rgt); m = 16; ph = np.arange(m) * 2 * np.pi / m; P, UV, Q = [c + gz * ER * HS * 1.010], [(.25 if s > 0 else .75, .5)], [gz]
    for t in RT[1:]:
        d = gz * math.cos(math.radians(t)) + (rgt * np.cos(ph)[:, None] + up * np.sin(ph)[:, None]) * math.sin(math.radians(t)); r = ER * HS * (1 + .010 * (1 - sstep(8, 46, t))); P += list(c + d * r); Q += list(d); UV += [((.25 if s > 0 else .75) + .25 * t / 100 * math.cos(a), .5 + .5 * t / 100 * math.sin(a)) for a in ph]
    F = [(0, 1 + k, 1 + (k + 1) % m) for k in range(m)]
    for i in range(len(RT) - 2):
        for k in range(m): a, b, e, f = 1 + i * m + k, 1 + i * m + (k + 1) % m, 1 + (i + 1) * m + k, 1 + (i + 1) * m + (k + 1) % m; F += [(a, e, b), (b, e, f)]
    p.add(P, F, UV, Q, one('head'))
p.done()

# ================================================================ eyelids: shells that turn 62 degrees about the x axis through the eyeball
LID = math.radians(62); p = Part('lids', 'dog_coat'); fc = V[T].mean(1); kf = cKDTree(fc); lidC = {}
def bary(P, k=24):
    """uv of the closest place of the coat mesh"""
    _, I = kf.query(P, k); best = np.full(len(P), 9.); U = np.zeros((len(P), 2))
    for j in range(k):
        t = I[:, j]; a, b, c = V[T[t, 0]], V[T[t, 1]], V[T[t, 2]]; n = np.cross(b - a, c - a); A2 = dot(n, n); q = P - n * (dot(P - a, n) / A2)[:, None]; u = dot(np.cross(c - b, q - b), n) / A2; v = dot(np.cross(a - c, q - c), n) / A2; w = np.clip(np.stack([u, v, 1 - u - v], 1), 0, 1); w /= w.sum(1, keepdims=True); q = a * w[:, :1] + b * w[:, 1:2] + c * w[:, 2:]; d = np.linalg.norm(P - q, axis=1); m = d < best; best[m] = d[m]; U[m] = (uv[t] * w[:, :, None]).sum(1)[m]
    return U
for s in S2:
    c, M, g = eye(s); ax = np.array([s, 0, 0.]); fw = np.array([0, -1., 0]); upz = np.array([0, 0, 1.]); aa = np.linspace(-56, 56, 400); uu, ll = almond(aa)
    def psiphi(a, b): d = M @ np.array([math.sin(math.radians(a)) * math.cos(math.radians(b)), math.sin(math.radians(b)), math.cos(math.radians(a)) * math.cos(math.radians(b))]); return math.degrees(math.acos(np.clip(d @ ax, -1, 1))), math.degrees(math.atan2(d @ upz, d @ fw))
    k = uu > ll - .5; U_ = np.array([psiphi(a, b) for a, b in zip(aa[k], uu[k])]); L_ = np.array([psiphi(a, b) for a, b in zip(aa[k], ll[k])]); U_ = U_[np.argsort(U_[:, 0])]; L_ = L_[np.argsort(L_[:, 0])]; p0, p1 = max(U_[0, 0], L_[0, 0]), min(U_[-1, 0], L_[-1, 0]); psi = np.linspace(p0 - 3, p1 + 4, 13); fu = np.interp(psi, U_[:, 0], U_[:, 1]); fl = np.interp(psi, L_[:, 0], L_[:, 1])
    lo = np.maximum(fl - 3.0, fu + .8 - 62); print('lid', s, 'opening angle max', (fu - fl).max().round(1), 'gap that stays open (degrees)', np.maximum(0, lo - fl).max().round(1)); rows = np.array([0, .035, .16, .36, .62, 1.]); P, UVp, Q = [], [], []
    for r_ in rows:
        ph = lo + r_ * 72 + 62.; ph_skin = fu + 3 + r_ * 46; R_ = ER * HS + (.00062 if r_ > 0 else .00030)               # stored open: turned back by 62 degrees
        d = np.cos(np.radians(psi))[:, None] * ax + np.sin(np.radians(psi))[:, None] * (np.cos(np.radians(ph))[:, None] * fw + np.sin(np.radians(ph))[:, None] * upz); P.append(c + d * R_); Q.append(d); ds = np.cos(np.radians(psi))[:, None] * ax + np.sin(np.radians(psi))[:, None] * (np.cos(np.radians(ph_skin))[:, None] * fw + np.sin(np.radians(ph_skin))[:, None] * upz); UVp.append(c + ds * (ER * HS + .0024 + .004 * r_))
    P = np.concatenate(P); Q = np.concatenate(Q); UVp = SF.proj(np.concatenate(UVp), 6); F = tri(len(rows), len(psi)); n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); F = F if dot(n, Q[F[:, 0]]).mean() > 0 else F[:, ::-1]; cu = np.load(A + '/cache/claw_uv.npz')['r']; UVl = np.array([(cu[0] + cu[2] * (.57 + .41 * j / (len(psi) - 1)), cu[1] + cu[3] * ((.54 if s > 0 else 0.) + .45 * r_)) for r_ in rows for j in range(len(psi))]); p.add(P, F, UVl, Q, one('lid.L' if s > 0 else 'lid.R')); lidC['L' if s > 0 else 'R'] = c
p.done(); np.savez(A + '/cache/lids.npz', L=lidC['L'], R=lidC['R'])

# ================================================================ neck: radius of the skin around the collar axis
NT = np.array([0, -.828, .561]); NT /= np.linalg.norm(NT); NC = np.array([0, -.302, .598]) + .020 * NT; NN = np.array([0, .561, .828]); NN /= np.linalg.norm(NN); XX = np.array([1., 0, 0])                          # 0 deg = nape, 90 = his left, 180 = throat, 270 = his right
def ringdir(th): return np.cos(th)[..., None] * NN + np.sin(th)[..., None] * XX
def skin_r(th, s, C0=NC):
    r = np.arange(.03, .150, .001); P = (C0 + NT * s)[None, None] + ringdir(th)[:, None] * r[None, :, None]; d = SF.d(P.reshape(-1, 3)).reshape(len(th), len(r)); i = np.argmax(d > 0, 1); a, b = d[np.arange(len(th)), i - 1], d[np.arange(len(th)), i]; return r[i - 1] + .001 * (-a) / (b - a)
def circ(x, sig, n):                                                                                                   # smoothing around the ring (sig in steps)
    k = np.exp(-.5 * (np.minimum(np.arange(n), n - np.arange(n)) / sig) ** 2); return np.real(np.fft.ifft(np.fft.fft(x, axis=0) * (np.fft.fft(k / k.sum())[:, None] if x.ndim > 1 else np.fft.fft(k / k.sum())), axis=0))
class Band:
    """strap round the neck; at(th, s, h) = point at angle th, s along the neck axis (+ = to the head), h above the leather's inner face"""
    def __init__(b, w, clear, C0=NC, n=180, sl=.75, soft=(3, 4)):                                                             # soft: stiffness of the strap (width of the smoothing in steps of 2 degrees, rounds)
        b.C0 = C0; b.n = n; th = np.arange(n) * 2 * np.pi / n; ss = np.linspace(-w / 2, w / 2, 7); R = np.stack([skin_r(th, s, C0) for s in ss], 1); sm = circ(R, 3, n); b.sl = circ(((sm[:, -1] - sm[:, 0]) / w), 6, n) * sl; r0 = (R - b.sl[:, None] * ss).max(1); lo = r0.copy()
        for _ in range(soft[1]): lo = circ(lo, soft[0], n); lo = np.maximum(lo, r0)
        b.r0 = circ(lo, 2, n) + clear; b.L = None; q = b.at(th, 0, 0); b.L = np.linalg.norm(np.roll(q, -1, 0) - q, axis=1).sum()
    def f(b, x, th): t = (np.asarray(th) / (2 * np.pi) * b.n) % b.n; i = t.astype(int); f = t - i; return x[i % b.n] * (1 - f) + x[(i + 1) % b.n] * f
    def at(b, th, s, h): th = np.asarray(th, float); r = b.f(b.r0, th) + b.f(b.sl, th) * s + h; return b.C0 + NT * np.asarray(s)[..., None] + ringdir(th) * r[..., None]
    def frame(b, th, h=0):
        """origin, along the strap, up (to the head), outwards"""
        e = .01; o = b.at(np.array([th]), np.array([0.]), h)[0]; u = nrm(b.at(np.array([th + e]), np.array([0.]), h)[0] - b.at(np.array([th - e]), np.array([0.]), h)[0]); v = nrm(b.at(np.array([th]), np.array([.004]), h)[0] - b.at(np.array([th]), np.array([-.004]), h)[0]); v = nrm(v - u * (u @ v)); w = np.cross(u, v); w = w if w @ ringdir(np.array([th]))[0] > 0 else -w; return o, u, v, w

def strap(p, B, th, prof, uvf, W=None, closed=True):
    """prof: list of (s, h); uv from uvf(length fraction, profile index)"""
    n = len(th); s = np.array([q[0] for q in prof]); h = np.array([q[1] for q in prof]); G = np.stack([B.at(np.full(len(prof), t), s, h) for t in th]); m = len(prof); k = n if closed else n; idx = np.arange(n + 1) % n if closed else np.arange(n); G2 = G[idx]; F = tri(len(idx), m); P = G2.reshape(-1, 3); d1 = np.gradient(np.concatenate([G[-2:], G, G[:2]]) if closed else G, axis=0); d1 = (d1[2:-2] if closed else d1)[idx]; d2 = np.gradient(G2, axis=1); nn = nrm(np.cross(d1, d2)); out = P - B.C0; sg = np.sign(dot(nn.reshape(-1, 3), out - NT * (out @ NT)[:, None]).mean()); nn *= sg
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); F = F if dot(fn, nn.reshape(-1, 3)[F[:, 0]]).mean() > 0 else F[:, ::-1]; f = np.arange(len(idx)) / max(len(idx) - 1, 1); U = np.array([[uvf(a, j) for j in range(m)] for a in f]).reshape(-1, 2); w = skinw(B.at(th, np.zeros(n), 0 * th))[idx] if W is None else np.tile(W, (len(idx), 1)); p.add(P, F, U, nn.reshape(-1, 3), np.repeat(w, m, 0))
def torus(p, C, a, b, R, r, m=14, k=6, uv0=(.5, .5), W=None, squash=None):
    """ring in the plane a, b (unit vectors) with radii R = (Ra, Rb), wire radius r"""
    c = np.cross(a, b); t = np.arange(m) * 2 * np.pi / m; q = np.arange(k) * 2 * np.pi / k; cen = C + np.cos(t)[:, None] * a * R[0] + np.sin(t)[:, None] * b * R[1]; tn = nrm(-np.sin(t)[:, None] * a * R[0] + np.cos(t)[:, None] * b * R[1]); no = np.cross(tn, c); P = cen[:, None] + (np.cos(q)[None, :, None] * no[:, None] + np.sin(q)[None, :, None] * c * (squash or 1)) * r; Q = np.cos(q)[None, :, None] * no[:, None] + np.sin(q)[None, :, None] * c; P, Q = P.reshape(-1, 3), Q.reshape(-1, 3); F = tri(m, k, True, True); fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); F = F if dot(fn, Q[F[:, 0]]).mean() > 0 else F[:, ::-1]; p.add(P, F, np.tile(uv0, (len(P), 1)), Q, W)

# ================================================================ collar: leather strap 27 mm, eyelets, buckle at the right front, ring, blank tag
WD, TH = .0265, .0030; B = Band(WD + .001, .0006); print('collar: length', round(B.L * 100, 1), 'cm'); pc = Part('collar', 'dog_collar'); pr = Part('ring', 'dog_ring'); nth = 60; th = np.arange(nth) * 2 * np.pi / nth; prof = [(-WD / 2, -.0004), (-WD / 2, .0019), (-WD / 2 + .0012, TH), (0, TH + .0004), (WD / 2 - .0012, TH), (WD / 2, .0019), (WD / 2, -.0004)]; vv = [.02, .06, .10, .375, .65, .69, .73]; REP = 3
strap(pc, B, th, prof, lambda f, j: (f * REP, vv[j])); deg = math.radians
BK = deg(214)                                                                                                            # buckle: his right front
o, u, v, w = B.frame(BK, TH); Wb = skinw(o[None])[0]
# second layer of leather that comes out of the buckle and runs on to the back, plus the keeper loop on the throat side
top = np.linspace(BK - deg(6), BK + deg(46), 15); lift = np.interp(np.arange(15), [0, 2, 13, 14], [.0008, .0026, .0026, .0008]); m = 7; s_ = np.array([q[0] * .965 for q in prof]); G = np.stack([B.at(np.full(m, t), s_ * (1 if i < 13 else .80 if i == 13 else .42), np.array([q[1] for q in prof]) + l + .0002) for i, (t, l) in enumerate(zip(top, lift))]); F = tri(15, m); P = G.reshape(-1, 3); nn = nrm(np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1))).reshape(-1, 3); rd = P - NC; rd = rd - NT * (rd @ NT)[:, None]; nn = nn if dot(nn, rd).mean() > 0 else -nn; fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); F = F if dot(fn, nn[F[:, 0]]).mean() > 0 else F[:, ::-1]; pc.add(P, F, [(i * .075, vv[j]) for i in range(15) for j in range(m)], nn, np.repeat(skinw(B.at(top, 0 * top, 0 * top)), m, 0))
kp = BK + np.radians([-21.4, -20.7, -18, -15.3, -14.6]); ks = np.array([.0009, .0015, .0010, -.0014]); kh = np.array([-.0004, .0014, .0044, .0054]); G = np.stack([B.at(np.full(8, t), np.r_[-WD / 2 - ks, (WD / 2 + ks)[::-1]] * (.93 if i in (0, 4) else 1), np.r_[kh, kh[::-1]] - (.0011 if i in (0, 4) else 0)) for i, t in enumerate(kp)]); F = tri(5, 8); P = G.reshape(-1, 3); nn = nrm(np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1))).reshape(-1, 3); rd = P - B.C0; rd -= NT * (rd @ NT)[:, None]; nn = nn if dot(nn, rd).mean() > 0 else -nn; fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); F = F if dot(fn, nn[F[:, 0]]).mean() > 0 else F[:, ::-1]; pc.add(P, F, [(.3 + .012 * i, .80 + .02 * j) for i in range(5) for j in range(8)], nn, skinw(B.at(kp, 0 * kp, 0 * kp))[2])
# buckle frame, bar pin
torus(pr, o + w * .0022, u, v, (.0150, .0192), .0023, 18, 6, W=Wb); pin = [o + u * .0145 + w * .0036, o + u * .004 + w * .0054, o - u * .0148 + w * .0040]
C = catmull(pin, 3)[0]; q = np.arange(5) * 2 * np.pi / 5; P = np.concatenate([c + (v * np.cos(q)[:, None] + w * np.sin(q)[:, None]) * .0015 for c in C]); Q = np.tile(v * np.cos(q)[:, None] + w * np.sin(q)[:, None], (len(C), 1)); F = tri(len(C), 5, False, True); fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); F = F if dot(fn, Q[F[:, 0]]).mean() > 0 else F[:, ::-1]; pr.add(P, F, np.tile((.5, .5), (len(P), 1)), Q, Wb)
# eyelets every 24 mm, on the top layer where there is one
arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(B.at(np.linspace(0, 2 * np.pi, 721), np.zeros(721), np.full(721, TH)), axis=0), axis=1))]); ang = np.linspace(0, 2 * np.pi, 721); a0 = np.interp(BK, ang, arc); a_end = np.interp(deg(180 - 16) + 2 * np.pi, np.r_[ang, ang[1:] + 2 * np.pi], np.r_[arc, arc[1:] + arc[-1]]); ne = int((a_end - a0 - .030) / .0238) + 1; k = 9
for i in range(ne):
    t = np.interp((a0 + .030 + i * .0238) % arc[-1], arc, ang); ontop = BK + deg(8) < t < BK + deg(41); h = TH + .0004 + (.0026 if ontop else 0); o1, u1, v1, w1 = B.frame(t, h); Wi = skinw(o1[None])[0]; q = np.arange(k) * 2 * np.pi / k; e = u1 * np.cos(q)[:, None] + v1 * np.sin(q)[:, None]; P = np.concatenate([o1 + e * .0056 - w1 * .0003, o1 + e * .0043 + w1 * .0012, o1 + e * .0027 + w1 * .0004]); Q = np.concatenate([e * .8 + w1 * .6, np.tile(w1, (k, 1)), -e * .8 + w1 * .5]); F = tri(3, k, False, True); fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); F = F if (fn @ w1).mean() > 0 else F[:, ::-1]; pr.add(P, F, np.tile((.5, .5), (len(P), 1)), Q, Wi)
    P = o1 + e * .0030 + w1 * .0002; F = np.array([(0, j, j + 1) for j in range(1, k - 1)]); fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); F = F if (fn @ w1).mean() > 0 else F[:, ::-1]; pc.add(P, F, np.tile((.5, .975), (len(P), 1)), np.tile(w1, (len(P), 1)), Wi)
# ring at the throat, small ring, round blank tag; hanging straight down, clear of the breast
o, u, v, w = B.frame(np.pi, TH / 2); Wt = skinw(B.at(np.array([np.pi]), np.array([0.]), 0)[0][None])[0]; torus(pr, o + w * .0004, v, w, (.0168, .0082), .0017, 18, 6, W=Wt); low = o - v * .0168 + w * .0004; dn = np.array([0, 0, -1.])
def clear(P, need):                                                                                                     # forward shift until the point is free of the coat
    q = np.array(P, float)
    for _ in range(60):
        if SF.d(q[None])[0] >= need: break
        q[1] -= .001
    return q
c1 = clear(low + dn * .0052 + np.array([0, -.0012, 0]), .0030); torus(pr, c1, nrm(np.array([.55, -.83, 0])), dn, (.0062, .0066), .0010, 12, 5, W=Wt); RTg = .0172; tc = c1 + dn * (.0056 + RTg + .0010); tc = clear(tc, .0045); bt = clear(tc + dn * RTg * .9, .0035); tup = nrm((c1 + dn * .0050) - bt); tc = c1 + dn * .0050 - tup * (RTg + .0012); tx = nrm(np.array([1., .10, 0])); tn = nrm(np.cross(tx, tup)); tn = tn if tn[1] < 0 else -tn; tx = np.cross(tup, tn); m = 24; q = np.arange(m) * 2 * np.pi / m; e = tx * np.cos(q)[:, None] + tup * np.sin(q)[:, None]
rr = [(0, .0010, (0, 1)), (.80, .0010, (0, 1)), (.86, .0015, (.0, 1)), (.95, .0015, (.35, 1)), (1.0, .0006, (1, .25)), (1.0, -.0006, (1, -.25)), (.95, -.0011, (.2, -1)), (0, -.0011, (0, -1))]; P, Q = [], []
for f_, h_, (a_, b_) in rr: P += list(tc + e * RTg * f_ + tn * h_); Q += list(nrm(e * a_ + tn * b_))
P, Q = np.array(P), np.array(Q); F = tri(len(rr), m, False, True); ar = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1); F = F[ar > 1e-10]; fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); fl = dot(fn, Q[F].mean(1)) < 0; F[fl] = F[fl][:, ::-1]; pr.add(P, F, np.tile((.5, .5), (len(P), 1)), Q, Wt); dpr = pr.done(); dpc = pc.done(); print('tag clearance to the coat (mm)', (SF.d(P).min() * 1000).round(1), 'strap clearance', [round(float(SF.d(B.at(th, np.full(nth, s), np.zeros(nth))).min() * 1000), 2) for s in (-.012, 0, .012)])
# leather texture
W_, H_ = 512, 128; yy, xx = np.mgrid[0:H_, 0:W_]; vq = 1 - (yy + .5) / H_; uq = (xx + .5) / W_; a = uq * 2 * np.pi; P3 = np.stack([np.cos(a) * .025, np.sin(a) * .025, vq * .037], -1).reshape(-1, 3); gr = noise(P3, 900).reshape(H_, W_) * .5 + noise(P3, 420, (3., 1., 7.)).reshape(H_, W_) * .5; wr = noise(P3 * [1, 1, .4], 160, (1., 9., 3.)).reshape(H_, W_); base = np.array(lin('#17151a')) * (1 + .30 * gr + .25 * wr)[..., None]; ht = .5 * gr + .4 * wr
for vc in (.165, .585): st_ = (np.abs(vq - vc) < .0085) & ((uq * 44) % 1 < .66); base[st_] = np.array(lin('#8d8a86')) * (1 + .2 * gr[st_])[:, None]; ht += np.where(np.abs(vq - vc) < .016, -.9, 0) + st_ * 1.3
ed = sstep(.105, .075, vq) + sstep(.645, .675, vq); base = base * (1 + .55 * np.clip(ed, 0, 1))[..., None]; base[vq > .95] = lin('#060506'); Image.fromarray((srgb(np.clip(base, 0, 1)) * 255 + .5).astype(np.uint8)).save(A + '/tex/collar_c.png')
def h2n(h, k, wrap=True): gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2; gy = -(np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2; n = np.stack([-gx * k, -gy * k, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); return Image.fromarray(((n * .5 + .5) * 255 + .5).astype(np.uint8))
h2n(ht, .55).save(A + '/tex/collar_n.png')

# ================================================================ bow tie on a thin black band
pb = Part('bow', 'dog_bow'); BB = Band(.011, .0005, NC + NT * .004, soft=(2, 3)); wb = .0100; prof = [(-wb / 2, -.0004), (-wb / 2 + .0006, .0013), (wb / 2 - .0006, .0013), (wb / 2, -.0004)]; nth = 48; th = np.arange(nth) * 2 * np.pi / nth; strap(pb, BB, th, prof, lambda f, j: (.02 + .96 * f, .955 + .012 * j)); o, u, v, w = BB.frame(np.pi, .0013); Wt = skinw(BB.at(np.array([np.pi]), np.array([0.]), 0)[0][None])[0]
ex = nrm(XX * 1.); fwd = nrm(w + np.array([0, -.25, .10])); eu = nrm(np.cross(fwd, ex)); eu = eu if eu[2] > 0 else -eu; ro = math.radians(-7); ex, eu = ex * math.cos(ro) + eu * math.sin(ro), eu * math.cos(ro) - ex * math.sin(ro); OB = o + fwd * .0075
def wing(side, a, q, fold=1.):
    """a = 0 at the knot ... 1 outer end, q = angle round the cross-section (0 = up, 90 = front)"""
    x = .0035 + .0510 * a; hb = (.0062 + .0215 * sstep(0., .80, a) ** .9) * np.sqrt(np.clip(1 - np.clip((a - .86) / .14, 0, 1) ** 2 * .55, 0, 1)); tk = (.0050 + .0062 * np.sin(np.pi * np.clip(a, 0, 1) ** .75) ** .8) * np.sqrt(np.clip(1 - np.clip((a - .80) / .20, 0, 1) ** 2, 0, 1)) + .0008
    y = np.cos(q) * hb; zf = np.sign(np.sin(q)) * np.abs(np.sin(q)) ** .72 * tk; t_ = y / (hb + 1e-9); f_ = fold * (.0021 * np.sin(t_ * 6.3 + .8 + side) + .0013 * np.sin(t_ * 12.1 + 1.9 * side)) * (1 - .45 * a) * sstep(0, .15, a) * (np.sin(q) > 0) * np.clip(np.sin(q) * 1.6, 0, 1); zf = zf + f_; x = x + .0045 * a * (1 - t_ ** 2) * 0 - .0060 * a * t_ ** 2 * .6; y = y - .0050 * a ** 1.6 * (1 if side > 0 else .25) + .0035 * (0 if side > 0 else a); back = -.0100 * a ** 1.5; return OB + ex * (side * x)[..., None] + eu * y[..., None] + fwd * (zf + back)[..., None]
def knot(a, q, fold=1.):
    y = (a - .5) * .0215; r = (1 - .22 * np.sin(np.pi * a)) * np.sqrt(np.clip(1 - np.abs(2 * a - 1) ** 5, 0, 1)) + .02; xk = np.sign(np.cos(q)) * np.abs(np.cos(q)) ** .75 * .0084 * r; zk = np.sign(np.sin(q)) * np.abs(np.sin(q)) ** .75 * .0098 * r; zk = zk + fold * .0007 * np.sin(xk * 1500 + 1) * (np.sin(q) > .2); return OB + ex * xk[..., None] + eu * y[..., None] + fwd * (zk + .0012)[..., None]
def fn_normal(fn, a, q, sgn): e = 1e-3; da = fn(np.clip(a + e, 0, 1), q) - fn(np.clip(a - e, 0, 1), q); dq = fn(a, q + e) - fn(a, q - e); n = np.cross(da, dq); return nrm(n) * sgn
SURF = [(lambda a, q, f=1.: wing(1, a, q, f), 10, 18, (.01, .01, .48, .60)), (lambda a, q, f=1.: wing(-1, a, q, f), 10, 18, (.51, .01, .48, .60)), (knot, 9, 14, (.01, .64, .40, .28))]; TW = 512; colr = np.tile(np.array(lin('#0d0c0e'), float), (TW, TW, 1)); nim = np.zeros((TW, TW, 3)); nim[..., 2] = 1
for i, (fn, na, nq, (u0, v0, du, dv)) in enumerate(SURF):
    al = np.linspace(0, 1, na) ** .85 if i < 2 else .5 - .5 * np.cos(np.linspace(0, np.pi, na)); ql = np.linspace(-np.pi, np.pi, nq + 1); Aa, Qq = np.meshgrid(al, ql, indexing='ij'); P = fn(Aa, Qq, .75); cen = P.mean(1, keepdims=True); n0 = fn_normal(lambda a, q: fn(a, q, .75), Aa, Qq, 1.); sg = np.sign(dot(n0, P - cen).mean()); n0 = n0 * sg
    if i < 2: n0[-1] = nrm(ex * (1 if i == 0 else -1) + 0 * n0[-1] + .5 * nrm(P[-1] - cen[-1]))
    U = np.stack([u0 + du * Aa, v0 + dv * (Qq + np.pi) / (2 * np.pi)], -1); F = tri(na, nq + 1); Pf = P.reshape(-1, 3); fnn = np.cross(Pf[F[:, 1]] - Pf[F[:, 0]], Pf[F[:, 2]] - Pf[F[:, 0]]); F = F if dot(fnn, n0.reshape(-1, 3)[F[:, 0]]).mean() > 0 else F[:, ::-1]; pb.add(Pf, F, U.reshape(-1, 2), n0.reshape(-1, 3), Wt)
    if i < 2: k0 = (na - 1) * (nq + 1); c = P[-1].mean(0); F = np.array([(nq + 1, j, j + 1) for j in range(nq)]); Pc = np.concatenate([P[-1], c[None]]); nc = np.tile(ex * (1 if i == 0 else -1), (len(Pc), 1)); fnn = np.cross(Pc[F[:, 1]] - Pc[F[:, 0]], Pc[F[:, 2]] - Pc[F[:, 0]]); F = F if dot(fnn, nc[F[:, 0]]).mean() > 0 else F[:, ::-1]; pb.add(Pc, F, np.concatenate([U[-1], [[u0 + du, v0 + dv * .5]]]), nc, Wt)
    x0, x1, y0, y1 = int(u0 * TW) - 3, int((u0 + du) * TW) + 4, int((1 - v0 - dv) * TW) - 3, int((1 - v0) * TW) + 4; x0 = max(x0, 0); X, Y = np.meshgrid(np.arange(x0, min(x1, TW)), np.arange(max(y0, 0), min(y1, TW))); a = np.clip(((X + .5) / TW - u0) / du, 0, 1); q = np.clip((1 - (Y + .5) / TW - v0) / dv, 0, 1) * 2 * np.pi - np.pi
    e = 2e-3; h_ = lambda a_, q_: dot(fn(a_, q_, 1.35) - fn(a_, q_, .75), fwd); P0 = fn(a, q, .75); du_ = np.linalg.norm(fn(np.clip(a + e, 0, 1), q, .75) - P0, axis=-1) / e + 1e-4; dq_ = np.linalg.norm(fn(a, q + e, .75) - P0, axis=-1) / e + 1e-4; W3 = np.stack([a * 60 * .001, q * .012, 0 * a + i], -1).reshape(-1, 3); cr = noise(W3, 420).reshape(a.shape); ga = (h_(np.clip(a + e, 0, 1), q) - h_(np.clip(a - e, 0, 1), q)) / (2 * e * du_); gq = (h_(a, q + e) - h_(a, q - e)) / (2 * e * dq_); n = nrm(np.stack([-ga + .05 * cr, -gq, np.ones_like(a)], -1)); nim[Y, X] = n
    hf = dot(fn(a, q, 1.) - fn(a, q, 0.), fwd) / .0030; nz = dot(fn_normal(lambda a_, q_: fn(a_, q_, 1.), a, q, sg), nrm(np.array([.15, -.6, .78]))); t_ = np.clip(.52 + .30 * hf + .20 * nz + .05 * cr, 0, 1)[..., None]; c0, c1, c2 = (np.array(lin(x), float) for x in ('#7d5f24', '#c79f4a', '#f0dc9c')); cc = np.where(t_ < .55, c0 + (c1 - c0) * np.clip(t_ / .55, 0, 1), c1 + (c2 - c1) * np.clip((t_ - .55) / .45, 0, 1)); cc = cc * (1 - .45 * sstep(.10, 0., a) * (i < 2))[..., None]; colr[Y, X] = cc
Image.fromarray((srgb(np.clip(colr, 0, 1)) * 255 + .5).astype(np.uint8)).save(A + '/tex/bow_c.png'); Image.fromarray(((nim * .5 + .5) * 255 + .5).astype(np.uint8)).save(A + '/tex/bow_n.png'); d = pb.done(); m = np.arange(len(d['V'])) >= (nth + 1) * 4; print('bow clearance (mm): lowest', (SF.d(d['V'][m]) * 1000).min().round(1), ' width', np.ptp(d['V'][m] @ ex).round(3), 'height', np.ptp(d['V'][m] @ eu).round(3))
np.savez(A + '/cache/parts.npz', bones=np.array(BN), **OUT); print('total parts', sum(len(v) for k, v in OUT.items() if k.endswith('|T')), round(time.time() - t0, 1), 's')
if len(sys.argv) > 1:
    def g(n): k = [x for x in OUT if x.startswith(n + '|')][0].rsplit('|', 1)[0]; return OUT[k + '|V'], OUT[k + '|T'], OUT[k + '|N']
    coat = (V, T, N, (.72, .69, .66)); a = [coat, g('eyes') + ((.12, .07, .04),), g('collar') + ((.04, .04, .045),), g('ring') + ((.75, .75, .78),)]; b = [coat, g('eyes') + ((.12, .07, .04),), g('bow') + ((.65, .48, .18),)]; ld = []
    v_, t_, n_ = g('lids'); r = np.array([[1, 0, 0], [0, math.cos(LID), -math.sin(LID)], [0, math.sin(LID), math.cos(LID)]]); vc = v_.copy(); nc = n_.copy()
    for k in 'LR': m = (v_[:, 0] > 0) == (k == 'L'); vc[m] = (v_[m] - lidC[k]) @ r.T + lidC[k]; nc[m] = n_[m] @ r.T
    cl = [coat, g('eyes') + ((.12, .07, .04),), (vc, t_, nc, (.55, .30, .25))]; op = [coat, g('eyes') + ((.12, .07, .04),), (v_, t_, n_, (.75, .1, .1))]; cam = ((.42, -1.15, .62), (0, -.33, .555), 15); cr = ((-.62, -1.02, .60), (0, -.32, .56), 15); f1 = ((.16, -1.1, .74), (.02, -.50, .685), 6.5)
    montage([render(a, cam, 640, 640), render(a, cr, 640, 640), render(b, ((0, -1.3, .60), (0, -.33, .555), 13), 640, 640), render(b, cam, 640, 640), render(op, f1, 640, 640), render(cl, f1, 640, 640)], 3, sys.argv[1]); print(round(time.time() - t0, 1), 's')
