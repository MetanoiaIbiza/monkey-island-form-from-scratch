# White jacket: welded cage of both halves, UVs, folds, textures. python gala_jacket.py -> tmp/jacket.npz + textures/jacket_*.png
from gala_parts import *
from gala_uv import *
os.makedirs(G + '/textures', exist_ok=True)
TEX = 1024; SS = 2
MIR = np.array([-1., 1, 1])

def full_cage(ctx):
    """left + mirrored right half, welded along the centre back above the vent. returns V, F, info per face"""
    V, F, L, BK, SL, nT = ctx['V'], ctx['F'], ctx['L'], ctx['BK'], ctx['SL'], ctx['nT']; n = len(V); VR = V * MIR; vent = 4   # rows 0..vent-1 are split
    mapR = np.arange(n) + n; seam = np.concatenate([L[vent:, JC], BK[1:, -1]]); mapR[seam] = seam; FR = mapR[F[:, ::-1]]; VV = np.concatenate([V, VR]).copy(); N = vnormals(V, F)
    for i in range(vent):     # left panel lies over the right one
        k = L[i, JC]; f = np.interp(i, [0, vent - 1, vent], [1, .9, 0]); VV[k] = V[k] + [-.016 * f, .0022 * f, 0]; VV[k + n] = V[k] + [.020 * f, -.0030 * f, 0]
        k2 = L[i, JC - 1]; VV[k2] += [0, .0010 * f, 0]; VV[k2 + n] += [0, -.0012 * f, 0]
    used = np.unique(np.concatenate([F.ravel(), FR.ravel()])); re = np.full(2 * n, -1); re[used] = np.arange(len(used)); return VV[used], re[np.concatenate([F, FR])], re, n
def shell_uv(ctx):
    """metre coordinates of the left half: torso vertices and sleeve corners"""
    V, L, FRo, BK, SL = ctx['V'], ctx['L'], ctx['FR'], ctx['BK'], ctx['SL']; n = len(V); jm = JF + JS // 2; T2 = np.full((n, 2), np.nan); lo = V[L]; a, b = arcs(lo); v = a - a[NA:NA + 1]; vv = v.mean(1, keepdims=True) * .5 + v * .5; w = 1 - np.linspace(0, 1, NA + 1)[:, None]; vv = np.where(np.arange(NA + 1)[:, None] >= NA, 0, vv); T2[L] = np.stack([b - b[:, [jm]], vv], -1)
    up = V[FRo]; a, b = arcs(up); j0 = JF // 2; base = T2[FRo[0]]; u = b - b[:, [j0]] + base[j0, 0]; w = np.clip(np.arange(NU + 1) / 2., 0, 1)[:, None]; u = base[None, :, 0] * (1 - w) + u * w; vv = a.mean(1, keepdims=True); T2[FRo[1:]] = np.stack([u, np.repeat(vv, JF + 1, 1)], -1)[1:]
    top = T2[FRo[-1]].copy(); up = V[BK]; a, b = arcs(up); base = T2[BK[0]]; j0 = BK.shape[1] - 1; u = b - b[:, [j0]] + base[j0, 0]; u = base[None, :, 0] * (1 - w) + u * w; bk = np.stack([u, np.repeat(a.mean(1, keepdims=True), BK.shape[1], 1)], -1)
    return T2, top, bk
def corner_uvs(ctx):
    """per face corner (metres): torso faces, sleeve faces; sleeve columns are cut under the arm"""
    T2, top, bk = shell_uv(ctx); F, nT, L, FRo, BK, SL, V = ctx['F'], ctx['nT'], ctx['L'], ctx['FR'], ctx['BK'], ctx['SL'], ctx['V']; tb = {}
    for i in range(BK.shape[0]):
        for j in range(BK.shape[1]): tb[int(BK[i, j])] = bk[i, j]
    for i, k in enumerate(BK[0]): tb[int(k)] = T2[k]
    Ut = np.zeros((nT, 4, 2)); nl = NA * JC; nf = NU * JF
    for f in range(nT):
        for c in range(4): k = int(F[f, c]); Ut[f, c] = tb[k] if f >= nl + nf else T2[k]
    ns = SL.shape[1]; cut = 2 * NU + JS // 2; R = V[SL]; R = np.roll(R, -cut, 1); R = np.concatenate([R, R[:, :1]], 1); a, b = arcs(R); r0 = 5; circ = b[:, -1:]; mid = b - circ / 2; ref = circ[r0:].mean(); u = np.linspace(-.5, .5, ns + 1)[None] * np.maximum(circ, 0) * .5 + mid * .5; vsl = -(a - a[r0:r0 + 1]); v = vsl.copy(); v[r0:] = vsl[r0:].mean(1, keepdims=True) * .6 + vsl[r0:] * .4; u[:r0] = u[r0] * (.35 + .65 * (np.arange(r0) / r0)[:, None]) * .0 + u[r0]
    SU = np.stack([u, v], -1); Us = np.zeros((len(F) - nT, 4, 2)); q = lambda i, j: SU[i, j]
    for f in range(len(F) - nT):
        i, j = divmod(f, ns); jj = (j - cut) % ns; quad = [(i, jj), (i, jj + 1), (i + 1, jj + 1), (i + 1, jj)][::-1]
        for c, (r, k) in enumerate(quad): Us[f, c] = SU[r, k]
    return Ut, Us, SU, cut

from gala_folds import sleeve_folds, torso_folds, noise2
CUT = 2 * NU + JS // 2
def corner_normals(V, F, grp=None):
    grp = np.zeros(len(F), int) if grp is None else np.asarray(grp); a, b, c, d = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]], V[F[:, 3]]; fn = np.cross(c - a, d - b); g = grp.max() + 1; key = F * g + grp[:, None]; A = np.zeros((len(V) * g, 3))
    for k in range(4): np.add.at(A, key[:, k], fn)
    return nrm(A[key])
def bilinear_sub(F, k):
    """like Sub, but straight: positions between the corners"""
    N = 2 ** k; x = np.linspace(0, 1, N + 1); s, t = np.meshgrid(x, x); w = np.stack([(1 - s) * (1 - t), s * (1 - t), s * t, (1 - s) * t], -1); return w      # (N+1,N+1,4)
class GridSub:
    """(faces, k) grid with own vertices per face (no welding); G as in Sub"""
    def __init__(s, F, k): N = 2 ** k; s.w = bilinear_sub(F, k); s.F = np.asarray(F); s.k = k; s.G = np.arange(len(F) * (N + 1) ** 2).reshape(len(F), N + 1, N + 1)
    def corner(s, A): return np.einsum('tsc,fcd->ftsd', s.w, A).reshape(-1, A.shape[-1])
def ao_rays(P, N, bvh, nray=40, dmax=.11, off=.0016, seed=1, pw=.8):
    r = np.random.default_rng(seed); u = (np.arange(nray) + .5) / nray; ph = np.arange(nray) * 2.399963; rad = np.sqrt(u); L = np.stack([rad * np.cos(ph), rad * np.sin(ph), np.sqrt(1 - u)], 1); up = np.where(np.abs(N[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); t = nrm(np.cross(up, N)); b = np.cross(N, t); rot = r.uniform(0, 2 * np.pi, len(P)); c, s = np.cos(rot), np.sin(rot); t, b = t * c[:, None] + b * s[:, None], b * c[:, None] - t * s[:, None]; out = np.empty(len(P)); O = P + N * off; rc = bvh.ray_cast
    for i in range(len(P)):
        Ds = L @ np.stack([t[i], b[i], N[i]]); o = Vector(O[i]); q = 0.
        for d in Ds.tolist():
            h = rc(o, d, dmax)[3]
            if h is not None: q += (1 - h / dmax) ** pw
        out[i] = 1 - q / nray
    return out
def under_scene(full=False):
    """shirt front, neck and hips (body moved out a little) so that the shadows fall on something; full = everything dark that is not covered (preview only)"""
    nn = vnormals(D, bodyF); k = (BWN[:, BI['head']] < .5) & (WH < .5); f = bodyF[k[bodyF].all(1)]
    if not full: c = D[f].mean(1); f = f[((WA[f] < .02).all(1)) & ((c[:, 2] < 1.03) | ((abs(c[:, 0]) < .115) & (c[:, 1] < -.04)) | ((c[:, 2] > 1.50) & (abs(c[:, 0]) < .075)))]
    return D + nn * .005, f
def clear_over(P, bvh, cols, gap, n=5, it=6):
    """grid piece P (ni,nj,3): push the columns cols[0]..cols[1] away from the surface until sampled points keep the gap (gap may vary per column)"""
    c0, c1 = cols; x = np.linspace(0, 1, n); s, t = np.meshgrid(x, x); w = np.stack([(1 - s) * (1 - t), s * (1 - t), s * t, (1 - s) * t], -1).reshape(-1, 4); gap = np.broadcast_to(np.asarray(gap, float), (P.shape[1],))
    for _ in range(it):
        mv = np.zeros(P.shape); mw = np.zeros(P.shape[:2]); worst = 0
        for i in range(P.shape[0] - 1):
            for j in range(c0, c1):
                Q = np.stack([P[i, j], P[i, j + 1], P[i + 1, j + 1], P[i + 1, j]]); g = np.array([gap[j], gap[j + 1], gap[j + 1], gap[j]]); X = w @ Q; G_ = w @ g
                for k, x_ in enumerate(X):
                    q, no, _, r = bvh.find_nearest(Vector(x_)); no = np.array(no); d = (x_ - np.array(q)) @ no; d = r if d > 0 else -r; need = G_[k] - d
                    if need > 0:
                        worst = max(worst, need)
                        for (a, b_), ww in zip(((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)), w[k]):
                            if ww * need > mw[a, b_] and ww > .15: mw[a, b_] = ww * need; mv[a, b_] = no * need * min(1, ww * 1.6)
        P = P + mv
        if worst < .0004: break
    return P, worst
def bvh_of(parts):
    V, T_, o = [], [], 0
    for v, f in parts: f = tri(np.asarray(f)); V.append(np.asarray(v)); T_.append(f + o); o += len(v)
    return BVHTree.FromPolygons([tuple(x) for x in np.concatenate(V)], [tuple(int(i) for i in x) for x in np.concatenate(T_)])

def disc(c, n, up, r, h, seg=10, bevel=.25, dome=.0):
    """button / stud: rings of quads (centre fan as degenerate quads); returns grid (rows, seg+1, 3) with uv in the unit square"""
    n = nrm(np.asarray(n, float)); u = nrm(np.cross(up, n)); v = np.cross(n, u); a = np.linspace(0, 2 * np.pi, seg + 1); ring = lambda rr, hh: c + (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v) * rr + n * hh
    P = np.stack([ring(r, 0), ring(r, h * (1 - bevel)), ring(r * .88, h), ring(r * .02, h - dome)]); U = np.stack([np.stack([.5 + np.cos(a) * q * .5, .5 + np.sin(a) * q * .5], 1) for q in (1., .97, .84, .02)]); return P, U
def grid_piece(P, uv, flip=False): ni, nj = P.shape[:2]; F = grid_faces(ni, nj, flip=flip); return P.reshape(-1, 3), F, uv.reshape(-1, 2)[F]

def jacket(k=3):
    ctx = make_ctx(); VV, FF, re, nV0 = full_cage(ctx); mF, nT = len(ctx['F']), ctx['nT']; mT = np.concatenate([np.arange(nT), mF + np.arange(nT)]); mS = np.arange(nT, mF); nv = len(VV); ns = ctx['SL'].shape[1]
    sub = Sub(FF, nv, k); C = sub.fit(VV); H = sub.apply(C); HN = vnormals(H, sub.F); print('hi', len(H))
    # displacement
    d = np.zeros(len(H)); rows, a = ctx['info']; phi = np.degrees(a); phi = np.concatenate([phi, [phi[0] + np.sign(phi[1] - phi[0]) * 360]]); SL = ctx['SL']; d1 = nrm(EL - SH); nr = SL.shape[0]; sv = np.zeros(SL.shape); ul = np.linalg.norm(EL - SH); fl = np.linalg.norm(WR - EL); ss = np.linspace(.128, ul + .885 * fl, nr - 5)
    for i in range(nr): sv[i] = (ctx['V'][SL[i]] - SH) @ d1 if i < 5 else ss[i - 5]
    sv = np.concatenate([sv, sv[:, :1]], 1); w = bilinear_sub(None, k); at_ = np.zeros((mF - nT, 4, 2))
    for f in range(mF - nT): i, j = divmod(f, ns); at_[f] = [(phi[j], sv[i + 1, j]), (phi[j + 1], sv[i + 1, j + 1]), (phi[j + 1], sv[i, j + 1]), (phi[j], sv[i, j])]
    A = np.einsum('tsc,fcd->ftsd', w, at_); fs = 1.4 * sleeve_folds(A[..., 0].ravel(), A[..., 1].ravel()); top = np.exp(-((np.abs(((A[..., 0].ravel() + 180) % 360) - 180)) / 75) ** 4)
    d[sub.G[mS].ravel()] = fs; d[sub.G[mS + mF][:, :, ::-1].ravel()] = fs if True else 0
    # right half: faces are mirrored with reversed corner order -> grid (t,s) of the mirror face equals (s,t) swapped; use positions instead
    from mathutils.kdtree import KDTree
    ids = np.unique(sub.G[mS]); kd = KDTree(len(ids)); [kd.insert(Vector(H[i]), int(i)) for i in ids]; kd.balance(); rid = np.unique(sub.G[mS + mF]); d[rid] = [d[kd.find(Vector(H[i] * MIR))[1]] for i in rid]
    tid = np.unique(sub.G[mT]); q = H[tid]; th = np.degrees(np.arctan2(q[:, 0], -(q[:, 1] - YC))); d[tid] = 1.35 * torso_folds(th, q[:, 2]) * smoothstep(1.56, 1.42, q[:, 2])
    H2 = H + HN * d[:, None]; HN2 = vnormals(H2, sub.F)
    lap = np.concatenate([sub.F[:, [i, (i + 1) % 4]] for i in range(4)]); dg_ = np.maximum(np.bincount(lap.ravel(), minlength=len(H)), 1); bl = d.copy()
    for _ in range(26): bl = (np.bincount(lap[:, 0], bl[lap[:, 1]], len(H)) + np.bincount(lap[:, 1], bl[lap[:, 0]], len(H))) / dg_
    cav = bl - d       # positive in the valleys
    # low mesh: cage vertices on the surface, moved by the wide part of the folds
    acc = np.zeros(nv); cnt = np.zeros(nv); N = 2 ** k; h = N // 2 + 1
    for c, (sl, tl) in enumerate(((slice(0, h), slice(0, h)), (slice(N + 1 - h, None), slice(0, h)), (slice(N + 1 - h, None), slice(N + 1 - h, None)), (slice(0, h), slice(N + 1 - h, None)))): g = d[sub.G[:, tl, sl]].reshape(len(FF), -1); np.add.at(acc, FF[:, c], g.mean(1)); np.add.at(cnt, FF[:, c], 1)
    dl = acc / np.maximum(cnt, 1); LP_ = H[:nv] + HN[:nv] * dl[:, None]; LN = HN[:nv]
    return dict(ctx=ctx, sub=sub, H=H2, HN=HN2, H0=H, V=LP_, N=LN, F=FF, mT=mT, mS=mS, mF=mF, nT=nT, d=d, ph=A, cav=cav)

def cuff_turn(J):
    """inside of the sleeve end: goes 3.5 cm up the sleeve"""
    SL = J['ctx']['SL']; V, N = J['V'], J['N']; re = J['re']; r = re[SL]; e = V[r[-1]]; n = N[r[-1]]; up1 = nrm(V[r[-2]] - V[r[-1]]); a = e; b = e - n * .0022 + up1 * .0008; c = V[r[-2]] * .6 + V[r[-1]] * .4 - N[r[-2]] * .0045; P = np.stack([a, b, c]); P = np.concatenate([P, P[:, :1]], 1); return P
def buttons(J, ctx):
    """front button (right side of the wearer), three on each sleeve"""
    out = []; p, n = front_hit(ctx, np.array([.0635]), np.array([1.098])); P, U = disc(p[0] * MIR + n[0] * MIR * .0004, n[0] * MIR, np.array([0, 0, 1.]), .0088, .0036, 12); out.append(('front', P, U))
    H, N, ph = J['H'], J['HN'], J['ph']; G_ = J['sub'].G[J['mS']]; pt = ph.reshape(-1, 2); gid = G_.ravel()
    for i, s_ in enumerate((.4715, .4590, .4465)):
        k = np.argmin(((((pt[:, 0] + 62 + 180) % 360) - 180) / 100) ** 2 + ((pt[:, 1] - s_) / .03) ** 2); c = H[gid[k]]; n = N[gid[k]]; P, U = disc(c + n * .0002, n, nrm(EL - WR), .0068, .0030, 9); out.append(('cuff%d' % i, P, U))
    return out
def uv_front(J, Ut):
    """(x,z) seen from the front -> chart metres of the left half"""
    sub = J['sub']; fs = np.concatenate([np.arange(NA * JC), NA * JC + np.arange(NU * JF)]); fs = fs[J['H0'][sub.G[fs][:, 4, 4]][:, 1] < -.02]; w = sub.G.shape[1]; st = bilinear_sub(None, sub.k); uvh = np.einsum('tsc,fcd->ftsd', st, Ut[fs]).reshape(-1, 2); X = J['H0'][sub.G[fs].ravel()][:, [0, 2]]
    def f(q):
        q = np.atleast_2d(q); o = np.zeros((len(q), 2))
        for i, p in enumerate(q):
            d = ((X - p) ** 2).sum(1); k = np.argsort(d)[:14]; A = np.c_[X[k] - p, np.ones(14)]; w = np.exp(-d[k] / (d[k][6] + 1e-9))[:, None]; o[i] = np.linalg.lstsq(A * w, uvh[k] * w, rcond=None)[0][2]
        return o
    return f

def uv_th(J, Ut):
    sub = J['sub']; nT = J['nT']; st = bilinear_sub(None, sub.k); uvh = np.einsum('tsc,fcd->ftsd', st, Ut[:nT]).reshape(-1, 2); q = J['H0'][sub.G[np.arange(nT)].ravel()]; th = np.degrees(np.arctan2(q[:, 0], -(q[:, 1] - YC))); k_ = (q[:, 2] < 1.40); X = np.stack([th * .19 * np.pi / 180, q[:, 2]], 1)[k_]; uvh = uvh[k_]
    def f(pts, n=1):
        pts = np.asarray(pts, float); pts = np.stack([np.interp(np.linspace(0, len(pts) - 1, (len(pts) - 1) * n + 1), np.arange(len(pts)), pts[:, i]) for i in (0, 1)], 1); o = np.zeros((len(pts), 2))
        for i, p in enumerate(pts * [.19 * np.pi / 180, 1]):
            d = ((X - p) ** 2).sum(1); k = np.argsort(d)[:16]; A = np.c_[X[k] - p, np.ones(16)]; w = np.exp(-d[k] / (d[k][7] + 1e-9))[:, None]; o[i] = np.linalg.lstsq(A * w, uvh[k] * w, rcond=None)[0][2]
        return o
    return f
def textures(J, pieces, pk, uvs, name='jacket', n=TEX, ss=SS):
    from PIL import Image, ImageDraw, ImageFilter
    N = n * ss; at = Atlas(n, ss); sub = J['sub']; t0 = time.time()
    # ambient occlusion on the fine mesh
    ctx = J['ctx']; und = under_scene(); la, co = pieces['lapel'], pieces['collar']; m2 = [(p['V'], p['F']) for p in (la, co)]; m2 += [(v * MIR, f[:, ::-1]) for v, f in m2]; f4 = sub.F[sub.par % 1 == 0]; scene = bvh_of([(J['H'], sub.F), und] + m2); used = np.unique(np.concatenate([sub.G[J['mT']].ravel(), sub.G[J['mS']].ravel()])); ao = np.ones(len(J['H'])); ao[used] = ao_rays(J['H'][used] , J['HN'][used], scene, 30); print('ao', round(time.time() - t0, 1))
    e = np.concatenate([sub.F[:, [i, (i + 1) % 4]] for i in range(4)]); dg = np.maximum(np.bincount(e.ravel(), minlength=len(ao)), 1); aon = ao.copy(); aon[np.setdiff1d(np.arange(len(ao)), used)] = 1
    for _ in range(3): aon = aon * .4 + .6 * (np.bincount(e[:, 0], aon[e[:, 1]], len(ao)) + np.bincount(e[:, 1], aon[e[:, 0]], len(ao))) / dg
    J['ao'] = aon; LNc = J['N'][J['F']]; UV = np.zeros((len(J['F']), 4, 2)); UV[J['mT'][:J['nT']]] = uvs['tl']; UV[J['mT'][J['nT']:]] = uvs['tr'][:, ::-1]; UV[J['mS']] = uvs['sl']
    bake(at, J['V'], LNc, J['F'], UV, sub, J['H'], J['HN'], tag=1, attrs={'ao': np.stack([aon, J['cav']], 1)}, faces=np.concatenate([J['mT'], J['mS']])); print('bake', round(time.time() - t0, 1))
    for nm, tag in (('lapel', 2), ('collar', 3), ('lining', 4), ('edge', 3), ('cuffin', 4), ('btn', 5), ('btc', 5)):
        p = pieces[nm]; g = GridSub(p['F'], 2); P = g.corner(p['V'][p['F']]); Nn = nrm(g.corner(p['N'])); a_ = ao_rays(P, Nn, scene, 24, off=.0012) if tag != 5 else np.ones(len(P)); bake(at, p['V'], p['N'], p['F'], uvs[nm], g, P, Nn, tag=tag, attrs={'ao': np.stack([a_, a_ * 0], 1)})
    print('small parts', round(time.time() - t0, 1)); return at
def height_layer(N): from PIL import Image; return Image.new('F', (N, N), 0.)
def draw_lines(N, items, scale):
    """items: (uv polyline 0..1, width m, value) -> array; antialiased by drawing larger"""
    from PIL import Image, ImageDraw
    im = Image.new('L', (N, N), 0); d = ImageDraw.Draw(im)
    for uv, w, v in items: q = [(float(p[0]) * N, float(1 - p[1]) * N) for p in uv]; d.line(q, fill=int(v * 255), width=max(1, int(round(w * scale * N))), joint='curve')
    return np.asarray(im, 'f4')[::-1] / 255
def blur(a, r):
    from scipy.ndimage import gaussian_filter
    return a if r <= 0 else gaussian_filter(np.asarray(a, 'f4'), r, mode='nearest', truncate=3.)
def poly_mask(N, uv):
    from PIL import Image, ImageDraw
    im = Image.new('L', (N, N), 0); ImageDraw.Draw(im).polygon([(float(p[0]) * N, float(1 - p[1]) * N) for p in uv], fill=255); return np.asarray(im, 'f4')[::-1] / 255
def add_height(nor, h, m_per_px):
    """tangent space normals bent by a height field (metres)"""
    gy, gx = np.gradient(h); n = nor.copy(); n[..., 0] -= gx / m_per_px * nor[..., 2]; n[..., 1] -= gy / m_per_px * nor[..., 2]; return nrm(n)
