"""the finished sculpture as one surface: body, head and paw grids blended into each other"""
from shape import *
def load(n):
    z = np.load(A + '/cache/f_' + n + '.npz'); F = Field.__new__(Field); F.f = z['f']; F.lo = z['lo']; F.h = float(z['h']); F.hi = F.lo + (np.array(F.f.shape) - 1) * F.h; return F
class Surf:
    def __init__(s): s.B = load('body'); s.H = load('head'); s.F = [load('fpaw'), load('hpaw')]
    def w(s, P): return sstep(-.318, -.342, P[:, 1]) * sstep(.522, .540, P[:, 2])                          # share of the fine head grid
    def wp(s, P): return sstep(.070, .056, P[:, 2]) * (np.abs(P[:, 0]) > .024)                             # share of the fine paw grids
    def d(s, P):
        P = np.asarray(P, float); w = s.w(P); q = s.wp(P); o = np.zeros(len(P), np.float32); k = w + q < 1; o[k] = sample(s.B, P[k]) * (1 - w[k] - q[k]); k = w > 0; o[k] += sample(s.H, P[k]) * w[k]
        for i in (0, 1):
            k = (q > 0) & ((P[:, 1] < 0) == (i == 0))
            if k.any(): o[k] += sample(s.F[i], np.stack([np.abs(P[k, 0]), P[k, 1], P[k, 2]], 1)) * q[k]
        return o
    def n(s, P, e=.0022, eh=.0013):
        P = np.asarray(P, float); w = s.w(P); q = s.wp(P); N = np.zeros((len(P), 3)); k = w + q < 1
        if k.any(): N[k] = normal(s.B, P[k], e)[0] * (1 - w[k] - q[k])[:, None]
        k = w > 0
        if k.any(): N[k] += normal(s.H, P[k], eh)[0] * w[k][:, None]
        for i in (0, 1):
            k = (q > 0) & ((P[:, 1] < 0) == (i == 0))
            if k.any(): g = np.sign(P[k, 0]); m = normal(s.F[i], np.stack([np.abs(P[k, 0]), P[k, 1], P[k, 2]], 1), eh)[0]; m[:, 0] *= g; N[k] += m * q[k][:, None]
        return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9)
    def proj(s, P, it=3, eh=.0013):
        P = np.array(P, float)
        for _ in range(it): P -= s.n(P, eh=eh) * np.clip(s.d(P), -.006, .006)[:, None]
        return P

def mouth():
    """line of the mouth (world points, right corner -> front -> left corner) and field that is < 0 on the lower jaw"""
    z = np.load(A + '/cache/mouth.npz'); D = Field.__new__(Field); D.f = z['f']; D.lo = z['lo']; D.h = float(z['h']); D.hi = D.lo + (np.array(D.f.shape) - 1) * D.h; return z['C'], D

def toe_valleys():
    """lines between the toes of all four paws, each 60 points, front -> back"""
    z = np.load(A + '/cache/toe_lines.npz'); L = [z[k] for k in z.files]; return L + [q * [-1, 1, 1] for q in L]
