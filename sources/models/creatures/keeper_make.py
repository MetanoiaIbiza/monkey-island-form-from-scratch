"""Makes the Keeper for the game: keeper.gltf + textures. python keeper_make.py [triangles of half a head] [triangles of the body] [texture size]"""
import time; t0 = time.time(); from keeper_skin import *
from goat_shape import ball, lock
say = lambda *a: print(f'{time.time() - t0:6.1f}', *a, flush=True)
NH = int(sys.argv[1]) if len(sys.argv) > 1 else 1900; NB = int(sys.argv[2]) if len(sys.argv) > 2 else 6200; TX = int(sys.argv[3]) if len(sys.argv) > 3 else 512; SS = 2; OUT = WORK + '/keeper'; os.makedirs(OUT, exist_ok=True)
fh = cached('khead.0065', ['keeper_shape.py'], lambda: build_head(.0065)); fb = cached('kbody.024', ['keeper_shape.py'], lambda: build_body(.024)); say('fields'); r = np.random.RandomState(12)
inhead = lambda P: fh.at(hl(P) * np.array((1, 1, 1)) * np.where(np.arange(3) == 0, np.sign(hl(P)) + (hl(P) == 0), 1)); inbody = lambda P: fb.at(P)
# ---- skeleton
B = [('root', None, (0, 0, 0)), ('hips', 'root', (0, .55, -1.75)), ('spine1', 'hips', (0, .62, -1.15)), ('spine2', 'spine1', (0, .75, -.55)), ('chest', 'spine2', (0, 1.00, .0)), ('neck1', 'chest', (0, 1.40, .38)), ('neck2', 'neck1', (0, 1.86, .58)), ('head', 'neck2', (0, 2.36, .78)), ('jaw', 'head', hw((0, -.055, .10))), ('throat', 'jaw', hw((0, -.22, .12))), ('tongue1', 'head', hw((0, -.074, .55))), ('tongue2', 'tongue1', hw((0, -.074, .80))),
     ('ribL', 'spine2', (.62, .80, -.60)), ('ribR', 'spine2', (-.62, .80, -.60)), ('handL', 'root', WRI), ('handR', 'root', mirx(WRI, -1))]
TB = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12]
for n, i in enumerate(TB): B.append((f'tail{n + 1}', f'tail{n}' if n else 'root', TAIL[i][0]))
names = [b[0] for b in B]; ix = names.index
def bodyskin(P):
    x, y, z = P.T; S = {'hips': [((0, .54, -2.05), (0, .60, -1.55), .60)], 'spine1': [((0, .62, -1.30), (0, .67, -.95), .72)], 'spine2': [((0, .72, -.75), (0, .84, -.35), .74)], 'chest': [((0, .90, -.10), (0, 1.12, .34), .72), ((.45, 1.10, .28), (.95, 1.0, .14), .24), ((-.45, 1.10, .28), (-.95, 1.0, .14), .24)], 'neck1': [((0, 1.44, .40), (0, 1.76, .54), .52)], 'neck2': [((0, 1.90, .60), (0, 2.18, .70), .46)], 'head': [((0, 2.38, .78), (0, 2.52, .86), .40)], 'root': [((-.30, STEP, .80), (.30, STEP, .80), .20)]}
    for s in (1, -1): M = lambda p: mirx(p, s); S['root'] += [(M((1.10, .88, .06)), M((1.09, .78, .36)), .17), (M((1.0, .62, .70)), M((.95, .53, .86)), .11), (M((.60, .55, -1.68)), M(KNE), .24), (M(KNE), M(ANK), .17), (M(ANK), M((1.42, .06, -1.1)), .16)]; S['handL' if s > 0 else 'handR'] = [(M((PALM[0], PALM[1], .98)), M((PALM[0] + .02, STEP + .03, 1.42)), .15)]
    for n, i in enumerate(TB): a, b = TAIL[i], TAIL[min(i + 1, len(TAIL) - 1)]; S[f'tail{n + 1}'] = [(a[0], b[0], .5 * (a[1] + b[1]) + .01)]
    n, W = weights(P, S, 4); c = {a: i for i, a in enumerate(n)}
    for s, k in ((1, 'L'), (-1, 'R')): W[:, c['hand' + k]] *= sstep(-.1, .1, x * s)
    W = W / W.sum(1, keepdims=True); trunk = W[:, [c[a] for a in ('hips', 'spine1', 'spine2', 'chest')]].sum(1); n = list(n)
    for s, k in ((1, 'L'), (-1, 'R')): g = .85 * np.exp(-(((x * s - .74) / .34) ** 2 + ((y - .74) / .42) ** 2 + ((z + .62) / .55) ** 2)) * trunk; W = W * (1 - g[:, None]); W = np.concatenate([W, g[:, None]], 1); n.append('rib' + k)
    return n, W
def headskin(Q):
    """weights in head space"""
    x, y, z = Q.T; n = ['head', 'jaw', 'throat', 'neck2']; jw = sstep(.006, -.006, y - LIP(z)) * sstep(.02, .16, z); th = .85 * np.exp(-((z - .13) / .28) ** 2) * sstep(-.20, -.36, y); nk = .75 * sstep(-.08, -.40, z) * (1 - th); W = np.stack([(1 - jw) * (1 - th) * (1 - nk), jw * (1 - th) * (1 - nk), th * (1 - nk), nk], 1); return n, W
def soft(P, T, W, it): wid = np.unique(np.round(P, 5), axis=0, return_inverse=True)[1].reshape(-1); W = np.stack([np.bincount(wid, W[:, j]) / np.bincount(wid) for j in range(W.shape[1])], 1); return relax(W, wid[T], len(W), it)[wid]
# ---- head: half of it is modelled, the other half is its mirror picture and uses the same part of the texture
P0, N0, T0 = fh.mesh(); hide = inbody(hw(P0)); out = (hide[T0] > -.045).any(1); T0 = T0[out]; grow = lambda P: P * (1 + .55 * sstep(-.10, .25, P[:, 2:3])); u, T = simplify(P0, T0, NH, grow(P0), True); P, N = P0[u], N0[u]; P[P[:, 0] < 1e-4, 0] = 0; N[P[:, 0] == 0, 0] = 0; N /= np.linalg.norm(N, axis=1, keepdims=True); say('half head', len(T))
KEY = hashlib.md5(P.tobytes() + T.tobytes()).hexdigest()[:10]; up = f'{WORK}/keeperuv_{KEY}.npy'
if os.path.exists(up): uvc = np.load(up)
else: uvc = unwrap(grow(P), T, 60, .008); [os.remove(f'{WORK}/{q}') for q in os.listdir(WORK) if q.startswith('keeperuv_')]; np.save(up, uvc)
BODY = .862; uvc = uvc * np.array((1, BODY)); i, UV, T = split(T, uvc); P, N = P[i], N[i]; say('unwrapped', len(P), 'points')
R = dict(stone=(.004, .872, .240, .122), moss=(.256, .872, .180, .122), claw=(.446, .872, .110, .122), paper=(.566, .872, .200, .122), flesh=(.776, .872, .090, .122), white=(.878, .872, .116, .122))
def place(uv, r, swap=False, pad=.04): a = np.clip(uv, 0, 1) * (1 - 2 * pad) + pad; a = a[:, ::-1] if swap else a; return np.array(r[:2]) + a * np.array(r[2:])
WHITE = np.array(R['white'][:2]) + np.array(R['white'][2:]) / 2
def part(P, N, T, uv, W, uv1=None, tint=(1, 1, 1), gloss=0.):
    n = len(P); J, w = rigid(n, ix(W)) if isinstance(W, str) else W; g = np.broadcast_to(np.asarray(gloss, float), (n,)); C = np.concatenate([np.broadcast_to(np.asarray(tint, float), (n, 3)), (1 - g)[:, None]], 1); return dict(P=np.asarray(P, float), N=np.asarray(N, float), T=np.asarray(T), UV=np.asarray(uv, float), UV1=np.zeros((n, 2)) if uv1 is None else uv1, C=C, J=J, W=w)
def onbody(p): n, W = bodyskin(np.atleast_2d(p)); return top4(W, [ix(a) for a in n])
rep = lambda JW, n: (np.tile(JW[0], (n, 1)), np.tile(JW[1], (n, 1)))
ms = []; n, W = headskin(P); W = soft(P, T, W, 2); JW = top4(W, [ix(a) for a in n])
ms.append(part(hw(P), (HD[1] @ N.T).T, T, UV, JW, np.tile((8., 0.), (len(P), 1))))                      # 8 in uv1: the game adds the mirror picture
for s in (1, -1): a, b, c, uv = ball(hw(mirx(EYE, s)), ER, HD[1] @ gaze(s), 18, 6); ms.append(part(a, b, c, np.tile(WHITE, (len(a), 1)), 'head', np.stack([uv[:, 0] * -s + 4 * s, uv[:, 1]], 1), gloss=.9))
# ---- collar: two rows of big worn scales that cover the joint of head and neck
def plate(c, nr, d, L, w, lift, h=.020):
    """keeled shield, the tip points along d"""
    d = d - nr * (d @ nr); d /= np.linalg.norm(d); sd = np.cross(nr, d); q = [(-.42, -.38, -.012), (-.42, 0, h * .3), (-.42, .38, -.012), (.10, -.53, lift * .30), (.12, 0, lift * .4 + h * .6), (.10, .53, lift * .30), (.40, -.38, lift * .75), (.40, .38, lift * .75), (.53, 0, lift * .95)]; P = np.array([c + d * a * L + sd * b * w + nr * z for a, b, z in q]); T = np.array([(0, 1, 3), (1, 4, 3), (1, 2, 4), (2, 5, 4), (3, 4, 6), (4, 8, 6), (4, 5, 7), (4, 7, 8)]); uv = np.array([(b + .5, a + .42) for a, b, z in q])
    if np.cross(P[T[0, 1]] - P[T[0, 0]], P[T[0, 2]] - P[T[0, 0]]) @ nr < 0: T = T[:, ::-1]
    return P, normals(P, T) * .6 + nr * .4, T, uv
Pb, Nb, Tb = fb.mesh(); hv = inhead(Pb); ring = np.where((np.abs(hv) < .020) & (Pb[:, 1] > 1.6))[0]; c0 = np.median(Pb[ring], 0); ax = np.array((0, .90, .43)); e1 = np.array((1., 0, 0)); e2 = np.cross(ax, e1); an = np.arctan2((Pb[ring] - c0) @ e2, (Pb[ring] - c0) @ e1)
def tintcol(c, v=.18): c = np.asarray(c); return c * (1 + r.uniform(-v, v))
STONE, MOSS = [lin(c) for c in ('#8f8f74', '#7f8a68', '#a39a78', '#6f8573')], [lin(c) for c in ('#7f9079', '#9aa68c', '#677b5e', '#b3b89f')]
for row, (cnt, L, w, lift, down) in enumerate([(24, .215, .150, .050, .085), (26, .200, .130, .055, .0)]):
    for k in range(cnt):
        a = (k + .5 * row) / cnt * 2 * np.pi - np.pi; j = ring[np.argsort(np.abs((an - a + np.pi) % (2 * np.pi) - np.pi))[:30]]; p = Pb[j].mean(0); p = fb.snap((p - ax * down)[None])[0]; nr = fb.grad(p[None])[0]; side = np.clip(-(nr @ np.array((0, .3, -1))), 0, 1); size = r.uniform(.86, 1.12); q = plate(p, nr, -ax, L * size, w * size, lift * r.uniform(.7, 1.3))
        shade_ = np.array([.40, .40, .40, .82, .70, .82, 1.08, 1.08, 1.25])[:, None]; hue = tintcol(G(['#46806a', '#4d8468', '#3a7872', '#5d8763'][r.randint(4)])) * 1.15; ms.append(part(*q[:3], np.tile(WHITE, (9, 1)), (np.tile([ix('head'), ix('neck2'), 0, 0], (9, 1)), np.tile([.45, .55, 0, 0], (9, 1))) if row else rep(onbody(p), 9), tint=(hue * (1 - .16 * shade_ ** 2) + lin('#a9bf9a') * .16 * shade_ ** 2) * shade_ * .92, gloss=.25))
# ---- crest: low stones along the back, worn and mossy
def crest(p, up, fw, L, h, w):
    """worn stone with a sharp ridge: every side has its own points"""
    sd = np.cross(up, fw); q = [fw * .5 * L, sd * .5 * w + fw * .08 * L, -fw * .5 * L, -sd * .5 * w + fw * .08 * L, up * h * .82 + fw * .06 * L, up * h - fw * .34 * L]; o = np.array([0, 1, 2, 4, 5, 0, 3, 2, 4, 5]); Q = np.array([p - up * .03 + v for v in q])[o]; T = np.array([(0, 3, 1), (1, 3, 4), (1, 4, 2), (5, 6, 8), (6, 9, 8), (6, 7, 9)]); c = Q.mean(0)
    for t in range(6):
        if np.cross(Q[T[t, 1]] - Q[T[t, 0]], Q[T[t, 2]] - Q[T[t, 0]]) @ (Q[T[t]].mean(0) - c) < 0: T[t] = T[t][::-1]
    N = normals(Q, T); uv = np.array([(.05, .5), (.35, .05), (.95, .5), (.35, .95), (.4, .5), (.75, .5)])[o]; return Q, N, T, uv
def backline(k, s): c = CH[k]; i = int(np.clip(np.interp(s, LEN[k], np.arange(len(c))), 0, len(c) - 1)); t, u_, _ = FR[k]; p = c[i, :3] + u_[i] * c[i, 3] * 1.25; return fb.snap(p[None], 14)[0], t[i]
S1 = []; s = LEN['trunk'][-1] - .16
while s > .05: S1.append(('trunk', s, 1.)); s -= .235 + .05 * r.rand()
s = LEN['tail'][-1] - .1
while s > .9: k = s / LEN['tail'][-1]; S1.append(('tail', s, .30 + .65 * k)); s -= (.235 + .05 * r.rand()) * (.35 + .6 * k)
for k, s, size in S1:
    p, tg = backline(k, s); nr = fb.grad(p[None])[0]; fw = tg - nr * (tg @ nr); fw /= np.linalg.norm(fw); nk = sstep(2.0, 1.0, LEN['trunk'][-1] - s) * sstep(.05, .5, LEN['trunk'][-1] - s) if k == 'trunk' else 0; q = crest(p, nr, fw, .245 * size * r.uniform(.85, 1.25), (.115 + .085 * nk) * size * r.uniform(.65, 1.25), .115 * size * (1 + .25 * nk)); ms.append(part(*q[:3], place(q[3], R['stone']), rep(onbody(p), 10), tint=tintcol(STONE[r.randint(4)]) * 1.25, gloss=.12))
# ---- claws
for s in (1, -1):
    for base, off, k, y0, bone in ((PALM, .10, 1., STEP, 'handL' if s > 0 else 'handR'), (SOLE, .25, 1.15, 0, 'root')):
        for a, L, rr in FINGERS: q = finger(mirx(base, s), a + off, L * k, rr, y0, s); d = np.array((s * np.sin(a + off), 0, np.cos(a + off))); t = q[-1][0]; a_, b_, c_, uv = tube(np.array([t - d * .02 + (0, .012, 0), t + d * .075 + (0, .022, 0), t + d * .150 + (0, -.028, 0)]), np.array((rr * .80, rr * .56, .002)), 5); ms.append(part(a_, b_, c_, place(uv, R['claw'], True), bone, gloss=.45))
# ---- moss that hangs from the chin like a beard, and in the joints of collar and crest
def ribbon(P, w, nr):
    """flat strand along the points P with half widths w, seen from both sides"""
    P = np.asarray(P, float); n = len(P); tg = np.gradient(P, axis=0); sd = np.cross(tg, nr); sd /= np.linalg.norm(sd, axis=1, keepdims=True) + 1e-9; Q = np.concatenate([np.stack([P[:-1] - sd[:-1] * w[:-1, None], P[:-1] + sd[:-1] * w[:-1, None]], 1).reshape(-1, 3), P[-1:]]); T = []
    for i in range(n - 2): a = 2 * i; T += [(a, a + 1, a + 2), (a + 1, a + 3, a + 2)]
    T.append((2 * n - 4, 2 * n - 3, 2 * n - 2)); s = np.tile((-1., 1), n - 1); N = nr * .8 + np.append(s, 0)[:, None] * np.concatenate([np.repeat(sd[:-1], 2, 0), sd[-1:]]) * .45; t = np.append(np.repeat(np.arange(n - 1), 2), n - 1) / (n - 1); return Q, N / np.linalg.norm(N, axis=1, keepdims=True), np.array(T), np.stack([np.append(np.tile((0., 1.), n - 1), .5), t], 1)
def strand(field, p, d, L, w, bone, sp=None, n=5, pull=(0, -1, 0), curl=.6, wave=.0, meet=0.):
    """strand of moss: leaves the skin at p along d and then hangs down"""
    p = np.array(p, float); nr = field.grad(p[None])[0]; d = np.array(d, float); d /= np.linalg.norm(d); g = np.array(pull, float); q = p - nr * .012; pts = [q.copy()]; ph = r.uniform(0, 6)
    for i in range(1, n): t = i / (n - 1); e = d * (1 - curl * t) + g * curl * t + nr * .30 * (t < .4); q = q + e / np.linalg.norm(e) * L / (n - 1); pts.append(q + np.array((np.sin(ph + t * 5), 0, np.cos(ph + t * 4))) * wave * t)
    pts = np.array(pts); pts[:, 0] *= 1 - meet * np.linspace(0, 1, n); side = nr if abs(nr[1]) < .8 else np.array((r.uniform(-.5, .5), 0, 1.)); a_, b_, c_, uv = ribbon(pts, w * np.interp(np.linspace(0, 1, n), [0, .3, .7, 1], [.55, 1, .70, .05]), side); b_ = b_ * .8 + np.array((0, 0, .5)); b_ /= np.linalg.norm(b_, axis=1, keepdims=True)
    if sp: a_ = hw(a_ * (sp, 1, 1)); b_ = (HD[1] @ (b_ * (sp, 1, 1)).T).T; c_ = c_ if sp > 0 else c_[:, ::-1]
    t = uv[:, 1]; ms.append(part(a_, b_, c_, place(uv, R['moss'], True), bone if isinstance(bone, str) else rep(bone, len(a_)), np.stack([.5 * np.ones(len(a_)), t], 1), tintcol(MOSS[r.randint(4)], .16) * (.50 + .75 * t[:, None])))
def lock(root, tip, cnt, spread, w, sp, bone, n=6, sag=.05, wave=.02, tone=1.):
    """strands that start side by side and meet at a common tip. All places in the frame of the head"""
    root, tip = np.array(root, float), np.array(tip, float); ph = r.uniform(0, 6); L = np.linalg.norm(tip - root); t = np.linspace(0, 1, n)[:, None]
    for i in range(cnt):
        p = snapv(fh, root + r.uniform(-1, 1, 3) * spread * (1, .2, 1))[0]; nr = fh.grad(p[None])[0]; p = p - nr * .010; e = tip + r.uniform(-1, 1, 3) * (.022, L * .16, .022); c = p + (e - p) * .42 + nr * L * .16 + np.array((0, 0, sag)); pts = p * (1 - t) ** 2 + 2 * c * t * (1 - t) + e * t * t; pts[:, 0] += wave * t[:, 0] * np.sin(ph + t[:, 0] * 5.5 + i * .25); pts[:, 2] += wave * t[:, 0] * np.cos(ph + t[:, 0] * 4.5 + i * .25)
        side = np.array((r.uniform(-.7, .7), .1, 1.)) if abs(nr[1]) > .5 else nr; a_, b_, c_, uv = ribbon(pts, w * r.uniform(.75, 1.2) * np.interp(t[:, 0], [0, .25, .65, 1], [.6, 1, .75, .05]), side); b_ = b_ * .8 + nr * .5; b_ /= np.linalg.norm(b_, axis=1, keepdims=True)
        a_ = hw(a_ * (sp, 1, 1)); b_ = (HD[1] @ (b_ * (sp, 1, 1)).T).T; c_ = c_ if sp > 0 else c_[:, ::-1]; k = uv[:, 1]
        ms.append(part(a_, b_, c_, place(uv, R['moss'], True), bone, np.stack([.5 * np.ones(len(a_)), k], 1), tone * tintcol(MOSS[r.randint(4)], .12) * (.34 + .86 * np.sqrt(k)[:, None])))
MOSS = [lin(c) for c in ('#aebfa4', '#c6d0b8', '#93a88c', '#dcdfca')]        # pale like old lichen
for sp in (1, -1):
    for x, z, L, dx, dz, cnt in ((.018, .945, .46, -.006, .02, 8), (.050, .915, .40, -.010, .0, 7), (.030, .870, .50, .004, -.02, 8), (.074, .860, .34, .004, -.03, 6), (.050, .800, .36, .010, -.05, 6), (.098, .790, .24, .020, -.05, 5), (.118, .700, .17, .030, -.05, 4), (.140, .600, .13, .035, -.05, 4), (.170, .500, .11, .035, -.05, 3), (.200, .400, .10, .035, -.05, 3)):
        lock((x, -.30, z), snapv(fh, (x, -.30, z))[0] + (dx, -L * r.uniform(.92, 1.08), dz), cnt, .030, .0105, sp, 'jaw', n=6 if L > .3 else 4)
    for (x, y, z), d, cnt in (((.30, .235, .50), (.10, -.055, .075), 3), ((.325, .225, .40), (.150, -.075, .03), 4), ((.330, .215, .30), (.165, -.105, -.05), 4), ((.325, .200, .20), (.150, -.130, -.11), 3), ((.330, .150, .02), (.09, -.12, -.12), 3), ((.350, .090, -.08), (.07, -.15, -.12), 3)):
        p = snapv(fh, (x, y, z))[0]; lock(p, p + d, cnt, .022, .0110, sp, 'head', n=4, sag=.0, wave=.012)
# ---- tongue, chart
Z = [.50, .66, .82, .92]; tp = lambda x, z: hw((x, -.074 - .004 * (z > .9), z)); q = [tp(sx * w_, z) for z, w_ in zip(Z, (.036, .036, .030, .026)) for sx in (-1, 1)] + [tp(-.040, 1.00), tp(-.010, .985), tp(.010, .985), tp(.040, 1.00), tp(-.060, 1.07), tp(.060, 1.07)]; T1 = [(0, 1, 2), (1, 3, 2), (2, 3, 4), (3, 5, 4), (4, 5, 6), (5, 7, 6), (6, 9, 8), (6, 7, 9), (7, 10, 9), (7, 11, 10), (8, 9, 12), (10, 11, 13)]; q = np.array(q); T1 = np.array(T1)
for sg in (1, -1): zz = hl(q)[:, 2]; t2 = sstep(.62, .84, zz); ms.append(part(q, np.tile(HD[1][:, 1] * sg, (len(q), 1)), T1 if sg > 0 else T1[:, ::-1], np.tile(WHITE, (len(q), 1)), (np.tile([ix('tongue1'), ix('tongue2'), 0, 0], (len(q), 1)), np.stack([1 - t2, t2, 0 * t2, 0 * t2], 1)), tint=lin('#6a2a3c'), gloss=.12))
for sg in (1, -1):   # both faces wound correctly whatever the frame says
    m_ = ms[-1 if sg < 0 else -2]; w_ = np.cross(m_['P'][m_['T'][:, 1]] - m_['P'][m_['T'][:, 0]], m_['P'][m_['T'][:, 2]] - m_['P'][m_['T'][:, 0]]) @ m_['N'][0]; m_['T'] = np.where((w_ < 0)[:, None], m_['T'][:, ::-1], m_['T'])
body_parts, ms = ms, []; c1, dr = np.array((-.30, STEP + .076, 1.36)), np.array((.955, 0, -.296)); L = .92; a_, b_, c_, uv = tube(np.array([c1 - dr * L / 2, c1 + dr * L / 2]), np.array((.074, .074)), 12); ms.append(part(a_, b_, c_, place(uv, R['paper'], True), 'root', gloss=.1))
for e_ in (-1, 1): o = c1 + dr * e_ * L / 2; v1 = np.array((0, 1., 0)); v2 = np.cross(dr, v1); q = np.array([o] + [o + (v1 * np.cos(t) + v2 * np.sin(t)) * .074 for t in np.arange(10) / 10 * 2 * np.pi]); T1 = np.array([(0, 1 + k, 1 + (k + 1) % 10) for k in range(10)]); T1 = T1 if (np.cross(q[1] - q[0], q[2] - q[0]) @ dr) * e_ > 0 else T1[:, ::-1]; ms.append(part(q, np.tile(dr * e_, (11, 1)), T1, np.tile(WHITE, (11, 1)), 'root', tint=np.array([lin('#5e4a30')] + [lin('#c9b183')] * 10)))
a_, b_, c_, uv = tube(np.array([c1 - dr * .035, c1 + dr * .035]), np.array((.079, .079)), 12); ms.append(part(a_, b_, c_, np.tile(WHITE, (len(a_), 1)), 'root', tint=lin('#8d2a22'), gloss=.35)); sl = c1 + np.array((0, .045, .066)); nr = np.array((0, .5, .86)); v1 = dr; v2 = np.cross(nr, v1); q = np.array([sl + nr * .018] + [sl + nr * .006 + (v1 * np.cos(t) + v2 * np.sin(t)) * .046 * (1 + .12 * np.sin(3 * t + 1)) for t in np.arange(9) / 9 * 2 * np.pi]); T1 = np.array([(0, 1 + k, 1 + (k + 1) % 9) for k in range(9)]); T1 = T1 if np.cross(q[1] - q[0], q[2] - q[0]) @ nr > 0 else T1[:, ::-1]; ms.append(part(q, np.tile(nr, (10, 1)), T1, np.tile(WHITE, (10, 1)), 'root', tint=lin('#a32c20'), gloss=.7))
def merge(ms, name):
    o = dict(name=name); n = 0; TT = []
    for m in ms: TT.append(m['T'] + n); n += len(m['P'])
    o['T'] = np.concatenate(TT); o |= {k: np.concatenate([m[k] for m in ms]) for k in ('P', 'N', 'UV', 'UV1', 'C', 'J', 'W')}; return o
chart_ = merge(ms, 'keeper_chart'); ms = body_parts; head = merge(ms, 'keeper_head'); say('head and stones', len(head['T']))
# ---- body
hide = inhead(Pb); T0 = Tb[(hide[Tb] > -.05).any(1)]; more = lambda P: P + 0 * P; near_ = 1 + .9 * sstep(-.9, .3, Pb[:, 2:3]) + .8 * (np.abs(Pb[:, 0:1]) > .75) * sstep(.62, .45, Pb[:, 1:2]); u, T = simplify(Pb, T0, NB, None); P, N = Pb[u].astype(float), Nb[u].astype(float); say('body', len(T))
mir = np.where(P[:, 0] < 0, -1., 1.)[:, None]; Pm = P * np.concatenate([mir, 0 * mir + 1, 0 * mir + 1], 1); D = np.stack([chart(k, P if k in ('tail', 'trunk') else Pm)[0] for k in CH], 1); D[:, 2] *= np.where(P[:, 2] > -.6, 1, 9); D[:, 3] *= np.where(P[:, 2] < -.5, 1, 9); Dt = D[T].mean(1); kind = Dt.argmin(1); ks = list(CH); uvc = np.zeros((len(T), 3, 2)); par = {k: chart(k, P if k in ('tail', 'trunk') else Pm) for k in CH}
# the rows across the belly run evenly: in the bend of the throat they were crowded and had a kink in the middle
tr = T[kind == ks.index('trunk')]; e0, e1 = np.concatenate([tr[:, [0, 1]], tr[:, [1, 2]], tr[:, [2, 0]]]).T; dg = np.bincount(np.append(e0, e1), minlength=len(P)); v_, th_ = par['trunk'][1].copy(), par['trunk'][2]; k_ = .6 * sstep(1.45, 2.3, np.abs(th_)) * (dg > 0)
for _ in range(90): v_ += k_ * ((np.bincount(e0, v_[e1], len(P)) + np.bincount(e1, v_[e0], len(P))) / np.maximum(dg, 1) - v_)
par['trunk'] = (par['trunk'][0], v_, th_)
for q, k in enumerate(ks): on = kind == q; row, th = par[k][1][T[on]], par[k][2][T[on]].copy(); th += 2 * np.pi * np.round((th[:, :1] - th) / (2 * np.pi)); uvc[on] = np.stack([th * RING[k] / (2 * np.pi), row + OFF[k]], 2)
Do = np.sort(D, 1); amp = sstep(.03, .30, (Do[:, 1] - Do[:, 0]) / (Do[:, 0] + .3)); key = np.concatenate([T.reshape(-1, 1).astype(float), np.repeat(kind, 3)[:, None], np.round(uvc.reshape(-1, 2), 3)], 1); uq, inv = np.unique(key, axis=0, return_inverse=True); i = uq[:, 0].astype(int); T = inv.reshape(-1, 3); P, N, amp, kd, UV = P[i], N[i], amp[i], uq[:, 1].astype(int), uq[:, 2:]
fing = sstep(STEP + .16, STEP + .05, P[:, 1]) * (np.abs(P[:, 0]) > .6) * (P[:, 2] > .85) * (kd == 2) + sstep(.16, .06, P[:, 1]) * (kd == 3) * (P[:, 2] > -1.5); amp = amp * (1 - .55 * fing)
n, W = bodyskin(P); W = soft(P, T, W, 3); J, w = top4(W, [ix(a) for a in n]); ao = np.ones(len(P))
for d in (.04, .10, .22, .42): q = P + N * d; ao *= np.clip(.25 + .75 * np.minimum(fb.at(q), np.minimum(q[:, 1] + .01, np.abs(inhead(q)) * 0 + np.maximum(inhead(q), -.01) + .012)) / d, 0, 1) ** .60
x, y, z = P.T; o, g = lichen(x, y, z, N[:, 1]); moss = sstep(.45, .85, N[:, 1]) * sstep(-.1, .35, fbm(x, y, z, 3.3, 3))
body = dict(name='keeper_body', tex=(3, 2), extras=dict(rows=round(TOT, 4)), P=P, N=N, T=T, UV=np.stack([UV[:, 0] / 64 + .5, UV[:, 1] / TOT], 1), UV1=np.stack([np.array([RING[k] for k in ks])[kd] / 8., amp * 4 + moss * 0], 1), C=np.stack([ao, 0 * ao + 1, 0 * ao + 1, 0 * ao + 1], 1), J=J, W=w); say('body points', len(P), 'rows', round(TOT, 1))
# ---- bake of the head
Wd = TX * SS; i, UVh, _ = 0, UV, 0; hp = ms[0]; Ph = hl(hp['P']); Nh = (HD[1].T @ hp['N'].T).T; tri, bar = uvmap(hp['T'], hp['UV'], Wd, Wd); m = (tri >= 0) & (np.arange(Wd)[:, None] < BODY * Wd); p, n, A, Bt = tframe(Ph, Nh, hp['UV'], hp['T'], tri[m], bar[m]); p[:, 0] = np.maximum(p[:, 0], 0); q = fh.snap(p, 4); far = np.linalg.norm(q - p, axis=1) > .05; q[far] = p[far]; q[:, 0] = np.maximum(q[:, 0], 0)
def hgrad(Q, e=.006): Qm = lambda d: np.abs((Q + d) * (1, 0, 0)) + (Q + d) * (0, 1, 1); g = np.stack([fh.at(Qm(np.eye(3)[k] * e)) - fh.at(Qm(-np.eye(3)[k] * e)) for k in range(3)], 1); return g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-9)
nh = hgrad(q); sd = seeds(fh); say('texels', len(q), 'shields', len(sd['S'])); ao = np.ones(len(q)); ab = lambda Q: np.abs(Q * (1, 0, 0)) + Q * (0, 1, 1)
for d in (.02, .05, .11, .22): ao *= np.clip(.28 + .72 * fh.at(ab(q + nh * d)) / d, 0, 1) ** .60
CI = np.zeros((Wd, Wd, 3)); NI = np.zeros((Wd, Wd, 3)); NI[..., 2] = 1; CI[m] = headcolor(sd, q, nh, ao); e = .0022; nb = nh * 1.; u1 = np.cross(nh, (.13, 1, .21)); u1 /= np.linalg.norm(u1, axis=1, keepdims=True); u2 = np.cross(nh, u1)
for ax_ in (u1, u2): d = (relief(sd, ab(q + ax_ * e)) - relief(sd, ab(q - ax_ * e))) / (2 * e); nb -= ax_ * np.clip(d, -1.3, 1.3)[:, None]
nb /= np.linalg.norm(nb, axis=1, keepdims=True); NI[m] = to_tangent(nb, A, Bt, n); b0 = int(BODY * Wd); CI[:b0] = fill(CI[:b0], m[:b0]); NI[:b0] = fill(NI[:b0], m[:b0]); say('painted')
nz = lambda a, b, s, o=0: noise(a * s[0] + o, b * s[1] + o * 1.7, 0 * a + o, 1.)
def patch(name, fn):
    x, y, w_, h_ = [v * Wd for v in R[name]]; X, Y = np.meshgrid(np.arange(int(x) - 3, int(x + w_) + 3), np.arange(int(y) - 3, int(y + h_) + 3)); X = np.clip(X, 0, Wd - 1); Y = np.clip(Y, 0, Wd - 1); a, b = np.clip(((X + .5 - x) / w_ - .04) / .92, 0, 1), np.clip(((Y + .5 - y) / h_ - .04) / .92, 0, 1); c, hg = fn(a, b); CI[Y, X] = c; gx, gy = np.gradient(hg, axis=1), np.gradient(hg, axis=0); v = np.stack([-gx, -gy, np.ones_like(gx)], -1); NI[Y, X] = v / np.linalg.norm(v, axis=-1, keepdims=True)
def f_stone(a, b): k = nz(a, b, (5, 4), 2) * .6 + nz(a, b, (14, 10), 5) * .4; ed = np.minimum(np.minimum(a, 1 - a), np.minimum(b, 1 - b)); rg = np.sin((ed * 40) + k * 2) * .5 + .5; c = np.ones((*a.shape, 3)) * (.62 + .22 * k + .16 * rg)[..., None]; mo = sstep(.15, .55, nz(a, b, (4, 5), 9) + .25 * k)[..., None]; c = c * (1 - mo * .7) + lin('#7d9148') * mo * .7; return c, k * 3 + rg * 1.6
def f_moss(a, b): st = nz(a, b, (6, 16), 3) * .6 + nz(a, b, (13, 34), 8) * .4; return np.ones((*a.shape, 3)) * (.80 + .35 * st)[..., None], st * 2.5
def f_claw(a, b): st = nz(a, b, (3, 18), 4); c = lin('#3a3026') * (1 - a[..., None]) + lin('#b8a684') * a[..., None]; return c * (.9 + .25 * st)[..., None], st * 1.2
def f_paper(a, b): st = nz(a, b, (9, 5), 6) * .5 + nz(a, b, (30, 18), 2) * .5; ed = sstep(.0, .10, np.minimum(a, 1 - a) + .02 * st); c = lin('#dcc697') * (.78 + .22 * ed + .12 * st)[..., None]; ln = sstep(.03, .01, np.abs(b - .62 - .02 * np.sin(a * 9))); return c * (1 - .45 * ln)[..., None], st * 1.2 - ln * 3
patch('stone', f_stone); patch('moss', f_moss); patch('claw', f_claw); patch('paper', f_paper); patch('flesh', lambda a, b: (np.ones((*a.shape, 3)) * lin('#7a3040'), nz(a, b, (9, 9)))); patch('white', lambda a, b: (np.ones((*a.shape, 3)), 0 * a))
CI = np.clip(shrink(CI, SS), 0, 1); NI = shrink(NI, SS); NI /= np.linalg.norm(NI, axis=2, keepdims=True); im = lambda a, f_: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(OUT + '/' + f_); im(srgb(CI), 'keeper_c.png'); im(NI * .5 + .5, 'keeper_n.png'); im(tile(256), 'keeper_t.png'); PT = pattern(); im(srgb(PT), 'keeper_p.png')
export(OUT + '/keeper.gltf', [head, body, chart_], B, [OUT + f'/keeper_{k}.png' for k in 'cntp']); json.dump(dict(rows=TOT), open(OUT + '/info.json', 'w')); say('exported')
# ---- check picture: head with its textures, body with the colour of the scales in the points
pc = np.stack([PT[np.clip((np.abs(((UV[:, 0] * 2 / np.array([RING[k] for k in ks])[kd] + 1) % 2) - 1) * 32).astype(int), 0, 31), np.clip((UV[:, 1] / TOT * 512).astype(int), 0, 511)]][0], 0); body['C2'] = pc * (body['C'][:, :1] * .75 + .25); o_ = head['UV1'][:, 0] == 8; mi = np.array((-1, 1, 1)); tm = head['T'][o_[head['T']].all(1)]; head2 = dict(P=head['P'] * mi, N=head['N'] * mi, T=tm[:, ::-1], C=head['C'], UV=head['UV'])
mm = join([dict(P=q['P'], N=q['N'], T=q['T'], C=q.get('C2', q['C'][:, :3]), G=(1 - q['C'][:, 3]) * (0 if 'C2' in q else 1) + (.35 if 'C2' in q else .25)) for q in (head, head2, chart_, body)]); mm['UV'] = np.concatenate([head['UV'], head['UV'], chart_['UV'], np.tile(WHITE, (len(P), 1))]); H = hw((0, .02, .45))
V6 = [((1.0, 2.0, 7.4), (0, 1.30, 0), 34), ((4.6, 2.3, 5.6), (-.2, 1.1, -.3), 36), (tuple(H + (1.6, .1, 2.2)), tuple(H), 34), (tuple(H + (.15, -.25, 2.9)), tuple(H), 30), (tuple(H + (2.9, .2, .1)), tuple(H), 30), ((-4.5, 5.0, 4.5), (-.4, .8, -.3), 40)]
sheet([draw(mm, v, (560, 560), tex=CI, ntex=NI) for v in V6], OUT + '/keeper_low.jpg'); sheet([draw(mm, v, (560, 560), wire=1) for v in V6[:3]], OUT + '/keeper_wire.jpg'); a_ = Image.new('RGB', (1536, 868)); a_.paste(Image.open(OUT + '/keeper_c.png').resize((768, 768)), (0, 0)); a_.paste(Image.open(OUT + '/keeper_n.png').resize((768, 768)), (768, 0)); a_.paste(Image.open(OUT + '/keeper_p.png').resize((1536, 96), 0), (0, 770)); a_.save(OUT + '/keeper_tex.jpg', quality=90); say('done')
