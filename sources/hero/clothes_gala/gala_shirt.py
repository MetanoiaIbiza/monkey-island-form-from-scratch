# Black shirt: torso (tucked in), stand-up collar with open top button, cuffs, buttons. Design pose -> tmp/shirt.npz + textures/shirt_*.png
from gala_jacket import *
from gala_folds import fold, noise2
from PIL import Image
S2L = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
L2S = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
rgb = lambda *c: S2L(np.array(c, float) / 255)
A3 = lambda *p: np.array(p, float)
FOLD = np.array([[.0235, -.0885, 1.506], [.0430, -.0785, 1.533], [.0585, -.0560, 1.565], [.0635, -.0230, 1.590], [.0560, .0060, 1.602], [.0330, .0255, 1.6055], [0, .0310, 1.606]])
LEAF = np.array([[.0575, -.1125, 1.4475], [.0640, -.0865, 1.490], [.0628, -.0705, 1.526], [.0690, -.0250, 1.5675], [.0610, .0115, 1.586], [.0360, .0315, 1.5895], [0, .0372, 1.590]])
SEAM = np.array([[.0070, -.0922, 1.4825], [.0300, -.0885, 1.494], [.0560, -.0690, 1.520], [.0690, -.0230, 1.556], [.0590, .0090, 1.5655], [.0350, .0290, 1.568], [0, .0345, 1.568]])
RS = gsm(gsm(R0, 2.0, 0), 3., 1, 'reflect') + np.interp(ZG, [.985, 1.04, 1.078, 1.12, 1.2, 1.345], [.0030, .0032, .0085, .0092, .0068, .0058])
COLS = np.radians([0, 7.5, 16, 26, 38, 56, 92, 140, 180]); ROWS = np.array([.985, 1.022, 1.052, 1.085, 1.13, 1.18, 1.23, 1.285, 1.345]); UP = [.36, .70, 1.]
def seam_at(th):
    """collar seam as a function of the angle around the neck"""
    u = np.linspace(0, 6, 121); P = catmull(np.concatenate([[[0, -.0935, 1.4795]], SEAM]), np.linspace(0, 7, 141)); a = np.arctan2(P[:, 0], -(P[:, 1] + .030)); a = np.maximum.accumulate(a); return np.stack([np.interp(th, a, P[:, k]) for k in range(3)], 1)
def torso_grid():
    lo = np.stack([form(COLS, z, RS) for z in ROWS]); S_ = seam_at(COLS); out = nrm(np.stack([S_[:, 0], S_[:, 1] + .03, S_[:, 2] * 0], 1)); S_ = S_ + out * .0008 - [0, 0, .0002]; up = []
    for t in UP:
        P = lo[-1] * (1 - t) + S_ * t
        if t < 1:
            fr = np.radians(50); k = np.where((COLS < fr) | (COLS > np.radians(135)))[0]
            for _ in range(4): d, n = sdist(P[k], bvh_torso); P[k] += n * (.0056 - d)[:, None]
        up.append(P)
    G_ = np.concatenate([lo, np.array(up)]); G_[:, 0, 0] = 0; G_[:, -1, 0] = 0; L = G_[:, ::-1] * MIR; return np.concatenate([L[:, :-1], G_], 1)      # columns: back centre (right side) .. front .. back centre (left side)
def collar_grid(ns=12):
    u = np.linspace(0, 6, ns + 1); F, E, B_ = catmull(FOLD, u), catmull(LEAF, u), catmull(SEAM, u); rows = []
    for k in range(ns + 1):
        f, e, b = F[k], E[k], B_[k]; o = nrm((f - [0, -.028, f[2]]) * [1, 1, 0]); up = A3(0, 0, 1); bul = (o * .6 + up * .5) * .0045 * np.interp(k, [0, 2, 6], [.35, .7, 1]); eo = nrm(o * .8 + up * .25) if k > 0 else A3(.25, -1, .2)
        eo = nrm(eo); r = [b, b * .5 + (f - o * .0016) * .5 + o * -.0004, f - o * .0018 - up * .0006, f + o * .0006 + up * .0008, f + (e - f) * .32 + bul + o * .0018, f + (e - f) * .68 + bul * .8 + o * .0010, e, e - eo * .0018]; rows.append(r)
    P = np.array(rows); r0 = P[0].copy(); r0[3:] = P[0, 3:] + A3(.0006, .0020, 0); r0[:3] = P[0, :3]; P = np.concatenate([r0[None], P]); P[-1, :, 0] = 0; return P
def band_grid(ns=12):
    u = np.linspace(0, 6, ns + 1)[:7]; F, B_ = catmull(FOLD, u), catmull(SEAM, u); o = nrm((F - np.stack([0 * u, 0 * u - .028, F[:, 2]], 1)) * [1, 1, 0]); up = A3(0, 0, 1); P = np.stack([B_ + o * .0030 - up * .0032, (B_ + F) / 2 + o * .0018, F + up * .0002 + o * .0002], 1); st = np.stack([B_[0], B_[0] * .5 + (F[0] - o[0] * .0016) * .5 - o[0] * .0004, F[0] - o[0] * .0018 - up * .0006]); return np.concatenate([st[None], P])      # the front edge joins the inner side of the stand
def arm_ring(f, ease, n=14, side=1):
    """ring around the left forearm at fraction f; angle 0 = outwards, 90 = front"""
    d = nrm(WR - EL); c = EL + (WR - EL) * f; e1 = nrm(A3(1, 0, 0) - d * d[0]); e2 = np.cross(d, e1); e2 = e2 if e2[1] < 0 else -e2; tr = tri(FAl); h = (D - c) @ d; e = np.concatenate([tr[:, [0, 1]], tr[:, [1, 2]], tr[:, [2, 0]]]); s = h[e[:, 0]] * h[e[:, 1]] < 0; e = e[s]; t = h[e[:, 0]] / (h[e[:, 0]] - h[e[:, 1]]); p = D[e[:, 0]] + (D[e[:, 1]] - D[e[:, 0]]) * t[:, None] - c; p2 = np.stack([p @ e1, p @ e2], 1); p2 = p2[np.linalg.norm(p2, axis=1) < .07]
    mid = (p2.min(0) + p2.max(0)) / 2; ang = np.radians(122); R2 = np.array([[np.cos(ang), np.sin(ang)], [-np.sin(ang), np.cos(ang)]]); q = (p2 - mid) @ R2.T; hf = (q.max(0) - q.min(0)) / 2; a = np.linspace(0, 2 * np.pi, n + 1); el = np.stack([np.cos(a - ang) * (hf[0] + ease), np.sin(a - ang) * (hf[1] + ease)], 1) @ R2; return c + e1 * (mid[0] + el[:, :1]) + e2 * (mid[1] + el[:, 1:]), (c + e1 * mid[0] + e2 * mid[1], d, e1, e2, hf)
CUFF = dict(l=.922, r=.945)
def cuff_grid(end):
    r = lambda f, e: arm_ring(f, e)[0]; return np.stack([r(.80, .0052), r(end - .012, .0060), r(end, .0058), r(end - .003, .0036), r(end - .075, .0030)])
def button_mesh(c, n, up, r, h, seg=8):
    """low button: bevelled rim + flat top as quads"""
    n = nrm(np.asarray(n, float)); u = nrm(np.cross(up, n)); v = np.cross(n, u); a = np.arange(seg) * 2 * np.pi / seg; ring = lambda rr, hh: c + (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v) * rr + n * hh; V = np.concatenate([ring(r, -.0004), ring(r * .90, h)]); F = [[i, (i + 1) % seg, seg + (i + 1) % seg, seg + i] for i in range(seg)]; k = seg // 2 - 1
    F += [[seg, seg + 1 + 2 * i, seg + 2 + 2 * i, seg + 3 + 2 * i] for i in range(k)]; uv = np.concatenate([np.stack([.5 + np.cos(a) * .5, .5 + np.sin(a) * .5], 1), np.stack([.5 + np.cos(a) * .44, .5 + np.sin(a) * .44], 1)]); F = np.array(F); return V, F, uv[F]
BTN_Z = [1.4150, 1.3300, 1.2450, 1.1600, 1.0750]
def screen_grid():
    """dark strip between the inside of lapel / jacket collar and the shirt: nothing can be seen through the gap"""
    d = np.load(T + '/jacket.npz'); la = d['lapel_V'].reshape(15, -1, 3)[:, 0]; cg = d['collar_V'].reshape(13, -1, 3)[1:]; w_ = np.interp(np.arange(12), [0, 2, 5], [0, 0, 1])[:, None]; co = cg[:, 0] * (1 - w_) + cg[:, 1] * w_; O = np.concatenate([la, co]); I = []
    for p in la: q = bvh_torso.ray_cast(Vector(p + [-.004, 0, 0]), Vector((0, 1, 0))); I.append(np.array(q[0]) + np.array(q[1]) * .0030)
    u = np.linspace(1, 6, 121); lf = catmull(LEAF, u); an = np.maximum.accumulate(np.arctan2(lf[:, 0], -(lf[:, 1] + .030))); th = np.arctan2(co[:, 0], -(co[:, 1] + .030)); se = np.stack([np.interp(th, an, lf[:, k]) for k in range(3)], 1); od = nrm((se - [0, -.030, 0]) * [1, 1, 0]); ff = catmull(FOLD, u); fo = np.stack([np.interp(th, an, ff[:, k]) for k in range(3)], 1); I = np.concatenate([np.array(I), se + nrm(fo - se) * .0035 - od * .0006]); M_ = (O + I) / 2; M_[15:] += od * .0012; return np.stack([O, M_, I], 1)
CN = A3(0, -.028, 0)
def ring(P):
    """stand of the collar seen from the axis of the neck: angle, own radius, radius of the stand at the same height, height of fold and seam there (points P, both sides)"""
    P = np.asarray(P, float); u = np.linspace(0, 6, 181); f, b = catmull(FOLD, u), catmull(SEAM, u); X = np.stack([abs(P[:, 0]), P[:, 1] + .028], 1); a = np.arctan2(X[:, 0], -X[:, 1]); r = np.linalg.norm(X, axis=1); R = np.zeros(len(P)); zf, zs = R.copy(), R.copy()
    for i in range(len(P)): t = np.clip((P[i, 2] - b[:, 2]) / (f[:, 2] - b[:, 2]), -1.2, 1)[:, None]; q = (b + (f - b) * t - CN)[:, :2]; ak = np.maximum.accumulate(np.arctan2(q[:, 0], -q[:, 1])); R[i], zf[i], zs[i] = np.interp(a[i], ak, np.linalg.norm(q, axis=1)), np.interp(a[i], ak, f[:, 2]), np.interp(a[i], ak, b[:, 2])
    return np.degrees(a), r, R, zf, zs
def neck_hidden(out=.0):
    """vertices of the neck and shoulders below the collar: hidden is what lies outside of the stand or deep inside of the garment. No remaining facet sticks out of the ring by more than out (side and back; in front the shirt covers the chest)"""
    H_ = np.zeros(len(D), bool); near = np.where(isb & (D[:, 2] > 1.44) & (D[:, 2] < 1.625) & (WA < .5) & (abs(D[:, 0]) < .13))[0]; a, r, R, zf, zs = ring(D[near]); z = D[near, 2]; front = a < 46; lim = np.interp(a, [0, 18, 30, 46], [1.462, 1.472, 1.484, 1.496]); idx = np.full(len(D), -1); idx[near] = np.arange(len(near))
    h = np.where(front, z < lim, (z < zs - .012) | ((r > R) & (z < zf - .004))); prot = np.where(front, 0, r - R) * (z < zf - .004); fc = idx[bodyF[(idx[bodyF] >= 0).all(1)]]
    for _ in range(6):
        k = ~h[fc].all(1) & (np.where(h[fc], prot[fc], 0).max(1) > out) & (a[fc].mean(1) > 46); q = np.unique(fc[k]); q = q[z[q] < zf[q] - .009]; n0 = h.sum(); h[q] = True
        if h.sum() == n0: break
    H_[near] = h; H_[isb & (D[:, 2] <= 1.44) & (D[:, 2] > .97)] = True; H_[isb & (D[:, 2] < 1.60) & (D[:, 2] > .97) & (abs(D[:, 0]) >= .13)] = True; return H_
def floor_grid():
    """dark ring between the stand of the collar and the neck: nobody can look down into the empty garment. It sits just above the lower border of the skin that is left"""
    hid = neck_hidden(); kept = bodyF[~hid[bodyF].all(1)]; bv = bvh_of([(D, kept)]); u = np.linspace(0, 6, 13); f, b = catmull(FOLD, u), catmull(SEAM, u); rows = []
    for k in range(1, 13):
        o = nrm((f[k] - [0, -.028, f[k][2]]) * [1, 1, 0]); best = None
        for z in np.arange(b[k][2] - .002, f[k][2] - .006, .001):      # lowest height from which on the skin is closed
            q = [bv.ray_cast(Vector((CN[0], CN[1], z + d)), Vector(o), .12)[0] for d in (0, .002, .004, .006)]
            if all(x is not None for x in q): best = (z + .003, np.array(q[1])); break
        z, q = best if best else (f[k][2] - .010, None); t = (z - b[k][2]) / (f[k][2] - b[k][2]); p = b[k] + (f[k] - b[k]) * t; rr = np.linalg.norm((q - p * [1, 1, 0] * 0 - CN)[:2]) if q is not None else np.linalg.norm((p - CN)[:2]) - .010; r_ = np.linalg.norm((p - CN)[:2]); i_ = CN * [1, 1, 0] + o * (min(rr, r_) - .0040) + A3(0, 0, z + .0015); rows.append([p + o * .0004, i_]); print('   floor %2d: %.0f mm below the fold, gap %.1f mm' % (k, (f[k][2] - z) * 1e3, (r_ - rr) * 1e3))
    Q = np.array(rows); Q[-1, :, 0] = 0; return Q
def shirt_folds(th, z):
    """th degrees (signed), z"""
    k = .125 * np.pi / 180; Q = np.stack([th * k, z], 1); h = np.zeros(len(th))
    F = [([(17, 1.44), (14, 1.36), (15, 1.26), (13, 1.17)], .0020, .006, .010), ([(-15, 1.45), (-18, 1.35), (-14, 1.24), (-16, 1.15)], .0021, .006, .010), ([(30, 1.42), (27, 1.33), (29, 1.22)], .0019, .008, .012), ([(-31, 1.42), (-28, 1.32), (-31, 1.21)], .0019, .008, .012),
         ([(3, 1.405), (10, 1.396), (20, 1.401), (31, 1.415)], .0011, .005, .008), ([(-3, 1.322), (-11, 1.315), (-21, 1.322), (-31, 1.34)], .0011, .005, .008), ([(3, 1.236), (12, 1.230), (22, 1.238), (33, 1.255)], .0011, .005, .008),
         ([(2, 1.135), (13, 1.122), (27, 1.128), (45, 1.142)], .0019, .006, .010), ([(-2, 1.118), (-14, 1.108), (-28, 1.116), (-47, 1.135)], .0020, .006, .010), ([(5, 1.092), (16, 1.082), (30, 1.090), (46, 1.100)], .0017, .005, .009), ([(-4, 1.082), (-17, 1.072), (-32, 1.080), (-46, 1.095)], .0017, .005, .009),
         ([(8, 1.062), (9, 1.085), (11, 1.11)], .0014, .004, .006), ([(-9, 1.060), (-11, 1.082), (-10, 1.105)], .0014, .004, .006), ([(20, 1.060), (21, 1.08), (19, 1.105)], .0013, .004, .006), ([(-22, 1.060), (-23, 1.08), (-21, 1.10)], .0013, .004, .006)]
    for p, A, w, w2 in F: h += fold(Q, np.array(p, float) * [k, 1], A, w, w2)
    r = np.radians(th); return h + noise2(np.stack([np.sin(r) * .13 + .4, z + np.cos(r) * .1], 1), .026, 11) * .0006
def build_shirt():
    P = torso_grid(); ni, nj = P.shape[:2]; V = P.reshape(-1, 3); w = np.arange(len(V)).reshape(ni, nj); w[:, -1] = w[:, 0]; F = grid_faces(ni, nj, flip=False); F = w.ravel()[F]; fn = vnormals(V, F); F = F if (fn[ni // 2 * nj + nj // 2] @ A3(0, -1, 0)) > 0 else F[:, ::-1]; flip = not ((fn[ni // 2 * nj + nj // 2] @ A3(0, -1, 0)) > 0)
    a, b = arcs(P); c0 = nj // 2; s = b - b[:, [c0]]; u = np.sign(s) * (np.minimum(abs(s), .098) + .22 * np.maximum(abs(s) - .098, 0)); v = np.repeat(a[:, [c0]], nj, 1); G_ = np.stack([u, v], -1).reshape(-1, 2); Fr = grid_faces(ni, nj, flip=flip); uv = G_[Fr]; return dict(P=P, V=V, F=F, uv=uv, ni=ni, nj=nj)
def main(k=3):
    t0 = time.time(); B0 = build_shirt(); V, F = B0['V'], B0['F']; n = len(V); used = np.unique(F); sub = Sub(F, n, k); C = sub.fit(V, 6); H = sub.apply(C); HN = vnormals(H, sub.F); hn0 = HN.copy(); th = np.degrees(np.arctan2(H[:, 0], -(H[:, 1] - YC))); d = shirt_folds(th, H[:, 2]) * smoothstep(1.035, 1.075, H[:, 2]) * smoothstep(1.485, 1.44, H[:, 2]) * smoothstep(75, 45, abs(th)); H2 = H + HN * d[:, None]; HN2 = vnormals(H2, sub.F)
    lap = np.concatenate([sub.F[:, [i, (i + 1) % 4]] for i in range(4)]); dg_ = np.maximum(np.bincount(lap.ravel(), minlength=len(H)), 1); bl = d.copy()
    for _ in range(14): bl = (np.bincount(lap[:, 0], bl[lap[:, 1]], len(H)) + np.bincount(lap[:, 1], bl[lap[:, 0]], len(H))) / dg_
    cav = bl - d; pc = {}; LV = H[:n] + HN[:n] * (d[:n] * .6)[:, None]; LN = HN[:n]; pc['torso'] = dict(V=LV, F=F, uv=B0['uv'], N=LN[F], sub=sub, H=H2, HN=HN2, cav=cav)
    def grid(nm, P, flip=False, grp=None, an=None): v, f, u = grid_piece(P, flat_grid(P, an), flip=flip); pc[nm] = dict(V=v, F=f, uv=u, N=corner_normals(v, f, grp))
    P = collar_grid(); ni, nj = P.shape[:2]; g = np.zeros((ni - 1) * (nj - 1), int); g[np.arange(len(g)) % (nj - 1) == nj - 2] = 1; g[:nj - 1] = 2; grid('collar', P, grp=g, an=3); P = band_grid(); g = np.zeros((P.shape[0] - 1) * 2, int); g[:2] = 1; grid('band', P, flip=True, grp=g)
    for s_ in 'lr': P = cuff_grid(CUFF[s_]); g = np.repeat([0, 0, 1, 2], P.shape[1] - 1); grid('cuff_' + s_, P, flip=False, grp=g, an=0)
    P = floor_grid(); grid('floor', P); P = screen_grid(); grid('screen', P); lowb = bvh_of([(LV, F)]); keep = (np.abs(np.arange(B0['nj'] - 1) + .5 - (B0['nj'] - 1) / 2) < 5); keep = np.tile(keep, (B0['ni'] - 1, 1)); keep[-4:] |= np.abs(np.arange(B0['nj'] - 1) + .5 - (B0['nj'] - 1) / 2) < 6; keep = keep.ravel(); pc['torso']['keep'] = keep;      # upper rows one column more: they close the view between lapel and collar
    bv, bf, bu, o = [], [], [], 0
    for z in BTN_Z:
        q = lowb.ray_cast(Vector((0, -.6, z)), Vector((0, 1, 0))); v, f, u = button_mesh(np.array(q[0]), np.array(q[1]), A3(0, 0, 1), .0056, .0022); bv.append(v); bf.append(f + o); bu.append(u); o += len(v)
    v, f = np.concatenate(bv), np.concatenate(bf); g = (np.arange(len(f)) % 11 >= 8).astype(int); pc['btn'] = dict(V=v, F=f, uv=np.concatenate(bu), N=corner_normals(v, f, g + 2 * (np.arange(len(f)) // 11)))
    # orientation check: outward
    for nm in ('collar', 'band', 'cuff_l', 'cuff_r', 'btn', 'screen', 'floor'):
        p = pc[nm]; fn = nrm(np.cross(p['V'][p['F'][:, 2]] - p['V'][p['F'][:, 0]], p['V'][p['F'][:, 3]] - p['V'][p['F'][:, 1]])); c = p['V'][p['F']].mean(1)
        if nm.startswith('cuff'): cen = EL + (WR - EL) * (((c - EL) @ (WR - EL)) / ((WR - EL) @ (WR - EL)))[:, None]; m = 28; sg = ((c - cen) * fn).sum(1)[:m].mean()
        elif nm == 'btn': sg = -fn[:, 1].mean()
        elif nm == 'band': sg = (fn * [1, -1, 0]).sum(1).mean()
        elif nm == 'floor': sg = fn[:, 2].mean()
        elif nm == 'screen': sg = -(fn[:26] * [1, 0, 0]).sum(1).mean()
        else: k7 = np.arange(len(c)) % 7; sg = ((c - [0, -.028, 0]) * [1, 1, 0] * fn).sum(1)[(k7 >= 4) & (k7 < 6)].mean()
        if sg < 0: p['F'] = p['F'][:, ::-1]; p['uv'] = p['uv'][:, ::-1]; p['N'] = -p['N'][:, ::-1]
        print('  ', nm, 'orientation ok' if sg > 0 else 'turned', len(p['F']))
    pk = Pack(.0030); pk.add('torso', pc['torso']['uv']); pk.add('collar', pc['collar']['uv'], scale=1.0); pk.add('band', pc['band']['uv'], scale=1.0); pk.add('cuff_l', pc['cuff_l']['uv'], scale=.8); pk.add('btn', pc['btn']['uv'] * .02); pk.add('screen', pc['screen']['uv'], scale=.12); fl = pc.pop('floor')      # packed together with the strip
    W = .566; pk.W = W; p_ = .004; tw, th_ = pk.ch['torso'][1]; pk.pos = dict(torso=(p_, p_)); x = tw + 3 * p_; pk.pos['collar'] = (x, p_); y = pk.ch['collar'][1][1] + 3 * p_; pk.pos['band'] = (x, y); y += pk.ch['band'][1][1] + 2 * p_; pk.pos['btn'] = (x, y); y += .02 + 2 * p_; pk.pos['cuff_l'] = (p_, th_ + 3 * p_); pk.pos['screen'] = (x + .030, pk.pos['btn'][1])
    for k_, (uv_, sz, _) in pk.ch.items(): a = np.array(pk.pos[k_]); b = a + sz; print('  %-7s %s .. %s %s' % (k_, np.round(a, 3), np.round(b, 3), '' if (b <= W).all() else 'OUT OF RANGE'))
    uvs = {k_: pk.uv(k_) for k_ in pk.ch}; uvs['cuff_r'] = uvs['cuff_l']; at = Atlas(1024, 2); jk = np.load(T + '/jacket.npz') if os.path.exists(T + '/jacket.npz') else None; sc = [(H2, sub.F)] + [(p['V'], p['F']) for nm, p in pc.items() if nm in ('collar', 'band')] + [(p['V'] * MIR, p['F'][:, ::-1]) for nm, p in pc.items() if nm in ('collar', 'band')]
    if jk is not None: sc += [(jk['V'], jk['F'])] + [(jk[q + '_V'] * m, jk[q + '_F'] if m[0] > 0 else jk[q + '_F'][:, ::-1]) for q in ('lapel', 'collar') for m in (np.ones(3), MIR)]
    neck = bodyF[(D[bodyF][:, :, 2] > 1.46).all(1) & (WA[bodyF] < .02).all(1)]; sc.append((D, neck)); scene = bvh_of(sc); ao = np.ones(len(H2)); kf = np.where((abs(th) < 60) | (H2[:, 2] > 1.5))[0]; ao[kf] = ao_rays(H2[kf], HN2[kf], scene, 28, dmax=.07); 
    for _ in range(2): ao = ao * .4 + .6 * (np.bincount(lap[:, 0], ao[lap[:, 1]], len(H)) + np.bincount(lap[:, 1], ao[lap[:, 0]], len(H))) / dg_
    bake(at, LV, pc['torso']['N'], F, uvs['torso'], sub, H2, HN2, tag=1, attrs={'ao': np.stack([ao, cav], 1)}); print('torso baked', round(time.time() - t0, 1))
    for nm, tag in (('collar', 2), ('band', 3), ('cuff_l', 4), ('btn', 5), ('screen', 6)):
        p = pc[nm]; g = GridSub(p['F'], 2); X = g.corner(p['V'][p['F']]); Nn = nrm(g.corner(p['N'])); a_ = ao_rays(X, Nn, scene, 24, off=.0012, dmax=.05) if tag in (2, 3) else np.ones(len(X)); bake(at, p['V'], p['N'], p['F'], uvs[nm], g, X, Nn, tag=tag, attrs={'ao': np.stack([a_, a_ * 0], 1)})
    paint(at, pk, uvs, pc, B0); print('painted', round(time.time() - t0, 1)); q = uvs['screen'].reshape(-1, 2); lo, hi = q.min(0), q.max(0); g = fl['uv'].reshape(-1, 2); uvs['floor'] = lo + (hi - lo) * (.3 + .4 * (fl['uv'] - g.min(0)) / np.ptp(g, 0)); pc['floor'] = fl; np.savez(T + '/shirt.npz', **{'%s_%s' % (k_, q): p[q] for k_, p in pc.items() for q in ('V', 'F', 'N')}, **{'%s_uv' % k_: uvs[k_] for k_ in pc}, torso_keep=pc['torso']['keep'])
def paint(at, pk, uvs, pc, B0):
    N = at.n; W = pk.W; px = W / N; sc = 1 / W; nor = at.nor; ao = np.clip(at.extra['ao'][..., 0], 0, 1); cv = at.extra['ao'][..., 1]; idm = at.id; mask = idm > 0; h = np.zeros((N, N), 'f4'); r = np.random.default_rng(8); w0 = r.normal(size=(N, N)).astype('f4'); yy, xx = np.mgrid[0:N, 0:N]
    lo = pk.ch['torso'][0].reshape(-1, 2); src = pc['torso']['uv'].reshape(-1, 2); off = np.array(pk.pos['torso']) - src.min(0); T_ = lambda q: (np.asarray(q, float) + off) / W; top = src[:, 1].max(); st, ed = [], []
    # placket (centre strip 32 mm, laps over to the right side of the wearer) with stitching
    pm = poly_mask(N, T_([(-.016, -.01), (.016, -.01), (.016, top + .01), (-.016, top + .01)])) * (idm == 1); h += blur(pm, 1.6) * .00115
    for x in (-.0115, .0115): st.append((T_([(x, 0), (x, top)]), .0011, 1.))
    ed += [(T_([(x, 0), (x, top)]), .0014, 1.) for x in (-.0165, .0165)]
    # collar: stitching 5 mm inside of the leaf edge and of the front edge, cuffs likewise
    q = pc['collar']; U = uvs['collar'].reshape(len(q['F']), 4, 2); nj = 7; X = q['V'][q['F']]; import itertools
    def line_in(nm, sel, dist):   # line parallel to an edge given by corner pairs
        out = []
        for (p1, p2, c) in sel: e = nrm(p2 - p1); n_ = np.array([-e[1], e[0]]); n_ = n_ if n_ @ (c - p1) > 0 else -n_; out.append((np.array([p1 + n_ * dist / W, p2 + n_ * dist / W]), .0011, 1.))
        return out
    ids = lambda i, j: i * nj + j; ec = []
    for i in range(1, 13): f = U[ids(i, 5)]; c = f.mean(0); d_ = np.argsort(-np.linalg.norm(f - U[ids(i, 4)].mean(0), axis=1))[:2]; ec.append((f[d_[0]], f[d_[1]], c))
    st += line_in('collar', ec, .0055); fr = []
    for j in range(3, 6): f = U[ids(1, j)]; c = f.mean(0); d_ = np.argsort(-np.linalg.norm(f - U[ids(2, j)].mean(0), axis=1))[:2]; fr.append((f[d_[0]], f[d_[1]], c))
    st += line_in('collar', fr, .0055)
    U = uvs['cuff_l'].reshape(-1, 4, 2); ec = [(f[np.argsort(-np.linalg.norm(f - U[k].mean(0), axis=1))[0]], f[np.argsort(-np.linalg.norm(f - U[k].mean(0), axis=1))[1]], f.mean(0)) for k in range(14) for f in [U[14 + k]]]; st += line_in('cuff', ec, .0050)
    s1 = draw_lines(N, st, sc); e1 = draw_lines(N, ed, sc); dash = (np.sin((xx + yy) * 2 * np.pi / (.0028 / px)) > -.45).astype('f4'); h -= blur(s1, 1.0) * .00035; h += blur(s1 * dash, .7) * .00030; h -= blur(e1, .8) * .00045
    # button holes, weave
    ho = [(T_([(0, z_ - .0075), (0, z_ + .0075)]), .0011, 1.) for z_ in [np.interp(b, B0['P'][:, B0['nj'] // 2, 2], arcs(B0['P'])[0][:, B0['nj'] // 2]) for b in BTN_Z]]; hh = draw_lines(N, ho, sc); h -= blur(hh, .7) * .0004; cloth = (idm > 0) & (idm < 5); wv = blur(w0, .8) * 1.5 + np.sin(xx * 2 * np.pi / 4.1) * np.sin(yy * 2 * np.pi / 4.1) * .6; h += wv * .000022 * cloth
    bt = idm == 5; c = (np.array(pk.pos['btn']) + .010) / px; rr = np.hypot(xx - c[0], yy - c[1]) * px / .02; hb = np.where(rr < .30, -.0006, 0.)
    for dx, dy in ((.08, .08), (-.08, .08), (.08, -.08), (-.08, -.08)): hb -= np.clip(1 - np.hypot((xx - c[0]) * px / .02 - dx, (yy - c[1]) * px / .02 - dy) / .06, 0, 1) * .0009
    h = np.where(rr < .55, blur(hb.astype('f4'), .9), h); nor = add_height(nor, h, px); nor[~mask] = [0, 0, 1]
    base = np.ones((N, N, 3)) * rgb(33, 34, 43); a = np.clip((ao - .25) / .7, 0, 1)[..., None]; base = base * (.30 + .70 * a); k = np.clip(blur(cv, 1.) / .0016, -1, 1)[..., None]; base = base * (1 - .30 * k); base *= (1 + (blur(w0, 10) * 10 * .05 + blur(w0, .8) * .05)[..., None]); base *= (1 + blur(s1 * dash, .7)[..., None] * .55); base *= (1 - blur(e1, 1.)[..., None] * .45); ph = np.clip((blur(pm, .8) - blur(pm, 3.)), 0, 1)[..., None]; base *= 1 + ph * .5
    base = np.where(bt[..., None], rgb(17, 17, 21), base); base = np.where((idm == 6)[..., None], rgb(13, 13, 17), base); rough = np.where(bt, .30, .66 + wv * .012)
    down = lambda im: im.reshape(at.size, 2, at.size, 2, -1).mean((1, 3)); col = dilate(base.astype('f4'), mask, 10); nd = dilate(nor.astype('f4'), mask, 10); rd = dilate(rough[..., None].astype('f4'), mask, 10); r1 = down(rd); save_png(G + '/textures/shirt_color.png', L2S(down(col))); save_png(G + '/textures/shirt_normal.png', nrm(down(nd)) * .5 + .5); save_png(G + '/textures/shirt_mr.png', np.concatenate([np.ones_like(r1), r1, np.zeros_like(r1)], -1))
def shirt_low():
    """all shirt pieces: V, F, UV, N, label"""
    d = np.load(T + '/shirt.npz'); V, F, U, N, lab = [], [], [], [], []; o = 0
    def add(nm, side, lb):
        nonlocal o; v, f, n, u = d[nm + '_V'], d[nm + '_F'], d[nm + '_N'], d[nm + '_uv']
        if nm == 'torso': k = d['torso_keep']; f, n, u = f[k], n[k], u[k]; q = np.unique(f); re = np.full(len(v), -1); re[q] = np.arange(len(q)); v, f = v[q], re[f]
        if side < 0: v = v * MIR; f = f[:, ::-1]; n = n[:, ::-1] * MIR; u = u[:, ::-1]
        V.append(v); F.append(f + o); N.append(n); U.append(u); lab.append(np.array([lb] * len(f))); o += len(v)
    add('torso', 1, 'torso'); add('btn', 1, 'button')
    for s in (1, -1): add('collar', s, 'collar'); add('band', s, 'band'); add('screen', s, 'screen'); add('floor', s, 'floor')
    add('cuff_l', 1, 'cuff_l'); add('cuff_r', -1, 'cuff_r'); return np.concatenate(V), np.concatenate(F), np.concatenate(U), np.concatenate(N), np.concatenate(lab)
if __name__ == '__main__':
    from gala_jacket_tex import preview, soup
    if 'preview' not in sys.argv: main()
    V, F, UV, N, lab = shirt_low(); v, i, u, n = soup(V, F, UV, N); print('shirt quads', len(F), {str(k): int((lab == k).sum()) for k in np.unique(lab)}); X = G + '/textures/shirt_'; preview(T + '/outfit.gltf', [dict(name='hero_shirt_black', V=v, F=i, uv=u, N=n, tex=X + 'color.png', normal=X + 'normal.png', mr=X + 'mr.png', color=(1, 1, 1), rough=1., metal=1.)])
