# teeth.py: the inside of the mouth as one small mesh: upper and lower row of teeth with gums, tongue, dark throat. Colours lie in the points (no picture). Everything hangs on the bone of the head; the lower row and the tongue go with the jaw.
#   build(level) -> dict(pos, tri, col (linear 0..1), jaw (0..1 how far a point goes with the jaw), kind, bend (0..1 how far its normal is turned down, see bend())). level 0 = computer, 1 = phone
from lib import *
JAW = np.array([0, 1.6740, .0700])      # the middle of the two jaw joints, just in front of the ears
ENAMEL, GUM, TONGUE = np.array([.64, .54, .42]), np.array([.36, .108, .090]), np.array([.57, .150, .112])
WARM = np.array([[1, 1, 1], [1.02, .98, .85], [1, 1, 1]])      # inside a mouth all light is reddened by the walls. The game has only blue light from the sky in the shade, so the lower row is painted warmer
UP = dict(w=[8.6, 6.7, 7.7, 7.0, 6.8, 10.2, 9.6], h=[9.6, 8.6, 9.6, 8.0, 7.6, 7.0, 6.6], t=[2.0, 2.0, 2.8, 7.0, 7.5, 9.0, 9.0], tip=[0, .55, .1, .5, .7, .9, 1.2], a=27.0, b=44, z=.1569, y=1.6273, sgn=1)
LO = dict(w=[5.4, 6.0, 7.0, 7.1, 7.2, 11.0, 10.6], h=[8.4, 8.6, 9.6, 8.0, 7.4, 6.8, 6.4], t=[2.0, 2.2, 3.0, 6.8, 7.4, 9.0, 9.0], tip=[0, 0, -.5, .1, .3, .3, .2], a=24.4, b=41.5, z=.1548, y=1.6287, sgn=-1)
def arch(q, s):
    """point and outward direction on the curve of the row, s = way from the middle in mm (+ = own left)"""
    t = np.linspace(0, np.pi / 2, 400); x = q['a'] * np.sin(t); z = q['b'] * (1 - np.cos(t)); L = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(z)))]; u = np.interp(np.abs(s), L, t); X = q['a'] * np.sin(u) * np.sign(s); Z = -q['b'] * (1 - np.cos(u)); n = np.stack([np.sin(u) / q['a'] * np.sign(s), np.cos(u) / q['b']], -1); return np.stack([X, Z], -1), n / np.linalg.norm(n, axis=-1, keepdims=True)
def row(q, level):
    """one row of teeth as one bent strip: columns along the row (grooves between the teeth), lines from the gum over the edge to the back"""
    sg = q['sgn']; cols = []; edge = np.r_[0, np.cumsum(q['w'])]; k = len(q['w'])
    inner = [(.0, 0), (.16, .72), (.5, 1), (.84, .72)] if level == 0 else [(.0, 0), (.22, .9), (.78, .9)]
    for i in range(k):
        for f, b in inner: cols.append((edge[i] + f * q['w'][i], b, i, f))
    cols.append((edge[k], 0, k - 1, 1.)); cols = [(-s, b, i, f) for s, b, i, f in cols[::-1] if s > 0] + cols
    P, C = [], []; S = np.array([c[0] for c in cols]); xy, n = arch(q, S)
    for (s, b, i, f), c, d in zip(cols, xy, n):
        h, t, tip = q['h'][i], q['t'][i], q['tip'][i]; g = 1 - b; front = -.62 * g ** 2 + .24 * b; mol = i >= 3; ed = .34 * g ** 1.5 + (.16 * abs(f - .5) * 2 * b if not mol else 0); o = []
        # (height from the edge, way outwards, colour, brightness)
        o.append((h + 5.5, -1.6, 0, .55)); o.append((h - .2 - 1.7 * g, .15 - .3 * g, 0, .95 - .25 * g)); o.append((h - .8 - 1.7 * g, front * .7 - .15, 1, .72 - .3 * g)); o.append((h * .45, front + .12 * b, 1, 1 - .55 * g)) ; o.append((.9 + ed, front - (.25 if not mol else .5), 1, 1 - .5 * g)); o.append((ed, front - .55 if not mol else front - 1.2, 1, .92 - .4 * g))
        if level == 0: o.append((ed + (0 if not mol else .8 * b), front - t * (.75 if not mol else .55), 1, .62 - .2 * g))
        o.append((h * .55, front - t - (1.6 if not mol else .4), 1, .42)); o.append((h + 2.5, front - t - 3.2, 0, .30))
        for y, out, kind, br in o: P.append([(c[0] + d[0] * out), sg * (y + tip), (c[1] + d[1] * out)]); C.append((ENAMEL if kind else GUM) * br)
    P, C = np.array(P) * 1e-3, np.array(C); m = len(o); nc = len(cols); P[:, 1] += q['y']; P[:, 2] += q['z']; T = []
    for a in range(nc - 1):
        for r in range(m - 1): v = a * m + r; T += [[v, v + 1, v + m + 1], [v, v + m + 1, v + m]]
    return P, np.array(T), C
def tongue(level):
    ns, nr = (9, 10) if level == 0 else (6, 8); P, C, J = [], [], []; L = .060; tip = np.array([0, 1.6222, .1478])
    for i in range(ns):
        s = (i / (ns - 1)) ** 1.25; w = .0205 * (1 - (1 - min(s / .55, 1)) ** 2.4) ** .5 * (1 - .12 * s) + .0004; th = .0052 * (1 - (1 - min(s / .4, 1)) ** 2.2) ** .5 + .0002 + .004 * s; c = tip + [0, .0034 * np.sin(np.pi * min(s, 1) * .75) - .010 * s ** 2, -L * s]
        for j in range(nr):
            t = 2 * np.pi * j / nr; x, y = np.cos(t), np.sin(t); y2 = y * th * (1 - .22 * np.exp(-(x / .22) ** 2) * (y > 0)); P.append(c + [np.sign(x) * abs(x) ** .8 * w, y2, 0]); C.append(TONGUE * (.95 if y > .2 else .5) * (1 - .10 * np.exp(-(x / .2) ** 2))); J.append(1 - .12 * s)
    T = []; P.append(tip + [0, .0002, .0012]); C.append(TONGUE * .85); J.append(1.); n = len(P) - 1
    for i in range(ns - 1):
        for j in range(nr): a, b = i * nr + j, i * nr + (j + 1) % nr; T += [[a, b, b + nr], [a, b + nr, a + nr]]
    for j in range(nr): T.append([n, (j + 1) % nr, j])
    return np.array(P), np.array(T), np.array(C), np.array(J)
def depth(P, C, kind):
    """it gets darker towards the back of the mouth and towards the cheeks: nobody lights the inside. The lower row lies in the shade of the upper lip"""
    d = np.clip((.1568 - P[:, 2]) / .044, 0, 1); side = smooth(np.abs(P[:, 0]), .009, .023); return C * ((1 - .93 * d ** .70) * (1 - .55 * side) * np.array([1., .80, .92])[kind])[:, None] * WARM[kind]
def bend(P, kind, m):
    """backs of the teeth and molars never see the sky, but the game does not know that and paints a blue shine on them. Their normals look down instead, where the light is warm, and their colour goes towards red like everything around them. m = points per column of a row"""
    line = np.arange(len(P)) % m; back = np.array([0] * (m - 3) + [.35 if m == 9 else .1, .85, .9])[line]; d = np.clip((.1568 - P[:, 2] - .008) / .030, 0, 1); return np.where(kind == 2, 0, np.maximum(back, .85 * d ** .8))
def build(level=0):
    U, L, T = row(UP, level), row(LO, level), tongue(level); P = np.r_[U[0], L[0], T[0]]; a, b = len(U[0]), len(U[0]) + len(L[0]); tri = np.r_[U[1], L[1] + a, T[1] + b]; jaw = np.r_[np.zeros(a), np.ones(b - a), T[3]]; kind = np.r_[np.zeros(a), np.ones(b - a), np.full(len(T[0]), 2)].astype(int); C = depth(P, np.r_[U[2], L[2], T[2]], kind)
    # all triangles look outwards
    c = P[tri].mean(1); n = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]])
    for k, sign in ((0, 1), (1, 1), (2, 1)):
        m = kind[tri[:, 0]] == k; 
        if k == 2: ref = c[m] - np.array([0, 1.6222, .118]) * [0, 1, 1] - c[m] * [0, 0, 0]; f = (n[m] * (c[m] - np.c_[np.zeros(m.sum()), np.full(m.sum(), 1.6222), c[m][:, 2]])).sum(1).sum() < 0
        else: front = np.abs(c[m][:, 0]) < .012; f = (n[m][front][:, 2] * (c[m][front][:, 2] > (UP['z'] if k == 0 else LO['z']) - .0013)).sum() < 0
        if f: tri[m] = tri[m][:, ::-1]
    m = 9 if level == 0 else 8; assert a % m == 0 and (b - a) % m == 0; bd = bend(P, kind, m); C = C * (1 - np.outer(bd, [0, .34, .30])); return dict(pos=P, tri=tri, col=np.clip(C, 0, 1), jaw=jaw, kind=kind, bend=bd)
ROWS = dict(oo=((0, 5.2, -4.2), (0, -1.6, -3.4), (0, -.8, -2.4)), smile=((0, -2.4, 0), (0, 0, 0), (0, 0, 0)))      # small ways of the rows of their own (mm: upper, lower, tongue): "oo" is a dark round opening, a laugh shows the upper teeth
def way(m, name, deg, tip=None):
    """way of every point for the face shape `name`: jaw turned by deg, tip of the tongue moved by tip (m)"""
    P = m['pos']; d = jaw(P, deg, m['jaw']) - P if deg else np.zeros_like(P)
    if tip is not None: d = d + np.outer((m['kind'] == 2) * smooth(P[:, 2], .100, .140), tip)
    if name in ROWS: d = d + np.array(ROWS[name])[m['kind']] * 1e-3
    return d
def jaw(P, deg, w=1.):
    """points turned with the jaw by deg (down), w = 0..1 per point"""
    t = np.radians(deg) * np.asarray(w, float) * np.ones(len(P)); y, z = P[:, 1] - JAW[1], P[:, 2] - JAW[2]; c, s = np.cos(t), np.sin(t); return np.stack([P[:, 0], JAW[1] + y * c - z * s, JAW[2] + z * c + y * s], 1)
if __name__ == '__main__':
    from ras import *; 
    for lv in (0, 1):
        m = build(lv); print('level', lv, 'points', len(m['pos']), 'triangles', len(m['tri'])); W = np.unique(np.round(m['pos'], 6), axis=0, return_inverse=True)[1].ravel(); p = []; 
        for o in (0, 11): q = jaw(m['pos'], o, m['jaw']); ob = Obj(q, m['tri'], vnormals(q, m['tri'], W), vc=m['col'], rgb=(1, 1, 1), rough=.3); p += [view([ob], c, 520, 420) for c in ([[0, 1.63, .45], [0, 1.627, .05], 8], [[.25, 1.65, .38], [0, 1.627, .13], 8], [[0, 1.80, .36], [0, 1.62, .12], 11])]
        sheet(p, 3, A + f'/tmp/teeth{lv}.jpg')
