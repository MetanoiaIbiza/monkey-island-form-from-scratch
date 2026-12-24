# The tailored form of the jacket in the design pose (arms hanging): torso cage + sleeves as one welded quad cage.
from gala_lib import *
import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector
M = design_pose(); D, _ = lbs(CO, BWN, M)
WA = BWN[:, ARM['l'] | ARM['r']].sum(1); bodyF = BF[isb[BF].all(1)]
FT = bodyF[(WA[bodyF] < .5).all(1)]           # torso, neck, head, legs
FT = FT[(D[FT][:, :, 2] < 1.66).all(1)]
HANDB = np.array([b.startswith(('hand', 'index', 'middle', 'ring', 'pinky', 'thumb')) for b in bones]); WH = BWN[:, HANDB].sum(1)
FAl = bodyF[(BWN[:, ARM['l']].sum(1)[bodyF] > .02).all(1)]
bvh_all = BVHTree.FromPolygons([tuple(v) for v in D], [tuple(int(i) for i in f) for f in bodyF[(WH[bodyF] < .5).all(1)]], epsilon=0.)
bvh_torso = BVHTree.FromPolygons([tuple(v) for v in D], [tuple(int(i) for i in f) for f in FT], epsilon=0.)
bvh_arm = BVHTree.FromPolygons([tuple(v) for v in D], [tuple(int(i) for i in f) for f in FAl], epsilon=0.)
def sdist(P, bvh):
    """signed distance (positive outside) and direction to the closest point"""
    d = np.empty(len(P)); n = np.empty((len(P), 3))
    for i, p in enumerate(P):
        q, no, k, r = bvh.find_nearest(Vector(p)); v = p - np.array(q); s = 1. if v @ np.array(no) >= 0 else -1.; d[i] = s * r; n[i] = np.array(no) if r < 1e-6 else s * v / r
    return d, n

YC = -.03; TH = np.linspace(0, np.pi, 121); ZS = np.arange(.74, 1.525, .01)
def torso_polar(X=None, tr=None):
    X, tr = (D, tri(FT)) if X is None else (X, tr); R = np.zeros((len(ZS), len(TH)))
    for k, z in enumerate(ZS):
        p = slice_polys(X, tr, z)[:, :2]
        if len(p) < 3: continue
        p = np.concatenate([p, p * [-1, 1]]); h = hull2(p); q = np.roll(h, -1, 0); o = np.array([0, YC])
        dr = np.stack([np.sin(TH), -np.cos(TH)], 1)
        for a, b in zip(h, q):   # ray / segment
            e = b - a; den = dr[:, 0] * e[1] - dr[:, 1] * e[0]; w = a - o; t = (w[0] * e[1] - w[1] * e[0]) / np.where(abs(den) < 1e-9, 1e-9, den); s = (w[0] * dr[:, 1] - w[1] * dr[:, 0]) / np.where(abs(den) < 1e-9, 1e-9, den)
            ok = (t > 0) & (s >= -1e-6) & (s <= 1 + 1e-6) & (abs(den) > 1e-9); R[k] = np.where(ok, np.maximum(R[k], t), R[k])
    return R
def gsm(A, s, ax, mode='edge'):
    r = int(3 * s + 1); k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2); k /= k.sum(); A = np.moveaxis(A, ax, 0); X = np.pad(A, [(r, r)] + [(0, 0)] * (A.ndim - 1), mode=mode); o = sum(k[i] * X[i:i + len(A)] for i in range(2 * r + 1)); return np.moveaxis(o, 0, ax)
R0 = torso_polar(); dz = .01; dg = np.degrees(TH)
def hang(R, s_dn, s_up):
    R = R.copy(); k0 = np.searchsorted(ZS, 1.36)
    for k in range(k0 - 1, -1, -1): R[k] = np.maximum(R[k], R[k + 1] - s_dn * dz)
    for k in range(1, k0 + 1): R[k] = np.maximum(R[k], R[k - 1] - s_up * dz)
    return R
s_dn = np.interp(dg, [0, 40, 70, 100, 130, 180], [.01, .02, .06, .085, .10, .115]); s_up = np.interp(dg, [0, 60, 90, 130, 180], [.05, .12, .21, .20, .18])
RJ = hang(R0, s_dn, s_up)
RJ = gsm(RJ, 2.2, 0); RJ = gsm(RJ, 4., 1, 'reflect')
ZG, TG = np.meshgrid(ZS, dg, indexing='ij')
EASE = np.interp(ZG, [.80, .88, .98, 1.10, 1.20, 1.34, 1.5], [.0215, .0205, .016, .015, .014, .012, .011])
RJ = RJ + EASE
# room for the real trousers with belt and loops below the jacket
if os.path.exists(T + '/trousers.npz'):
    from scipy.ndimage import maximum_filter
    tz = np.load(T + '/trousers.npz'); RT = torso_polar(tz['V'], tz['F']); RT0 = RT.copy(); kt = np.where(RT.max(1) > 0)[0].max(); RT[kt + 1:kt + 3] = RT[kt]; RT = maximum_filter(RT, (5, 7), mode='nearest'); RT = np.where(RT > 0, RT + np.interp(ZS, [.94, 1.0], [.0060, .0095])[:, None], 0); fade = np.interp(ZS, [ZS[min(kt + 2, len(ZS) - 1)], ZS[min(kt + 9, len(ZS) - 1)]], [0, 1]); 
    for k in range(kt + 3, len(ZS)): RT[k] = np.where(RT[kt + 2] > 0, RJ[k] * fade[k] + np.maximum(RT[kt + 2] - .0012 * (k - kt - 2), RJ[k]) * (1 - fade[k]), 0)
    w_ = np.interp(dg, [20, 45], [0, 1])[None]; add = np.maximum(RT - RJ, 0) * w_; add = np.maximum(gsm(gsm(add, 1.6, 0), 4., 1, 'reflect'), add); RJ = RJ + add

def bil(A, th, z):
    a = np.clip(np.asarray(th) / (TH[1] - TH[0]), 0, len(TH) - 1.001); b = np.clip((np.asarray(z) - ZS[0]) / dz, 0, len(ZS) - 1.001); i, j = b.astype(int), a.astype(int); u, v = b - i, a - j
    return (A[i, j] * (1 - u) * (1 - v) + A[i + 1, j] * u * (1 - v) + A[i, j + 1] * (1 - u) * v + A[i + 1, j + 1] * u * v)
def form(th, z, A=RJ, off=0.): r = bil(A, th, z) + off; return np.stack([r * np.sin(th), YC - r * np.cos(th), np.asarray(z) + 0 * r], -1)
def th_of_x(x, z, A=RJ):
    """front angle where the form reaches x at height z"""
    x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); lo = np.zeros(x.shape); hi = np.full(x.shape, np.radians(85))
    for _ in range(40): m = (lo + hi) / 2; f = bil(A, m, z) * np.sin(m) < x; lo = np.where(f, m, lo); hi = np.where(f, hi, m)
    return (lo + hi) / 2
if __name__ == '__main__':
    for z in (.80, .84, .9, .96, 1.02, 1.08, 1.14, 1.2, 1.26, 1.32, 1.36, 1.4, 1.44):
        k = int(round((z - .74) / .01)); print('z %.2f' % z, 'body  front %.3f side %.3f back %.3f' % (YC - R0[k, 0], R0[k, 60], YC + R0[k, -1]), '| jacket front %.3f side %.3f back %.3f' % (YC - RJ[k, 0], RJ[k, 60], YC + RJ[k, -1]))
