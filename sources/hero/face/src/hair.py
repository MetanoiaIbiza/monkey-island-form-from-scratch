# hair.py: which hair cards the phone model can do without. Looks at the head from all sides and leaves out, one after the other, the card that uncovers the least.
#   The smooth cap under the hair shines when the sun stands behind him, so it has to stay covered, most of all at the hairline
from ras import *; from ras import _c; from gl import comps
VIEWS = [(y, u, 1.) for y in (-75, -50, -25, 0, 25, 50, 75) for u in (-4, 14)] + [(y, 16, .6) for y in (110, 145, 180, -145, -110)]; N, AT, FOV, FAR = 420, np.array([0, 1.785, .045]), 20, .75
UNDER = dict(cap=1., skin=.7, strands=.12, air=.3)      # how much it hurts when this shows between the cards
def look(pos, y, u): y, u = np.radians(y), np.radians(u); f = -np.array([np.sin(y) * np.cos(u), np.sin(u), np.cos(y) * np.cos(u)]); r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); d = pos - (AT - f * FAR); z = d @ f; k = N / 2 / np.tan(np.radians(FOV) / 2); return np.stack([N / 2 + d @ r / z * k, N / 2 - d @ np.cross(r, f) / z * k, z], 1).astype('f4')
def keep(card, under, share, step=3):
    """card = Obj with the cards (cut = its picture has holes), under = [(Obj, name in UNDER)]. Gives back True for every piece that stays"""
    c = comps(len(card.pos), card.tri); n = c.max() + 1; own = c[card.tri[:, 0]]; o = np.argsort(own, kind='stable'); tri = np.ascontiguousarray(card.tri[o], 'i4'); at = np.searchsorted(own[o], np.arange(n + 1)); lo = np.full((n, 2), 1e9); hi = np.full((n, 2), -1e9); C, X, L, base = [], [], [], []
    a = (tex(card.tex)[..., 3] * 255).astype('u1') if card.cut else None; al = np.ascontiguousarray(a) if card.cut else None; th, tw = a.shape if card.cut else (0, 0); uv = np.ascontiguousarray(card.uv, 'f4') if card.cut else None
    for k, (y, u, w) in enumerate(VIEWS):
        ID, IZ, BB, BC = np.full(N * N, -1, 'i4'), np.zeros(N * N, 'f4'), np.zeros(N * N, 'f4'), np.zeros(N * N, 'f4'); W = np.full(N * N, UNDER['air'], 'f4')
        for ob, name in under: v = look(ob.pos, y, u); _c.ras(N, N, P(v), P(ob.tri), len(ob.tri), 0, None, None, 0, 0, ctypes.c_float(0), 0, P(ID), P(IZ), P(BB), P(BC)); W[ID >= 0] = UNDER[name]; ID[:] = -1
        base.append(W * w); v = look(card.pos, y, u); Z0 = IZ.copy(); lo[:] = 1e9; hi[:] = -1e9; np.minimum.at(lo, c, v[:, :2]); np.maximum.at(hi, c, v[:, :2]); lo_, hi_ = np.clip(lo, 0, N - 1).astype(int), np.clip(hi + 1, 0, N).astype(int)
        for i in range(n):
            t = tri[at[i]:at[i + 1]]; _c.ras(N, N, P(v), P(t), len(t), 0, P(uv) if card.cut else None, P(al) if card.cut else None, tw, th, ctypes.c_float(20 if card.cut else 0), 0, P(ID), P(IZ), P(BB), P(BC)); (x0, y0), (x1, y1) = lo_[i], hi_[i]
            yy, xx = np.nonzero(ID.reshape(N, N)[y0:y1, x0:x1] >= 0); px = (yy + y0) * N + xx + x0
            if not len(px): continue
            if card.cut: q = t[ID[px]]; b, g = BB[px][:, None], BC[px][:, None]; m = card.uv[q[:, 0]] * (1 - b - g) + card.uv[q[:, 1]] * b + card.uv[q[:, 2]] * g; f = a[np.mod((m[:, 1] * th).astype(int), th), np.mod((m[:, 0] * tw).astype(int), tw)] / 255.
            else: f = np.ones(len(px))
            C.append(np.full(len(px), i)); X.append(px + k * N * N); L.append(-np.log(1 - np.minimum(f, .93))); ID[px] = -1; IZ[px] = Z0[px]
    C, X, L, W = np.concatenate(C), np.concatenate(X), np.concatenate(L), np.concatenate(base); stay = np.ones(n, bool); S = np.bincount(X, L, len(W)); drop = int(round(n * (1 - share)))
    while drop > 0:
        cost = np.bincount(C, W[X] * np.exp(-S[X]) * (np.exp(L) - 1), n); cost[~stay] = 1e9; out = np.argsort(cost)[:min(step, drop)]; stay[out] = False; drop -= len(out); gone = np.isin(C, out); S -= np.bincount(X[gone], L[gone], len(W)); C, X, L = C[~gone], X[~gone], L[~gone]
    return stay
