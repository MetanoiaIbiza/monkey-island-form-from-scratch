# shapes.py: the 14 face shapes as displacements of all points of the body library, SHAPE[name] = dict(D = (points, 3) metres, jaw = degrees, lid = {side: (upper, lower) turn of the lid edges}).
# Raw material are the face units of the library (CC0), fitted to this head: lids turn around the eyeballs (lids.py), the jaw turns around its joints, lips are led by hand so that they never cut through the teeth (teeth.py).
from lib import *; from lids import *; import teeth as T; import scipy.sparse as sp, scipy.sparse.csgraph as cg
E = EDGE; body = np.zeros(NB, bool); body[_b_ := np.sort(B['g:body'])] = True; LIPS = np.zeros(NB, bool); LIPS[B['g:lips']] = True
_e = E[(body & ~LIPS)[E].all(1)]; _l = cg.connected_components(sp.coo_matrix((np.ones(len(_e)), (_e[:, 0], _e[:, 1])), shape=(NB, NB)), directed=False)[1]; BAG = _l == _l[656]; OUT = body & ~BAG      # the inside of the mouth
HEADB = np.zeros(NB, bool); HEADB[GID[HV]] = True; X, Y, Z = CO.T; ax = np.abs(X)
_A = sp.coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(NB, NB)).tocsr(); _A = sp.diags(1 / np.maximum(np.asarray(_A.sum(1)).ravel(), 1)) @ _A
def soft(v, n=1, k=.5, only=None):
    """laplace smoothing over the mesh, n rounds"""
    v = v.copy()
    for _ in range(n): s = _A @ v; v = np.where((only if only is not None else body)[(slice(None),) + (None,) * (v.ndim - 1)], v * (1 - k) + s * k, v)
    return v
U = {n[:-10]: unit(n[:-10]) for n in os.listdir(UNITS + '/caucasian')}; u2 = lambda n: U[n.replace('*', 'left')] + U[n.replace('*', 'right')]
gauss = lambda d, s: np.exp(-(d / s) ** 2)
# ---------- jaw: how far every point goes with it ----------
mo = U['mouth-open']; lt = B['g:helper-lower-teeth']; _p, _q = CO[lt], CO[lt] + mo[lt]; _pc, _qc = _p.mean(0), _q.mean(0); _u, _s, _v = np.linalg.svd((_p - _pc).T @ (_q - _qc)); _R = _v.T @ np.diag([1, 1, np.linalg.det(_v.T @ _u.T)]) @ _u.T; _rig = (CO - _pc) @ _R.T + _qc - CO
WJ = np.clip((mo * _rig).sum(1) / np.maximum((_rig ** 2).sum(1), 1e-6), 0, 1); WJ[~HEADB] = 0; WJ = np.where(BAG, 0, WJ)
_bag = smooth(1.6385 - Y, 0, .030) * (.35 + .65 * smooth(Z, .060, .120)); WJ = np.where(BAG, _bag, WJ); WJ = soft(WJ, 3, .5, HEADB & ~LIPS); WJ = soft(WJ, 1, .4, HEADB)
def jaw(deg): return T.jaw(CO, deg, WJ) - CO
# ---------- lips ----------
YL = lambda x: 1.6284 + .0066 * np.clip(np.abs(x) / .028, 0, 1.15) ** 2      # the line where the lips meet
H = Y - YL(X); NEAR = HEADB & (Y > 1.57) & (Y < 1.70) & (Z > .06); LOWER = np.clip(WJ, 0, 1); UPPER = 1 - LOWER; CX, CY, CZ = .0285, 1.6352, .1430      # corner of the mouth
def weld(D, r=.0022, reach=.0042, on=1.):
    """closed lips stay closed: near the line where they meet, upper and lower lip get the same way"""
    i = np.flatnonzero(LIPS & (np.abs(H) < .010)); P = CO[i]; t = cKDTree(P); D = D.copy(); W = sp.lil_matrix((len(i), len(i))); nb = t.query_ball_point(P, r * 2.2); m = np.array([(np.exp(-(np.linalg.norm(P[n] - p, axis=1) / r) ** 2)[:, None] * D[i][n]).sum(0) / np.exp(-(np.linalg.norm(P[n] - p, axis=1) / r) ** 2).sum() for p, n in zip(P, nb)]); up = LOWER[i] < .5; du = cKDTree(P[up]).query(P)[0]; dl = cKDTree(P[~up]).query(P)[0]; far = np.maximum(du, dl); k = (np.exp(-(np.maximum(far - .0006, 0) / (reach * .5)) ** 2) * on)[:, None]; D[i] = D[i] * (1 - k) + m * k; return D
# the red of the lips lies in rings: 0 = border to the skin, 3-6 = where the lips touch, 10 = inside. The edges are led by hand (ways in mm at the middle, at 1/3, at 2/3 and at the corner), everything around them follows like a sheet of rubber (bilaplacian on the mesh)
RING = np.full(NB, -1); _c = np.flatnonzero(LIPS & (np.asarray(_A[:, np.flatnonzero(OUT & ~LIPS & HEADB)].sum(1)).ravel() > 0)); _k = 0
while len(_c): RING[_c] = _k; _k += 1; _n = np.unique(np.concatenate([_A.indices[_A.indptr[i]:_A.indptr[i + 1]] for i in _c])); _c = _n[LIPS[_n] & (RING[_n] < 0)]
LOW = LIPS & (LOWER > .5); TOP = LIPS & ~LOW; SS = np.zeros(NB)
for _m in (LOW, TOP):
    for _r in range(_k): _i = np.flatnonzero(_m & (RING == _r)); SS[_i] = ax[_i] / ax[_i].max()
_free = HEADB & OUT & (((ax / .056) ** 2 + ((Y - 1.627) / .052) ** 2) < 1) & (Z > .085) & ~((Y > 1.6462) & (ax < .021)); _near = LIPS.copy()
for _ in range(3): _near |= (np.asarray(_A @ _near.astype(float)).ravel() > 0) & BAG
FREE = _free | LIPS | (_near & BAG); _w = sp.coo_matrix((np.r_[1 / np.linalg.norm(CO[E[:, 0]] - CO[E[:, 1]], axis=1), 1 / np.linalg.norm(CO[E[:, 0]] - CO[E[:, 1]], axis=1)], (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(NB, NB)).tocsr(); LAP = sp.diags(1 / np.maximum(np.asarray(_w.sum(1)).ravel(), 1e-9)) @ _w - sp.identity(NB); LAP = LAP.tocsr()
from scipy.interpolate import PchipInterpolator
from scipy.sparse.linalg import splu
def curve(v, s):
    """v = 4 triples (out, up, forward) in mm at s = 0, .35, .7, 1; even over the middle"""
    v = np.array(v, float); k = np.array([-1, -.7, -.35, 0, .35, .7, 1]); o = np.stack([PchipInterpolator(k, np.r_[(v[:0:-1, j] * (-1 if j == 0 else 1)), v[:, j]])(s) for j in range(3)], 1); return o * 1e-3
_solve = {}
def lips(D0, top, low, red_top=None, red_low=None, tight=0.):
    """D0 = what happens anyway (jaw, a face unit); top, low = ways of the two edges measured from the face at rest; red_* = the same for the border of the red"""
    H_ = [(TOP & (RING >= 3) & (RING <= 6), top), (LOW & (RING >= 4) & (RING <= 7), low)] + [(m & (RING == 0), v) for m, v in ((TOP, red_top), (LOW, red_low)) if v is not None]; key = (red_top is not None, red_low is not None, tight); hm = np.zeros(NB, bool); W = np.zeros((NB, 3))
    for m, v in H_: hm |= m; W[m] = curve(v, SS[m] * np.sign(X[m])) - D0[m]
    f = np.flatnonzero(FREE & ~hm); h = np.flatnonzero(hm)
    if key not in _solve: r = np.flatnonzero((np.asarray(_A @ FREE.astype(float)).ravel() > 0) | FREE); L = LAP[r]; A_ = L[:, f]; w = sp.diags(np.where(BAG[r], .3, 1.)); G = (A_.T @ w @ A_ + sp.identity(len(f)) * (1e-6 + tight)).tocsc(); _solve[key] = (splu(G), A_.T @ w @ L[:, h])
    lu, B_ = _solve[key]; D = D0.copy(); D[f] += np.stack([lu.solve(-(B_ @ W[h, j])) for j in range(3)], 1); D[h] += W[h]; return D
def tuck(k=1., slope=.22):
    """the underside of the upper lip rises towards the teeth when the mouth opens (at rest it hangs down behind the edge and would lie in front of the teeth like a dark notch)"""
    g = np.linspace(0, .026, 27); at = lambda r, v: np.array([np.average(v[TOP & (RING == r)], weights=gauss(ax[TOP & (RING == r)] - x, .0016) + 1e-9) for x in g]); yf, zf, y7 = (np.interp(ax, g, at(r, v)) for r, v in ((3, Y), (3, Z), (7, Y))); z7 = np.interp(ax, g, at(7, Z)); most = np.maximum(yf + slope * (zf - z7) - y7, 0); f = np.where(TOP & (RING >= 4) & (RING <= 7), np.maximum(yf + slope * (zf - Z) - Y, 0) * smooth(zf - Z, .0008, .003), 0.); f = np.where((TOP & (RING > 7)) | (BAG & (Y > 1.6255) & (Y < 1.650) & (Z > .140)), most * np.exp(-np.maximum(Y - y7, 0) / .0055), f)
    return np.outer(f * (1 - smooth(ax, .015, .024)) * k, [0, 1, 0])
def cheeks(up=0., fwd=0., out=0., c=(.037, 1.6690, .1440), r=.0165):
    f = gauss(np.sqrt((ax - c[0]) ** 2 + (Y - c[1]) ** 2 + ((Z - c[2]) * .7) ** 2), r) * NEAR * OUT; return np.stack([f * np.sign(X) * out, f * up, f * fwd], 1) * 1e-3
# ---------- brows ----------
YB = lambda a: np.interp(a, [0, .008, .014, .022, .032, .040, .046, .052, .060, .072], [1.7065, 1.7070, 1.7082, 1.7092, 1.7100, 1.7098, 1.7085, 1.7072, 1.7050, 1.7010]); HB = Y - YB(ax)
def brow(y, x=(0,) * 8, z=(0,) * 8, above=.046, lid=.0065, low=-.0105):
    """way of the brow in mm at |x| = 0 8 16 26 36 46 56 70 mm; it fades out over the forehead and into the upper lid"""
    at = [0, .008, .016, .026, .036, .046, .056, .070]; g = lambda v: np.interp(ax, at, v); f = np.where(HB > 0, smooth(above - HB, 0, above - .004), smooth(HB, low, low + lid)) * smooth(Z, .075, .110) * (HEADB & OUT) * smooth(.076 - ax, 0, .012); D = np.stack([g(x) * np.sign(X), g(y), g(z)], 1) * f[:, None] * 1e-3; D[:, 2] -= .20 * D[:, 1] * smooth(HB, .004, .020); return soft(D, 2, .5, HEADB & OUT & (Y > 1.66))
def lids_(up, lo, l=True, r=True, fit=0.):
    """turn of the lid edges in the middle of the eye, degrees (upper: + = up, lower: + = up)"""
    D = np.zeros((NB, 3)); L = {}
    for e, on in ((L_, l), (R_, r)):
        if not on: continue
        b = lambda x, e=e: np.clip(4 * np.clip((x - e.xi) / (e.xo - e.xi), 0, 1) * (1 - np.clip((x - e.xi) / (e.xo - e.xi), 0, 1)), 0, 1) ** .6; fu, fl = (lambda x, b=b: up * b(x)), (lambda x, b=b: lo * b(x)); D += e.move(fu, fl, fit=fit); L[e.side] = (fu, fl)
    return D, L
SH = {}
def put(name, D, jaw=0., lid=None): SH[name] = dict(D=D, jaw=jaw, lid=lid or {})
def make():
    for e in (L_, R_): D, u, l = close(e); put('blink_' + e.side, D, 0, {e.side: (u, l)})
    slit = u2('eye-*-slit'); rim = np.maximum.reduce([L_.fields()[0], L_.fields()[1], R_.fields()[0], R_.fields()[1]]); away = (1 - np.clip(rim * 1.6, 0, 1))[:, None]
    D, l = lids_(-4.5, 9.5); put('squint', D + soft(slit * away, 2, .5, HEADB & OUT) * .55 + cheeks(1.6, .5), 0, l)
    D, l = lids_(7.5, -1.8); put('wide', D + brow((.6, .8, 1.2, 1.6, 1.6, 1.2, .6, 0)), 0, l)
    put('brow_up', brow((4.2, 5.0, 6.0, 6.8, 6.8, 6.0, 4.0, 0)))
    D, l = lids_(-1.6, .8); put('brow_down', D + brow((-4.4, -5.2, -4.8, -3.6, -2.4, -1.2, -.4, 0), (0, -1.9, -2.2, -1.5, -.8, -.3, 0, 0), (.9, 1.1, .8, .4, .1, 0, 0, 0), above=.030, low=-.0095) + U['nose-compression'], 0, l)
    put('brow_sad', brow((5.0, 6.2, 5.6, 2.8, .2, -1.5, -1.9, 0), (0, -1.2, -1.3, -.8, -.3, 0, 0, 0), (.3, .4, .3, 0, 0, 0, 0, 0), above=.040))
    put('open', lips(jaw(11.2), [(0, 1.0, .3), (-.6, .7, .1), (-1.9, -2.2, -1.0), (-3.4, -6.6, -2.6)], [(0, -17.6, -9.4), (-.6, -17.3, -9.0), (-1.9, -14.4, -6.6), (-3.4, -6.6, -2.6)]), 11.2)
    put('ee', lips(jaw(2.2) + U['mouth-retraction'] * .3, [(0, 3.0, -1.1), (1.3, 3.0, -1.3), (2.9, 2.3, -2.2), (4.2, .8, -3.0)], [(0, -3.3, -1.6), (1.3, -3.2, -1.7), (2.9, -2.2, -2.3), (4.2, .8, -3.0)]), 2.2)
    put('oo', lips(jaw(2.4), [(0, 2.3, 6.2), (-5.2, 1.6, 6.2), (-10.4, -1.2, 6.6), (-16.0, -5.2, 6.4)], [(0, -3.5, 5.4), (-5.2, -3.7, 5.4), (-10.4, -4.9, 5.9), (-16.0, -5.2, 6.4)]), 2.4)
    put('mbp', lips(jaw(0) * 0, [(0, -.1, -2.4), (.1, -.1, -2.2), (.4, -.6, -1.6), (.7, -1.4, -.6)], [(0, -.1, -2.4), (.1, -.1, -2.2), (.4, -.6, -1.6), (.7, -1.4, -.6)], [(0, -1.5, -1.4), (0, -1.5, -1.3), (.3, -1.3, -.8), (.6, -1.2, -.4)], [(0, 2.6, -.8), (0, 2.4, -.8), (.3, 1.2, -.6), (.6, -.6, -.4)]))
    put('fv', lips(jaw(1.6), [(0, 2.4, .5), (.1, 2.2, .4), (.5, 1.1, 0), (.9, -.2, -.6)], [(0, -.6, -3.7), (.1, -.7, -3.5), (.5, -1.0, -2.4), (.9, -.2, -.6)]), 1.6)
    put('smile', lips(soft(U['mouth-corner-puller'], 2, .4, HEADB & OUT) * .40 + cheeks(1.8, .9), [(0, .1, -.8), (1.4, .7, -1.2), (3.4, 2.9, -2.6), (5.2, 5.4, -3.6)], [(0, .1, -.8), (1.4, .7, -1.2), (3.4, 2.9, -2.6), (5.2, 5.4, -3.6)]) + lids_(-.8, 3.2)[0], 0, lids_(-.8, 3.2)[1])
    put('frown', lips(soft(U['mouth-depression'], 1, .4, HEADB & OUT) * .5 + np.outer(gauss(np.sqrt(X ** 2 + (Y - 1.603) ** 2 + ((Z - .165) * .6) ** 2), .015) * NEAR * OUT, [0, .0016, .0004]), [(0, .2, .5), (.1, -.8, .1), (.3, -5.4, -.5), (.8, -10.4, -1.0)], [(0, .2, .5), (.1, -.8, .1), (.3, -5.4, -.5), (.8, -10.4, -1.0)]))
    for n, k in dict(open=1.3, ee=1., oo=.8, fv=1.).items(): SH[n]['D'] = SH[n]['D'] + tuck(k)
    for n in NAMES: SH[n]['D'][~HEADB] = 0
    return SH
