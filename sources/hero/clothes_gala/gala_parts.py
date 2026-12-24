# Lapels, collar, lining, shirt, collar of the shirt, cuffs (design pose). Every part: dict(name, V, F(quads, outward), rows/cols grid) -> used by preview, baking and export.
from gala_shell import *
from gala_sub import *
def make_ctx():
    s = shell(); V, F = s['V'], s['F']; nT = s['nT']; F = F.copy(); F[nT:] = F[nT:, ::-1]        # torso and sleeves both outward
    sub = Sub(F, len(V), 2); H = sub.apply(sub.fit(V)); s.update(F=F, sub=sub, H=H, HN=vnormals(H, sub.F)); s['bvh'] = BVHTree.FromPolygons([tuple(v) for v in H], [tuple(int(i) for i in f) for f in sub.F]); s['bvhT'] = BVHTree.FromPolygons([tuple(v) for v in H], [tuple(int(i) for i in f) for f in sub.F[sub.par < nT]]); return s
def front_hit(ctx, x, z):
    """point and normal of the jacket front at (x,z) seen from the front; beyond the edge the nearest edge point is continued"""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); P = np.zeros(x.shape + (3,)); N = np.zeros(x.shape + (3,))
    for i in np.ndindex(x.shape):
        h = ctx['bvhT'].ray_cast(Vector((x[i], -.6, z[i])), Vector((0, 1, 0)))
        if h[0] is not None and h[0].y < .03 and x[i] >= xroll(z[i]) + .002: P[i] = h[0]; N[i] = h[1]
        else:
            q = ctx['bvhT'].ray_cast(Vector((float(xroll(z[i])) + .003, -.6, z[i])), Vector((0, 1, 0)))
            q = q if q[0] is not None else ctx['bvhT'].find_nearest(Vector((x[i], -.12, z[i]))); n = np.array(q[1]); p = np.array(q[0]); N[i] = n; P[i] = [x[i], p[1] - (n[0] * (x[i] - p[0]) + n[2] * (z[i] - p[2])) / min(n[1], -.35) * .8, z[i]]
    return P, nrm(N)
G0 = np.array([.0605, 1.505]); LP = np.array([.1085, 1.4615]); G1 = G0 + .60 * (LP - G0); GC = G1 + .029 * nrm(np.array([.80, .60]))
def grid_part(name, P, flip=False): P = np.asarray(P); ni, nj = P.shape[:2]; return dict(name=name, V=P.reshape(-1, 3).copy(), F=grid_faces(ni, nj, flip=flip), ni=ni, nj=nj)
def lapel(ctx, ns=14):
    s = np.linspace(0, 1, ns + 1); zr = 1.092 + s * (G0[1] - 1.092); xr = xroll(zr); b = np.array([.046, 1.086]); so = s ** .96; out = b + (LP - b) * so[:, None]; nn = np.array([LP[1] - b[1], -(LP[0] - b[0])]); nn = nn / np.linalg.norm(nn); out = out + nn * (.0035 * np.sin(np.pi * s) ** 1.2)[:, None]; roll = np.stack([xr, zr], 1)
    lift = np.interp(s, [0, .15, .5, .85, 1], [.0022, .0042, .0055, .0065, .0065]); cols = [(-1, .020, -.0045), (-1, .005, -.0042), (-1, -.0035, -.0005), (.035, 0, 1.), (.25, 0, .98), (.5, 0, .80), (.77, 0, .66), (1., 0, .60), (.997, 0, 0)]
    P = np.zeros((ns + 1, len(cols), 3)); 
    for c, (t, dx, h) in enumerate(cols):
        q = roll + np.array([dx, 0]) if t < 0 else roll + (out - roll) * t; pt, n = front_hit(ctx, q[:, 0], q[:, 1]); hh = np.full(ns + 1, h) if t < 0 else lift * h
        if c == len(cols) - 1: hh = np.full(ns + 1, -.0006)
        P[:, c] = pt + n * hh[:, None]
    P[:, 2] = P[:, 2] * .5 + (P[:, 1] + P[:, 3]) / 2 * .5 + np.array([-.003, -.001, 0]) * np.clip(lift / .0055, .4, 1)[:, None]
    # thin wall along the free top edge of the tip
    p = grid_part('lapel', P[:, :], flip=False); return p
def collar(ctx, ns=12):
    """left half of the collar; row 0 = gorge / notch edge, last row = centre back"""
    g0, gn = front_hit(ctx, np.array([G0[0]]), np.array([G0[1]])); f0 = g0[0] + gn[0] * .0060
    fold = np.array([f0, [.0665, -.066, 1.541], [.0785, -.021, 1.579], [.0715, .013, 1.5885], [.0435, .0375, 1.590], [0, .0445, 1.590]]); 
    q1 = front_hit(ctx, np.array([GC[0]]), np.array([GC[1]]))[0][0]; edge = np.array([q1, [.1175, -.052, 1.541], [.1190, -.008, 1.560], [.0985, .043, 1.5555], [.0535, .0665, 1.5475], [0, .0715, 1.5445]])
    # the outer edge seen from the front starts at the notch corner; inside of the leaf row 0 follows the gorge seam
    u = np.linspace(0, 5, ns + 1); Fo, Ed = catmull(fold, u), catmull(edge, u); Fo[-1, 0] = Ed[-1, 0] = 0; T_ = np.array([.03, .26, .52, .78, 1.]); rows = []
    down = lambda: None
    for k in range(ns + 1):
        a, b = Fo[k], Ed[k]; side = nrm(b - a); cen = np.array([0, -.03, a[2]]); outd = nrm((a - cen) * [1, 1, 0]); up = np.array([0, 0, 1.])
        leaf = [a + (b - a) * t + (outd * .5 + up * .9) * .010 * np.sin(np.pi * t) ** .8 * np.interp(k / ns, [0, .17, .45, 1], [0, .5, 1, 1]) for t in T_]
        sh = np.interp(k, [0, 1, 2, 4, 6], [.18, .30, .52, .85, 1.]); st = [a - outd * .0055 - up * .030 * sh, a - outd * .0045 - up * .012 * sh, a - outd * .0012 + up * .0008]; rows.append(st + leaf)
    P = np.array(rows)
    pts = [G0 + (G1 - G0) * t for t in (.03, .5)] + [G1, G1 + (GC - G1) * .5, GC]; h, n = front_hit(ctx, np.array([p[0] for p in pts]), np.array([p[1] for p in pts])); P[0, 3:] = h + n * np.array([.0055, .0050, .0046, .0043, .0040])[:, None]
    P[0, 2] = f0 + [-.0035, 0, 0]; P[0, 1] = f0 + [.0015, .0050, -.0012]; P[0, 0] = f0 + [.0075, .0085, -.0030]
    # keep the leaf above the jacket
    for k in range(1, ns + 1):
        for c in range(3, P.shape[1]):
            d, dr = sdist(P[k, c][None], ctx['bvhT']); want = np.interp(c, [3, 7], [.0075, .0040]); 
            if d[0] < want: P[k, c] += dr[0] * (want - d[0])
    for _ in range(2): P[1:-1, 3:] = P[1:-1, 3:] * .6 + (P[:-2, 3:] + P[2:, 3:]) * .2
    P[-1, :, 0] = 0
    low = P[:, -1].copy(); q = [ctx['bvhT'].find_nearest(Vector(p)) for p in low]; low = np.array([np.array(a[0]) + (np.array(p) - np.array(a[0])) * .0 - nrm(np.array(a[1])) * .0006 for a, p in zip(q, low)]); low[-1, 0] = 0
    return grid_part('collar', np.concatenate([P, low[:, None]], 1), flip=False)
def lining(ctx, rows=8):
    """inside of the skirt and front edges: offset copy of the lower cage rows, joined to the hem"""
    V, L = ctx['V'], ctx['L']; N = vnormals(V, ctx['F'][:ctx['nT']]); I = L[:rows + 1]; P = V[I] - N[I] * .0035; ni, nj = I.shape
    P[0] = V[L[0]] - N[L[0]] * .0032 + (V[L[1]] - V[L[0]]) * .03; P[:, 0] = V[I[:, 0]] - N[I[:, 0]] * .0032 + (V[I[:, 1]] - V[I[:, 0]]) * .04
    return grid_part('lining', P, flip=True)
def edge_wall(ctx, rows=8):
    """thin wall between shell and lining along front edge and hem"""
    V, L = ctx['V'], ctx['L']; li = lining(ctx, rows)['V'].reshape(rows + 1, -1, 3); a = np.concatenate([V[L[rows:0:-1, 0]], V[L[0]]]); b = np.concatenate([li[rows:0:-1, 0], li[0]]); return grid_part('edge', np.stack([a, b], 1), flip=True)
if __name__ == '__main__':
    t0 = time.time(); c = make_ctx(); print('ctx', round(time.time() - t0, 1)); la = lapel(c); co = collar(c); li = lining(c); ed = edge_wall(c); print('parts', round(time.time() - t0, 1)); mir = lambda P: P * [-1, 1, 1]; W = dict(color=(.86, .87, .88), rough=.65); K = dict(color=(.02, .022, .035), rough=.35)
    parts = []
    def both(p, **kw):
        parts.append(dict(name=p['name'], V=p['V'], F=p['F'], **kw)); parts.append(dict(name=p['name'] + '_r', V=mir(p['V']), F=p['F'][:, ::-1], **kw))
    both(dict(name='shell', V=c['H'], F=c['sub'].F), **W); both(la, **K); both(co, **W); both(li, color=(.25, .26, .3), rough=.5); both(ed, **W)
    bn = vnormals(D, bodyF); hd = BWN[:, [BI['head'], BI['neck_01']]].sum(1) + WH; shead = bodyF[(hd[bodyF] > .5).all(1)]; dark = bodyF[~(hd[bodyF] > .5).all(1) & ~((WA[bodyF] > .3).any(1) & (D[bodyF][:, :, 2].min(1) > 1.0))]
    parts += [dict(name='skin', V=D, F=shead, color=(.75, .5, .38)), dict(name='under', V=D + bn * .004, F=dark, color=(.03, .032, .045), rough=.8)]
    write_gltf(T + '/parts.gltf', parts)
