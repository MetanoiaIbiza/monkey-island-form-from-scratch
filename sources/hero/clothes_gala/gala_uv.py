# Flattening of grid pieces into metres and packing of the charts into one texture
from gala_lib import *
def arcs(P):  # cumulative length along axis 0 / 1 of a grid
    a = np.zeros(P.shape[:2]); a[1:] = np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=-1), 0); b = np.zeros(P.shape[:2]); b[:, 1:] = np.cumsum(np.linalg.norm(np.diff(P, axis=1), axis=-1), 1); return a, b
def flat_grid(P, anchor=None):
    """(u,v) in metres for a grid; anchor = column that stays vertical"""
    a, b = arcs(P); j = P.shape[1] // 2 if anchor is None else anchor; u = b - b[:, [j]]; v = np.repeat(a.mean(1)[:, None], P.shape[1], 1); return np.stack([u, v], -1)
class Pack:
    def __init__(s, pad=.004): s.ch = {}; s.pad = pad
    def add(s, name, uv, rot=False, scale=1.): uv = np.asarray(uv, float) * scale; uv = np.stack([uv[..., 1], -uv[..., 0]], -1) if rot else uv; lo = uv.reshape(-1, 2).min(0); s.ch[name] = [uv - lo, uv.reshape(-1, 2).max(0) - lo, scale]
    def shelves(s, W, order):
        x = y = h = 0; pos = {}; p = s.pad
        for n in order:
            w, hh = s.ch[n][1] + p * 2
            if x + w > W + 1e-9: x = 0; y += h; h = 0
            pos[n] = (x + p, y + p); x += w; h = max(h, hh)
        return pos, y + h
    def solve(s, order=None):
        order = order or sorted(s.ch, key=lambda n: -s.ch[n][1][1]); lo, hi = .1, 5.
        for _ in range(40):
            W = (lo + hi) / 2; ok = max(c[1][0] + 2 * s.pad for c in s.ch.values()) <= W and s.shelves(W, order)[1] <= W; lo, hi = (lo, W) if ok else (W, hi)
        pos, h = s.shelves(hi, order); s.W = hi; s.pos = pos; fill = sum(np.prod(c[1]) for c in s.ch.values()) / hi ** 2; return hi, fill
    def uv(s, name): return (s.ch[name][0] + np.array(s.pos[name])) / s.W
    def to_uv(s, name, local, rot=False):   # local: metre coordinates relative to the chart's own flattening minimum
        return (np.asarray(local) + np.array(s.pos[name])) / s.W
