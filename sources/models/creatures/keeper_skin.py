"""Skin of the Keeper: shields and scales of the head (baked), pattern and scale tile of the body."""
from keeper_shape import *
G = lin
def snapv(f, p, it=12): return f.snap(np.array(p, float).reshape(-1, 3), it)
# ---------------------------------------------------------------- head: every shield has a centre and a size
def seeds(f, rnd=4):
    r = np.random.RandomState(rnd); B = [(0, -.03, 1.05, .078), (.050, .055, .975, .058), (0, .115, .850, .085), (.082, .165, .715, .085), (0, .215, .540, .118), (.222, .195, .600, .060), (.262, .245, .470, .084), (.262, .240, .335, .074), (.250, .215, .225, .055), (.090, .262, .345, .088), (0, .280, .215, .066),
         (.180, .262, .085, .140), (0, .285, .060, .066), (.090, .272, -.085, .088), (.250, .225, -.130, .095), (0, .265, -.220, .080), (.140, .245, -.275, .085), (.160, .075, .800, .056), (.196, .085, .690, .064), (.110, .075, .930, .040), (.410, .000, .060, .078), (.385, .120, .080, .060), (.400, .080, -.010, .040), (.400, -.115, .150, .055),
         (0, -.155, .985, .064), (.062, -.215, .850, .072), (.110, -.225, .690, .080), (.150, -.235, .520, .082), (.175, -.250, .350, .070)]
    B = [(*snapv(f, b[:3])[0], b[3]) for b in B]
    for i in range(9): t = i / 8; z = .985 - .80 * t; y = LIP(z) + .058 + .006 * t; B.append((*snapv(f, (.10 + .30 * t ** .8, y, z))[0], .052 + .008 * np.sin(t * 3.1)))
    for i in range(8): t = i / 7; z = .940 - .76 * t; y = LIP(z) - .056 - .010 * t; B.append((*snapv(f, (.09 + .31 * t ** .8, y, z))[0], .052 + .010 * np.sin(t * 3.1)))
    B = np.array(B); big = len(B); P, N, T = f.mesh(); ok = (P[:, 2] < 1.0); P = P[ok]; i = r.permutation(len(P)); P = P[i]
    ed = np.linalg.norm(P - np.array(EYE), axis=1); R = np.full(len(P), .040); R = np.where(P[:, 1] < -.20, .031, R); R = np.where(P[:, 2] < -.16, .050, R); R = np.where(ed < .215, .021 + .055 * np.clip(ed - .125, 0, .1), R); far = (np.linalg.norm(P[:, None] - B[None, :, :3], axis=2) > .80 * (B[None, :, 3] + R[:, None])).all(1); P, R = P[far], R[far]
    tr = cKDTree(P); keep = np.ones(len(P), bool)
    for k in range(len(P)):
        if keep[k]:
            for j in tr.query_ball_point(P[k], R[k] * 1.45):
                if j > k: keep[j] = False
    P, R = P[keep], R[keep]; S = np.concatenate([B, np.concatenate([P, R[:, None]], 1)]); M = S[(S[:, 0] < .16) & (S[:, 0] > .012)] * np.array((-1, 1, 1, 1)); isbig = np.concatenate([np.arange(len(S)) < big, S[(S[:, 0] < .16) & (S[:, 0] > .012)][:, 3] >= .05])
    S = np.concatenate([S, M]); v = r.rand(len(S), 3); return dict(S=S, big=isbig, v=v, tr=cKDTree(S[~isbig][:, :3]), small=np.where(~isbig)[0], large=np.where(isbig)[0])
def shields(sd, q):
    """-> number of the shield, distance to its edge in metres, its size"""
    S = sd['S']; n = len(q); out = [np.zeros(n, int), np.zeros(n), np.zeros(n)]
    for c in range(0, n, 80000):
        p = q[c:c + 80000]; _, i = sd['tr'].query(p, k=6); i = np.concatenate([sd['small'][i], np.tile(sd['large'], (len(p), 1))], 1); an = np.where(sd['big'][i], 1, 1)[..., None]; d = np.linalg.norm(p[:, None] - S[i][..., :3], axis=2) / S[i][..., 3]; o = np.argpartition(d, 1, 1)[:, :2]; dd = np.take_along_axis(d, o, 1); w = dd.argsort(1); o = np.take_along_axis(o, w, 1); dd = np.take_along_axis(dd, w, 1); a = np.take_along_axis(i, o, 1); R1, R2 = S[a[:, 0], 3], S[a[:, 1], 3]
        out[0][c:c + 80000] = a[:, 0]; out[1][c:c + 80000] = (dd[:, 1] - dd[:, 0]) * R1 * R2 / (R1 + R2) * 1.15; out[2][c:c + 80000] = R1
    return out
def relief(sd, q, fine=True):
    """height of the skin in metres"""
    i, e, R = shields(sd, q); x, y, z = q.T; w = np.clip(R * .30, .006, .022); t = np.clip(e / w, 0, 1); h = np.clip(R * .17, .004, .0125) * np.sqrt(1 - (1 - t) ** 2 + 1e-9); v = sd['v'][i]; big = R > .049
    h = h * (.75 + .5 * v[:, 0]); h += np.where(big, .0011 * np.sin(e * 420 + 5 * v[:, 1]) * sstep(.02, .0, e) * sstep(0, .008, e), 0)          # rings of growth
    ed = np.linalg.norm(q - np.array(EYE), axis=1); ring = sstep(.200, .165, ed) * sstep(.098, .112, ed); h = h * (1 - .55 * ring) + ring * .0040 * np.sin(ed * 330 + 3 * noise(x, y, z, 14))      # wrinkles around the eye
    thr = sstep(-.24, -.30, y) * sstep(.45, .30, z); h = h * (1 - .25 * thr)
    if fine: h += .0009 * noise(x, y, z, 95) + .0006 * noise(x, y, z, 210) * big; k = np.abs(noise(x * 1.0, y * 1.3, z * .8, 9.)); h -= np.where(big, .0030 * sstep(.030, .0, k) * sstep(.2, .6, noise(x, y, z, 3.1) + .3), 0)      # hair cracks in the old shields
    m = sstep(.020, .010, np.abs(y - LIP(z))) * (z > .12); return h * (1 - m)
def lichen(x, y, z, up):
    """0..1 crust of lichen, orange and grey, on what looks up"""
    a = fbm(x + 3.1, y, z, 5.2, 4) + .30 * noise(x, y, z, 38); b = fbm(x + 9.7, y + 4, z, 4.3, 4) + .30 * noise(x + 1, y, z, 33); return sstep(.24, .34, a) * sstep(.05, .5, up), sstep(.20, .32, b) * sstep(-.1, .4, up)
def headcolor(sd, q, n, ao):
    i, e, R = shields(sd, q); x, y, z = q.T; v = sd['v'][i]; S = sd['S'][i]; cx, cy, cz = S[:, 0], S[:, 1], S[:, 2]; m1 = lambda C, c, k: C * (1 - np.clip(k, 0, 1)[:, None]) + np.asarray(c) * np.clip(k, 0, 1)[:, None]; up = n[:, 1]
    C = np.tile(G('#2c7f76'), (len(q), 1)); C = m1(C, G('#3f7f4e'), sstep(-.02, .16, cy)); C = m1(C, G('#6f7f3c'), sstep(.12, .27, cy) * .85); C = m1(C, G('#8e7f45'), sstep(.14, .22, cy) * sstep(.30, .10, np.linalg.norm(S[:, :3] - np.array(EYE), axis=1)) * .55)
    C = m1(C, G('#8fae8a'), sstep(-.10, -.20, cy) * .85); C = m1(C, G('#c3cfae'), sstep(-.17, -.27, cy) * .8); C = m1(C, G('#2f93a0'), (v[:, 2] > .80) * sstep(-.02, -.20, cy) * .9); C = m1(C, G('#17443f'), (v[:, 2] < .16) * sstep(.02, .10, cy) * sstep(.30, .2, cz) * .65)
    lp = (R > .045) & (R < .064) & (np.abs(cy - LIP(cz)) < .10) & (cz > .15); C = m1(C, G('#a7b483'), lp * .60)                          # pale lips
    C = C * (.74 + .52 * v[:, :1]); lum = C.mean(1, keepdims=True); C = lum + (C - lum) * (.85 + .4 * v[:, 1:2])
    w = np.clip(R * .30, .006, .022); C = m1(C, C * 1.0 + .10, sstep(1.5, .8, e / w) * sstep(.35, .7, e / w) * (R > .049) * .5)                 # worn edges
    C = m1(C, G('#0d1a16'), sstep(.55, .05, e / w) * .88)                                                                                 # grooves
    o, g = lichen(x, y, z, up); top = sstep(.02, .16, y); C = m1(C, G('#9da187'), g * .62 * top * sstep(.1, .5, e / w)); C = m1(C, G('#c98a34'), o * .75 * top * sstep(.1, .5, e / w)); C = m1(C, G('#3d5423'), sstep(.5, .0, e / w) * top * sstep(-.1, .25, noise(x, y, z, 6)) * .8)      # moss in the grooves
    k = np.abs(noise(x, y * 1.3, z * .8, 9.)); C = m1(C, G('#2a2412'), (R > .049) * sstep(.030, .0, k) * sstep(.2, .6, noise(x, y, z, 3.1) + .3) * .7)
    ed = np.linalg.norm(q - np.array(EYE), axis=1); C = m1(C, G('#54492c'), sstep(.170, .118, ed) * .75); C = m1(C, G('#120d0a'), sstep(.120, .106, ed) * .9)
    mo = sstep(.0165, .0095, np.abs(y - LIP(z))) * (z > .12); C = m1(C, G('#3a1512'), mo); a = ao[:, None]; return C * (a + (1 - a) * np.array((.24, .30, .34)))
# ---------------------------------------------------------------- body: charts along tail, trunk, arm and leg. Every ring around the body has the same number of scales, so they get smaller where the body gets thinner
def smooth_line(pts, n): p = np.array([np.array((*a, r), float) for a, r in pts]); return curve(p, n)
CH = {'tail': smooth_line(TAIL[::-1], 220), 'trunk': smooth_line(SPINE, 120), 'arm': smooth_line([((.20, 1.08, .30), .30), (SHO, .235), ((.90, 1.02, .16), .200), (ELB, .150), ((1.09, .78, .36), .158), ((.97, .58, .78), .112), (WRI, .098), (PALM, .11), ((PALM[0] + .02, STEP + .05, 1.45), .09)], 60),
      'leg': smooth_line([((.18, .54, -1.90), .30), (HIP, .27), ((.88, .62, -1.40), .245), (KNE, .175), ((1.24, .42, -1.42), .160), (ANK, .105), (SOLE, .10), ((1.40, .06, -1.05), .09)], 60)}
RING = {'tail': 24, 'trunk': 56, 'arm': 24, 'leg': 24}; ROW = {}; OFF = {}; TOT = 1.; LEN = {}
for k_, c_ in CH.items(): dl = np.linalg.norm(np.diff(c_[:, :3], axis=0), axis=1); LEN[k_] = np.concatenate([[0], np.cumsum(dl)]); ROW[k_] = np.concatenate([[0], np.cumsum(dl * RING[k_] / (2 * np.pi * np.maximum(.5 * (c_[1:, 3] + c_[:-1, 3]) * 1.12, .045)))]); OFF[k_] = TOT; TOT += ROW[k_][-1] + 3
def frames(c):
    t = np.gradient(c[:, :3], axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); up = np.array((0, 1., 0)) - t * t[:, 1:2]; bad = np.linalg.norm(up, axis=1) < .15; up[bad] = np.array((0, 0, 1.)) - t[bad] * t[bad][:, 2:3]; up /= np.linalg.norm(up, axis=1, keepdims=True); return t, up, np.cross(up, t)
FR = {k: frames(c) for k, c in CH.items()}; TREE = {k: cKDTree(c[:, :3]) for k, c in CH.items()}
def chart(k, P):
    """distance / radius, place along the line in rows of scales, angle from the back"""
    c = CH[k]; d, i = TREE[k].query(P); t, up, sd = FR[k]; q = P - c[i, :3]; a = (q * t[i]).sum(1); row = ROW[k][i] + a * RING[k] / (2 * np.pi * np.maximum(c[i, 3] * 1.12, .045)); return d / c[i, 3], row, np.arctan2((q * sd[i]).sum(1), (q * up[i]).sum(1))
def pattern(W=512, H=32):
    """one texel per scale. x: place along the body (all charts behind each other), y: from the back to the belly"""
    out = np.zeros((H, W, 3)); y = (np.arange(W) + .5) / W * TOT; a = (np.arange(H) + .5) / H * np.pi
    for k in CH:
        s = y - OFF[k]; c = CH[k]; on = (s > -1.6) & (s < ROW[k][-1] + 1.6); s = np.clip(s[on], 0, ROW[k][-1]); i = np.interp(s, ROW[k], np.arange(len(c))); j = np.clip(i.round().astype(int), 0, len(c) - 1); t, up, sd = FR[k]; col = np.zeros((H, on.sum(), 3))
        for n, th in enumerate(a): P = c[j, :3] + (up[j] * np.cos(th) + sd[j] * np.sin(th)) * c[j, 3:4]; col[n] = bodycolor(P, np.full(len(P), th), LEN[k][j] + (LEN['tail'][-1] if k == 'trunk' else 0), 'spine' if k in ('tail', 'trunk') else k)
        out[:, on] = col
    return out
TOP, SIDE, NET, BLUE, PALE, SAND = (lin(c) for c in ('#6b7a3a', '#2b7a68', '#16332c', '#2b7f95', '#aebf97', '#d2caa0'))
def bodycolor(P, th, s, kind):
    """colour of one scale at P. th: 0 back .. pi belly"""
    x, y, z = P.T; a = np.abs(th) / np.pi; m1 = lambda C, c, k: C * (1 - np.clip(k, 0, 1)[:, None]) + np.asarray(c) * np.clip(k, 0, 1)[:, None]; n1 = fbm(x + 2, y, z, 2.2, 3); n2 = noise(x, y, z, 6.5)
    C = np.tile(TOP, (len(P), 1)); C = m1(C, G('#3d7d4d'), sstep(.10, .26, a + n1 * .10)); C = m1(C, SIDE, sstep(.24, .42, a + n1 * .10)); C = m1(C, PALE, sstep(.60, .74, a + n1 * .05)); C = m1(C, SAND, sstep(.76, .92, a) * .8)
    if kind == 'spine':
        w = np.sin(s * 5.2 + 2.2 * n1 + 3 * a); net = np.abs(np.sin(s * 7.5 + 1.8 * noise(x, y, z, 2.6)) * np.cos(a * 15 + 1.6 * noise(x + 5, y, z, 2.6))) + n2 * .22; band = sstep(.13, .22, a) * sstep(.62, .50, a); C = m1(C, NET, sstep(.34, .20, net) * band * .88); C = m1(C, NET, sstep(.055, .03, np.abs(a - .175 - .02 * w)) * .75)      # two dark stripes, a net on the flanks
        C = m1(C, G('#a7a85c'), sstep(.030, .016, np.abs(a - .235 - .015 * w)) * .55)                                                    # pale line beside the stripe
        C = m1(C, BLUE, sstep(.50, .62, a + .03 * n2) * sstep(.72, .66, a) * (np.sin(s * 11 + 2 * n1) > .25) * .70); C = m1(C, G('#3aa1a8'), sstep(.10, .55, n1 + n2 * .3) * sstep(.30, .42, a) * sstep(.62, .52, a) * .40); C = m1(C, NET, (np.sin(s * 9.) > .45) * sstep(.30, .1, a) * (s < 7.2) * .35)
    else: C = m1(C, NET, sstep(.30, .55, noise(x, y, z, 5.0) + .2 * n2) * sstep(.62, .45, a) * .75); C = m1(C, BLUE, sstep(.42, .55, noise(x + 7, y, z, 5.5)) * sstep(.25, .45, a) * sstep(.8, .6, a) * .6)
    if kind != 'spine': C = m1(C, SIDE * (.72 + .5 * sstep(-.3, .4, n2))[:, None], sstep(.62, .12, s) * sstep(.75, .5, a))        # shoulder and hip have the colour of the flank
    return C
def tile(n=256, nx=8, ny=5, ry=1.5, SS=3, seed=2):
    """overlapping scales that repeat: normal (r, g) and depth of the grooves (b). x across, y along the body, the free edge points to the tail (-y)"""
    r = np.random.RandomState(seed); m = n * SS; X, Y = np.meshgrid((np.arange(m) + .5) / m * nx, (np.arange(m) + .5) / m * ny * ry); H = np.zeros((m, m)); best = np.full((m, m), -1.)
    for j in range(-1, ny * 2 + 2):
        for i in range(-1, nx + 1):
            a = (i % nx, j % (ny * 2)); rr = np.random.RandomState(a[0] * 97 + a[1] * 131 + seed).rand(5); cx, cy = i + .5 * (j % 2) + .25, j * ry / 2 + .4; dx, dy = X - cx, Y - cy; box = (np.abs(dx) < .8) & (np.abs(dy) < 1.1); u, v = dx[box] / (.535 + .02 * rr[0]), dy[box] / (.62 + .03 * rr[1])
            sh = np.abs(u) ** (2.1 + .9 * (v > 0)) + np.abs(v) ** 2.2; ins = sh < 1; dome = np.sqrt(np.clip(1 - sh, 0, 1)); h = .20 + .62 * dome ** .8 - .26 * v + .09 * np.exp(-(u / .16) ** 2) * dome + .05 * (rr[2] - .5) - .06 * (rr[3] - .5) * u; h = np.where(ins, h, -1); b = best[box]; best[box] = np.maximum(b, h)
    H = np.where(best < 0, 0, best); H = H + .018 * np.random.RandomState(1).rand(m, m); H = gaussian_filter(H, SS * .55, mode='wrap'); s = 12.5 * m / 768; gx = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / 2 * s; gy = (np.roll(H, -1, 0) - np.roll(H, 1, 0)) / 2 * s; N = np.stack([-gx, -gy, np.ones_like(H)], -1); N /= np.linalg.norm(N, axis=2, keepdims=True); cav = np.clip(.5 + (H - gaussian_filter(H, m / 40, mode='wrap')) * 1.1 + (H - .5) * .55, 0, 1); return shrink(np.dstack([N[..., :2] * .5 + .5, cav]), SS)
