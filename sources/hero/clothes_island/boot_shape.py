# shape of the left boot: lofted rings around the foot, sole, laces. f = forward (-y), x lateral = +x, z up. metres
from cloth import *
from scipy.interpolate import PchipInterpolator, CubicSpline
XC = PchipInterpolator([-.07, .0, .06, .13, .18, .22, .26], [.2035, .2035, .2045, .2050, .2030, .1975, .1930])      # centre line of the foot
#            fB      zB     fF     zF     width at relative length .12 .3 .5 .7 .88        (half widths medial = lateral, shape of the outline)
RINGS = [(-.0600, .0200, .2480, .0220, .0345, .0385, .0400, .0510, .0465),
         (-.0635, .0340, .2520, .0370, .0365, .0405, .0420, .0535, .0490),
         (-.0645, .0520, .2430, .0540, .0365, .0400, .0410, .0515, .0465),
         (-.0635, .0700, .2150, .0720, .0350, .0385, .0390, .0460, .0405),
         (-.0610, .0880, .1760, .0885, .0330, .0370, .0365, .0400, .0340),
         (-.0575, .1060, .1360, .1050, .0315, .0355, .0350, .0355, .0290),
         (-.0540, .1240, .1020, .1250, .0310, .0355, .0360, .0340, .0265),
         (-.0525, .1430, .0790, .1480, .0315, .0375, .0385, .0355, .0265),
         (-.0540, .1650, .0690, .1730, .0325, .0395, .0410, .0375, .0275),
         (-.0565, .1880, .0680, .1980, .0335, .0410, .0430, .0395, .0290)]
def ring(R, n):
    """n points, start at the back seam, over the lateral side to the toe and back over the medial side"""
    fB, zB, fF, zF, *w = R; th = np.arange(n) / n * 2 * np.pi; L = fF - fB
    s = .5 - .5 * np.cos(th); hw = PchipInterpolator([0, .12, .3, .5, .7, .88, 1.], [w[0] * .93, w[0], w[1], w[2], w[3], w[4], w[4] * .80])(s)   # width without the closing ends
    p = 2.55; e = np.clip(1 - np.abs(2 * s - 1) ** p, 0, 1) ** (1 / p); side = np.where(th <= np.pi, 1., -1.); y = np.sqrt(np.clip(1 - np.abs(2 * s - 1) ** 2, 0, 1)); f = fB + s * L; x = XC(f) + side * hw * e ** .92
    return np.stack([x, -f, zB + (zF - zB) * s], 1)
def loft(nth, nt, t=None):
    """(nth, nt+1, 3) grid; t: ring parameter 0..1"""
    K = np.stack([ring(R, 240) for R in RINGS]); ts = np.linspace(0, 1, nt + 1) if t is None else np.asarray(t)
    # even spacing around each ring (arc length blended with the angle so that the toe has enough points)
    out = []
    for r in K:
        c = np.concatenate([r, r[:1]]); a = arclen(c); a /= a[-1]; g = np.arange(nth) / nth; idx = np.interp(g, a, np.arange(241)); h = np.arange(nth) / nth * 240; q = .75 * idx + .25 * h; out.append(np.stack([np.interp(q, np.arange(241), c[:, k]) for k in range(3)], 1))
    K = np.stack(out); d = np.linalg.norm(np.diff(K, axis=0), axis=2).mean(1); u = np.concatenate([[0], np.cumsum(d)]); u /= u[-1]; return np.moveaxis(CubicSpline(u, K, axis=0)(ts), 0, 1)
