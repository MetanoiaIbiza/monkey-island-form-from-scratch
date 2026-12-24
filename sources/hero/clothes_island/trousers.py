# slim straight trousers: lofted start shape, drape with extra length that gathers on the boots
from torso import *
t0 = time.time(); r = int(sys.argv[1]) if len(sys.argv) > 1 else 4
B = load(); body = smooth_body(B, B.co); lo, hi = (-.34, -.33, -.03), (.34, .16, 1.14); h = .006
hand = B.W[:, [i for b, i in B.bi.items() if b.split('_')[0] in ('upperarm', 'lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb')]].sum(1); tb = B.tri[(hand[B.tri] < .5).all(1)]; sdf = make_sdf(body, tb, lo, hi, h)
bs = np.load('tmp/boot_surface.npz')['X']; tp = bs[:, -1]; ct = tp.mean(0); dr = (tp - ct) * [1, 1, 0]; dr /= np.linalg.norm(dr, axis=1, keepdims=True); bs = np.concatenate([bs, np.stack([tp + dr * .001 + [0, 0, .004], tp - dr * .002 + [0, 0, .009], tp - dr * .009 + [0, 0, .014], tp - dr * .022 + [0, 0, .017]], 1)], 1); n, k = bs.shape[:2]; ids = np.arange(n * k).reshape(n, k); jj = (np.arange(n) + 1) % n; q = np.stack([ids[:, :-1], ids[:, 1:], ids[jj][:, 1:], ids[jj][:, :-1]], -1).reshape(-1, 4); bv = bs.reshape(-1, 3); bt = quads_to_tris(q); NB = vert_normals(bv, bt)
if ((bv - bv.mean(0)) * NB).sum(1).mean() < 0: bt = bt[:, ::-1]
cap = lambda V, T: (V, T)
bV = np.concatenate([bv, bv * [-1, 1, 1]]); bT = np.concatenate([bt, bt[:, ::-1] + len(bv)]); bo = make_sdf(bV, bT, lo, hi, h); gz = lo[2] + np.arange(bo.g.shape[2]) * h; bo.g[:, :, gz > .222] = np.maximum(bo.g[:, :, gz > .222], .02)      # the boot is open at the top
col = sdf.union(bo); print('sdf', round(time.time() - t0, 1))
# ---- start shape (left half)
P_ = lambda *p: PchipInterpolator([q[0] for q in p][::-1], [q[1] for q in p][::-1])
from scipy.interpolate import PchipInterpolator
cx = P_((.88, .104), (.80, .112), (.70, .127), (.60, .140), (.50, .158), (.40, .176), (.30, .187), (.20, .196), (.10, .2015)); cy = P_((.88, -.028), (.80, -.036), (.70, -.036), (.60, -.034), (.50, -.018), (.40, -.004), (.30, -.002), (.20, -.005), (.10, -.007))
hx = P_((.88, .104), (.80, .099), (.70, .088), (.60, .076), (.50, .0695), (.40, .0700), (.30, .0665), (.20, .0635), (.10, .0615)); hy = P_((.88, .108), (.80, .100), (.70, .092), (.60, .079), (.50, .0740), (.40, .0745), (.30, .0725), (.20, .0720), (.10, .0725))
wa = P_((1.07, .1600), (1.04, .1640), (1.0, .1740), (.96, .1830), (.92, .1930), (.88, .2010)); wf = P_((1.07, -.1500), (1.04, -.1485), (1.0, -.1460), (.96, -.1400), (.92, -.1330), (.88, -.1300)); wb = P_((1.07, .070), (1.04, .0880), (1.0, .1000), (.96, .1040), (.92, .0990), (.88, .0850))
M_, K1, K2, NTp, NL = 15, 3, 4, 7, 24; F0 = np.array([0, -.1310, .905]); B0 = np.array([0, .0930, .912]); LOWP = np.array([0, -.012, .848])
phi = np.concatenate([np.linspace(-50, 223, M_ * r + 1), np.linspace(223, 310, (K1 + K2) * r + 1)[1:]])           # leg ring angles, 0 = front, 90 = lateral
def legring(z, ph, e=2.25):
    a = np.radians(ph); s, c = np.sin(a), np.cos(a); rr = (np.abs(s) ** e + np.abs(c) ** e) ** (-1 / e); return np.stack([cx(z) + hx(z) * s * rr, cy(z) - hy(z) * c * rr, np.broadcast_to(z, ph.shape)], -1)
def waistring(z, t, e=2.35):
    """t 0 (centre front) .. 1 (centre back)"""
    a = np.linspace(0, np.pi, 200); s, c = np.sin(a), np.cos(a); rr = (s ** e + np.abs(c) ** e) ** (-1 / e); yc = -.02; y = yc + np.where(c > 0, c * rr * (wf(z) - yc), -c * rr * (wb(z) - yc)); return at(np.stack([wa(z) * s * rr, y, np.full(200, z)], 1), t * arclen(np.stack([wa(z) * s * rr, y], 1))[-1])
nO = M_ * r; t = np.arange(nO + 1) / nO
crotch_o = np.stack([waistring(z_, np.array([tt_]))[0] for tt_, z_ in zip(t, np.interp(t, [0, .25, .5, .75, 1], [.905, .885, .880, .890, .912]))]); crotch_o[0] = F0; crotch_o[-1] = B0
ci = bez(B0, (0, .070, .858), (0, .010, .838), (0, -.075, .842), F0, n=80); crotch_i = resample(ci, (K1 + K2) * r)
zt = np.concatenate([[1.045, 1.008], np.linspace(1.008, .90, NTp)[1:]]) ; zr = fine(np.interp(np.arange(NTp + 1), np.arange(len(zt)), zt)[:, None], r)[:, 0]
top = np.stack([waistring(z_, t) for z_ in zr], 1); w = np.clip((np.arange(top.shape[1]) / (top.shape[1] - 1) - .35) / .65, 0, 1)[None, :, None] ** 1.3; lift = np.interp(t, [0, .5, 1], [0, .004, .016])[:, None] * np.linspace(1, 0, top.shape[1])[None]; top[..., 2] += lift; top = top * (1 - w) + (crotch_o[:, None] + (top - top[:, -1:]) * [0, 0, 1]) * w; top[:, -1] = crotch_o
top[0, :, 0] = 0; top[-1, :, 0] = 0
zl = np.array([.80, .765, .73, .695, .66, .63, .60, .572, .546, .520, .495, .470, .445, .415, .380, .345, .310, .279, .251, .226, .204, .184, .165, .147]); assert len(zl) == NL; 
def legs(ids, start):
    """rows from the crotch curve down to the hem"""
    rows = [start]; R1 = [legring(z_, phi[ids]) for z_ in zl]; pts = np.stack([start] + R1, 1); return np.stack([fine(c, r) for c in pts])
O = legs(np.arange(nO + 1), crotch_o); I_ = legs(np.arange(nO, nO + (K1 + K2) * r + 1), crotch_i); IB, IF = I_[:K2 * r + 1], I_[K2 * r:]
# hem lower at the back
for A in (O, IB, IF): kz = np.clip((.30 - A[..., 2]) / .17, 0, 1); A[..., 2] -= kz * .016 * np.clip((A[..., 1] - A[:, -1:, 1].mean() * 0 + .01) / .06, -1, 1)
# ---- flat coordinates (metres) for texture and pattern: side line vertical, arc length around
def unroll():
    full = np.concatenate([IF[:-1], np.concatenate([O])[:]], 0); ring = np.concatenate([IF[:-1], O, IB[1:]], 0); a = np.concatenate([np.zeros((1, ring.shape[1])), np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=2), 0)]); mid = len(IF) - 1 + nO // 2; u = a - a[mid]; side = ring[mid]; v = -np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(side, axis=0), axis=1))]); return u, np.broadcast_to(v[None], u.shape), len(IF) - 1
u, v, nf = unroll(); at_ = np.concatenate([np.zeros((1, top.shape[1])), np.cumsum(np.linalg.norm(np.diff(top, axis=0), axis=2), 0)]); ut = at_ - at_[nO // 2]; vt = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(top[nO // 2], axis=0), axis=1))]); vt = (vt[-1] - vt)
m = Mesh2(); G = {}; mir = lambda X: X * [-1, 1, 1]
for sd in (1, -1):
    s_ = 'l' if sd > 0 else 'r'; f = (lambda X: X) if sd > 0 else mir; uo = 0 if sd > 0 else 1.3
    UVt = np.stack([sd * ut + uo, np.broadcast_to(vt[None], ut.shape)], -1)[:, ::-1]; G[sd, 'T'] = m.add('T' + s_, UVt, f(top)[:, ::-1], flip=sd > 0)       # v index runs upwards
    for nm, X, sl in (('O', O, slice(nf, nf + nO + 1)), ('IF', IF, slice(0, nf + 1)), ('IB', IB, slice(nf + nO, None))): G[sd, nm] = m.add(nm + s_, np.stack([sd * u[sl] + uo, v[sl]], -1)[:, ::-1], f(X)[:, ::-1], flip=sd > 0)
    a, b, c, d = (G[sd, x] for x in ('T', 'O', 'IF', 'IB')); m.seam(a[:, 1], a[:, 0], b[:, -1], b[:, -2]); m.seam(c[-2], c[-1], b[0], b[1]); m.seam(b[-2], b[-1], d[0], d[1]); m.seam(d[-2], d[-1], c[0], c[1])
a, b = G[1, 'T'], G[-1, 'T']; m.seam(a[1], a[0], b[0], b[1]); m.seam(a[-2], a[-1], b[-1], b[-2]); 
for nm in ('IF', 'IB'): a, b = G[1, nm], G[-1, nm]; m.seam(a[:, -2], a[:, -1], b[:, -1], b[:, -2])
m.build(); print('verts', m.n, 'quads', len(m.q))
X3 = np.concatenate([p['x'].reshape(-1, 3) for p in m.p]); rg = np.random.default_rng(3)
def scale(name, uv, d):
    """extra cloth: length below the calf and behind the knee, a little width in front of the hip"""
    y = uv[..., 1]; z = .88 + y; k = 1.
    if name[0] != 'T':
        hem = np.interp(z, [.12, .16, .27, .36, .42], [.0, .060, .060, .025, .0]); knee = .055 * np.exp(-((z - .50) / .075) ** 2); thigh = .030 * np.exp(-((z - .78) / .05) ** 2); g = hem + knee + thigh
        k = 1 + (g if d == 1 else g * .5 if d == 2 else .018 * np.exp(-((z - .50) / .1) ** 2) + .02 * np.exp(-((z - .2) / .08) ** 2))
    elif d != 1: k = 1.012
    return k
E = m.edges(stretch=2e-8, shear=5e-7, bend=1.1e-5, seam_bend=1.0e-5, metric=X3, scale=scale); x0 = m.x0.copy()
# firm hem band: the lowest 2.2 cm keep their height and do not crumple
add = []
for sd in (1, -1):
    for nm in ('O', 'IF', 'IB'):
        i = G[sd, nm]
        for a_, b_, c_ in ((0, r, 3e-7), (0, r // 2, 3e-7), (r // 2, r, 3e-7)): add.append((m.vid[i[:, a_]], m.vid[i[:, b_]], np.linalg.norm(X3[i[:, a_]] - X3[i[:, b_]], axis=1), c_))
        for st_ in (2, 4): add.append((m.vid[i[:-st_, 0]], m.vid[i[st_:, 0]], np.linalg.norm(X3[i[:-st_, 0]] - X3[i[st_:, 0]], axis=1), 4e-6))
E = tuple(np.concatenate([E[k]] + [np.broadcast_to(a[k], a[0].shape) for a in add]) for k in range(4))
for _ in range(30): D, nn = col(x0); x0 += nn * np.minimum(np.maximum(.004 - D, 0), .02)[:, None]
s = Sim(x0, E, col, thick=.0035); s.rex = .02; s.pr = .0052; s.mu = .45; nz = rg.standard_normal(x0.shape) * .0004; s.x += nz
wb_ = np.unique(np.concatenate([m.vid[G[sd, 'T'][:, -1 - k]] for sd in (1, -1) for k in range(r + 1)])); s.pin(wb_, x0[wb_], .5)
hem = np.unique(np.concatenate([m.vid[G[sd, nm][:, 0]] for sd in (1, -1) for nm in ('O', 'IF', 'IB')])); tgt = x0[hem].copy(); s.pin(hem, tgt, .02)
s.run(.5, k0=0, k1=1, damp=.98, grav=3.); print('ramp', s.strain(), round(time.time() - t0, 1)); s.run(1.6, damp=.995); print(s.strain(), round(time.time() - t0, 1)); s.ti, s.tx, s.tk = s.ti[:len(wb_)], s.tx[:len(wb_)], s.tk[:len(wb_)]; s.run(.9, damp=.985); s.run(.3, damp=.95); x = s.x; print(s.strain(), 'speed', np.abs(s.v).max().round(3), 'min dist', col(x)[0].min().round(4), 'hem z', x[hem, 2].min().round(3), x[hem, 2].max().round(3), round(time.time() - t0, 1))
save_hi('tmp/trousers_hi.npz', m, x, r); write_gltf('tmp/trousers.gltf', [hi_part(m, x, 'trousers', (.16, .20, .32), rough=.85)])
