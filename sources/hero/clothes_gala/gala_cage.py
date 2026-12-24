# Welded quad cage of the jacket shell (left half built, right half mirrored) in the design pose.
from gala_form import *
NA, NU, JF, JS, KN = 13, 7, 6, 6, 3            # rows below / above the arm pit, columns front / under the arm / back neck
JB = JF + JS; JC = JB + JF + KN; ZAP = 1.345; ZBTN = 1.10
xroll = lambda z: interp(z, [.98, ZBTN, 1.29, 1.40, 1.48, 1.53, 1.576, 1.60], [.046, .043, .045, .049, .056, .065, .080, .088])      # fold line of the lapel seen from the front
NECK = np.array([.080, -.010, 1.576]); SHP = np.array([.2090, -.012, 1.5395])

def lower_block():
    # boundary curves in (theta, z)
    zt = ZAP + np.concatenate([np.full(JF, 0.), -.010 * np.sin(np.pi * np.arange(JS + 1) / JS), np.full(JC - JB, 0.)])
    t0 = th_of_x(xroll(ZAP), ZAP); tj = np.concatenate([np.linspace(t0, np.radians(66), JF + 1), np.linspace(np.radians(66), np.radians(118), JS + 1)[1:], np.linspace(np.radians(118), np.pi, JC - JB + 1)[1:]])
    Z0 = 1.045; zl = np.linspace(ZAP, Z0, 40); xl = xroll(zl); A, H = .112, .850; ph = np.linspace(0, np.pi / 2, 40)      # cut-away front: a wide curve from below the button to the hem
    xa = xl[-1] + A * (1 - np.cos(ph)); za = Z0 - (Z0 - H) * np.sin(ph); X = np.concatenate([xl, xa[1:]]); Z = np.concatenate([zl, za[1:]]); TT = th_of_x(X, Z); ic = 39 + int(39 * .56)
    left = resample(np.stack([TT * .17, Z], 1)[:ic + 1][::-1], NA + 1) / [.17, 1]      # corner -> arm pit level
    hem_t = np.linspace(TT[-1], np.pi, 60)[1:]; hem_z = np.interp(np.degrees(hem_t), [45, 90, 180], [.850, .855, .852]); bot = np.stack([np.concatenate([TT[ic:], hem_t]), np.concatenate([Z[ic:], hem_z])], 1)
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(bot[:, 0]) * .19, np.diff(bot[:, 1])))]); at = lambda th: np.interp(th, bot[:, 0], s)
    sj = np.concatenate([np.linspace(0, at(np.radians(69)), JF + 1), np.linspace(at(np.radians(69)), at(np.radians(115)), JS + 1)[1:], np.linspace(at(np.radians(115)), s[-1], JC - JB + 1)[1:]]); botj = np.stack([np.interp(sj, s, bot[:, 0]), np.interp(sj, s, bot[:, 1])], 1)
    top = np.stack([tj, zt], 1); v = np.linspace(0, 1, NA + 1)[:, None, None]; P = (1 - v) * botj[None] + v * top[None]
    w = np.clip(1 - np.arange(JC + 1) / (JF + 2.), 0, 1)[None, :, None] ** 1.3; P = P + w * (left[:, None] - P[:, :1]); return form(P[..., 0], P[..., 1]), P

def zseam(x): return NECK[2] + (x - NECK[0]) / (SHP[0] - NECK[0]) * (SHP[2] - NECK[2]) + .003 * np.sin(np.pi * np.clip((x - NECK[0]) / (SHP[0] - NECK[0]), 0, 1))
def upper_blocks(L):
    P0 = L[NA]; E = NECK + (SHP - NECK) * (np.linspace(0, 1, JF + 1)[:, None]); E[:, 2] = zseam(E[:, 0])
    ps = np.radians([30, 60, 90][:KN]) if KN == 3 else np.linspace(0, np.pi / 2, KN + 1)[1:]; EN = np.stack([NECK[0] * np.cos(ps), NECK[1] + (.054 - NECK[1]) * np.sin(ps), NECK[2] - .018 * np.sin(ps)], 1)
    def rise(p0, e, n, px):
        t = np.linspace(0, 1, NU + 1); f = t * np.pi / 2; c = np.cos(f) ** (2 / n); s = np.sin(f) ** (2 / n); return np.stack([p0[0] + (e[0] - p0[0]) * s ** px, e[1] + (p0[1] - e[1]) * c, p0[2] + (e[2] - p0[2]) * s], 1)
    F = np.stack([rise(P0[j], E[j], 2.1 + .7 * j / JF, 1 + 3.5 * (j / JF) ** 1.5) for j in range(JF + 1)], 1)
    dx = xroll(F[:, 0, 2]) - F[:, 0, 0]; F[:, :, 0] += dx[:, None] * np.clip(1 - np.arange(JF + 1) / JF, 0, 1)[None] ** 1.2
    bk = []
    for j in range(JB, JC + 1):
        k = JF - (j - JB); e = E[k] if k >= 0 else EN[-k - 1]; bk.append(rise(P0[j], e, 2.7, 1 + 3.5 * max(k, 0) / JF))
    return F, np.stack(bk, 1)

def arm_frame():
    j = lambda n, tail=False: (M[BI[n]] @ np.append(TAIL[BI[n]] if tail else HEAD[BI[n]], 1))[:3]
    return j('upperarm_l'), j('lowerarm_l'), j('hand_l')
SH, EL, WR = arm_frame()

def sleeve(loop, tang, nc=5, nt=16, end=.885):
    """loop: arm hole points (n,3) closed, starting at the front lower corner, over the shoulder, down the back, under the arm. rows: 0 = arm hole."""
    n = len(loop); arm = tri(FAl); fl = np.linalg.norm(WR - EL)
    # centre line: a smooth curve through shoulder, elbow, wrist
    def axis(s):    # s in metres measured from the shoulder joint
        ul = np.linalg.norm(EL - SH); d1 = nrm(EL - SH); d2 = nrm(WR - EL); s = np.asarray(s, float)[..., None]; r = .05
        a = SH + d1 * s; b = EL + d2 * (s - ul); k = np.clip((s - ul + r) / (2 * r), 0, 1); return a * (1 - k) + b * k, nrm(d1 * (1 - k) + d2 * k)
    ul = np.linalg.norm(EL - SH); s_end = ul + end * fl; s0 = .128; ss = np.linspace(s0, s_end, nt + 1); C, Dn = axis(ss)
    # cross sections of the arm
    rows = []; ring0 = None
    for k, (c, d) in enumerate(zip(C, Dn)):
        e1 = nrm(np.array([1., 0, 0]) - d * d[0]); e2 = np.cross(d, e1); e2 = e2 if e2[1] < 0 else -e2          # e1 outwards, e2 to the front
        rel = D - c; h = rel @ d; tr = arm; dd = h; e = np.concatenate([tr[:, [0, 1]], tr[:, [1, 2]], tr[:, [2, 0]]]); sg = dd[e[:, 0]] * dd[e[:, 1]] < 0; e = e[sg]; t = dd[e[:, 0]] / (dd[e[:, 0]] - dd[e[:, 1]]); p = rel[e[:, 0]] + (rel[e[:, 1]] - rel[e[:, 0]]) * t[:, None]
        p2 = np.stack([p @ e1, p @ e2], 1); p2 = p2[np.linalg.norm(p2, axis=1) < .085]; lo, hi = p2.min(0), p2.max(0); mid = (lo + hi) / 2; half = (hi - lo) / 2; f = (ss[k] - s0) / (s_end - s0)
        rows.append((c + e1 * mid[0] + e2 * mid[1], e1, e2, half, f))
    HX = np.array([r[3] for r in rows]); HX = gsm(HX, 1.2, 0); f = np.array([r[4] for r in rows]); CC = gsm(np.array([r[0] for r in rows]), .8, 0); CC[0], CC[-1] = rows[0][0], rows[-1][0]
    ex = np.interp(f, [0, .3, .5, .75, 1.], [-.003, .004, .011, .013, .0125]); ey = np.interp(f, [0, .3, .5, .75, 1.], [.016, .015, .014, .013, .011])
    hx, hy = HX[:, 0] + ex, HX[:, 1] + ey; hx[-1], hy[-1] = max(hx[-1], .0385), max(hy[-1], .0415); hx, hy = gsm(hx, .8, 0), gsm(hy, .8, 0)
    # angles of the columns: 0 = outwards, 90 = front. loop order: front corner .. shoulder .. back corner .. under arm
    def angles(loop, c, e1, e2): q = loop - c; return np.unwrap(np.arctan2(q @ e2, q @ e1))
    a0 = angles(loop, SH + [0, 0, -.045], np.array([0, 0, 1.]), np.array([0, -1., 0]))        # angle in the arm hole plane: 0 = up, 90 = front
    a0 = a0 - 2 * np.pi * np.round(a0[NU] / (2 * np.pi)); tgt = np.linspace(a0[0], a0[0] + np.sign(a0[NU] - a0[0]) * 2 * np.pi, n, endpoint=False); a = tgt - (tgt[NU] - 0)
    R = np.stack([CC[k] + rows[k][1] * hx[k] * np.cos(a)[:, None] + rows[k][2] * hy[k] * np.sin(a)[:, None] for k in range(nt + 1)])
    # keep the inside of the upper sleeve outside of the torso
    tors = form(np.radians(90), R[..., 2])[..., 0]; near = np.exp(-((np.abs(R[..., 1] - YC)) / .09) ** 4); R[..., 0] = np.maximum(R[..., 0], (tors + .002) * near + R[..., 0] * (1 - near) - 0)
    A = loop; Bp = R[0]; dist = np.linalg.norm(Bp - A, axis=1, keepdims=True); tb = nrm(R[1] - R[0]); ta = nrm(tang); t = (np.arange(1, nc) / nc)[:, None, None]
    Hm = (2 * t ** 3 - 3 * t ** 2 + 1) * A + (t ** 3 - 2 * t ** 2 + t) * ta * dist * 1.25 + (-2 * t ** 3 + 3 * t ** 2) * Bp + (t ** 3 - t ** 2) * tb * dist * 1.25
    return np.concatenate([A[None], Hm, R]), (rows, a)

class Cage: pass
def build():
    L, prm = lower_block(); F, Bk = upper_blocks(L); V = []; add = lambda P: (V.append(np.asarray(P).reshape(-1, 3)), sum(len(v) for v in V) - len(V[-1]))[1]
    o = add(L); idL = o + np.arange((NA + 1) * (JC + 1)).reshape(NA + 1, JC + 1); o = add(F[1:]); idF = np.concatenate([idL[NA:, :JF + 1], o + np.arange(NU * (JF + 1)).reshape(NU, JF + 1)])
    nb = Bk.shape[1]; o = add(Bk[1:]); idB = np.concatenate([idL[NA:, JB:], o + np.arange(NU * nb).reshape(NU, nb)]); idB[NU, :JF + 1] = idF[NU, ::-1]
    VV = np.concatenate(V); q = lambda I: np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4)
    c = Cage(); c.V = VV; c.L, c.F, c.B = idL, idF, idB; c.faces = np.concatenate([q(idL), q(idF), q(idB)])
    c.loop = np.concatenate([idF[:, JF], idB[NU - 1::-1, 0], idL[NA, JB - 1:JF:-1]]); return c, prm
def smooth_cage(c, it=60, ease=.0115, keep=.04, lam=.5):
    """relax the torso cage, keep it off the body"""
    V = c.V.copy(); used = np.unique(c.faces); n = len(V); e = np.concatenate([c.faces[:, [k, (k + 1) % 4]] for k in range(4)]); e = np.unique(np.sort(e, 1), axis=0); deg = np.bincount(e.ravel(), minlength=n)
    fe = np.sort(np.concatenate([c.faces[:, [k, (k + 1) % 4]] for k in range(4)]), 1); u, cnt = np.unique(fe, axis=0, return_counts=True); bd = np.zeros(n, bool); bd[u[cnt == 1].ravel()] = True
    cb = np.concatenate([c.L[:, JC], c.B[1:, -1]]); X0 = V.copy(); hole = np.zeros(n, bool); hole[c.loop] = True; fix = bd & ~hole; fix[c.F[NU]] = True; free = np.zeros(n, bool); free[used] = True
    ez = np.interp(X0[:, 2], [.8, 1.0, 1.2, 1.36, 1.5, 1.6], [.012, .012, .012, ease, ease - .001, ease - .002])
    for k in range(it):
        avg = lambda A: (np.stack([np.bincount(e[:, 0], A[e[:, 1], d], n) + np.bincount(e[:, 1], A[e[:, 0], d], n) for d in range(3)], 1)) / np.maximum(deg, 1)[:, None]
        l1 = avg(V) - V; l1[fix] = 0; l1[cb, 0] = 0; l2 = avg(l1) - l1; mv = lam * l1 - lam * .85 * 0 - lam * .8 * l2 * 0; 
        W = V + lam * l1; W[fix] = V[fix]; m1 = avg(W) - W; W2 = W - lam * .92 * np.where((fix | bd)[:, None], 0, m1)      # Taubin: smooths without shrinking
        V = np.where(free[:, None], W2, V); V = V + keep * (X0 - V); V[cb, 0] = 0; V[fix] = X0[fix]
        if k % 5 == 4 or k == it - 1:
            i = np.where(free & ~fix)[0]; d, dr = sdist(V[i], bvh_all); push = np.clip(ez[i] - d, 0, .03); V[i] += dr * push[:, None] * .9; V[cb, 0] = 0
    c.V = V; return c
if __name__ == '__main__':
    import time; t0 = time.time(); c, prm = build(); c = smooth_cage(c); V = c.V; print('cage', len(np.unique(c.faces)), len(c.faces), round(time.time() - t0, 1)); lp = V[c.loop]
    nb = {}; 
    inner = np.concatenate([c.F[:, JF - 1], c.B[NU - 1::-1, 1], c.L[NA - 1, JB - 1:JF:-1]]); tang = lp - V[inner]; tang[NU] = nrm(np.array([1., 0, -.42])) * .03
    SL, info = sleeve(lp, tang); print('sleeve', SL.shape, round(time.time() - t0, 1)); ns = SL.shape[1]
    parts = []; mir = lambda P: P * [-1, 1, 1]
    for nm, P, Q in (('jl', V, c.faces), ('sl', SL.reshape(-1, 3), grid_faces(len(SL), ns, wrap=True))):
        nn = vnormals(P, Q); s = 1 if (nn * (P - P.mean(0))).sum() > 0 else -1; Q = Q if s > 0 else Q[:, ::-1]
        parts += [dict(name=nm, V=P, F=Q, color=(.86, .87, .88), rough=.65, ds=True), dict(name=nm + 'r', V=mir(P), F=Q[:, ::-1], color=(.86, .87, .88), rough=.65, ds=True)]
    bn = vnormals(D, bodyF); hd = BWN[:, [BI['head'], BI['neck_01']]].sum(1) + WH; shead = bodyF[(hd[bodyF] > .5).all(1)]; dark = bodyF[~(hd[bodyF] > .5).all(1)]
    parts += [dict(name='skin', V=D, F=shead, color=(.75, .5, .38)), dict(name='under', V=D + bn * .004, F=dark, color=(.015, .016, .025), rough=.8)]
    write_gltf(T + '/cage.gltf', parts); np.savez(T + '/cage.npz', V=V, F=c.faces, SL=SL, loop=c.loop)
