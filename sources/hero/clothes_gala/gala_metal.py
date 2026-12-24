# Pendant (bolo) on a cord, steel watch and silver rings: geometry in the design pose, one shared small texture (colour, normal, roughness/metal)
from gala_form import *
from gala_sub import save_png, TRI, dilate
from mathutils.bvhtree import BVHTree
import sys
A = 1024      # size of the atlas in the painting, saved with OUT pixels
OUT = 1024
REG = dict(dial=(0, 0, 384, 384), pend=(384, 0, 768, 384), signet=(768, 0, 1024, 256), link=(768, 256, 1024, 384), cord=(0, 392, 1024, 424), steel=(0, 432, 1024, 496), sband=(0, 504, 512, 600), dark=(0, 608, 512, 704), layer=(0, 712, 512, 808), plain=(0, 816, 512, 880), tip=(0, 888, 512, 952), plate=(520, 504, 776, 760), backs=(784, 504, 1016, 632), clasp=(784, 640, 1016, 760))
def ruv(k, u, v): x0, y0, x1, y1 = REG[k]; u, v = np.broadcast_arrays(u, v); p = 1.5; return np.stack([(x0 + p + (x1 - x0 - 2 * p) * u) / A, (y0 + p + (y1 - y0 - 2 * p) * v) / A], -1)

# ---------- mesh helpers ----------
class Mesh:
    def __init__(s): s.V = []; s.F = []; s.U = []; s.g = []; s.n = 0; s.k = 0; s.W = []
    def add(s, V, F, U, W=None, smooth=40.):
        """V (n,3), F (m,4), U (m,4,2); W: weights (n,53) or one row"""
        s.V.append(V); s.F.append(np.asarray(F) + s.n); s.U.append(U); s.g.append(np.full(len(F), smooth)); s.n += len(V); s.W.append(None if W is None else np.broadcast_to(W, (len(V), len(bones)))); s.k += 1
    def out(s): V = np.concatenate(s.V); F = np.concatenate(s.F); return V, F, np.concatenate(s.U), auto_normals(V, F, np.concatenate(s.g)), (np.concatenate(s.W) if s.W[0] is not None else None)
def auto_normals(V, F, deg):
    """corner normals: area weighted mean over the neighbours that lie within the angle"""
    a, b, c, d = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]], V[F[:, 3]]; an = np.cross(c - a, d - b); un = nrm(an); key = np.unique(np.round(V * 2e5).astype('i8'), axis=0, return_inverse=True)[1].ravel(); at = {}
    for i, f in enumerate(F):
        for v in {int(key[x]) for x in f}: at.setdefault(v, []).append(i)
    N = np.zeros((len(F), 4, 3)); cs = np.cos(np.radians(deg))
    for i, f in enumerate(F):
        for k in range(4): q = at[int(key[f[k]])]; j = [x for x in q if un[x] @ un[i] > min(cs[i], cs[x]) - 1e-9] or [i]; N[i, k] = an[j].sum(0)
    return nrm(N)
def orient(V, F, U, ref):
    """turn faces so that they look away from ref (point or function of the face centres)"""
    c = V[F].mean(1); n = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); r = ref(c) if callable(ref) else np.asarray(ref); bad = (n * (c - r)).sum(1) < 0; F = F.copy(); U = U.copy(); F[bad] = F[bad][:, ::-1]; U[bad] = U[bad][:, ::-1]; return F, U
def lathe(prof, seg, c, ax, e1, uv, start=0.):
    """prof [(r,h)...] around axis ax; uv(theta 0..1, index in profile, r) -> (.,2)"""
    e1 = nrm(e1 - ax * (e1 @ ax)); e2 = np.cross(ax, e1); th = (np.arange(seg + 1) + start) / seg * 2 * np.pi; P = np.stack([c + ax * h + r * (np.cos(th)[:, None] * e1 + np.sin(th)[:, None] * e2) for r, h in prof]); U = np.stack([uv(th / (2 * np.pi), i, r) for i, (r, h) in enumerate(prof)])
    n = len(prof); V = P[:, :-1].reshape(-1, 3); F = []; UU = []
    for i in range(n - 1):
        for j in range(seg):
            k = (j + 1) % seg; f = [i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j]; u = [U[i, j], U[i, j + 1], U[i + 1, j + 1], U[i + 1, j]]
            if prof[i][0] == 0: f = [f[2], f[3], f[0], f[0]]; u = [u[2], u[3], (u[0] + u[1]) / 2, (u[0] + u[1]) / 2]
            elif prof[i + 1][0] == 0: f = [f[0], f[1], f[2], f[2]]; u = [u[0], u[1], (u[2] + u[3]) / 2, (u[2] + u[3]) / 2]
            F.append(f); UU.append(u)
    # one vertex per pole
    F = np.array(F); 
    for i, (r, h) in enumerate(prof):
        if r == 0: m = (F >= i * seg) & (F < (i + 1) * seg); F[m] = i * seg
    return V, F, np.array(UU)
def tube(P, r, seg, up, uv, ends=True):
    """round tube along the points P with radius r (number or per point)"""
    P = np.asarray(P, float); n = len(P); t = nrm(np.gradient(P, axis=0)); u = nrm(np.asarray(up) - t * (t * up).sum(1, keepdims=True)); w = np.cross(t, u); r = np.broadcast_to(r, n); th = np.arange(seg + 1) / seg * 2 * np.pi; Q = P[:, None] + r[:, None, None] * (np.cos(th)[None, :, None] * u[:, None] + np.sin(th)[None, :, None] * w[:, None]); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); V = Q[:, :-1].reshape(-1, 3); F = []; U = []
    for i in range(n - 1):
        for j in range(seg): k = (j + 1) % seg; F.append([i * seg + j, i * seg + k, (i + 1) * seg + k, (i + 1) * seg + j]); U.append([uv(s[i], j / seg), uv(s[i], (j + 1) / seg), uv(s[i + 1], (j + 1) / seg), uv(s[i + 1], j / seg)])
    F = np.array(F); ci = P[np.repeat(np.arange(n - 1), seg)] * .5 + P[np.repeat(np.arange(n - 1), seg) + 1] * .5; F, U = orient(V, F, np.array(U), lambda c: ci); return V, F, U, np.repeat(np.arange(n), seg)
def box(c, ex, ey, ez, sx, sy, h, bev, uvt, uvs, taper=0.):
    """plate: top face sx*sy at height h, bevel bev, open bottom; ex,ey in the plane, ez up"""
    q = lambda a, b, z: c + ex * a + ey * b + ez * z; x, y = sx / 2, sy / 2; t = taper; R = [[(-x - t, -y - t), (x + t, -y - t), (x + t, y + t), (-x - t, y + t)], [(-x, -y), (x, -y), (x, y), (-x, y)], [(-x + bev, -y + bev), (x - bev, -y + bev), (x - bev, y - bev), (-x + bev, y - bev)]]; Z = [0, h - bev * .7, h]; V = np.array([q(a, b, z) for r, z in zip(R, Z) for a, b in r]); F = []; U = []
    for i in range(2):
        for j in range(4): k = (j + 1) % 4; F.append([i * 4 + j, i * 4 + k, i * 4 + 4 + k, i * 4 + 4 + j]); U.append([uvs(j / 4, i / 2), uvs((j + 1) / 4, i / 2), uvs((j + 1) / 4, (i + 1) / 2), uvs(j / 4, (i + 1) / 2)] if i == 0 else [uvt(*(np.array(R[r][m]) / [sx, sy] + .5)) for r, m in ((1, j), (1, k), (2, k), (2, j))])
    F.append([8, 9, 10, 11]); U.append([uvt(*(np.array(R[2][m]) / [sx, sy] + .5)) for m in range(4)]); return V, np.array(F), np.array(U)

# ---------- measuring the arm and the fingers in the design pose ----------
JP = lambda n, t=False: (M[BI[n]] @ np.append(TAIL[BI[n]] if t else HEAD[BI[n]], 1))[:3]
def section(c, d, faces):
    """points where the plane through c with normal d cuts the faces"""
    f = tri(faces); s = (D - c) @ d; e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = e[s[e[:, 0]] * s[e[:, 1]] < 0]; r = s[e[:, 0]] / (s[e[:, 0]] - s[e[:, 1]]); return D[e[:, 0]] + (D[e[:, 1]] - D[e[:, 0]]) * r[:, None]
def support(p2, n=180, smooth=3.):
    """smoothed convex outline (angles 0..2pi around the middle) of 2D points: middle, radius per angle"""
    h = hull2(p2); c = (h.min(0) + h.max(0)) / 2; a = np.arange(n) / n * 2 * np.pi; dr = np.stack([np.cos(a), np.sin(a)], 1); q = np.concatenate([h - c, (h - c)[:1]]); R = np.zeros(n)
    for i in range(n):
        for k in range(len(h)):
            p, e = q[k], q[k + 1] - q[k]; m = np.array([[dr[i, 0], -e[0]], [dr[i, 1], -e[1]]]); 
            if abs(np.linalg.det(m)) > 1e-14:
                t, u = np.linalg.solve(m, p)
                if t > 0 and -1e-6 <= u <= 1 + 1e-6: R[i] = max(R[i], t)
    k = np.exp(-.5 * (np.minimum(a, 2 * np.pi - a) / np.radians(smooth * 2)) ** 2); k /= k.sum(); R = np.maximum(np.real(np.fft.ifft(np.fft.fft(R) * np.fft.fft(k))), R - .0002); return c, a, R

# ---------- watch ----------
WF = .990      # centre of the watch along the left forearm (1 = wrist joint)
def one(**kw): w = np.zeros(len(bones)); [w.__setitem__(BI[k], v) for k, v in kw.items()]; return w / w.sum()
def watch(m, W=None):
    W = one(lowerarm_l=.75, hand_l=.25) if W is None else W; e, w = JP('lowerarm_l'), JP('hand_l'); d = nrm(w - e); c = e + (w - e) * WF; n0 = np.array([.895, -.37, .039]); n = nrm(n0 - d * (n0 @ d)); u = nrm(np.cross(n, d)); u = u if u @ (JP('index_01_l') - JP('pinky_01_l')) < 0 else -u      # u: 12 o'clock (side of the little finger), d: 3 o'clock (towards the hand)
    sel = bodyF[(BWN[:, ARM['l']].sum(1)[bodyF] > .5).all(1)]; pts = np.concatenate([(lambda p: np.stack([(p - c) @ u, (p - c) @ n], 1))(section(c + d * s, d, sel)) for s in (-.008, 0, .008)]); cc, a, R = support(pts); wr = cc + np.stack([np.cos(a), np.sin(a)], 1) * (R + .0011)[:, None]
    top = wr[np.abs(wr[:, 0] - cc[0]) < .011][:, 1].max(); o = c + u * cc[0] + n * (top - .0004); mm = .001
    # case, bezel and dial
    st = lambda v: (lambda t, i, r: ruv('steel', t, v[i])); prof = [(17.2, -.2), (19.0, 1.5), (19.4, 3.2), (19.2, 5.2), (18.0, 6.5), (16.4, 7.2), (15.75, 6.7)]; V, F, U = lathe([(r * mm, h * mm) for r, h in prof], 24, o, n, u, st([.02, .16, .30, .44, .60, .84, .98])); F, U = orient(V, F, U, lambda f: o + n * .003 + ((f - o) @ n)[:, None] * 0); k = V[F].mean(1); inner = np.arange(len(F)) >= 24 * 5; F2, U2 = F.copy(), U.copy(); m.add(V, *fix_inner(V, F, U, inner, o, n), W, 34.)
    face = lambda t, i, r: ruv('dial', .5 + .5 * (r / (15.75 * mm)) * np.sin(-2 * np.pi * t) * -1, .5 + .5 * (r / (15.75 * mm)) * np.cos(2 * np.pi * t)); V, F, U = lathe([(15.75 * mm, 6.72 * mm), (0, 6.72 * mm)], 24, o, n, u, lambda t, i, r: dial_uv(t, r / (15.75 * mm))); F, U = orient(V, F, U, o - n); m.add(V, F, U, W, 20.)
    # crown at 3 o'clock
    V, F, U = lathe([(2.6 * mm, 0), (3.0 * mm, .6 * mm), (3.0 * mm, 2.9 * mm), (2.3 * mm, 3.5 * mm), (0, 3.6 * mm)], 8, o + d * 18.8 * mm + n * 3.4 * mm, d, u, lambda t, i, r: ruv('steel', (t * .10) % 1.0001, [.1, .2, .4, .6, .8][i])); F, U = orient(V, F, U, o + d * 18.8 * mm + n * 3.4 * mm); m.add(V, F, U, W, 30.)
    # bracelet: tight curve around the wrist and the two lugs
    h1 = top + 1.6 * mm; lug = np.array([[cc[0] + 16.6 * mm, h1], [cc[0] - 16.6 * mm, h1]]); hp = hull2(np.concatenate([wr, lug])); i0 = np.argmin(np.linalg.norm(hp - lug[0], axis=1)); hp = np.roll(hp, -i0, 0); i1 = np.argmin(np.linalg.norm(hp - lug[1], axis=1)); path = hp[:i1 + 1] if i1 > 1 and np.mean(hp[1:i1, 1]) < cc[1] else np.concatenate([hp[i1:], hp[:1]])[::-1]
    for _ in range(30): q = resample(path, 200); q[1:-1] = q[1:-1] * .5 + (q[2:] + q[:-2]) * .25; path = q
    # push out again where smoothing went below the skin offset
    v = path - cc; an = np.arctan2(v[:, 1], v[:, 0]) % (2 * np.pi); rr = np.interp(an, np.concatenate([a, [2 * np.pi]]), np.concatenate([R, R[:1]])) + .0010; L = np.linalg.norm(v, axis=1); path = cc + v * np.maximum(1, rr / L)[:, None]; ln = np.linalg.norm(np.diff(path, axis=0), axis=1).sum(); nl = int(round(ln / .0088)); P2 = resample(path, nl + 1); P3 = c + P2[:, :1] * u + P2[:, 1:] * n; ctr = c + u * cc[0] + n * cc[1]
    for i in range(nl):
        p, q = P3[i], P3[i + 1]; t = nrm(q - p); out = nrm(np.cross(t, d)); out = out if out @ ((p + q) / 2 - ctr) > 0 else -out; s = (i + .5) / nl; wd = (21.5 - 5.0 * (1 - abs(2 * s - 1)) ** .8) * mm; g = -.20 * mm; h = (2.7 - .4 * (1 - abs(2 * s - 1))) * mm; cl = abs(s - .5) < 1.4 / nl
        x = [-wd / 2, -wd / 2 + 1.1 * mm, wd / 2 - 1.1 * mm, wd / 2]; ln_ = np.linalg.norm(q - p); y = [g, .75 * mm, ln_ - .75 * mm, ln_ - g]; hz = lambda ix, iy: h - (1.0 * mm if ix in (0, 3) else 0) - (.55 * mm if iy in (0, 3) else 0) if not (ix in (0, 3) and iy in (0, 3)) else h - 1.4 * mm; V = [p + t * y[b] + d * x[a_] + out * hz(a_, b) for b in range(4) for a_ in range(4)]; F = [[b * 4 + a_, b * 4 + a_ + 1, b * 4 + a_ + 5, b * 4 + a_ + 4] for b in range(3) for a_ in range(3) if not (a_ != 1 and b != 1)]
        xs = [0, .05, .95, 1]; ys = [0, .13, .87, 1]; rg = 'clasp' if cl else 'link'; U = [[ruv(rg, xs[a_], ys[b]), ruv(rg, xs[a_ + 1], ys[b]), ruv(rg, xs[a_ + 1], ys[b + 1]), ruv(rg, xs[a_], ys[b + 1])] for b in range(3) for a_ in range(3) if not (a_ != 1 and b != 1)]
        # corner triangles and the two sides down to the skin
        cor = [(0, 0, 1, 5, 4), (0, 3, 7, 6, 2), (0, 12, 8, 9, 13), (0, 15, 14, 10, 11)]
        for _, a0, a1, a2, a3 in cor: F.append([a0, a1, a2, a3]); U.append([ruv(rg, xs[z % 4], ys[z // 4]) for z in (a0, a1, a2, a3)])
        o0 = len(V); V += [p + t * g + d * x[0] * .96, q - t * g + d * x[0] * .96, p + t * g + d * x[3] * .96, q - t * g + d * x[3] * .96]
        for ids, b0, b1 in (((0, 4, 8, 12), o0, o0 + 1), ((3, 7, 11, 15), o0 + 2, o0 + 3)): F += [[ids[0], ids[1], ids[2], b0], [ids[2], ids[3], b1, b0]]; U += [[ruv('steel', (.1 + .02 * z) % 1, .3) for z in range(4)]] * 2
        V = np.array(V); F, U = orient(V, np.array(F), np.array(U), ctr + d * 0); m.add(V, F, U, W, 24.)
def fix_inner(V, F, U, inner, o, n):
    """the inner slope of the bezel looks inwards"""
    F, U = F.copy(), U.copy(); c = V[F].mean(1); a = np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]); bad = inner & ((a @ n) < 0); F[bad] = F[bad][:, ::-1]; U[bad] = U[bad][:, ::-1]; return F, U
def dial_uv(t, r):
    """t: turn from 12 o'clock; seen from outside 3 o'clock is on the right"""
    a = 2 * np.pi * t; return ruv('dial', .5 + .5 * r * np.sin(a) * DIR, .5 + .5 * r * np.cos(a))
DIR = 1.

# ---------- rings ----------
def ring(m, s, finger, q, width, thick, reg, seg=16, kind=None, W=None):
    """band around the first joint of a finger; width/thick: functions of the angle (90 = back of the hand) in mm"""
    b = finger + '_01_' + s; h, t = JP(b), JP(finger + '_02_' + s); ax = nrm(t - h); axh = nrm(JP('middle_01_' + s) - JP('hand_' + s)); side = nrm(JP('index_01_' + s) - JP('pinky_01_' + s)); dn = nrm(np.cross(axh, side)) * (-1 if s == 'l' else 1); up = nrm(dn - ax * (dn @ ax)); lat = np.cross(ax, up); c = h + (t - h) * q; fw = sum(BWN[:, BI[finger + '_0%d_' % k + s]] for k in (1, 2, 3)); sel = bodyF[(fw[bodyF] > .6).all(1)]
    zs = np.array([-7., -4.5, -2., 0, 2., 4.5, 7.]) * .001; RR = []; cc = None
    for z in np.concatenate([[0], zs]):
        p = section(c + ax * z, ax, sel); p = np.stack([(p - c) @ lat, (p - c) @ up], 1); c_, a, R = support(p, smooth=5.)
        if cc is None: cc = c_; continue
        # the same middle for all sections: radius measured along the ring's own rays
        dr = np.stack([np.cos(a), np.sin(a)], 1); q = c_ - cc + dr * R[:, None]; an = np.arctan2(q[:, 1], q[:, 0]) % (2 * np.pi); k = np.argsort(an); L_ = np.linalg.norm(q, axis=1)[k]; an = an[k]; RR.append(np.interp(a, np.concatenate([an - 2 * np.pi, an, an + 2 * np.pi]), np.tile(L_, 3)))
    RR = np.array(RR) - .0004; W = one(**{b: 1.}) if W is None else W; mm = .001; o = c + lat * cc[0] + up * cc[1]; th = np.arange(seg + 1) / seg * 2 * np.pi + np.pi / 2; dg = np.degrees(th) % 360; V = []; U = []; tw = 2 * np.pi
    rad = lambda t, z: np.interp(z, zs, [np.interp(t % tw, np.concatenate([a, [tw]]), np.concatenate([r_, r_[:1]])) for r_ in RR])
    for k in range(seg + 1):
        wd, tk = width(dg[k]) * mm, thick(dg[k]) * mm; ra, rb = rad(th[k], -wd / 2), rad(th[k], wd / 2); r = max(ra, rb, rad(th[k], 0)); dr = lat * np.cos(th[k]) + up * np.sin(th[k]); bv = min(.0009, wd * .2); V += [o + dr * ra - ax * wd / 2, o + dr * (r + tk * .72) - ax * (wd / 2), o + dr * (r + tk) - ax * (wd / 2 - bv), o + dr * (r + tk) + ax * (wd / 2 - bv), o + dr * (r + tk * .72) + ax * (wd / 2), o + dr * rb + ax * wd / 2]
    V = np.array(V); nc = 6; F = grid_faces(seg + 1, nc); vv = np.array([0, .12, .22, .78, .88, 1.]); uv = np.stack([ruv(reg, np.full(nc, k / seg), vv) for k in range(seg + 1)]).reshape(-1, 2); U = uv[F]; F, U = orient(V, F, U, lambda f: o + ((f - o) @ ax)[:, None] * ax); m.add(V, F, U, W, 40.); rt = max(rad(np.pi / 2, z) for z in (-.004, 0, .004)); return o, lat, up, ax, rt
def rings(m):
    mm = .001; pk = lambda d, w: np.clip(1 - abs((d - 90 + 180) % 360 - 180) / w, 0, 1); ss = lambda x: x * x * (3 - 2 * x)
    # right hand: square signet on the ring finger (blank), dark band with silver rims on the middle finger
    o, lat, up, ax, r = ring(m, 'r', 'ring', .56, lambda d: 6.0 + 8.0 * ss(pk(d, 88)), lambda d: 1.7 + 1.1 * ss(pk(d, 60)), 'sband', 16); top = o + up * (r - .8 * mm); ey = ax; V, F, U = box(top, lat, ey, up, 14.5 * mm, 14.0 * mm, 3.6 * mm, .55 * mm, lambda a, b: ruv('signet', a, b), lambda a, b: ruv('backs', a, b), taper=-1.2 * mm); F, U = orient(V, F, U, o); m.add(V, F, U, one(ring_01_r=1.), 25.)
    ring(m, 'r', 'middle', .55, lambda d: 7.6, lambda d: 1.9, 'dark', 16)
    # left hand: stepped plates on the middle finger, plain band on the ring finger
    o, lat, up, ax, r = ring(m, 'l', 'middle', .55, lambda d: 5.0 + 4.0 * ss(pk(d, 80)), lambda d: 1.7 + .5 * ss(pk(d, 60)), 'layer', 16)
    for (sx, sy, h, dx, dy, rot, z) in ((14.5, 10.5, 2.8, -.8, .3, 0, -.6), (10.5, 10.5, 1.5, 1.4, -.3, 0, 2.1)):
        c, s_ = np.cos(np.radians(rot)), np.sin(np.radians(rot)); ex = lat * c + ax * s_; ey = ax * c - lat * s_; V, F, U = box(o + up * (r + z * mm) + lat * dx * mm + ax * dy * mm, ex, ey, up, sx * mm, sy * mm, h * mm, .5 * mm, lambda a, b: ruv('plate', a, b), lambda a, b: ruv('backs', a, b), taper=-.6 * mm); F, U = orient(V, F, U, o); m.add(V, F, U, one(middle_01_l=1.), 25.)
    ring(m, 'l', 'ring', .55, lambda d: 5.2, lambda d: 1.8, 'plain', 14)

# ---------- pendant ----------
def pendant(m, shirt=None, Wfun=None):
    from gala_shirt import shirt_low
    V, F, UV, N, lab = shirt_low(); fr = F[np.isin(lab, ['torso'])]; bt = BVHTree.FromPolygons([Vector(p) for p in V], [tuple(x) for x in tri(fr).tolist()]); mm = .001
    def surf(x, z):
        h = bt.ray_cast(Vector((x, -.6, z)), Vector((0, 1, 0))); return (np.array(h[0]), np.array(h[1])) if h[0] is not None else (None, None)
    def frame(x, z, r):   # mean plane under a disc
        q = [surf(x + dx * r, z + dz * r) for dx in (-1, 0, 1) for dz in (-1, 0, 1)]; P = np.array([a for a, b in q if a is not None]); c = P.mean(0); _, _, v = np.linalg.svd(P - c); n = v[2] * (-1 if v[2][1] > 0 else 1); off = ((P - c) @ n).max(); return c + n * off, n
    zc = 1.283; c, n = frame(.001, zc, .019); up = nrm(np.array([0, 0, 1.]) - n * n[2]); R = 20.5 * mm; o = c + n * .8 * mm; wt = lambda p: np.eye(len(bones))[BI['spine_03']][None].repeat(len(p), 0) if Wfun is None else Wfun(p); wd = wt(o[None])[0]
    prof = [(0, 5.4), (7.0, 5.0), (13.0, 3.9), (16.6, 2.8), (17.6, 3.5), (19.6, 3.4), (20.5, 2.2), (19.6, .2)]; V, F, U = lathe([(r * mm, h * mm) for r, h in prof], 24, o, n, up, lambda t, i, r: ruv('pend', .5 - .5 * min(r / R, 1.) * (1 if i < 7 else 1.) * np.sin(2 * np.pi * t) * -DP, .5 + .5 * min(r / R, 1.) * np.cos(2 * np.pi * t))); F, U = orient(V, F, U, o - n * .012); m.add(V, F, U, wd, 38.)
    # cords
    rc = 1.35 * mm
    def cord(pts, k0, blend0=None, blend1=None, seg=6):
        P = []
        for x, z in pts: a, b = surf(x, z); P.append((a if a is not None else P[-1]) + (np.array([0, -1., 0]) if b is None else (b if b[1] < 0 else -b)) * rc * .9)
        P = np.array(P); P[1:-1] = P[1:-1] * .5 + (P[2:] + P[:-2]) * .25; V, F, U, ri = tube(P, rc, seg, np.array([0, -1., 0]), lambda s_, j: ruv('cord', k0 + s_ / .30, (j + .0) % 1.0001)); W = wt(P); s_ = np.arange(len(P)) / (len(P) - 1)
        if blend0: w = np.clip(1 - s_ / blend0, 0, 1)[:, None]; W = W * (1 - w) + wd * w
        if blend1: w = np.clip((s_ - 1 + blend1) / blend1, 0, 1)[:, None]; W = W * (1 - w) + wd * w
        m.add(V, F, U, W[ri], 60.); return P, W
    for sg in (1, -1):
        zz = np.linspace(1.492, zc + .012, 9); tt = np.linspace(0, 1, 9); xx = sg * (.0052 + .0400 * (1 - tt) ** 1.25); xx = np.where(tt > .93, sg * .004, xx); cord([(x + .001, z) for x, z in zip(xx, zz)], .02 if sg > 0 else .52, blend1=.35)
        zb = np.linspace(zc - .014, 1.163 - (.006 if sg < 0 else 0), 6); xb = sg * (.0040 + .0014 * np.sin(np.linspace(0, 3.0, 6))) + .001; P, W = cord(list(zip(xb, zb)), .30 if sg > 0 else .80, blend0=.6); e = P[-1]; ax = nrm(P[-1] - P[-2]); ax = nrm(ax * .5 + np.array([0, 0, -1.]) * .5); V, F, U = lathe([(1.5 * mm, -1.5 * mm), (2.3 * mm, -.8 * mm), (2.4 * mm, 3 * mm), (2.1 * mm, 17 * mm), (1.3 * mm, 20 * mm), (0, 21 * mm)], 7, e + np.array([0, -.9 * mm, 0]), ax, np.array([1., 0, 0]), lambda t, i, r: ruv('tip', t * .5, [.0, .06, .22, .85, .95, 1.][i])); F, U = orient(V, F, U, lambda f: e + ((f - e) @ ax)[:, None] * ax - (((f - e) @ ax)[:, None] < 0) * 0 - ax * 0); m.add(V, F, U, W[-1], 40.)
DP = 1.
def preview():
    from gala_jacket_tex import preview as pv, soup
    from gala_shirt import shirt_low
    X = G + '/textures/'; parts = []; V, F, UV, N_, lab = shirt_low(); v, i, u, n = soup(V, F, UV, N_); parts.append(dict(name='hero_shirt_black', V=v, F=i, uv=u, N=n, tex=X + 'shirt_color.png', normal=X + 'shirt_normal.png', mr=X + 'shirt_mr.png', color=(1, 1, 1), rough=1., metal=1.))
    for nm, fn in (('hero_watch', watch), ('hero_rings', rings), ('hero_pendant', pendant)):
        m = Mesh(); fn(m); V, F, UV, N_, W = m.out(); a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) > 1e-12; b = np.linalg.norm(np.cross(V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 0]]), axis=1) > 1e-12; print(nm, 'verts', len(V), 'tris', int(a.sum() + b.sum())); v, i, u, n = soup(V, F, UV, N_); parts.append(dict(name=nm, V=v, F=i, uv=u, N=n, tex=X + 'metal_color.png', normal=X + 'metal_normal.png', mr=X + 'metal_mr.png', color=(1, 1, 1), rough=1., metal=1.))
    pv(T + '/metal.gltf', parts); w = JP('lowerarm_l') + (JP('hand_l') - JP('lowerarm_l')) * WF; print('watch', w, 'ring r', JP('ring_01_r'), 'ring l', JP('middle_01_l'))
if __name__ == '__main__': preview()
