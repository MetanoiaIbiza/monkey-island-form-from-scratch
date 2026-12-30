# same.py: do the clips of the phone model move the bones like those of the big one? Largest distance of any bone over all clips, plus the numbers of the old clips compared one by one
from rig import *; from gl import Model
B, P = Model(A + '/wip/new'), Model(A + '/wip/new_m'); b, p = Played(B), Played(P); worst = {}; assert list(b.dur) == list(p.dur), 'different clips'
for n in b.dur:
    d = 0.; assert abs(b.dur[n] - p.dur[n]) < 1e-5, n
    for t in np.linspace(0, b.dur[n], 41):
        x, y = b.bones(n, t), p.bones(n, t); d = max(d, max(float(np.linalg.norm(x[k][:3, 3] - y[k][:3, 3])) for k in x))
    worst[n] = round(d * 1000, 2)
new = 'listen talk greet point shrug think laugh offer take no idle rest_sea rest_roll rest_hips'.split(); print('clips', len(worst), 'old: largest distance mm', max(v for k, v in worst.items() if k not in new), 'new:', {k: worst[k] for k in new})
def seams(M):
    """where the picture of the skin is cut two points lie at one place: they have to move alike in every shape, or a slit opens in the face. Largest difference in steps of 0.11 mm"""
    p = M['hero_skin']; w = np.unique(p.P.astype(int), axis=0, return_inverse=True)[1].ravel(); o = 0
    for k in range(p.nt):
        d = M.get(f'{p.id}/T{k}/POSITION').astype(int); hi = np.full((w.max() + 1, 3), -10**6); lo = -hi; np.maximum.at(hi, w, d); np.minimum.at(lo, w, d); o = max(o, int((hi - lo).max()))
    return o
shapes = lambda M: {p.material: p.targets for p in M.parts if p.nt}; gap = [seams(M) for M in (B, P)]; print('shapes', len(B['hero_skin'].targets), 'the same in both models:', shapes(B) == shapes(P), ' slits in the face:', gap); assert shapes(B) == shapes(P) and not any(gap)
