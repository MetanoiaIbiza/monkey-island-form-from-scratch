# skin weights of harness and chain (they ride on shirt and T-shirt), rest pose, finished parts
from fin import *
t0 = time.time(); C = Ctx(); B = C.B; arm = [i for b, i in B.bi.items() if b.split('_')[0] in ARMB]
def comp(T, n, V):
    """vertices with the same position share their weights"""
    return np.unique(np.round(V, 5), axis=0, return_inverse=True)[1].ravel()
def weld_smooth(V, T, W, it):
    key = comp(T, len(V), V); k = key.max() + 1; S = np.zeros((k, W.shape[1])); c = np.bincount(key, minlength=k)[:, None]; np.add.at(S, key, W); S /= c; t = key[T]; Q = np.stack([t[:, 0], t[:, 1], t[:, 2], t[:, 2]], 1); G = graph(k, Q); return smooth_w(S, G, it)[key]
# ---- harness: nearest cloth of the shirt body (never the sleeves), rings and rivets rigid
sh = np.load('tmp/pose_shirt.npz'); sV, sT, sW = sh['V'], sh['T'][:int(sh['outer'])], sh['W']; sT = sT[(sW[:, arm].sum(1)[sT] < .30).all(1)]; d = np.load('tmp/pose_straps.npz'); V, T, TU, TN, part = d['V'], d['T'], d['TU'], d['TN'], d['part']; W = np.zeros((len(V), sW.shape[1])); rib = part < 10; W[rib] = near_w(sV, sT, sW, V[rib])[0]; tr = T[rib[T].all(1)]; W[rib] = weld_smooth(V, tr, W, 10)[rib]; ring = {}
for r in np.unique(part[(part >= 10) & (part < 100)]): m = part == r; c = V[m].mean(0); ring[r] = (c, near_w(sV, sT, sW, c[None])[0][0])
# the strap ends are held by the ring: same movement next to it
for r, (c, w) in ring.items(): k = np.where(rib, sstep(.062, .030, np.linalg.norm(V - c, axis=1)), 0)[:, None]; W = W * (1 - k) + w * k; W[part == r] = w
rT = T[rib[T].all(1)]
for q in np.unique(part[part >= 100]): m = part == q; W[m] = near_w(V, rT, W, V[m].mean(0)[None])[0][0]
W = limit4(W); RV, RN = unpose(C, V, W, TN, T); save_fin('straps', RV, T, TU, RN, W)
# ---- chain: rides on the T-shirt, medallion rigid
te = np.load('tmp/pose_tee.npz'); d = np.load('tmp/pose_chain.npz'); V, T, TU, TN, part = d['V'], d['T'], d['TU'], d['TN'], d['part']; W = near_w(te['V'], te['T'], te['W'], V)[0]; ch = part < 2; W[ch] = weld_smooth(V, T[ch[T].all(1)], W, 8)[ch]; m = part == 3; c = V[m].mean(0); w = near_w(te['V'], te['T'], te['W'], c[None])[0][0]; b = V[part == 2].mean(0); k = np.where(ch, sstep(.06, .012, np.linalg.norm(V - b, axis=1)), 1)[:, None]; W = limit4(W * (1 - k) + w * k); RV, RN = unpose(C, V, W, TN, T); save_fin('chain', RV, T, TU, RN, W); print('done', round(time.time() - t0, 1))
