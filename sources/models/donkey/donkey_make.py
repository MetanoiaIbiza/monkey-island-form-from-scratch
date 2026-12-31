"""Makes the donkey for the game: one file of numbers, gx_donkey.json, without pictures. python donkey_make.py [grid step] [triangles near] [far]
The coat is painted in the corners, the hair itself is drawn by the shader in game/gfx/donkey.js. See README.md"""
from donkey_shape import *
from kit import cached, simplify, weights
import base64
t0 = time.time(); say = lambda *a: print(f'{time.time() - t0:6.1f}', *a, flush=True)
h = float(sys.argv[1]) if len(sys.argv) > 1 else .0068; NEAR = int(sys.argv[2]) if len(sys.argv) > 2 else 9000; FAR = int(sys.argv[3]) if len(sys.argv) > 3 else 2200; OUT = WORK + '/donkey'; os.makedirs(OUT, exist_ok=True)
f = build(h); P0, N0, T0 = f.mesh(); say('fine model', len(T0))
# the head and the joints keep more triangles
def grow(P):
    hd, lg, tl, L = parts(P); x, y, z = P.T; Q = P + (hd * 1.15 + hd * sstep(.25, .32, L[:, 2]) * .5)[:, None] * (P - HD[0]); e = np.linalg.norm(np.stack([np.abs(L[:, 0]), L[:, 1], L[:, 2]], 1) - np.array(EYE), axis=1); Q = Q + (hd * sstep(.06, .03, e) * 1.2)[:, None] * (P - np.stack([np.sign(x) * hw(EYE)[0], 0 * y + hw(EYE)[1], 0 * z + hw(EYE)[2]], 1))
    no = np.linalg.norm(np.stack([np.abs(L[:, 0]), L[:, 1], L[:, 2]], 1) - np.array((.043, -.0075, .381)), axis=1); c = np.array((.043, -.0075, .381)); Q = Q + (hd * sstep(.045, .020, no) * 1.6)[:, None] * (P - np.stack([np.sign(x) * hw(c)[0], 0 * y + hw(c)[1], 0 * z + hw(c)[2]], 1))      # nostrils
    return Q + (lg * .55)[:, None] * np.stack([x - np.sign(x) * .112, 0 * x, z - np.where(z > 0, .28, -.52)], 1)
u, TA = simplify(P0, T0, NEAR, grow(P0)); PA, NA = P0[u], N0[u]; uB, TB = simplify(PA, TA, FAR, grow(PA)); TB = uB[TB]; say('near', len(TA), 'far', len(TB), 'points', len(PA))
# ---- skeleton: no bone is turned at rest, x is the axis of every joint of the legs
SHO, ELB, HIP, STI = (.112, .930, .285), (.130, .660, .238), (.098, .890, -.405), (.132, .665, -.305)
B = [('root', None, (0, 0, 0)), ('hips', 'root', (0, .930, -.330)), ('chest', 'hips', (0, .930, .040)), ('neck1', 'chest', (0, .950, .345)), ('neck2', 'neck1', (0, 1.105, .500)), ('head', 'neck2', tuple(hw((0, .008, -.030)))), ('jaw', 'head', tuple(hw((0, -.030, .045)))), ('tail1', 'hips', (0, 1.030, -.560)), ('tail2', 'tail1', (0, .930, -.680)), ('tail3', 'tail2', (0, .690, -.700))]
for s, k in ((1, 'L'), (-1, 'R')):
    M = lambda p: tuple(mirx(p, s)); B += [('ear' + k, 'head', tuple(hw(M((.050, .046, -.052))))), ('foreA' + k, 'chest', M(SHO)), ('foreB' + k, 'foreA' + k, M(ELB)), ('foreC' + k, 'foreB' + k, M(KNEE)), ('foreD' + k, 'foreC' + k, M(FET)), ('hindA' + k, 'hips', M(HIP)), ('hindB' + k, 'hindA' + k, M(STI)), ('hindC' + k, 'hindB' + k, M(HOCK)), ('hindD' + k, 'hindC' + k, M(HFET))]
names = [b[0] for b in B]; ix = names.index
def skin(P):
    x, y, z = P.T; hd, lg, tl, L = parts(P); S = {'hips': ((0, .84, -.46), (0, .82, -.20), .25), 'chest': ((0, .82, -.05), (0, .84, .30), .25), 'neck1': ((0, .97, .39), (0, 1.09, .48), .17), 'neck2': ((0, 1.13, .52), (0, 1.25, .63), .12), 'head': (hw((0, .0, -.01)), hw((0, -.01, .25)), .10), 'tail1': ((0, 1.02, -.60), (0, .95, -.67), .034), 'tail2': ((0, .91, -.685), (0, .71, -.70), .022), 'tail3': ((0, .67, -.70), (0, .45, -.70), .022)}
    for s, k in ((1, 'L'), (-1, 'R')):
        M = lambda p: mirx(p, s); S |= {'foreA' + k: (M((.120, .900, .300)), M((.135, .700, .270)), .085), 'foreB' + k: (M((.126, .625, .252)), M((.114, .410, .285)), .056), 'foreC' + k: (M((.112, .335, .284)), M((.110, .165, .286)), .034), 'foreD' + k: (M((.110, .085, .305)), M((.111, .0, .335)), .038), 'hindA' + k: (M((.112, .840, -.410)), M((.128, .690, -.340)), .130), 'hindB' + k: (M((.124, .610, -.390)), M((.114, .480, -.520)), .062), 'hindC' + k: (M((.112, .395, -.552)), M((.112, .175, -.512)), .036), 'hindD' + k: (M((.112, .085, -.482)), M((.111, .0, -.455)), .038)}
    n, W = weights(P, S); c = {a: i for i, a in enumerate(n)}
    for s, k in ((1, 'L'), (-1, 'R')):
        for q in ('foreA', 'foreB', 'foreC', 'foreD', 'hindA', 'hindB', 'hindC', 'hindD'): W[:, c[q + k]] *= sstep(-.015, .045, x * s) * (sstep(.98, .82, y) if q[-1] == 'A' else sstep(.80, .64, y)) * (1 - tl)
    for q in ('tail1', 'tail2', 'tail3'): W[:, c[q]] *= sstep(-.560, -.640, z) * (sstep(.045, .020, np.abs(x)) if q != 'tail1' else sstep(.07, .03, np.abs(x)))
    for q in ('hips', 'chest', 'neck1', 'neck2', 'head'): W[:, c[q]] *= 1 - .999 * sstep(-.655, -.675, z) * sstep(.92, .88, y)
    W /= W.sum(1, keepdims=True) + 1e-9; hh = sstep(.35, .80, hd); n.append('jaw'); W = np.concatenate([W, np.zeros((len(P), 1))], 1); jw = hh * sstep(.004, -.007, L[:, 1] - LIP(L[:, 2])) * sstep(.060, .150, L[:, 2]) * (1 - sstep(.0, .012, L[:, 1] - LIP(L[:, 2]))); W *= (1 - hh)[:, None]; W[:, n.index('head')] += hh * (1 - jw); W[:, -1] = hh * jw; return n, W
def joints(P, T=None, it=4):      # weights are softened along the skin, so that the neck bends in a wide curve
    n, W = skin(P)
    if T is not None: soft = relax(W, T, len(P), 26); k = (sstep(.62, .74, P[:, 1]) * sstep(.20, .30, P[:, 2]) * (1 - parts(P)[0]))[:, None]; W = relax(W, T, len(P), it) * (1 - k) + soft * k
    J, w = top4(W, [ix(a) for a in n]) if top4.__code__.co_argcount > 1 else (None, None); return J, w
def top4(W, ids): i = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, i, 1); w = np.where(w < .02, 0, w); w /= w.sum(1, keepdims=True); return np.array(ids)[i], w
JA, WA = joints(PA, TA)
# ---- light that never reaches the hollows, worked out once
ao = np.ones(len(PA)); g = build(.016); q = PA + NA * .004
for d in (.03, .07, .15, .28): ao *= np.clip(.25 + .75 * np.minimum(g.at(q + NA * d), .055) / min(d, .055), 0, 1) ** .55
C, ln = coat(PA, False); bc, bk, bg = bare(PA, False); C = C * (1 - bk[:, None]) + bc * bk[:, None]; C = C * (.45 + .55 * ao)[:, None]
# kind: 0 coat, 1 bare skin and horn, 2 eye, 3 mane and tail, 4 rope, 5 inside of the ear
V = [dict(P=PA, N=NA, C=C, H=ln * (1 - bk), K=np.where(bk > .5, 1, 0), U=np.stack([bg, ao], 1), D=flow(PA, NA), J=JA, W=WA)]; lists = {'a': [TA], 'b': [TB]}; n = [len(PA)]
def part(P, N, T, C, H, K, U, D, J, W, far=True):
    m = len(P); V.append(dict(P=np.asarray(P, float), N=np.asarray(N, float), C=np.broadcast_to(np.asarray(C, float), (m, 3)), H=np.broadcast_to(H, (m,)), K=np.full(m, K), U=np.asarray(U, float), D=np.broadcast_to(np.asarray(D, float), (m, 3)), J=J, W=W)); T = np.asarray(T) + n[0]; lists['a'].append(T)
    if far: lists['b'].append(T)
    n[0] += m
def rigid(m, a, b=None, t=None):
    J = np.zeros((m, 4), int); W = np.zeros((m, 4)); J[:, 0] = ix(a); W[:, 0] = 1
    if b: J[:, 1] = ix(b); W[:, 1] = t; W[:, 0] = 1 - t
    return J, W
for s, k in ((1, 'L'), (-1, 'R')):
    P, N, T, uv, ins = ear(s); t = uv[:, 1]; e = np.abs(uv[:, 0] * 2 - 1); nz = fbm(P[:, 0] * 2, P[:, 1], P[:, 2], 30., 2); out = BASE * .92 * (1 - sstep(.70, .96, t + nz * .06))[:, None] + BLACK * 1.4 * sstep(.70, .96, t + nz * .06)[:, None]; rim = sstep(.74, .98, e + nz * .05)[:, None]
    inn = CREAM * .88 * (1 - rim) + DARK * .8 * rim; deep = sstep(.42, .0, t)[:, None] * (1 - e[:, None]); inn = inn * (1 - .62 * deep) * (1 - .5 * sstep(.86, 1, t))[:, None]; c = np.where(ins[:, None] == 1, inn, out * (1 - .4 * rim)); ax = np.array((s * .25, .95, -.05)); d = np.array((0, 1., 0)) + np.array((s * .22, 0, 0)); d = d - N * (N @ d)[:, None]
    m = len(P); a = t < 1.5; J, W = rigid(m, 'head', 'ear' + k, sstep(.0, .16, t)); part(P, N, T, c, .35 + .3 * ins, 0, np.stack([np.zeros(m), np.where(ins == 1, .6 + .4 * t, 1)], 1), d, J, W)
    KK = V[-1]['K']; KK[:] = np.where(ins == 1, 5, 0)
    P, N, T, uv = ball(s); part(P, N, T, (.02, .013, .010), 0, 2, uv * .5 + .5, (0, 0, 1), *rigid(len(P), 'head'))
def band(q, strands, dark, W=None):      # hair on strips: the shader cuts the strands out of them. H: how many
    P, N, T, uv = q; J, w = joints(P) if W is None else W; t = uv[:, 1]
    if W is None: r = np.arange(len(P)) % int((t == 0).sum()); J, w = J[r], w[r]      # the tip goes with its root
    part(P, N, T, (BLACK * 1.3 * dark + (DARK * .9 + BASE * .35) * (1 - dark)) * np.ones((len(P), 1)), strands / 255, 3, np.stack([uv[:, 0], t], 1), (0, 1, 0), J, w)
for q, strands, dark in mane(f): band(q, strands, dark)
for q, strands, dark in tuft(f): band(q, strands, dark, rigid(len(q[0]), 'tail2', 'tail3', np.clip(.35 + q[3][:, 1] * 2, 0, 1)))
for path, r in halter(f):
    P, N, T, uv = tube(path, np.full(len(path), r), 6, cap=False); part(P, N, T, lin('#a98a5a'), min(1, np.linalg.norm(np.diff(path, axis=0), axis=1).sum() / r / 255), 4, np.stack([uv[:, 0], uv[:, 1]], 1), (0, 1, 0), *rigid(len(P), 'head'), far=False)
lists['h'] = []; # the harness has a list of its own: it is only drawn while the donkey works
for path, r, c in harness(f):
    P, N, T, uv = tube(path, np.full(len(path), r), 9 if r > .02 else 6); JJ, WW = joints(path); i = np.repeat(np.arange(len(path)), len(P) // len(path)); L = np.linalg.norm(np.diff(path, axis=0), axis=1).sum(); lists['h'].append(T + n[0]); part(P, N, T, lin(c), min(1, L / r / 255), 4 if c != '#6a4830' else 1, np.stack([uv[:, 0] if c != '#6a4830' else 0 * uv[:, 0] + .45, uv[:, 1]], 1), (0, 1, 0), JJ[i], WW[i], far=False); lists['a'].pop()
A = {k: np.concatenate([v[k] for v in V]) for k in V[0]}; Ta, Tb = np.concatenate(lists['a']), np.concatenate(lists['b']); say('points', len(A['P']), 'near', len(Ta), 'far', len(Tb))
# ---- the order of the corners: skin first; then packed
lo, hi = A['P'].min(0), A['P'].max(0); q = float((hi - lo).max() / 65535); b64 = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode(); u8 = lambda a: np.clip(np.round(a * 255), 0, 255).astype(np.uint8); i8 = lambda a: np.clip(np.round(a * 127), -127, 127).astype(np.int8)
W = np.round(A['W'] * 255).astype(int); W[:, 0] += 255 - W.sum(1); D = A['D'] / (np.linalg.norm(A['D'], axis=1, keepdims=True) + 1e-6)
out = dict(n=len(A['P']), o=[round(float(v), 5) for v in lo], q=q, bones=[[b[0], names.index(b[1]) if b[1] else -1, *[round(float(v), 4) for v in b[2]]] for b in B], p=b64(np.round((A['P'] - lo) / q).astype(np.uint16)), nn=b64(i8(A['N'])), c=b64(np.concatenate([u8(np.sqrt(np.clip(A['C'], 0, 1))), u8(A['H'])[:, None]], 1)), k=b64(np.concatenate([A['K'].astype(np.uint8)[:, None], u8(A['U'])], 1)), d=b64(i8(D)), j=b64(A['J'].astype(np.uint8)), w=b64(W.astype(np.uint8)), a=b64(Ta.astype(np.uint16)), b=b64(Tb.astype(np.uint16)), h=b64(np.concatenate(lists['h']).astype(np.uint16)))
json.dump(out, open(OUT + '/gx_donkey.json', 'w'), separators=(',', ':')); say('written', os.path.getsize(OUT + '/gx_donkey.json') // 1024, 'KB')
np.savez(OUT + '/mesh.npz', **A, Ta=Ta, Tb=Tb)
G = np.where(A['K'] == 2, .95, A['U'][:, 0] * (A['K'] == 1)); mm = dict(P=A['P'], N=A['N'], T=np.concatenate([Ta] + lists['h']), C=A['C'], G=G); w = (560, 480)
V6 = [((3.3, .95, .1), (0, .78, .1), 27), ((.6, 1.15, 3.6), (0, .8, .1), 25), ((2.5, 1.5, 2.6), (0, .82, .15), 25), ((-2.3, 1.4, -2.6), (0, .78, 0), 25), ((1.15, 1.40, 1.30), (0, 1.24, .82), 28), ((.22, 1.45, 2.1), (0, 1.25, .85), 24)]
sheet([draw(mm, v, w) for v in V6], OUT + '/near.jpg'); sheet([draw(dict(mm, T=Tb), v, w, wire=1) for v in V6[:3]], OUT + '/far.jpg'); say('done')
