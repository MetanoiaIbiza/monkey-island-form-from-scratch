# check: boot (laces, shaft) coming out through the trousers above the hem, in all clips
from layers import *
def leg_frame(V, z0=.13): m = (V[:, 0] > 0) & (np.abs(V[:, 2] - z0) < .05); return V[m, :2].mean(0)
def above_hem(P, tv, tt):
    """height of points above the trouser hem at the same direction around the leg (rest pose)"""
    low = tv[(tv[:, 2] < .30)]; c = leg_frame(low); a = lambda p: np.arctan2(np.abs(p[:, 0]) - c[0], -(p[:, 1] - c[1])); al = a(low); bins = np.linspace(-np.pi, np.pi, 37); hz = np.array([low[(np.abs((al - b + np.pi) % (2 * np.pi) - np.pi) < .16), 2].min() for b in bins]); return P[:, 2] - np.interp(a(P), bins, hz)
def outer_faces(V, T):
    """cloth faces that look away from the leg axis (not the turned-in hem)"""
    c = leg_frame(V[V[:, 2] < .30]); p = V[T].mean(1); n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); q = np.stack([p[:, 0] - np.sign(p[:, 0]) * c[0], p[:, 1] - c[1]], 1); return (n[:, :2] * q).sum(1) > 0
if __name__ == '__main__':
    CL = Clips(); tr, bo = np.load('tmp/fin_trousers.npz'), np.load('tmp/fin_boots.npz'); zt = tr['V'][tr['T']][:, :, 2].max(1); Tt = tr['T'][zt < .45]; Tt = Tt[outer_faces(tr['V'], Tt)]; h = above_hem(bo['V'], tr['V'], tr['T']); sel = (h > .003) & (h < .20); print('boot vertices above the hem', sel.sum(), 'highest', h.max().round(3)); res = {}; worst = np.full(len(bo['V']), -9.)
    for f in range(len(CL.M)):
        P, Q = skin(tr['V'], tr['W'], CL.M[f]), skin(bo['V'], bo['W'], CL.M[f]); s = signed(bvh_of(P, Tt), Q[sel], .05); s = np.where(np.isnan(s), -9., s); worst[sel] = np.maximum(worst[sel], s); r = res.setdefault(str(CL.clip[f]), [0, 0.]); r[0] = max(r[0], int((s > 0).sum())); r[1] = max(r[1], float(s.max()))
    print({k: (a, round(b * 1000, 1)) for k, (a, b) in res.items()}); b = worst > 0; print('vertices ever outside', b.sum(), 'height above hem', np.histogram(h[b], np.arange(0, .2, .01)))
