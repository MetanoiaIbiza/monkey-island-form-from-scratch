# T-shirt: pattern, drape in the lowered-arm pose
from torso import *
t0 = time.time(); r = int(sys.argv[1]) if len(sys.argv) > 1 else 4
B = load(); M = sim_pose(B); body = smooth_body(B, lbs(B.co, B.W, M)); sdf = armpit(make_sdf(body, B.tri, LO, HI, HH)).union(trousers_sdf(.0035)); print('sdf', round(time.time() - t0, 1))
# ---- pattern (metres). hem lowered because the way over chest and back is longer than the height
HEM = .872; HPS = (.094, 1.545); TIP = (.224, 1.486); UA = (.272, 1.288); CFN, CBN = 1.398, 1.508
nu, ns, na = 7, 9, 7; nv = ns + na
side = lambda: bez((.262, HEM), (.262, 1.1), UA, n=40)
arm_f = bez(UA, (.222, 1.292), (.192, 1.385), TIP, n=60); arm_b = bez(UA, (.230, 1.292), (.206, 1.385), TIP, n=60)
neck_f = bez((0, CFN), (.062, CFN), (.092, CFN + .06), HPS, n=50); neck_b = bez((0, CBN), (.05, CBN), (.082, CBN + .004), HPS, n=50)
def half(front):
    neck = neck_f if front else neck_b; cn = CFN if front else CBN; k = 4 if front else 3
    L = join(resample(poly((0, HEM), (0, cn)), nv - k), resample(neck, k)); R = join(resample(side(), ns), resample(arm_f if front else arm_b, na)); return resample(poly((0, HEM), (.262, HEM)), nu), resample(poly(HPS, TIP), nu), L, R
m = Mesh2(); I = {}
for sd in (1, -1):
    for fr in (1, 0):
        bo, to, L, R = [fine(c, r) for c in half(fr)]; P = coons(bo, to, L, R); X = dome(P[..., 0], P[..., 1], fr, .268, .212, .145, .125); X[..., 0] *= sd; P = P * [sd, 1.] + ([0, 0] if fr else [1.2, 0]); I[sd, fr] = m.add(('F' if fr else 'B') + ('l' if sd > 0 else 'r'), P, X, flip=(sd > 0) ^ (not fr))
for fr in (1, 0): m.seam(I[1, fr][1, :(nv - (4 if fr else 3)) * r + 1], I[1, fr][0, :(nv - (4 if fr else 3)) * r + 1], I[-1, fr][0, :(nv - (4 if fr else 3)) * r + 1], I[-1, fr][1, :(nv - (4 if fr else 3)) * r + 1])
# sleeves: cap curve as long as the armhole
alen = arclen(arm_f)[-1] + arclen(arm_b)[-1]; WU, WH, CAP, SL = .356, .336, .120, .205
from scipy.optimize import brentq
print('armhole f/b', arclen(arm_f)[-1].round(3), arclen(arm_b)[-1].round(3))
def cap(c): return join(bez((-WU / 2, -CAP), (-WU / 2 + .08, -CAP + .012), (-.085, 0 + c), (0, 0), n=60), bez((0, 0), (.085, 0 + c), (WU / 2 - .075, -CAP + .008), (WU / 2, -CAP), n=60))
c0 = brentq(lambda c: arclen(cap(c))[-1] - alen * 1.01, -.1, .12); CC = cap(c0); print('armhole', round(alen, 3), 'cap bulge', round(c0, 3)); nsl = 4
for sd in (1, -1):
    C = CC; half_i = len(C) // 2; top = join(resample(C[:60], na), resample(C[59:], na)); bo = resample(poly((-WH / 2, -SL), (WH / 2, -SL)), 2 * na); L = resample(poly((-WH / 2, -SL), (-WU / 2, -CAP)), nsl); R = resample(poly((WH / 2, -SL), (WU / 2, -CAP)), nsl); bo, top, L, R = [fine(c, r) for c in (bo, top, L, R)]; P = coons(bo, top, L, R)
    A0, d, f, lat = arm_frame(M, B, sd); b, fr_ = I[sd, 0], I[sd, 1]; k = ns * r; xa = np.concatenate([p['x'].reshape(-1, 3) for p in m.p]); hole = np.concatenate([(xa[b[-1, k:]] ), xa[fr_[-1, k:][::-1]][1:]]); X = sleeve_start(A0, d, f, lat, hole, P.shape[1] - 1, .17, .25, .062); P2 = P * [1, 1] + [2.2 + (0 if sd > 0 else .5), 1.2]
    I['S', sd] = i = m.add('S' + ('l' if sd > 0 else 'r'), P2, X, flip=sd < 0)
    m.seam(i[1], i[0], i[-1], i[-2]); m.seam(i[:na * r + 1, -2], i[:na * r + 1, -1], b[-1, k:], b[-2, k:]); m.seam(i[na * r:, -2], i[na * r:, -1], fr_[-1, k:][::-1], fr_[-2, k:][::-1])
    m.seam(b[-2, :k + 1], b[-1, :k + 1], fr_[-1, :k + 1], fr_[-2, :k + 1]); m.seam(b[:, -2], b[:, -1], fr_[:, -1], fr_[:, -2])
# neck band: ring, 1.9 cm high, a little shorter than the neck line
nl = []; 
def nb_path(fr, sd): k = 4 if fr else 3; return I[sd, fr][0, (nv - k) * r:]
ring = np.concatenate([nb_path(1, 1), nb_path(0, 1)[::-1][1:], nb_path(0, -1)[1:], nb_path(1, -1)[::-1][1:]])      # CF -> left shoulder -> CB -> right shoulder -> CF
pn = np.concatenate([p['uv'].reshape(-1, 2) for p in m.p]); seg = np.linalg.norm(np.diff(pn[ring], axis=0), axis=1); seg[seg > .05] = 0; bad = seg == 0; seg[bad] = np.median(seg[~bad]); s = np.concatenate([[0], np.cumsum(seg)]); print('neck line', round(s[-1], 3))
xn = np.concatenate([p['x'].reshape(-1, 3) for p in m.p])[ring]; hb = .019; nh = max(2, r); P = np.stack(np.broadcast_arrays(s[:, None] * .90, np.linspace(0, hb, nh + 1)[None]), -1) + [0, 1.9]
cen = np.array([0, -.03]); X = np.repeat(xn[:, None], nh + 1, 1).copy(); q = np.linspace(0, 1, nh + 1)[None, :]; X[..., :2] = cen + (X[..., :2] - cen) * (1 - .14 * q[..., None]); X[..., 2] += .012 * q
i = m.add('N', P, X, flip=True); m.weld(i[:, 0], ring); m.weld(i[0], i[-1]); m.p[-1]['bend'] = 2e-6
m.build(); print('verts', m.n, 'quads', len(m.q))
x0 = m.x0.copy(); D, n = sdf(x0); 
for k in range(30): D, n = sdf(x0); o = np.maximum(.004 - D, 0); x0 += n * np.minimum(o, .02)[:, None]
s = Sim(x0, m.edges(stretch=2e-8, shear=6e-7, bend=1.5e-5, seam_bend=1.5e-5), sdf, thick=.0022); s.rex = .022; s.pr = .0045
s.run(.35, k0=0, k1=1, damp=.97, grav=1.); print('ramp', s.strain(), round(time.time() - t0, 1)); s.run(1.2, damp=.992); print(s.strain(), round(time.time() - t0, 1)); s.run(.4, damp=.985); ins, ex = corridor(s.x); s.maxd = np.where(ins > 0, .0040 + .25 * ex, 9.); s.run(.9, damp=.985); s.run(.2, damp=.95); x = s.x; print(s.strain(), 'speed', np.abs(s.v).max().round(3), 'min dist', sdf(x)[0].min().round(4), round(time.time() - t0, 1))
z = x[m.vid[I[1, 1][0, 0]]], x[m.vid[I[1, 0][0, 0]]], x[m.vid[I[1, 1][-1, 0]]]; print('hem CF, CB, side', np.round(z, 3), 'neck CF', x[m.vid[I[1, 1][0, (nv - 4) * r]]].round(3), 'CB', x[m.vid[I[1, 0][0, (nv - 3) * r]]].round(3), 'HPS', x[m.vid[I[1, 1][0, -1]]].round(3), 'tip', x[m.vid[I[1, 1][-1, -1]]].round(3))
save_hi('tmp/tee_hi.npz', m, x, r); sx, st = skin_parts(B, M); write_gltf('tmp/tee.gltf', [hi_part(m, x, 'tee', (.17, .29, .42)), dict(name='skin', V=sx, T=st, color=(.75, .5, .38), rough=.6)])
