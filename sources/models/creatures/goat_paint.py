"""Paints the coat: thousands of overlapping tufts. The upper tuft hides the root of the next one, each has the colour of the place it grows from."""
from goat_shape import *
def tufts(f, n=5200, seed=5):
    P, N, T = f.mesh(); r = np.random.RandomState(seed); head, leg, _ = parts(P); a = np.linalg.norm(np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), axis=1); size = lambda h, l: 1 - .60 * h - .38 * l
    w = a / size(head[T[:, 0]], leg[T[:, 0]]) ** 2; i = r.choice(len(T), n * 5, p=w / w.sum()); u, v = r.rand(2, n * 5); q = u + v > 1; u[q], v[q] = 1 - u[q], 1 - v[q]; Q = P[T[i, 0]] * (1 - u - v)[:, None] + P[T[i, 1]] * u[:, None] + P[T[i, 2]] * v[:, None]
    # even spacing: throw away points that sit too close to an earlier one
    hq, lq, _ = parts(Q); s = size(hq, lq); d0 = np.sqrt((a.sum() / 2) / n) * .80; tr = cKDTree(Q); keep = np.ones(len(Q), bool)
    for k, nb in enumerate(tr.query_ball_point(Q, d0 * s)):
        if keep[k]:
            for j in nb:
                if j > k: keep[j] = False
    Q = Q[keep]; s = s[keep]; N = f.grad(Q); D = flow(Q, N); sd = np.cross(N, D); a = r.normal(0, .24, len(Q))[:, None]; D = D * np.cos(a) + sd * np.sin(a); return dict(Q=Q, N=N, D=D, L=(.074 * s * r.uniform(.8, 1.25, len(Q))), w=(.0135 * s * r.uniform(.85, 1.2, len(Q))), C=coat(Q), v=r.normal(0, 1, len(Q)), r=r.rand(len(Q)))
def paint(tf, P, N, k=26, fine=True):
    """for points on the skin: colour, height of the hair (metres), shade in the gaps"""
    n = len(P); out = np.zeros((n, 3)); hh = np.zeros(n); ao = np.ones(n); tr = cKDTree(tf['Q'])
    for c in range(0, n, 60000):
        p = P[c:c + 60000]; nn = N[c:c + 60000]; _, i = tr.query(p, k=k); q = p[:, None] - tf['Q'][i]; D = tf['D'][i]; L = tf['L'][i]; w = tf['w'][i]; a = (q * D).sum(2) / L; sd = np.cross(tf['N'][i], D); b = (q * sd).sum(2) / w
        prof = np.where(a < .55, 1.12, 1.12 * np.sqrt(np.clip(1 - ((a - .55) / .45), 0, 1)) + 1e-3); bb = np.abs(b) / prof; ok = (a > -.05) & (a < 1) & (bb < 1) & ((tf['N'][i] * nn[:, None]).sum(2) > .35)
        pri = np.where(ok, a + tf['r'][i] * .16, -1); j = pri.argmax(1); m = np.arange(len(p)); none = ~ok[m, j]; a1, b1, i1 = np.clip(a[m, j], 0, 1), b[m, j] / prof[m, j], i[m, j]; i1 = np.where(none, i[:, 0], i1); a1 = np.where(none, .15, a1); b1 = np.where(none, .5, np.clip(b1, -1, 1))
        # distance to the edge of the next tuft above: soft shadow line
        st = np.sin((b[m, j] * 5.2 + tf['v'][i1] * 9) + np.sin(a1 * 5 + tf['v'][i1] * 4) * .7) * .5 + .5; round_ = np.sqrt(np.clip(1 - b1 ** 2, 0, 1)); tip = sstep(.35, 1, a1)
        tone = .80 + .15 * tip + .17 * round_ + .070 * tf['v'][i1] * .6 + (.07 * (st - .5) if fine else 0); base = tf['C'][i1]; lum = base.mean(1, keepdims=True); warm = np.clip(1 - tone, -.2, .5)[:, None]
        col = base * tone[:, None]; col = col * (1 - warm * np.array((-.06, .14, .34))); out[c:c + 60000] = np.where(none[:, None], base * .72, col); hh[c:c + 60000] = np.where(none, 0, (.0010 + .0042 * a1 * round_ + .0016 * round_ + (.0005 * st if fine else 0)) * tf['w'][i1] / .0135)
    return out, hh, ao

def locks(f):
    """beard, forelock, mane, chest, belly, trousers, tail: list of (P, N, T, uv, colour at the root, name)"""
    r = np.random.RandomState(3); out = []; j = lambda a: r.uniform(-a, a); K = HD[1]
    def put(p, d, L, w, name, bend=(0, -1, 0), curl=.5, n=4, sides=4, flat=.55, up=None, col=None, snap=True):
        p = np.array(p, float); p = f.snap(p[None])[0] if snap else p; P, N, T, uv = lock(f, p, d, L * r.uniform(.78, 1.18), w * r.uniform(.85, 1.15), bend, curl, n, sides, flat, up=up); c = coat(p[None])[0] if col is None else col; out.append((P, N, T, uv, c * r.uniform(.86, 1.02), name))
    h = lambda a: K @ np.array(a, float)
    for i, (x, z) in enumerate([(0, .218), (-.013, .208), (.013, .204), (-.020, .184), (.020, .180), (0, .192), (-.011, .160), (.011, .156), (0, .172)]): put(hw((x, -.100, z)), h((x * 5 + j(.10), -1, -.32 + j(.12))), .152 - .06 * (abs(x) > .017) - .025 * (z < .165), .0205, 'beard', (0, -.55, .85), .55 + j(.1), n=5, up=h((1, 0, .2)), col=CREAM * .97)
    for s in (-1, 1):
        for z, L in ((.072, .070), (.040, .085), (.008, .075)): put(hw((s * .046, -.092, z)), h((s * .10, -.8, -.75)), L, .019, 'jowl')
    for i, (x, z, a, L) in enumerate(((0, .042, .04, .118), (-.010, .041, -.18, .124), (.011, .040, .20, .112), (-.019, .037, -.40, .112), (.020, .036, .42, .118), (-.028, .031, -.66, .098), (.029, .030, .70, .102), (-.036, .022, -.98, .084), (.036, .020, .94, .080), (.004, .014, .10, .100), (-.014, .020, -.30, .104), (.015, .018, .34, .098))):
        put(hw((x, .092, z)), h((a * .55 + j(.1), .45, .85)), L, .0108, 'forelock', h((a * .30, -1, .30)), .92, n=5, sides=3, up=h((0, .8, .6)), col=(CREAM * .86 if i in (0, 2, 10) else CHEST * .62 if i % 2 else CHEST * .85))
    for i in range(15): t = i / 14; p = np.array((0, 1.155 - .275 * t - .02 * np.sin(t * 3), .500 - .345 * t)); s = (-1, 1, 0)[i % 3]; q = p + (s * .016, 0, 0); put(q, (s * .42 + j(.1), .02 - .2 * t, -.8), .092 - .02 * t, .0150, 'mane', (s * .25, -1, -.3), .6, up=(s * .5, 1, 0), sides=3, col=coat(f.snap(q[None]))[0] * .86)
    for i, (x, y, z) in enumerate([(0, .955, .56), (.035, .90, .52), (-.035, .90, .52), (.01, .84, .47), (.050, .81, .45), (-.050, .81, .45), (-.02, .765, .44), (.030, .745, .45), (-.066, .755, .42), (.072, .75, .42)]): put((x, y, z), (x * 2.0, -.95, -.15), .100, .0185, 'throat', (0, -1, .1), .5, sides=3)
    for i, (x, y, z) in enumerate([(0, .70, .47), (.040, .68, .46), (-.042, .675, .46), (.022, .635, .46), (-.026, .625, .46), (.072, .635, .42), (-.074, .63, .42), (.050, .59, .44), (-.050, .585, .44), (0, .575, .44), (.024, .55, .43), (-.026, .545, .43)]): put((x, y, z), (x * 1.6, -1, -.10), .104, .0195, 'chest', (0, -1, -.1), .5, sides=3)
    for s in (-1, 1):
        for i in range(9): t = i / 8; put((s * (.100 + .026 * np.sin(t * 3.1) + j(.012)), .462 - .012 * np.sin(t * 3.1) + j(.01), .140 - .330 * t), (s * .10, -.50, -1), .082 + .014 * np.sin(t * 3.1), .0265, 'belly', (0, -.9, -.5), .55)
        for i in range(5): t = i / 4; put((s * (.085 + .035 * t), .690 - .215 * t, -.425 + .070 * t), (s * .10, -.95, -.35 + j(.1)), .100 - .012 * t, .0255, 'trousers', (0, -1, .0), .5)
    for i in range(10): a = i / 10 * 2 * np.pi; put((np.cos(a) * .016, .897 + np.sin(a) * .010, -.512), (np.cos(a) * .42, .85 + np.sin(a) * .26, -.62), .120 - .022 * (np.sin(a) < 0), .0215, 'tail', (np.cos(a) * .25, -.35, -1), .62, n=5, up=(np.cos(a), np.sin(a), .2), snap=False)
    return out
def sprig(s=1):
    """what is left of the rosemary: a twig with needles and violet flowers in the corner of the mouth"""
    r = np.random.RandomState(8); a = hw((s * .030, LIP(.205) - .001, .205)); K = HD[1]; q = a - K @ np.array((s * .02, 0, 0)); pts = [q]; d = K @ np.array((s * .92, -.12, .42)); ms = []
    for i in range(6): d = d + np.array((0, -.10, 0)); q = q + d / np.linalg.norm(d) * .043; pts.append(q)
    pts = np.array(pts); P, N, T, uv = tube(curve(pts, 5), np.linspace(.0055, .0028, 5), 3); ms.append((P, N, T, uv, lin('#5d4a30')))
    for i in range(16):
        t = .22 + .78 * i / 15; k = t * 6; b = int(min(k, 5)); c = pts[b] + (pts[b + 1] - pts[b]) * (k - b); u = pts[b + 1] - pts[b]; u /= np.linalg.norm(u); v = r.normal(size=3); v -= u * (v @ u); v /= np.linalg.norm(v); e = v * .9 + u * .55; L = .043 * (1.15 - .4 * t)
        P, N, T, uv = tube(np.array([c, c + e * L * .5, c + e * L]), np.stack([np.array((.0030, .0062, .0005)), np.array((.0014, .0022, .0004))], 1), 3, up=u); ms.append((P, N, T, uv, lin('#7a965c') * r.uniform(.75, 1.2)))
        if i % 3 == 1: P, N, T, uv = tube(np.array([c + v * .004, c + v * .016 + u * .005, c + v * .026 + u * .008]), np.array((.0050, .0150, .0020)), 4, up=u); ms.append((P, N, T, uv, lin('#9a86f0')))
    return ms
