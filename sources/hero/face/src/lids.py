# lids.py: the eyelids as two shells that turn around the middle of the eyeball. The body library has 14 closed rings of 28 points around every eye, from the inside of the lids out to the cheek.
from lib import *; import scipy.sparse as sp, scipy.sparse.linalg as sl
ORDER = ['in4', 'in3', 'in2', 'in1'] + ['out%d' % i for i in range(10)]; EYES = M['hero_eyes']
def rings(a=7899, b=7898, c=7873):
    """the rings of the left eye: a, b = two neighbours on the innermost one, c = the point next to a on the second. Every ring follows from the one before: straight on at every crossing of four edges, the few other points are what lies between"""
    F = [[int(i) for i in f if i >= 0] for f in B['face4']]; around, near = {}, {}
    for f in F:
        for i, v in enumerate(f): around.setdefault(v, []).append(set(f)); near.setdefault(v, set()).update((f[i - 1], f[(i + 1) % len(f)]))
    on = lambda p, v: (lambda q: q[0] if len(near[v]) == 4 and len(q) == 1 else None)([q for q in near[v] if q != p and not any(p in f and q in f for f in around[v])])      # opposite of p at v
    R = [[a, b]]
    while len(R[0]) < 28: R[0].append(on(*R[0][-2:]))
    n = R[0].copy(); n[0] = c
    for i in range(1, 28): n[i] = next(q for q in near[n[i - 1]] & near[R[0][i]] if q != R[0][i - 1])
    R.append(n)
    while len(R) < len(ORDER):
        p, r = R[-2:]; n = [on(x, y) for x, y in zip(p, r)]; used = set(p) | set(r)
        while None in n:
            i = next(i for i in range(28) if n[i] is None and (n[i - 1] is not None or n[(i + 1) % 28] is not None)); q = n[i - 1] if n[i - 1] is not None else n[(i + 1) % 28]; n[i] = next(x for x in near[q] & near[r[i]] if x not in used and x not in n)
        R.append(n)
    return {k: np.array(r) for k, r in zip(ORDER, R)}
RI = rings()
def fit_ball(p): Q = np.c_[2 * p, np.ones(len(p))]; x = np.linalg.lstsq(Q, (p ** 2).sum(1), rcond=None)[0]; return x[:3], float(np.sqrt(x[3] + (x[:3] ** 2).sum()))
_pl = B['plain'].astype(float); _b = np.sort(B['g:body']); MIR = np.arange(NB); MIR[_b] = _b[cKDTree(_pl[_b]).query(_pl[_b] * [-1, 1, 1])[1]]      # the same point on the other side of the body
class Eye:
    def __init__(e, side):
        e.side = side; e.sg = 1 if side == 'l' else -1; e.c, e.r = fit_ball(EYES.pos[EYES.pos[:, 0] * e.sg > 0]); e.rings = {k: (RI[k] if side == 'l' else MIR[RI[k]]) for k in ORDER}
        d = lambda i: (CO[i] - e.c) / np.linalg.norm(CO[i] - e.c); o3 = e.rings['out3']; lat = np.array([np.arctan2(e.sg * (CO[i] - e.c)[0], (CO[i] - e.c)[2]) for i in o3]); e.ci, e.co = o3[np.argmin(lat)], o3[np.argmax(lat)]
        u, v = d(e.ci), d(e.co); n = np.cross(v, u) * e.sg; n = -n if n[1] < 0 else n; e.n = n / np.linalg.norm(n); f = u + v; e.f = f / np.linalg.norm(f); a = np.cross(e.n, e.f); e.a = a * np.sign(a[0] * e.sg)      # a: from the inner to the outer corner, n: up, f: forward
        e.xi, e.xo = (CO[e.ci] - e.c) @ e.a, (CO[e.co] - e.c) @ e.a; e.up, e.lo = {}, {}
        for k, r in e.rings.items():      # upper and lower half of every ring
            la = np.array([np.arctan2(e.sg * (CO[i] - e.c)[0], (CO[i] - e.c)[2]) for i in r]); i0, i1 = np.argmin(la), np.argmax(la); p = np.roll(r, -i0); m = (i1 - i0) % 28; h1, h2 = p[:m + 1], np.r_[p[m:], p[0]]; e.up[k], e.lo[k] = (h1, h2) if CO[h1][:, 1].mean() > CO[h2][:, 1].mean() else (h2, h1)
        e.fU, e.fL = e.curve(e.up['out3'], 1), e.curve(e.lo['out3'], 1); e.rU, e.rL = e.curve(e.up['out3'], 3), e.curve(e.lo['out3'], 3)
    def polar(e, p): v = p - e.c; x, y, z = v @ e.a, v @ e.n, v @ e.f; return x, np.degrees(np.arctan2(y, z)), np.hypot(y, z), np.linalg.norm(v, axis=1)      # along the axis, angle, distance to the axis, distance to the middle
    def point(e, x, al, R): al = np.radians(al); return e.c + np.outer(x, e.a) + np.outer(R * np.sin(al), e.n) + np.outer(R * np.cos(al), e.f)
    def curve(e, ids, what):
        q = e.polar(CO[ids]); o = np.argsort(q[0]); x, y = q[0][o], q[what][o]; return lambda t: np.interp(t, x, y)
    def harmonic(e, val, reach=.034):
        """values at the ring points -> all points around the eye (0 far away), smooth over the mesh"""
        near = _b[np.linalg.norm(CO[_b] - e.c, axis=1) < reach]; loc = np.full(NB, -1); loc[near] = np.arange(len(near)); E = EDGE[(loc[EDGE] >= 0).all(1)]; i, j = loc[E[:, 0]], loc[E[:, 1]]; w = 1 / np.maximum(np.linalg.norm(CO[E[:, 0]] - CO[E[:, 1]], axis=1), 1e-5); n = len(near)
        L = sp.coo_matrix((np.r_[w, w], (np.r_[i, j], np.r_[j, i])), (n, n)).tocsr(); L = sp.diags(np.asarray(L.sum(1)).ravel()) - L; fix = np.zeros(n, bool); x = np.zeros(n); fix[np.linalg.norm(CO[near] - e.c, axis=1) > reach * .82] = True
        for k, v in val.items(): fix[loc[k]] = True; x[loc[k]] = v
        fr = ~fix; x[fr] = sl.spsolve(L[fr][:, fr].tocsc(), -L[fr][:, fix] @ x[fix]); out = np.zeros(NB); out[near] = x; return out
    def fields(e):
        """how much every point goes with the upper and the lower lid (1 = like the edge of the lid)"""
        if hasattr(e, 'wu'): return e.wu, e.wl
        WU = dict(out0=1, out1=1, out2=1, out3=1, out4=.92, out5=.68, out6=.40, out7=.17, out8=.04, out9=0, in1=.7, in2=.3, in3=.08, in4=0); WL = dict(out0=1, out1=1, out2=1, out3=1, out4=.93, out5=.70, out6=.44, out7=.22, out8=.08, out9=0, in1=.7, in2=.3, in3=.08, in4=0)
        vu, vl = {}, {}
        for k in ORDER:
            for i in e.up[k]: vu[i] = WU[k]
            for i in e.lo[k]: vl[i] = WL[k]
        for i in set(vu) & set(vl): vu[i] = vl[i] = max(vu[i], vl[i])      # the corners
        for i in vl: vu.setdefault(i, 0)
        for i in vu: vl.setdefault(i, 0)
        e.wu, e.wl = e.harmonic(vu), e.harmonic(vl); return e.wu, e.wl
    def move(e, up, lo, fit=0., over=0., tuck=0.):
        """displacement of all points: up / lo = degrees of the lid edges as functions of the place along the axis (upper: negative = down). fit = how far the edges and shells are laid round on the ball (for a closed eye)"""
        wu, wl = e.fields(); near = np.flatnonzero((wu > 1e-4) | (wl > 1e-4)); x, al, R, rho = e.polar(CO[near]); t = np.clip(x, min(e.xi, e.xo), max(e.xi, e.xo)); da = wu[near] * up(t) + wl[near] * lo(t); rn = rho.copy()
        if fit:
            for half, W, over_ in ((e.up, wu, over), (e.lo, wl, -tuck)):
                for k, base in (('out1', -1.75e-3), ('out2', -.85e-3), ('out3', 0), ('out4', .12e-3), ('out5', .45e-3), ('out6', .95e-3)):
                    ids = half[k]; j = np.searchsorted(near, ids); ok = (j < len(near)); j = j[ok]; s = np.clip((t[j] - e.xi) / (e.xo - e.xi), 0, 1); edge = np.clip(4.5 * s * (1 - s) * 1.6, 0, 1); seam = (e.rU(t[j]) + e.rL(t[j])) / 2; want = np.maximum(np.maximum(seam, e.r + 1.35e-3) + base + over_, e.r + (.1e-3 if k == 'out1' else .5e-3)); rn[j] = rho[j] + (want - rho[j]) * fit * edge * (1 if k in ('out1', 'out2', 'out3', 'out4') else .6)
        Rn = np.sqrt(np.maximum(rn ** 2 - x ** 2, 1e-8)); D = np.zeros((NB, 3)); D[near] = e.point(x, al + da, Rn) - CO[near]; return D
EDGE = edges(); EDGE = EDGE[np.isin(EDGE, _b).all(1)]
L_, R_ = Eye('l'), Eye('r')
def close(e, rise=3.6, over=.30e-3, deg=1.3, pw=.8, tuck=.42e-3):
    """fully closed: both edges meet on one calm line from corner to corner; the lower lid comes up a little (rise, degrees), the upper lid does the rest and lies a hair over it"""
    s = lambda x: np.clip((x - e.xi) / (e.xo - e.xi), 0, 1); b = lambda x: np.clip(6 * s(x) * (1 - s(x)), 0, 1); line = lambda x: rise * (4 * s(x) * (1 - s(x))) ** pw
    up = lambda x: line(x) - e.fU(x) - deg * b(x); lo = lambda x: line(x) - e.fL(x); return e.move(up, lo, fit=1., over=over, tuck=tuck), up, lo
if __name__ == '__main__':
    for e in (L_, R_): print(e.side, 'middle', e.c.round(5), 'radius', round(e.r, 5), 'opening in degrees', np.round([e.fU(x) - e.fL(x) for x in np.linspace(e.xi, e.xo, 9)], 1), 'axis', e.a.round(3), 'x', round(e.xi, 4), round(e.xo, 4))
