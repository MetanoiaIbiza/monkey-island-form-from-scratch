# touch.py [clips] [step]: how deep hands and forearms go into cloth, trousers and face in every clip, both outfits (mm; the present idle for comparison). The cloth is covered with points every 7 mm, a hand point behind the nearest cloth point counts as inside
from clips import *; from gl import Model; from scipy.spatial import cKDTree
CLOTH = dict(island=('hero_shirt', 'hero_tee', 'hero_straps', 'hero_trousers', 'hero_belt'), gala=('hero_jacket', 'hero_shirt_black', 'hero_trousers', 'hero_belt')); STEP = 3
def shares(M):
    J = M.joints; ix = lambda ks, s=None: [i for i, n in enumerate(J) if any(k in n for k in ks) and (s is None or n.endswith('_' + s))]; far = {s: ix(('lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb'), s) for s in 'lr'}; whole = {s: far[s] + ix(('upperarm', 'clavicle'), s) for s in 'lr'}
    return far, whole, lambda p, js: sum(p.wt[:, k] * np.isin(p.J[:, k], js) for k in range(4))
def cover(p, T, step=.007):
    """points on the triangles T: (triangle, weights)"""
    if not len(T): return np.zeros(0, int), np.zeros((0, 3))
    a, b, c = (p.pos[T[:, k]] for k in range(3)); n = np.clip(np.ceil(np.maximum.reduce([np.linalg.norm(a - b, axis=1), np.linalg.norm(b - c, axis=1), np.linalg.norm(c - a, axis=1)]) / step).astype(int), 1, 14); t, w = [], []
    for k in np.unique(n):
        g = np.array([(i + 1 / 3, j + 1 / 3) for i in range(k) for j in range(k - i)]) / k; v = np.flatnonzero(n == k); t.append(np.repeat(v, len(g))); q = np.tile(g, (len(v), 1)); w.append(np.stack([1 - q.sum(1), q[:, 0], q[:, 1]], 1))
    return np.concatenate(t), np.concatenate(w)
class Touch:
    def __init__(T, M, sk, wear):
        far, whole, share = shares(M); T.fn = skinner(M, sk); T.C = []; T.A = []; T.names = []
        for p in M.parts:
            if p.material in CLOTH[wear]:
                for s in 'lr': tri = p.tri[(share(p, whole[s])[p.tri] < .3).all(1)]; t, w = cover(p, tri); T.C.append((s, p, tri, t, w, p.material[5:]))
            if p.material in ('hero_skin', 'hero_beard'): hd = [M.joints.index('head')]; tri = p.tri[(share(p, hd)[p.tri] > .8).all(1)]; t, w = cover(p, tri); [T.C.append((s, p, tri, t, w, 'face')) for s in 'lr']
            if p.material in ('hero_skin', 'hero_skin_' + wear, 'hero_jacket' if wear == 'gala' else ''):
                for s in 'lr': T.A.append((s, p, np.flatnonzero(share(p, far[s]) > .97)))
    def at(T, pose):
        f = T.fn(pose); cache = {}; S = lambda p: cache.setdefault(id(p), f(p, p.pos, p.nor)); out = {}
        for s in 'lr':
            P_, N_, K = [], [], []
            for ss, p, tri, t, w, nm in T.C:
                if ss != s: continue
                a, b = S(p); V_ = tri[t]; P_.append((a[V_] * w[..., None]).sum(1)); N_.append((b[V_] * w[..., None]).sum(1)); K += [nm] * len(t)
            C = np.concatenate(P_); N = np.concatenate(N_); K = np.array(K); tr = cKDTree(C)
            for ss, p, v in T.A:
                if ss != s or not len(v): continue
                x = S(p)[0][v]; d, j = tr.query(x, k=6, distance_upper_bound=.05); ok = np.isfinite(d[:, 0]); j = np.where(np.isfinite(d), j, 0); h = np.einsum('ijk,ijk->ij', x[:, None] - C[j], N[j]); inside = ok & (np.where(np.isfinite(d), h < 0, True).all(1)); dep = np.where(inside, -d[:, 0], np.where(ok, d[:, 0], .05))
                for nm in np.unique(K[j[ok, 0]]) if ok.any() else []:
                    m = ok & (K[j[:, 0]] == nm); k = np.flatnonzero(m)[np.argmin(dep[m])]; key = f'{s} {nm}'; val = (round(float(dep[k]) * 1e3, 1), int((dep[m] < -.0015).sum()), p.material[5:], [round(float(q), 2) for q in x[k]])
                    if key not in out or val[0] < out[key][0]: out[key] = val
        return out
def worst(T, P, step=STEP):
    w = {}
    for i in range(0, len(P), step):
        for k, v in T.at(P[i]).items():
            if k not in w or v[0] < w[k][0]: w[k] = v + (round(i / FPS, 2),)
    return w
if __name__ == '__main__':
    import pickle; M = Model(A + '/wip/new'); sk = load_sk(); PK = pickle.load(open(A + '/wip/poses.pkl', 'rb'))
    def pose(x): p = sk.pose(); p.d, p.t = x; return p
    names = sys.argv[1].split(',') if len(sys.argv) > 1 and sys.argv[1] != '-' else list(CLIPS); st = int(sys.argv[2]) if len(sys.argv) > 2 else STEP
    for wear in ('island', 'gala'):
        T = Touch(M, sk, wear); w = worst(T, [poses.idle_pose(sk, u) for u in (0, .25, .5, .75)], 1); print(wear, 'IDLE NOW', {k: v[:4] for k, v in w.items() if v[0] < 4}, flush=True)
        for n in names: P = [pose(x) for x in PK[n][3]]; w = worst(T, P, st); print(wear, n, {k: v for k, v in w.items() if v[0] < 1}, flush=True)
