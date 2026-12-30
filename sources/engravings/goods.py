# goods.py: paper and small things for the plates: sea charts, torn pieces, feathers, fur, pots
from people import *
def chart_art(seed=1, island=(.46, .52, .27), rose=(.77, .26, .085), more=1, rhumbs=True):
    """what is drawn on a sea chart: a list of (points in 0..1 across and down, width, closed)"""
    g = np.random.RandomState(seed); L_ = []; box_ = lambda a: np.array([(a, a), (1 - a, a), (1 - a, 1 - a), (a, 1 - a), (a, a)]); [L_.append((resample(box_(a), 160), w)) for a, w in ((.035, 1.3), (.062, .9))]
    for k in range(40): u = .062 + (1 - .124) * (k + .5) / 40; [L_.append((np.array(p), .8)) for p in (([(u, .035), (u, .062)], [(u, .938), (u, .965)], [(.035, u), (.062, u)], [(.938, u), (.965, u)]) if k % 2 else ())]
    def coast(cx, cy, r, sd, ticks=True):
        a = np.linspace(0, 2 * np.pi, 220); q = r * (1 + .46 * noise1(a * .95 + sd * 3, sd) * np.sin(a / 2) ** .5 + .13 * noise1(a * 3.6, sd + 1) + .055 * noise1(a * 11, sd + 2) + .03 * noise1(a * 23, sd + 4)); p = np.c_[cx + np.cos(a) * q * 1.18, cy + np.sin(a) * q]; p[-1] = p[0]; L_.append((p, 1.5))
        if ticks:      # short lines on the water side of the coast
            for i in range(0, 219, 3): n = p[i] - [cx, cy]; s = np.sign(n[0] + 1e-6); L_.append((np.array([p[i], p[i] + [s * (.012 + .012 * g.rand()), 0]]), .8))
        return p
    p = coast(*island, seed); cx, cy, r = island
    for i in range(6): a = g.rand() * 6.28; q = r * .55 * math.sqrt(g.rand()); x, y = cx + math.cos(a) * q, cy + math.sin(a) * q; h = .022 + .016 * g.rand(); L_.append((np.array([(x - h, y), (x - h * .3, y - h * 1.5), (x + h * .1, y - h * .7), (x + h * .5, y - h * 1.2), (x + h * 1.2, y)]), 1.)); [L_.append((np.array([(x - h * .2 + j * h * .22, y - h * 1.2 + j * h * .35), (x + h * (.1 + .25 * j), y - h * .2)]), .8)) for j in range(3)]      # hills
    for i in range(26): k = int(g.rand() * 210); d = nrm(np.array([cx, cy]) - p[k]); l = .03 + .045 * g.rand(); t = np.linspace(.012, l, 12); L_.append((p[k] + d * t[:, None] + np.array([-d[1], d[0]]) * (.0035 * np.sin(t * 900 * (1 + .2 * g.rand())))[:, None], .8))      # names of coves, too small to read
    for i in range(more): coast(.14 + .10 * g.rand() + .55 * (i % 2), .80 + .06 * g.rand(), .030 + .02 * g.rand(), seed + 7 + i, False)
    rx, ry, rr = rose
    if rhumbs:
        for i in range(32):
            a = 2 * np.pi * i / 32; d = np.array([math.cos(a), math.sin(a)]); t = min([(q - c) / v for q, c, v in ((.062, rx, d[0]), (.938, rx, d[0]), (.062, ry, d[1]), (.938, ry, d[1])) if abs(v) > 1e-6 and (q - c) / v > 0]); L_.append((np.array([rx, ry]) + d * np.linspace(rr * 1.1, t, 40)[:, None], .7 if i % 2 else .8))
    t = np.linspace(0, 2 * np.pi, 60); [L_.append((np.c_[rx + np.cos(t) * k * rr, ry + np.sin(t) * k * rr], w)) for k, w in ((1., 1.1), (.86, .8), (.3, .8))]
    for i in range(8): a = 2 * np.pi * i / 8 - np.pi / 2; k = (1.18 if i == 0 else 1.) if i % 2 == 0 else .62; d, n = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)]); o = np.array([rx, ry]); q = .16 * rr; b = o + (d + n) * q * .8, o + (d - n) * q * .8; L_.append((np.array([b[0], o + d * rr * k, b[1]]), 1.)); L_.append((np.array([o, o + d * rr * k]), .8)); [L_.append((np.array([lerp(o, b[1], j) * .0 + o + (d - n) * q * .8 * (1 - j) + d * rr * k * j, o + d * rr * k * j]), .9)) for j in (.12, .26, .40, .54, .68)]
    return L_
def bitten(bites, teeth=5, seed=1):
    """what is left of a sheet: bites = list of (u, v, radius, height / width of the sheet). Every bite has the small waves of the teeth"""
    def f(u, v):
        ok = np.ones(np.shape(u), bool)
        for i, (a, b, r, k) in enumerate(bites): x, y = u - a, (v - b) * k; w = np.arctan2(y, x); ok &= np.hypot(x, y) > r * (1 + .075 * np.abs(np.sin(w * teeth + i * 1.7)) + .05 * np.sin(w * 3 + i * 2.1 + seed))
        return ok
    return f
def edge_of(mask, n=400):
    """the edges of what is left, as lines in u, v"""
    y, x = np.mgrid[0:n, 0:n] / (n - 1); f = np.pad(mask(x, y).astype(float), 1); import skimage.measure as SM; return [np.clip((c[:, ::-1] - 1) / (n - 1), 0, 1) for c in SM.find_contours(ND.gaussian_filter(f, .7), .5) if len(c) > 12]
def sheet(pl, S, art=(), part='paper', mask=None, nu=70, nv=90, n_hole=1100, rim=1.7, thin=1., lift=.0035, g='u'):
    """a sheet of paper: S(u, v) -> places in space (u across, v down). mask(u, v) -> True where paper is left"""
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv)); P = S(u, v); m = grid(P, 180, g=g); m.uv = np.stack([u, v], -1).reshape(-1, 2)[quads(nv, nu)]
    if mask is not None: y, x = np.mgrid[0:n_hole, 0:n_hole] / (n_hole - 1); m.hole = np.where(mask(x, y), 255, 0).astype(np.uint8)
    pl.add(m, part); box_ = [np.c_[np.linspace(0, 1, 40), np.zeros(40)], np.c_[np.ones(40), np.linspace(0, 1, 40)], np.c_[np.linspace(1, 0, 40), np.ones(40)], np.c_[np.zeros(40), np.linspace(1, 0, 40)]]
    for c in (box_ if mask is None else edge_of(mask)): c = resample(c, max(12, len(c))) if len(c) < 60 else c; pl.line(S(c[:, 0], c[:, 1]), rim, part, lift=.006, hand=.7)
    for p, w in art:
        q = resample(p, max(3, int(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() * 70) + 2)) if len(p) < 30 else p; ok = mask(q[:, 0], q[:, 1]) if mask is not None else np.ones(len(q), bool)
        for seg in np.split(np.arange(len(q)), np.nonzero(np.diff(ok.astype(int)))[0] + 1):
            if ok[seg[0]] and len(seg) > 1: pl.line(S(q[seg, 0], q[seg, 1]), w * thin, part, lift=lift, hand=.6, taper=(.3, .3))
def peg(pl, c, k=1.): c = np.asarray(c, float); [pl.add(board(c + [e * .004 * k, .022 * k, .006 * k], c + [e * .009 * k, -.034 * k, .006 * k], .009 * k, .010 * k, (0, 0, 1), to=.8), 'wood', alb=1.) for e in (-1, 1)]
def hung(pl, w, h, seed, sag=.05, curl=.05, art=None, mask=None, part='paper', thin=1.):
    """a chart on the line: held by two pegs, it bows between them, the lower edge rolls up a little. Middle of the upper edge at 0, 0, 0; faces +z"""
    def S(u, v): u, v = np.asarray(u, float), np.asarray(v, float); x = (u - .5) * w * (1 - .03 * v); s = np.sin(u * np.pi); z = curl * np.sin((u - .5) * 5.4 + seed) * (.4 + .8 * v) + .035 * np.sin(v * 5 + seed * 2) + .10 * np.clip(v - .82, 0, 1) ** 1.2 * 2.2; y = -h * v - sag * s * (1 - v) ** 3 + .30 * np.clip(v - .88, 0, 1) ** 2 * h; return np.stack([x, y, z], -1)
    sheet(pl, S, art if art is not None else chart_art(seed), part, mask, thin=thin); [peg(pl, S(np.array(u), np.array(.012)) + [0, .01, .004]) for u in (.03, .97)]
def feather(pl, a, b, up, w, part='feather', bow=.10, slits=(), lop=.42, seed=1, quill=.14, twist=0., n=44, shaft=1.5, barbs=0):
    """a feather from a (quill) to b (tip): two vanes at a shaft, the lines run from the shaft outwards and forwards. lop: share of the narrow vane; slits: list of (side, place 0..1)"""
    a, b, up = (np.asarray(v, float) for v in (a, b, up)); L_ = np.linalg.norm(b - a); ax = (b - a) / L_; sd = nrm(np.cross(ax, up)); nn = np.cross(sd, ax); t = np.linspace(0, 1, n); C_ = a + ax * L_ * t[:, None] + nn * (bow * L_ * np.sin(t * np.pi))[:, None]; f = np.interp(t, [0, quill, quill + .05, quill + .20, .62, .84, .95, 1], [0, 0, .45, .88, 1., .82, .46, .03]); g = np.random.RandomState(seed); pl.add(tube(C_, w * .030 * (1.15 - t), 7), part)
    for s, k in ((-1, lop), (1, 1 - lop)):
        q = f * (1 + .05 * noise1(t * 14 + s, seed))
        for e, pos in slits:
            if e == s: q = q * (1 - .75 * np.exp(-((t - pos) / .016) ** 2))
        u = np.linspace(0, 1, 9); sw = L_ * .085 * u ** 1.3; P = C_[:, None] + (sd * s * w * k)[None, None] * (q[:, None] * u)[..., None] + ax * (sw[None] * f[:, None])[..., None] + nn * ((.10 + twist * s) * w * (q[:, None] * u ** 1.6) * -1)[..., None]; pl.add(grid(P if s > 0 else P[:, ::-1], 180, g='v', uv=False), part); pl.line(P[:, -1][f > .02], 1.15, part)
        for i in range(barbs): j = int((quill + .06 + (.9 - quill) * g.rand()) * n); pl.line(P[min(j, n - 1)], .85, part, lift=.006)
    pl.line(C_ + nn * w * .012, shaft, part, lift=.01, taper=(1, .3)); return C_
def fur(pl, m, n, L_=.05, part='goat', w=1.1, seed=1, lay=.30, tone=.12, jit=16., keep=None, taper=(.25, .9), bend=.25):
    """single hairs on a coat: short bent strokes that lie along the grain, only where it is darker than tone. keep(p) -> True where they may grow"""
    g = np.random.RandomState(seed); ar = np.linalg.norm(np.cross(m.p[:, 1] - m.p[:, 0], m.p[:, 2] - m.p[:, 0]), axis=1)
    if keep is not None: ar = ar * keep(m.p.mean(1))
    T = g.choice(len(ar), n, p=ar / ar.sum()); b = g.dirichlet((1, 1, 1), n)[..., None]; p, nr, gr = (m.p[T] * b).sum(1), nrm((m.n[T] * b).sum(1)), (m.g[T] * b).sum(1); gr = nrm(gr - nr * (gr * nr).sum(1, keepdims=True)); sd = np.cross(nr, gr); a = np.radians(jit) * g.randn(n)[:, None]; gr = gr * np.cos(a) + sd * np.sin(a); t = np.linspace(0, 1, 7)[:, None]
    for i in range(n): l = L_ * (.6 + .8 * g.rand()); pl.line(p[i] + gr[i] * l * t + sd[i] * l * bend * (g.rand() - .5) * t ** 2 + nr[i] * (lay * l * t ** 1.5 + .001), w, part, lift=.006, taper=taper, tone=tone, hand=.5)
def inkpot(pl, c, r=.030, part='pot', quill=None):
    c = np.asarray(c, float); pl.add(lathe([(.001, 0), (r * 1.05, 0), (r * 1.12, r * .3), (r * 1.0, r * 1.0), (r * .55, r * 1.35), (r * .50, r * 1.55), (r * .66, r * 1.68), (r * .60, r * 1.72), (r * .40, r * 1.60)], 40).tf(None, c), part)
    if quill is not None: feather(pl, c + [0, r * .9, 0], c + np.asarray(quill, float), (.1, .1, 1), r * 2.0, 'feather', bow=.08, slits=((1, .55), (-1, .4)), seed=3)
def book(pl, c, R, s=(.26, .05, .19), part='cover', pages='paper'):
    """a closed account book: covers, back and the lines of the pages"""
    q = Put(pl.sc, R, c, 1., pl); w, h, d = s; [q.add(box((0, y, 0), (w, .006, d), None, 0), part) for y in (.003, h)]; q.add(box((-w / 2 + .004, h / 2, 0), (.008, h, d), None, 2), part); q.add(box((.002, h / 2, 0), (w - .02, h - .008, d - .014), None, 0), pages)
    for i in range(7): y = .008 + (h - .012) * (i + .5) / 7; q.line([(-w / 2 + .02, y, d / 2 - .0065), (w / 2 - .01, y + .001, d / 2 - .0065)], .8, pages, lift=.004)
def scrap(pl, c, s, seed, tilt=(0, 0), part='paper', art=True):
    """a bitten-off piece that lies about, with a bit of coast on it"""
    g = np.random.RandomState(seed); a = np.linspace(0, 2 * np.pi, 46, endpoint=False); r = s * (.62 + .38 * noise1(a * 1.1 + seed, seed)) * (1 + .07 * np.abs(np.sin(a * 6))); p = np.c_[np.cos(a) * r * 1.25, np.sin(a) * r]; R = rot('x', -90 + tilt[0]) @ rot('y', tilt[1]) @ rot('z', g.rand() * 360); q = Put(pl.sc, R, c, 1., pl); m = flat(p); m.p[..., 2] += .16 * (m.p[..., 0] ** 2) / s; q.add(m, part); z = .16 * p[:, 0] ** 2 / s; e = np.c_[p, z + .001]; q.line(np.concatenate([e, e[:1]]), 1.5, part, lift=.01)
    if art: x = np.linspace(-.9, .9, 40) * s; y = s * .30 * noise1(x / s * 3.1, seed + 2); ok = np.array([np.hypot(u, v) < .55 * s for u, v in zip(x, y)]); L_ = np.c_[x, y, .16 * x * x / s + .002]; q.line(L_[ok], 1.2, part, lift=.01); [q.line([L_[i], L_[i] + [0, s * (.10 + .12 * g.rand()), 0]], .8, part, lift=.01) for i in np.nonzero(ok)[0][::3]]
