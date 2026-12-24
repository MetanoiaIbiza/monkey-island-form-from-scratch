"""Makes the goat for the game: goat.gltf + two textures. python goat_make.py [step of the grid] [triangles of the body] [texture size]"""
from goat_paint import *
t0 = time.time(); say = lambda *a: print(f'{time.time() - t0:6.1f}', *a, flush=True)
h = float(sys.argv[1]) if len(sys.argv) > 1 else .0055; NT = int(sys.argv[2]) if len(sys.argv) > 2 else 3700; TX = int(sys.argv[3]) if len(sys.argv) > 3 else 512; SS = 2; OUT = WORK + '/goat'; os.makedirs(OUT, exist_ok=True)
f = cached(f'goatfield{h}', ['goat_shape.py', 'kit.py'][:1], lambda: build(h)); P0, N0, T0 = f.mesh(); say('fine model', len(T0))
# ---- low model: the head keeps more triangles, and gets more room in the texture
hd, lg, _ = parts(P0); big = lambda P, a: P + (parts(P)[0] * a)[:, None] * (P - HD[0]); leg2 = lambda P, a: P + (parts(P)[1] * a)[:, None] * np.stack([P[:, 0] - np.sign(P[:, 0]) * .113, 0 * P[:, 0], P[:, 2] - np.where(P[:, 2] > 0, .26, -.34)], 1)
u, T = simplify(P0, T0, NT, leg2(big(P0, 1.0), .5)); P, N = P0[u], N0[u]; say('low model', len(T))
KEY = hashlib.md5(P.tobytes() + T.tobytes()).hexdigest()[:10]; up = f'{WORK}/goatuv_{KEY}.npy'
if os.path.exists(up): uvc = np.load(up)
else: uvc = unwrap(big(P, .75), T, 62, .007); [os.remove(f'{WORK}/{q}') for q in os.listdir(WORK) if q.startswith('goatuv_')]; np.save(up, uvc)
BODY = .872; uvc = uvc * np.array((1, BODY)); i, UV, T = split(T, uvc); P, N = P[i], N[i]; say('unwrapped', len(P), 'points')
R = dict(horn=(.004, .884, .300, .112), earF=(.312, .884, .180, .112), earB=(.500, .884, .180, .112), lock0=(.690, .882, .200, .034), lock1=(.690, .922, .200, .034), lock2=(.690, .962, .200, .034), white=(.905, .884, .09, .11))
def place(uv, r, swap=False, pad=.03):
    a = np.clip(uv, 0, 1) * (1 - 2 * pad) + pad; a = a[:, ::-1] if swap else a; return np.array(r[:2]) + a * np.array(r[2:])
WHITE = np.array(R['white'][:2]) + np.array(R['white'][2:]) / 2
# ---- skeleton
B = [('root', None, (0, 0, 0)), ('hips', 'root', (0, .70, -.22)), ('chest', 'hips', (0, .72, .12)), ('neck1', 'chest', (0, .765, .285)), ('neck2', 'neck1', (0, .915, .425)), ('head', 'neck2', (0, 1.068, .545)), ('jaw', 'head', hw((0, -.022, .040))), ('beard', 'jaw', hw((0, -.092, .190))), ('sprig', 'jaw', hw((.026, LIP(.205), .205))), ('tail1', 'hips', (0, .845, -.455)), ('tail2', 'tail1', (0, .900, -.520))]
for s, k in ((1, 'L'), (-1, 'R')):
    M = lambda p: mirx(p, s); B += [('ear' + k, 'head', hw(M((.060, .040, -.030)))), ('foreA' + k, 'chest', M((.118, .640, .195))), ('foreB' + k, 'foreA' + k, M(KNEE)), ('foreC' + k, 'foreB' + k, M(FET)), ('hindA' + k, 'hips', M((.105, .670, -.290))), ('hindB' + k, 'hindA' + k, M(STIF)), ('hindC' + k, 'hindB' + k, M(HOCK)), ('hindD' + k, 'hindC' + k, M(HFET))]
names = [b[0] for b in B]; ix = names.index
def skin(P):
    x, y, z = P.T; hd, lg, L = parts(P); S = {'hips': ((0, .68, -.37), (0, .67, -.12), .205), 'chest': ((0, .67, -.02), (0, .69, .25), .205), 'neck1': ((0, .78, .30), (0, .90, .41), .125), 'neck2': ((0, .92, .43), (0, 1.03, .52), .095), 'head': (hw((0, .01, -.01)), hw((0, .005, .22)), .085), 'jaw': (hw((0, -.066, .06)), hw((0, -.074, .23)), .030), 'tail1': ((0, .85, -.47), (0, .90, -.52), .035)}
    for s, k in ((1, 'L'), (-1, 'R')):
        M = lambda p: mirx(p, s); S |= {'foreA' + k: (M((.120, .600, .205)), M((.114, .355, .250)), .068), 'foreB' + k: (M((.112, .285, .260)), M((.110, .135, .256)), .034), 'foreC' + k: (M((.110, .080, .262)), M((.113, .0, .300)), .036), 'hindA' + k: (M((.112, .620, -.285)), M((.128, .500, -.240)), .105), 'hindB' + k: (M((.127, .440, -.255)), M((.115, .365, -.370)), .050), 'hindC' + k: (M((.113, .310, -.392)), M((.112, .135, -.372)), .034), 'hindD' + k: (M((.112, .080, -.362)), M((.113, .0, -.320)), .036)}
    n, W = weights(P, S); c = {a: i for i, a in enumerate(n)}
    for s, k in ((1, 'L'), (-1, 'R')):
        for q in ('foreA', 'foreB', 'foreC', 'hindA', 'hindB', 'hindC', 'hindD'): W[:, c[q + k]] *= sstep(-.02, .03, x * s) * sstep(.74, .60, y)
    hh = sstep(.45, .85, hd); jw = hh * sstep(.004, -.006, L[:, 1] - LIP(L[:, 2])) * sstep(.045, .095, L[:, 2]); keep = W[:, [c['head'], c['jaw']]].sum(1); W *= (1 - hh)[:, None]; W[:, c['jaw']] = 0; W /= W.sum(1, keepdims=True) + 1e-9; W *= (1 - hh)[:, None]; W[:, c['head']] += hh * (1 - jw); W[:, c['jaw']] = hh * jw; return n, W
nm, W = skin(P); from scipy.sparse import csr_matrix, diags
wid = np.unique(np.round(P, 5), axis=0, return_inverse=True)[1]; W = np.stack([np.bincount(wid, W[:, j]) / np.bincount(wid) for j in range(W.shape[1])], 1); W = relax(W, wid[T], len(W), 3)[wid]; J, w = top4(W, [ix(a) for a in nm])
bc, bk, bg = bare(P); body = dict(P=P, N=N, T=T, UV=UV, UV1=np.zeros((len(P), 2)), C=np.concatenate([np.ones((len(P), 3)), (1 - bg)[:, None]], 1), J=J, W=w); solid = [body]
def part(P, N, T, uv, bone, uv1=None, tint=(1, 1, 1), gloss=0, W=None):
    n = len(P); J, w = rigid(n, ix(bone)) if W is None else W; g = np.broadcast_to(np.asarray(gloss, float), (n,)); C = np.concatenate([np.broadcast_to(np.asarray(tint, float), (n, 3)), (1 - g)[:, None]], 1); return dict(P=np.asarray(P, float), N=np.asarray(N, float), T=np.asarray(T), UV=uv, UV1=np.zeros((n, 2)) if uv1 is None else uv1, C=C, J=J, W=w)
for s, k in ((1, 'L'), (-1, 'R')):
    a, b, c, uv = horn(s, 14, 6); solid.append(part(a, b, c, place(uv, R['horn'], True), 'head', gloss=.42 + .2 * uv[:, 1]))
    for q, (a, b, c, uv) in enumerate(ear(s, 5, 3)): solid.append(part(a, b, c, place(uv, R['earB' if q else 'earF'], True), 'ear' + k, np.stack([.95 * np.ones(len(a)), 0 * uv[:, 1]], 1)))
    a, b, c, uv = ball(hw(mirx(EYE, s)), ER * HS, gaze(s), 12, 4); solid.append(part(a, b, c, np.tile(WHITE, (len(a), 1)), 'head', np.stack([uv[:, 0] * -s + 4 * s, uv[:, 1]], 1), gloss=.9))
hair = []; tone = lambda uv: np.stack([.86 + .22 * uv[:, 1]] * 3, 1)
for n, (a, b, c, uv, col, name) in enumerate(locks(f)):
    t = uv[:, 1]; rt = f.snap(a[t < .5].mean(0)[None]); nn, Wr = skin(rt); Jr, wr = top4(Wr, [ix(q) for q in nn]); sk = f.grad(rt)[0]; b = b * .28 + sk * .9; b /= np.linalg.norm(b, axis=1, keepdims=True)
    if name == 'beard': WW = np.zeros((len(a), 4)); WW[:, 0] = 1 - t; WW[:, 1] = t; JJ = np.tile([ix('jaw'), ix('beard'), 0, 0], (len(a), 1)); Wq = (JJ, WW)
    elif name == 'tail': WW = np.zeros((len(a), 4)); WW[:, 0] = np.clip(1 - t * 1.6, 0, 1); WW[:, 1] = 1 - WW[:, 0]; Wq = (np.tile([ix('tail1'), ix('tail2'), 0, 0], (len(a), 1)), WW)
    elif name == 'forelock': Wq = rigid(len(a), ix('head'))
    else: Wq = (np.tile(Jr, (len(a), 1)), np.tile(wr, (len(a), 1)))
    hair.append(part(a, b, c, place(uv, R[f'lock{n % 3}'], True), 'head', np.stack([.5 * np.ones(len(a)), t], 1), col, 0, Wq))
for a, b, c, uv, col in sprig(): hair.append(part(a, b, c, np.tile(WHITE, (len(a), 1)), 'sprig', np.stack([.6 * np.ones(len(a)), 0 * uv[:, 1]], 1), col, .15))
def merge(ms, name):
    o = dict(name=name); n = 0; TT = []
    for m in ms: TT.append(m['T'] + n); n += len(m['P'])
    o['T'] = np.concatenate(TT); o |= {k: np.concatenate([m[k] for m in ms]) for k in ('P', 'N', 'UV', 'UV1', 'C', 'J', 'W')}; return o
solid = merge(solid, 'goat'); hair = merge(hair, 'goat_hair'); say('parts', len(solid['T']), len(hair['T']))
# ---- bake
Wd = TX * SS; tri, bar = uvmap(T, UV, Wd, Wd); m = (tri >= 0) & (np.arange(Wd)[:, None] < BODY * Wd); tq, bq = tri[m], bar[m]; p, n, A, Bt = tframe(P, N, UV, T, tq, bq); q = f.snap(p, 4); far = np.linalg.norm(q - p, axis=1) > .035; q[far] = p[far]; nh = f.grad(q); say('texels', len(q))
tf = tufts(f, 5600); col, hh, _ = paint(tf, q, nh); bc, bk, bg = bare(q); ao = np.ones(len(q))
for d in (.02, .045, .10, .20): ao *= np.clip(.30 + .70 * f.at(q + nh * d) / d, 0, 1) ** .62
ao = np.clip(ao, 0, 1)[:, None]; col = col * (1 - bk[:, None]) + bc * bk[:, None]; col = col * (ao + (1 - ao) * np.array((.40, .30, .26)))
e = .0016; nb = nh * 1.; u1 = np.cross(nh, (0.13, 1, .21)); u1 /= np.linalg.norm(u1, axis=1, keepdims=True); u2 = np.cross(nh, u1)
for ax in (u1, u2): d = (paint(tf, q + ax * e, nh)[1] - paint(tf, q - ax * e, nh)[1]) / (2 * e); nb -= ax * (np.clip(d, -1.1, 1.1) * (1 - bk) * .8)[:, None]
nb /= np.linalg.norm(nb, axis=1, keepdims=True); tn = to_tangent(nb, A, Bt, n); CI = np.zeros((Wd, Wd, 3)); NI = np.zeros((Wd, Wd, 3)); NI[..., 2] = 1; CI[m] = col; NI[m] = tn; b0 = int(BODY * Wd); CI[:b0] = fill(CI[:b0], m[:b0]); NI[:b0] = fill(NI[:b0], m[:b0]); say('painted')
def patch(name, fn):
    x, y, w_, h_ = [v * Wd for v in R[name]]; X, Y = np.meshgrid(np.arange(int(x) - 2, int(x + w_) + 2), np.arange(int(y) - 2, int(y + h_) + 2)); a, b = np.clip(((X + .5 - x) / w_ - .03) / .94, 0, 1), np.clip(((Y + .5 - y) / h_ - .03) / .94, 0, 1); c, hg = fn(a, b); CI[Y, X] = c; gx, gy = np.gradient(hg, axis=1), np.gradient(hg, axis=0); v = np.stack([-gx, -gy, np.ones_like(gx)], -1); NI[Y, X] = v / np.linalg.norm(v, axis=-1, keepdims=True)
nz = lambda a, b, s, o=0: noise(a * s[0] + o, b * s[1] + o * 1.7, 0 * a + o, 1.)
def fh(a, b): k = a ** .85 * 2 * np.pi * 9; r = .5 + .5 * np.cos(k + nz(a, b, (12, 6)) * .5); g = lin('#8d775c') * (1 - a[..., None]) ** .7 + lin('#3b2c22') * (1 - (1 - a[..., None]) ** .7); g = g * (.50 + .70 * r * (1 - a * .8) + .22 * nz(a, b, (5, 26), 3))[..., None]; return g, r * 5.5 * (1 - a * .8) + nz(a, b, (6, 40), 5) * .5
def fe(front):
    def g(a, b):
        e = np.abs(b * 2 - 1); st = nz(a, b, (7, 34), 9); base = lin('#d79c88') * np.ones((*a.shape, 3)) if front else CHEST * np.ones((*a.shape, 3))
        if front: k = sstep(.50, .86, e + st * .16 + .15 * (1 - sstep(0, .22, a)) + .2 * sstep(.8, 1, a))[..., None]; base = base * (1 - .32 * sstep(.5, 0, a)[..., None]) ; base = base * (1 - k) + CREAM * .85 * k; v = sstep(.06, .02, np.abs(b - .5 - .12 * np.sin(a * 5)))[..., None] * .25; base = base * (1 - v) + lin('#b5665a') * v
        else: k = sstep(.55, .95, a + st * .1)[..., None]; base = base * (1 - k) + DARK * k
        return base * (1 + .16 * st)[..., None], st * .8
    return g
def fl(o):
    def g(a, b): st = nz(a, b, (4, 17), o) * .6 + nz(a, b, (7, 40), o + 4) * .4; return np.ones((*a.shape, 3)) * (.93 + .17 * st - .10 * (1 - a) * np.abs(b * 2 - 1))[..., None], st * 1.6
    return g
patch('horn', fh); patch('earF', fe(True)); patch('earB', fe(False)); [patch(f'lock{k}', fl(11 + 7 * k)) for k in range(3)]; patch('white', lambda a, b: (np.ones((*a.shape, 3)), 0 * a))
CI = np.clip(shrink(CI, SS), 0, 1); NI = shrink(NI, SS); NI /= np.linalg.norm(NI, axis=2, keepdims=True); Image.fromarray((srgb(CI) * 255 + .5).astype(np.uint8)).save(OUT + '/goat_c.png'); Image.fromarray(((NI * .5 + .5) * 255 + .5).astype(np.uint8)).save(OUT + '/goat_n.png')
export(OUT + '/goat.gltf', [solid, hair], B, [OUT + '/goat_c.png', OUT + '/goat_n.png']); say('exported')
# ---- check picture
mm = join([dict(P=q['P'], N=q['N'], T=q['T'], C=q['C'][:, :3], G=(1 - q['C'][:, 3])) for q in (solid, hair)]); mm['UV'] = np.concatenate([solid['UV'], hair['UV']]); V6 = [((2.5, 1.2, 2.0), (0, .70, .05), 29), ((.5, 1.15, 3.1), (0, .72, 0), 27), ((2.6, 2.6, 3.6), (0, .70, .1), 26), ((-2.2, 1.7, -2.4), (0, .7, 0), 28), ((1.0, 1.35, 1.75), (0, 1.08, .65), 24), ((0.12, 1.25, 1.95), (0, 1.06, .7), 22)]
sheet([draw(mm, v, (500, 500), tex=CI, ntex=NI) for v in V6], OUT + '/goat_low.jpg'); sheet([draw(mm, v, (500, 500), wire=1) for v in V6], OUT + '/goat_wire.jpg'); say('done')
