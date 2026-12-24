# lace boots: low mesh, normal/colour/ORM textures, weights. left boot is built, the right one is its mirror image (same texture)
from lowpoly import *
import boot_shape as BS
from boot_shape import *
from scipy.ndimage import gaussian_filter, zoom
t0 = time.time(); SS = 2; R = 1024 * SS; rng = np.random.default_rng(5)
BS.RINGS[:] = [(-.0600, .0215, .2480, .0215, .0345, .0385, .0405, .0525, .0500), (-.0640, .0350, .2535, .0380, .0365, .0405, .0425, .0550, .0530), (-.0650, .0530, .2465, .0580, .0365, .0400, .0415, .0530, .0505), (-.0640, .0710, .2200, .0760, .0350, .0385, .0395, .0475, .0435),
               (-.0615, .0885, .1790, .0915, .0330, .0370, .0370, .0415, .0355), (-.0575, .1060, .1370, .1075, .0315, .0355, .0355, .0365, .0300), (-.0540, .1240, .1025, .1270, .0310, .0355, .0365, .0350, .0275), (-.0525, .1430, .0800, .1490, .0315, .0375, .0390, .0360, .0275), (-.0540, .1650, .0705, .1730, .0325, .0395, .0415, .0380, .0285), (-.0565, .1880, .0700, .1980, .0335, .0410, .0435, .0400, .0300)]
def ring(Rg, n):
    fB, zB, fF, zF, *w = Rg; th = np.arange(n) / n * 2 * np.pi; L = fF - fB; s = .5 - .5 * np.cos(th); hw = PchipInterpolator([0, .12, .3, .5, .7, .88, 1.], [w[0] * .93, w[0], w[1], w[2], w[3], w[4], w[4] * .86])(s); a = np.abs(2 * s - 1); p = np.where(s > .5, 2.9, 2.5); e = np.clip(1 - a ** p, 0, 1) ** (1 / p); side = np.where(th <= np.pi, 1., -1.); f = fB + s * L; return np.stack([XC(f) + side * hw * e ** .93, -f, zB + (zF - zB) * s], 1)
BS.ring = ring
zw = PchipInterpolator([-.08, .01, .05, .12, .17, .22, .27], [.0235, .0230, .0205, .0145, .0150, .0190, .0260])      # upper edge of the sole
def upper(nth, nt):
    X = BS.loft(nth, nt); f = -X[..., 1]; t = np.linspace(0, 1, nt + 1); X[..., 2] += (zw(f) - .0215) * np.clip(1 - t / .22, 0, 1) ** 1.5; return X
# ---------------------------------------------------------------- low mesh
NT, NR = 28, 12; K = 8; Xh = upper(NT * K, NR * K); Xl = Xh[::K, ::K].copy()
def ringuv(nth, nt, w): g = np.arange(nth + 1) / nth; return g, np.arange(nt + 1) / nt
per = np.linalg.norm(np.diff(np.concatenate([Xh, Xh[:1]]), axis=0), axis=2).sum(0); PM = per.max(); print('perimeter', per[[0, -1]].round(3))
A0, A1 = .345, .985                                     # v range of the upper
def uv_upper(g, t): w = np.interp(t, np.linspace(0, 1, len(per)), per) / PM * .985; return np.stack([.5 + (g - .5) * w, A0 + (A1 - A0) * t], -1)
V, F, UV, KD = [], [], [], []; nv = 0
def addgrid(P, U, flip=False):
    """P (a,b,3) vertices, U (a,b,2); quads"""
    global nv; a, b = P.shape[:2]; G = nv + np.arange(a * b).reshape(a, b); nv += a * b; V.append(P.reshape(-1, 3)); q = np.stack([G[:-1, :-1], G[1:, :-1], G[1:, 1:], G[:-1, 1:]], -1).reshape(-1, 4); u = np.stack([U[:-1, :-1], U[1:, :-1], U[1:, 1:], U[:-1, 1:]], 2).reshape(-1, 4, 2)
    if flip: q, u = q[:, ::-1], u[:, ::-1]
    F.append(q); UV.append(u); return G
wrap = lambda P: np.concatenate([P, P[:1]])
gg, tt = np.meshgrid(np.arange(NT + 1) / NT, np.arange(NR + 1) / NR, indexing='ij'); groups = []
G = addgrid(wrap(Xl), uv_upper(gg, tt), True); groups.append(('upper', G))
# padded collar: roll over the edge and go inside
top = Xl[:, -1]; ctr = top.mean(0); d = top - ctr; d[:, 2] = 0; d /= np.linalg.norm(d, axis=1, keepdims=True); roll = np.stack([top, top - d * .0035 + [0, 0, .0035], top - d * .0075 + [0, 0, .0015], top - d * .0085 - [0, 0, .030]], 1)
vv = np.array([0, .004, .009, .034]); U = np.stack(np.broadcast_arrays(.02 + gg[:, :1] * .50, .30 - vv[None] * 1.1), -1); groups.append(('collar', addgrid(wrap(roll), U, True)))
# sole: welt top, side, bottom edge. extra pair of points at the heel breast
o = Xl[:, 0].copy(); f = -o[:, 1]; nxt, prv = np.roll(o, -1, 0), np.roll(o, 1, 0); tn = nxt - prv; tn[:, 2] = 0; nn = np.stack([-tn[:, 1], tn[:, 0], 0 * tn[:, 0]], 1); nn /= np.linalg.norm(nn, axis=1, keepdims=True); nn *= np.sign((nn * (o - o.mean(0))).sum(1, keepdims=True))
ext = np.interp(f, [-.06, 0, .06, .10, .25], [.0035, .0030, .0030, .0065, .0070])[:, None]; zb = PchipInterpolator([-.08, -.045, .016, .0225, .050, .085, .17, .215, .27], [.0010, 0, 0, .0105, .0095, 0, 0, .0025, .0115])
for k in np.where((f > -.01) & (f < .05))[0]:           # snap ring points to the heel breast
    pass
fs = f.copy(); 
for sgn in (1, -1):
    c = np.where(np.sign(o[:, 0] - XC(f)) == sgn)[0]; c = c[np.argsort(np.abs(f[c] - .019))][:2]; c = c[np.argsort(f[c])]; fs[c[0]], fs[c[1]] = .0165, .0225
sh = (f - fs)[:, None] * [0, 1, 0]; o2 = o + sh; w0 = o2 + nn * ext; w0[:, 2] = zw(fs) + .0002; w1 = w0 + nn * .0006; w1[:, 2] = zw(fs) - .0060 * np.interp(fs, [0, .05], [.8, 1]); w2 = o2 + nn * ext * .55; w2[:, 2] = zb(fs)
s0 = o - nn * .003; s0[:, 2] = zw(f) - .0005
a = arclen(wrap(o2)); a = a / a[-1]; U = np.stack(np.broadcast_arrays(.008 + a[:, None] * .985, np.array([.258, .243, .215, .155])[None]), -1); groups.append(('sole', addgrid(wrap(np.stack([s0, w0, w1, w2], 1)), U)))
# bottom: strips between the lateral and the medial edge
c = np.argsort(np.arange(NT)); bl = np.concatenate([w2[:NT // 2 + 1]]); bm = np.concatenate([w2[:1], w2[NT // 2:][::-1]]); mid = (bl + bm) / 2; mid[1:-1, 2] = np.where((-mid[1:-1, 1] > .02) & (-mid[1:-1, 1] < .08), mid[1:-1, 2] + .001, mid[1:-1, 2]); P = np.stack([bl, mid, bm], 1); U = np.stack([.02 + (-P[..., 1] + .07) / .34 * .52, .010 + (P[..., 0] - .143) / .125 * .135], -1); groups.append(('bottom', addgrid(P, U, True)))
nupper = nv
# ---------------------------------------------------------------- laces and eyelet positions (on the fine surface)
gm = NT * K // 2; ridge = Xh[gm]; al = arclen(ridge); Nh = None
def surf(tpos, side_dist):
    """point on the upper at ring parameter t and arc distance from the front centre line (+ lateral)"""
    j = np.clip(tpos, 0, 1) * NR * K; j0 = int(min(j, NR * K - 1)); w = j - j0; r_ = Xh[:, j0] * (1 - w) + Xh[:, j0 + 1] * w; r_ = np.roll(r_, -gm, 0); q = r_[:80][::-1] if side_dist > 0 else None
    fw = np.concatenate([Xh[:gm + 1][::-1]]) if side_dist > 0 else np.concatenate([Xh[gm:], Xh[:1]]); fw = fw[:, j0] * (1 - w) + fw[:, j0 + 1] * w; return at(fw, np.array([abs(side_dist)]))[0]
def tpar(f0): return np.interp(-f0, ridge[:, 1][np.argmax(-ridge[:, 1]):], (np.arange(len(ridge)) / (NR * K))[np.argmax(-ridge[:, 1]):])
s_th = np.interp(-.122, ridge[np.argmax(-ridge[:, 1]):, 1], al[np.argmax(-ridge[:, 1]):]); s_top = al[-1] - .012; NE = 6; es = np.linspace(s_th, s_top, NE); et = np.interp(es, al, np.arange(len(ridge)) / (NR * K)); ED = .0205
eye = np.array([[surf(t, ED), surf(t, -ED)] for t in et]); print('eyelets f', (-eye[:, 0, 1]).round(3), 'z', eye[:, 0, 2].round(3))
def surfn(p):       # outward normal by nearest fine vertex
    return NH[np.argmin(((Xh.reshape(-1, 3) - p) ** 2).sum(1))]
idx = np.arange(Xh.shape[0] * Xh.shape[1]).reshape(Xh.shape[:2]); ii = np.arange(len(Xh)); jj = (ii + 1) % len(Xh); QH = np.stack([idx[ii][:, :-1], idx[ii][:, 1:], idx[jj][:, 1:], idx[jj][:, :-1]], -1).reshape(-1, 4); NH = vert_normals(Xh.reshape(-1, 3), quads_to_tris(QH)); print('normals outward', ((Xh.reshape(-1, 3) - Xh.reshape(-1, 3).mean(0)) * NH).sum(1).mean() > 0)
LW, LH = .0034, .0024
def lace(P, uo):
    """flat 4-sided band along the points P lying on the leather"""
    P = np.array(P); N = np.array([surfn(p) for p in P]); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); S_ = np.cross(N, T); S_ /= np.linalg.norm(S_, axis=1, keepdims=True); ring_ = np.stack([P + S_ * LW * .5 - N * .0006, P + S_ * LW * .30 + N * LH, P - S_ * LW * .30 + N * LH, P - S_ * LW * .5 - N * .0006], 1); a = arclen(P); U = np.stack(np.broadcast_arrays(.58 + (a[:, None] / .06) * .19 + uo, .012 + np.array([0, .33, .66, 1])[None] * .036), -1); groups.append(('lace', addgrid(ring_, U)))
def span(p, q, lift, n=5):
    t = np.linspace(0, 1, n)[:, None]; m = p * (1 - t) + q * t; out = []
    for k, x in enumerate(m):
        N = surfn(x); near = Xh.reshape(-1, 3)[np.argmin(((Xh.reshape(-1, 3) - x) ** 2).sum(1))]; out.append(near + N * (lift * np.sin(np.pi * t[k, 0]) + .0008 - .0024 * (np.abs(2 * t[k, 0] - 1) > .99)))
    return out
lace(span(eye[0, 0], eye[0, 1], .0014), 0)
for k in range(NE - 1): lace(span(eye[k, 0], eye[k + 1, 1], .0034 if k % 2 else .0016), .2 * (k % 2)); lace(span(eye[k, 1], eye[k + 1, 0], .0016 if k % 2 else .0034), .2 * (k % 2))
V = np.concatenate(V); Q = np.concatenate(F); UVq = np.concatenate(UV); print('verts', len(V), 'tris per boot', 2 * len(Q), round(time.time() - t0, 1))
# ---------------------------------------------------------------- texture space data of the upper
g, t = np.meshgrid(np.arange(NT * K + 1) / (NT * K), np.arange(NR * K + 1) / (NR * K), indexing='ij'); Xw = np.concatenate([Xh, Xh[:1]]); Nw = np.concatenate([NH.reshape(Xh.shape), NH.reshape(Xh.shape)[:1]]); arc = np.concatenate([np.zeros((1, Xw.shape[1])), np.cumsum(np.linalg.norm(np.diff(Xw, axis=0), axis=2), 0)]); dc = arc - arc[gm]; db = np.minimum(arc, arc[-1] - arc); hgt = np.concatenate([np.zeros((Xw.shape[0], 1)), np.cumsum(np.linalg.norm(np.diff(Xw, axis=1), axis=2), 1)], 1); dtop = hgt[:, -1:] - hgt
ia = np.arange((NT * K + 1) * (NR * K + 1)).reshape(NT * K + 1, NR * K + 1); qh = np.stack([ia[:-1, :-1], ia[:-1, 1:], ia[1:, 1:], ia[1:, :-1]], -1).reshape(-1, 4); th = quads_to_tris(qh); attr = np.concatenate([Xw, Nw, dc[..., None], db[..., None], hgt[..., None], dtop[..., None], g[..., None], t[..., None]], 2).reshape(-1, 12); uvh = uv_upper(g, t).reshape(-1, 2)
IM, cov, _ = raster(uvh[th], attr[th], R); X_, N_, DC, DB, HG, DT, G_, T_ = IM[..., :3], IM[..., 3:6], IM[..., 6], IM[..., 7], IM[..., 8], IM[..., 9], IM[..., 10], IM[..., 11]; fm, zm = -X_[..., 1], X_[..., 2]; lat = np.sign(DC)
SM = np.interp(T_, np.arange(len(ridge)) / (NR * K), al)                # arc position along the front centre line of the same ring
sstep = lambda a, b, x: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1))
def noise(scale, seed, oct=3, sq=(1, 1, 1)):
    """value noise in object space (no seams, no stretching)"""
    rg = np.random.default_rng(seed); out = np.zeros(cov.shape); amp = 1.; tot = 0
    for o_ in range(oct):
        P = X_ * np.array(sq) / scale * 2 ** o_ + 50; g_ = rg.random((32, 32, 32)); i = np.floor(P).astype(int); fr = P - i; fr = fr * fr * (3 - 2 * fr); i &= 31; j = (i + 1) & 31; c = 0
        for a in (0, 1):
            for b in (0, 1):
                for d_ in (0, 1): c = c + g_[(j if a else i)[..., 0], (j if b else i)[..., 1], (j if d_ else i)[..., 2]] * (fr[..., 0] if a else 1 - fr[..., 0]) * (fr[..., 1] if b else 1 - fr[..., 1]) * (fr[..., 2] if d_ else 1 - fr[..., 2])
        out += c * amp; tot += amp; amp *= .5
    return out / tot
# signed distances (metres, positive on the raised piece)
cap = fm - (.190 - .32 * np.abs(DC) ** 1.25 * 1.9) ; cap = cap * .92                                                   # toe cap
thr = SM[...] ; q_f = np.interp(np.abs(DC), [0, .012, .030, .060, .090, .13, .2], [.128, .128, .125, .112, .094, .070, .05]); quarter = (q_f - fm) * .85   # quarters start behind this line
opening = np.abs(DC) - (.0125 + .004 * sstep(.13, .06, fm)); lacing = SM > s_th - .012                                     # gap between the quarters = tongue
q_d = np.where(lacing, np.minimum(quarter, opening), np.where(SM > s_th - .03, np.minimum(quarter, opening), quarter)); eyestay = np.abs(DC) - .034
hc = np.interp(zm, [.015, .04, .065, .085, .100, .110], [.030, .022, .006, -.018, -.040, -.06]) - fm                     # heel counter
strap = .0115 - DB; collar = .024 - DT
def edge(d, h, w=.0009): return h * sstep(-w, w, d)
def stitch(d0, along, pitch=.0042, w=.00055, ln=.62):
    """thread line where d0 = 0; returns mask of the thread and the groove"""
    m = np.exp(-(d0 / w) ** 2); ph = (along / pitch) % 1; on = sstep(0, .12, ph) * sstep(ln + .12, ln, ph); return m * on, np.exp(-(d0 / (w * 2.1)) ** 2)
H = np.zeros(cov.shape); TH = np.zeros(cov.shape); GR = np.zeros(cov.shape); AOe = np.zeros(cov.shape)
def piece(d, h, lines, along, mask=1.):
    global H, TH, GR, AOe
    H += edge(d, h) * mask; AOe = np.maximum(AOe, np.exp(-np.clip(-d, 0, 1) / .0022) * (d < .0006) * mask)
    for l in lines: a, b = stitch(d - l, along); TH = np.maximum(TH, a * mask); GR = np.maximum(GR, b * mask)
tongue = (~(opening > 0)) & lacing
piece(cap, .0011, (.0028, .0056), DC + 5); piece(q_d, .0016, (.0026,), np.where(np.abs(quarter - .0026) < np.abs(opening - .0026), DC, SM) + 5); piece(np.where(lacing, eyestay, -1) * -1, .0, (), SM); a, b = stitch(np.where(lacing & (q_d > .004), eyestay, 1), SM); TH = np.maximum(TH, a); GR = np.maximum(GR, b)
piece(hc, .0011, (.0028, .0056), zm + fm + 5, (DB > .0115).astype(float)); piece(strap, .0012, (.0022,), HG, 1.); a, b = stitch(collar, DC + DB); TH = np.maximum(TH, a * (~tongue)); GR = np.maximum(GR, b * (~tongue)); H += .0022 * np.sqrt(np.clip(1 - ((DT - .012) / .012) ** 2, 0, 1)) * (~tongue)
# creases: across the vamp where the toes bend, around the ankle
def crease(c0, coord, wid, amp, seed, freq):
    n = noise(.03, seed, 2); y = 0
    for k, (c, a_) in enumerate(zip(c0, amp)): d_ = coord - c - (n - .5) * .016; y = y - a_ * np.exp(-(d_ / wid) ** 2) + a_ * .55 * np.exp(-((d_ - wid * 1.9) / (wid * 1.3)) ** 2) + a_ * .55 * np.exp(-((d_ + wid * 1.9) / (wid * 1.3)) ** 2)
    return y
vz = sstep(.105, .055, np.abs(DC)) * (cap < 0) * (quarter < .002); CR = crease([.141, .152, .164, .174], fm + .10 * np.abs(DC) ** 1.3, .0016, [.0011, .0016, .0013, .0007], 3, 1) * vz
an = sstep(.020, .045, np.abs(DC)) * sstep(.002, .02, DB); CR += crease([.098, .112, .127, .141], zm - .25 * fm, .0021, [.0009, .0015, .0014, .0008], 9, 1) * an * sstep(-.055, -.02, fm)
H += CR; H -= GR * .00045; H += TH * .0005; H += (noise(.0035, 21, 2) - .5) * .00022 + (noise(.02, 22, 3) - .5) * .0008
# eyelets
MET = np.zeros(cov.shape); HO = np.zeros(cov.shape)
for p in eye.reshape(-1, 3): d_ = np.linalg.norm(X_ - p, axis=2); m = sstep(.0044, .0040, d_); MET = np.maximum(MET, m * sstep(.0019, .0022, d_)); HO = np.maximum(HO, sstep(.0021, .0018, d_)); H = np.where(d_ < .0046, H * (1 - m) + m * (H * 0 + .0022 + .0009 * np.sin(np.clip((d_ - .002) / .0022, 0, 1) * np.pi)) - .0012 * sstep(.0022, .0016, d_), H)
H = np.where(cov, H, 0)
# ---------------------------------------------------------------- colours (sRGB 0..1, painted by hand values)
def mix(a, b, m): return a * (1 - m[..., None]) + np.asarray(b) * m[..., None]
C = np.empty((R, R, 3)); C[:] = (.36, .205, .135); big = noise(.05, 31, 4); C = mix(C, (.245, .125, .080), sstep(.45, .75, big)); C = mix(C, (.47, .285, .19), sstep(.55, .30, big) * .55)
C = mix(C, (.19, .092, .060), sstep(.0, .035, cap) * .62 * sstep(.09, .03, zm - .02)); C = mix(C, (.21, .105, .070), sstep(.055, .022, zm) * .65); C = mix(C, (.40, .27, .19), (quarter > 0) * sstep(.08, .16, zm) * .40); scr = noise(.006, 33, 3, (1, 1, 4)); C = mix(C, (.62, .42, .30), sstep(.70, .86, scr) * .35 * (sstep(.20, .25, fm) + .45)); C = mix(C, (.60, .40, .28), sstep(.0002, .0009, CR) * .42); C = mix(C, (.12, .055, .038), sstep(-.0003, -.0013, CR) * .70)
rimw = np.exp(-np.abs(np.minimum(np.abs(cap), np.abs(q_d)) - .0004) / .0007) * .35; C = mix(C, (.58, .37, .25), rimw * ((cap > 0) | (q_d > 0))); C = mix(C, (.10, .050, .035), AOe * .72); C = mix(C, (.17, .105, .078), tongue.astype(float) * .80); C = mix(C, (.11, .055, .038), GR * .45); C = mix(C, (.66, .50, .34), TH * .92); C = mix(C, (.62, .60, .56), MET); C = mix(C, (.03, .02, .018), HO)
C *= (1 - .10 * (noise(.0035, 21, 2) - .5) * 2)[..., None]; Rg = .52 + .16 * (big - .5) + .12 * tongue + .10 * sstep(.0, .0012, np.abs(CR)); Rg = np.where(MET > .5, .34, Rg)
# sole side, bottom, collar inside, laces: simple areas of the sheet
yy, xx = (np.arange(R) + .5) / R, (np.arange(R) + .5) / R; vv_, uu_ = np.meshgrid(1 - yy, xx, indexing='ij'); rnd = gaussian_filter(rng.standard_normal((R, R)), 2.2 * SS); rnd /= rnd.std() * 3; fine_ = gaussian_filter(rng.standard_normal((R, R)), .7 * SS); fine_ /= fine_.std() * 3
def area(u0, u1, v0, v1): return (uu_ >= u0) & (uu_ < u1) & (vv_ >= v0) & (vv_ < v1)
S_ = area(0, 1, .145, .268) ; C[S_] = np.array([.150, .095, .070]); wt = S_ & (vv_ > .2425); C[wt] = (.30, .185, .12); per_m = .80; st_ = np.exp(-((vv_ - .2505) / .0011) ** 2) * (((uu_ * per_m / .0075) % 1) < .62); C[S_] = mix(C, (.70, .56, .40), st_ * .9)[S_]; HS_ = np.zeros((R, R)); HS_ += st_ * .0008 * S_; ln = S_ & (vv_ < .2425)
for v0 in (.2155, .200, .186, .172): C[ln] = mix(C, (.07, .045, .035), np.exp(-((vv_ - v0) / .0012) ** 2) * .75)[ln]; HS_ -= np.exp(-((vv_ - v0) / .0012) ** 2) * .0007 * ln
C[S_] *= (1 + .16 * rnd + .08 * fine_)[S_][:, None]; C[S_] = mix(C, (.42, .32, .24), sstep(.18, .147, vv_) * .35 * (rnd > -.1))[S_]
Bm = area(0, .56, 0, .150); C[Bm] = (.135, .098, .078); fb = uu_ / .52 * .34 - .0831; xb = (vv_ - .010) / .135 * .125 + .143; lug = np.zeros((R, R), bool)
for y0 in np.arange(.085, .245, .0165): lug |= (np.abs(fb - y0 - .25 * np.abs(xb - .204)) < .0052) & (np.abs(xb - .204) < .042)
for y0 in np.arange(-.050, .012, .0125): lug |= (np.abs(fb - y0) < .0040) & (np.abs(xb - .2035) < .029)
C[Bm & lug] = (.23, .17, .135); HS_[Bm] = gaussian_filter(np.where(lug, .0022, 0), 1.2 * SS)[Bm]; C[Bm] *= (1 + .20 * rnd)[Bm][:, None]; arch = Bm & (fb > .018) & (fb < .076); C[arch] = np.array([.085, .060, .048])
In = area(0, .56, .150, .30) & ~S_; C[In] = np.array([.30, .20, .145]); C[In] *= (1 + .12 * rnd)[In][:, None]; C[area(0, .56, .268, .30)] = np.array([.27, .15, .10])
La = area(.56, 1, 0, .060); tw = np.sin((uu_ - .58) / .19 * .06 / .0016 * np.pi + (vv_ - .012) / .036 * 5.); C[La] = (.115, .075, .058); C[La] = mix(C, (.26, .18, .135), (tw * .5 + .5) * .75)[La]; HS_[La] = tw[La] * .00025
OR = np.zeros((R, R, 3)); OR[..., 0] = 1; OR[..., 1] = np.where(cov, np.clip(np.maximum(Rg, .50) + .30 * sstep(.00015, .0007, np.abs(CR)), 0, .95), .82); OR[..., 2] = np.where(cov, MET, 0); C = np.clip(C, 0, 1)
# ---------------------------------------------------------------- normal bake
T = quads_to_tris(Q, V); 
def corner(Q, U, V):
    d1 = np.linalg.norm(V[Q[:, 0]] - V[Q[:, 2]], axis=1); d2 = np.linalg.norm(V[Q[:, 1]] - V[Q[:, 3]], axis=1); c = d1 <= d2; R_ = np.arange(len(Q))[:, None]; i0 = np.where(c[:, None], [[0, 1, 2]], [[0, 1, 3]]); i1 = np.where(c[:, None], [[0, 2, 3]], [[1, 2, 3]]); return np.concatenate([Q[R_, i0], Q[R_, i1]]), np.concatenate([U[R_, i0], U[R_, i1]])
T, TU = corner(Q, UVq, V)
# smooth normals per part (seam vertices of the wrapped grids share their normal)
key = np.round(V, 6); VN = np.zeros_like(V)
for nm, G_i in groups:
    ids = np.unique(G_i); m = np.isin(T, ids).all(1); _, inv = np.unique(key[ids], axis=0, return_inverse=True); inv = inv.ravel(); mp = np.full(len(V), -1); mp[ids] = inv; Vv = np.zeros((inv.max() + 1, 3)); Vv[inv] = V[ids]; VN[ids] = vert_normals(Vv, mp[T[m]])[inv]
NC = VN[T]
sole_g = np.unique([G for n_, G in groups if n_ == 'sole'][0]); fnc = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); fnc /= np.linalg.norm(fnc, axis=1, keepdims=True) + 1e-15; m = np.isin(T, sole_g).all(1); NC[m] = fnc[m][:, None] * .55 + NC[m] * .45; NC /= np.linalg.norm(NC, axis=2, keepdims=True)
up = np.isin(T, np.unique(groups[0][1])).all(1); nmap, ok = bake_normal(attr[th][..., :3], attr[th][..., 3:6], uvh[th], V[T[up]], NC[up], TU[up], R)
pu = np.linalg.norm(np.gradient(X_, axis=1), axis=2); pv = np.linalg.norm(np.gradient(X_, axis=0), axis=2); pu = np.where(cov & (pu < .003) & (pu > 5e-5), pu, .0006); pv = np.where(cov & (pv < .003) & (pv > 5e-5), pv, .0006); pu, pv = gaussian_filter(pu, 6), gaussian_filter(pv, 6); Hh = H + HS_; 
gx = (np.roll(Hh, -1, 1) - np.roll(Hh, 1, 1)) / (2 * np.where(cov, pu, .80 / R)); gy = (np.roll(Hh, 1, 0) - np.roll(Hh, -1, 0)) / (2 * np.where(cov, pv, .42 / R)); ce = gaussian_filter(cov.astype(float), 1.5) > .98; gx = np.where(ce | ~cov, gx, 0); gy = np.where(ce | ~cov, gy, 0); z = np.maximum(nmap[..., 2], .2); sx, sy = nmap[..., 0] / z - gx, nmap[..., 1] / z - gy; sl_ = np.hypot(sx, sy) + 1e-9; k_ = .55 * np.tanh(sl_ / .55) / sl_; sx, sy = sx * k_, sy * k_; nmap = np.stack([sx, sy, np.ones_like(sx)], -1); nmap /= np.linalg.norm(nmap, axis=2, keepdims=True)
from PIL import Image
def save(a, p, lin=False): a = a.reshape(R // SS, SS, R // SS, SS, 3).mean((1, 3)); Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(p)
Cd, _ = dilate(C, cov | (vv_ < .30), 10 * SS); nd, _ = dilate(nmap, cov | (vv_ < .30), 6 * SS); os.makedirs('tex', exist_ok=True); save(Cd, 'tex/boots_c.png'); save(nd * .5 + .5, 'tex/boots_n.png'); save(OR, 'tex/boots_orm.png')
# ---------------------------------------------------------------- weights + mirror
B = load(); f = -V[:, 1]; z = V[:, 2]; W = np.zeros((len(V), len(B.bones))); ba = sstep(.118, .172, f) * (z < .11); ca = sstep(.082, .160, z - .10 * np.clip(f, 0, .1)); W[:, B.bi['ball_l']] = ba; W[:, B.bi['calf_l']] = (1 - ba) * ca; W[:, B.bi['foot_l']] = (1 - ba) * (1 - ca)
sw = [B.bi[b[:-2] + ('_r' if b.endswith('_l') else '_l')] if b.endswith(('_l', '_r')) else B.bi[b] for b in B.bones]; Vm = V * [-1, 1, 1]; Wm = W[:, sw]; Tm = T[:, ::-1]; TUm = TU[:, ::-1]; NCm = NC[:, ::-1] * [-1, 1, 1]; n = len(V)
np.savez_compressed('tmp/fin_boots.npz', V=np.concatenate([V, Vm]), T=np.concatenate([T, Tm + n]), TU=np.concatenate([TU, TUm]), NC=np.concatenate([NC, NCm]), W=limit4(np.concatenate([W, Wm])))
np.savez_compressed('tmp/boot_surface.npz', X=Xh, sole=w1)     # outer boot surface = collider for the trouser hem
VV = np.concatenate([V[T].reshape(-1, 3), Vm[Tm].reshape(-1, 3)]); NN = np.concatenate([NC.reshape(-1, 3), NCm.reshape(-1, 3)]); UU = np.concatenate([TU.reshape(-1, 2), TUm.reshape(-1, 2)]); write_gltf('tmp/boots.gltf', [dict(name='boots', V=VV, T=np.arange(len(VV)).reshape(-1, 3), N=NN, UV=UU, tex='tex/boots_c.png', ntex='tex/boots_n.png', ormtex='tex/boots_orm.png', rough=1., metal=1.)]); print('done', round(time.time() - t0, 1), 'tris', 2 * len(T))
