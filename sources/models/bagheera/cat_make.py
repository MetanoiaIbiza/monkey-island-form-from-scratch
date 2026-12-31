"""Makes gx_bagheera.json: one set of points with bones, hair direction and shade, two lists of triangles (near, far). python cat_make.py <out> [grid step .0014] [near 5850] [far 1400]"""
from cat_shape import *
from scipy.sparse import csr_matrix
t0 = time.time(); say = lambda *a: print(f'{time.time() - t0:6.1f}', *a, flush=True)
OUT = sys.argv[1]; h = float(sys.argv[2]) if len(sys.argv) > 2 else .0014; NEAR = sys.argv[3] if len(sys.argv) > 3 else '5850'; FAR = sys.argv[4] if len(sys.argv) > 4 else '1400'
key = hashlib.md5(open(HERE.replace('creatures', 'bagheera') + '/cat_shape.py', 'rb').read() + str(h).encode()).hexdigest()[:12]; cf = f'{WORK}/cat_{key}.npz'
if os.path.exists(cf): z = np.load(cf); f = Field((0, 0, 0), (h, h, h), h); f.lo, f.f = z['lo'], z['f']; f.ax = [(f.lo[i] + h * np.arange(f.f.shape[i])).astype(F) for i in range(3)]
else: f = build(h); [os.remove(f'{WORK}/{q}') for q in os.listdir(WORK) if q.startswith('cat_') and q.endswith('.npz')]; np.savez(cf, lo=f.lo, f=f.f)
P, N, T = f.mesh(); N = f.grad(P, h * 1.4); say('fine model', len(T))
x, y, z = P.T; ax = np.abs(x); L = hl(P); lx, ly, lz = L.T; la = np.abs(lx)
# ---------------------------------------------------------------- what a point is
def earat(P):
    """0..1 along the ear and how far across, for the nearer ear; how much the point looks into the hollow side"""
    s = np.sign(L[:, 0]); a, n, u = earframe(1); Q = np.stack([la, ly, lz], 1) - np.array(EARO); v = Q @ a / EARL; q = Q @ (u * np.sign(u[0])) / EARW; nn = (N @ HD[1]) * np.stack([s, 0 * s + 1, 0 * s + 1], 1); return v, q, nn @ n
ev, eq, en = earat(P); isear = sstep(.06, .30, ev) * (np.abs(eq) < 1.5)
head = sstep(-.034, -.014, lz + .45 * np.minimum(ly + .004, 0)) * (z > .14)
leg = sstep(.150, .125, y) * (z < .15)
def taild(P):
    """how far a point is from the middle line of the tail"""
    T_ = np.array(TAIL); a = T_[:-1]; e = T_[1:] - a; k = np.clip(((P[:, None] - a) * e).sum(2) / (e ** 2).sum(1), 0, 1); return np.linalg.norm(P[:, None] - a - k[..., None] * e, axis=2).min(1)
# hair direction
def norm(v): return v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9)
def mix(a, b, k): return a * (1 - k[:, None]) + b * k[:, None]
D = np.tile(np.array((0, -.30, -1.)), (len(P), 1)); D[:, 1] -= .55 * sstep(.24, .18, y)
front = sstep(.085, .125, z) * sstep(.225, .19, y); D = mix(D, np.array((0, -1., -.25)), front)                       # chest
hau = sstep(-.02, -.12, z) * sstep(.23, .17, y) * (z > -.19); D = mix(D, np.array((0, -.85, -.65)), hau)                  # haunch
D = mix(D, np.array((0, -1., -.10)), leg); foot = sstep(.030, .018, y); D = mix(D, np.array((0, -.25, 1.)), foot)            # legs, paws: towards the toes
tl = sstep(-.172, -.190, z) * (taild(P) < .021); tp = np.array(TAIL); ti = np.clip(np.searchsorted(-tp[:, 2], -z) - 1, 0, 6); D = mix(D, norm(tp[ti + 1] - tp[ti]), tl)
hd = -HD[1][:, 2] * .95 + HD[1][:, 1] * .22; side = np.sign(x)[:, None] * HD[1][:, 0] * (.75 * sstep(.030, .0, lz))[:, None] * sstep(.010, .024, la)[:, None]; hh = hd + side - HD[1][:, 1] * (.7 * sstep(-.004, -.016, ly))[:, None]; D = mix(D, hh, head)
ea, _, eu = earframe(1); eu = eu * np.sign(eu[0]); up = np.stack([np.sign(x) * ea[0], 0 * x + ea[1], 0 * x + ea[2]], 1) @ HD[1].T; D = mix(D, up, isear)
A = csr_matrix((np.ones(len(T) * 6), (np.concatenate([T[:, 0], T[:, 1], T[:, 2], T[:, 1], T[:, 2], T[:, 0]]), np.concatenate([T[:, 1], T[:, 2], T[:, 0], T[:, 0], T[:, 1], T[:, 2]]))), shape=(len(P),) * 2); A.data[:] = 1; deg = np.maximum(np.asarray(A.sum(1)).ravel(), 1)      # who is whose neighbour
for _ in range(160): k = (.6 * (1 - head) * (1 - tl) * (1 - foot))[:, None]; D = D * (1 - k) + (A @ D / deg[:, None]) * k      # the coat turns softly from the flank to the thigh, or a hard line stands there in the sun
D = norm(D - N * (D * N).sum(1, keepdims=True))
# shade: how open the sky and the ground are from here
ao = np.ones(len(P))
for d in (.004, .010, .022, .045): ao *= np.clip(.35 + .65 * f.at(P + N * d) / d, 0, 1) ** .55
ao = np.clip(ao, 0, 1)
# bare skin: leather of the nose, pads under the paws, rims of the lids, inside of the ears (a little)
nose = sstep(.0505, .0530, lz) * sstep(-.0072, -.0052, ly) * sstep(.0068, .0054, la + .25 * np.maximum(-ly - .002, 0)); pads = sstep(.0075, .0035, y) * sstep(-.35, -.7, N[:, 1])
gz = np.array(GAZE) / np.linalg.norm(GAZE); e = np.linalg.norm(np.stack([la, ly, lz], 1) - np.array(EYE), axis=1); rim = sstep(ER * 1.16, ER * 1.02, e) * (lz > .012)
bare = np.maximum.reduce([nose * head, pads * (y < .03), rim]); inside = isear * sstep(.05, .5, en) * sstep(1.05, .75, np.abs(eq)); lips = head * sstep(.0022, .0006, np.abs(ly - lipz(lz + la * .55))) * (lz > .020) * (la < .019)
# length of the hair 0..1 (1 = 6 mm)
hair = .62 + .30 * sstep(.20, .15, y) * (1 - leg) + .22 * front - .30 * leg + .18 * hau * (1 - leg); hair = mix(hair[:, None], .80 * np.ones((len(P), 1)), tl)[:, 0]; hair = hair * (1 - head) + head * np.interp(lz, [-.03, .0, .03, .05], [.62, .48, .26, .08]); hair = hair * (1 - .55 * isear) * (1 - foot * .6)
hair = np.clip(hair * (1 - np.maximum(bare, inside * .8)) * (1 - .5 * lips), 0, 1); hair *= sstep(ER * 1.05, ER * 1.5, np.where(lz > .01, e, 1))
C = np.stack([ao, np.maximum(bare, lips * .6), inside, hair], 1)
# ---------------------------------------------------------------- bones
B = [('root', None, (0, 0, 0))]
for i, (n, p) in enumerate(SPINE): B.append((n, B[-1][0], p))
B += [('neck1', 'chest', NECK1), ('neck2', 'neck1', NECK2), ('head', 'neck2', SKULL), ('jaw', 'head', hw((0, -.0100, .0060)))]
for s, k in ((1, 'L'), (-1, 'R')):
    M = lambda p: mirx(p, s); B += [('ear' + k, 'head', hw(M(EARO))), ('scap' + k, 'chest', M(SCAP)), ('hum' + k, 'scap' + k, M(SHO)), ('fore' + k, 'hum' + k, M(ELB)), ('wrist' + k, 'fore' + k, M(WRI)), ('paw' + k, 'wrist' + k, M(FBALL)), ('thigh' + k, 'hips', M(HIP)), ('shin' + k, 'thigh' + k, M(KNEE)), ('hock' + k, 'shin' + k, M(HOCK)), ('toe' + k, 'hock' + k, M(HBALL))]
for i in range(7): B.append((f'tail{i + 1}', 'hips' if i == 0 else f'tail{i}', TAIL[i]))
# half bones: one at every joint that bends far. It turns half as much as the bone below the joint and keeps the skin there round
HALF = {'groin': ('hips', 'thigh'), 'knee': ('thigh', 'shin'), 'heel': ('shin', 'hock'), 'pit': ('scap', 'hum'), 'elbow': ('hum', 'fore'), 'cuff': ('fore', 'wrist')}
for k in 'LR':
    for h_, (a, b) in HALF.items(): a = a if a == 'hips' else a + k; B.append((h_ + k, a, next(q[2] for q in B if q[0] == b + k)))
names = [b[0] for b in B]; ix = names.index
S = {'hips': ((0, .226, -.165), (0, .228, -.095), .038), 'spine1': ((0, .216, -.090), (0, .216, -.055), .041), 'spine2': ((0, .212, -.050), (0, .212, -.012), .044), 'spine3': ((0, .208, -.006), (0, .206, .036), .047), 'chest': ((0, .205, .044), (0, .210, .112), .046), 'neck1': ((0, .232, .118), (0, .246, .140), .033), 'neck2': ((0, .257, .150), (0, .276, .172), .028), 'head': (hw((0, 0, -.012)), hw((0, -.004, .040)), .027)}
for i in range(7): S[f'tail{i + 1}'] = (TAIL[i], TAIL[i + 1], TAILR[i] * 1.1)
for s, k in ((1, 'L'), (-1, 'R')):
    M = lambda p: mirx(p, s); S |= {'scap' + k: (M((.0190, .2580, .0900)), M((.0300, .2120, .1240)), .0195), 'hum' + k: (M((.0325, .1960, .1230)), M((.0345, .1500, .0780)), .0205), 'fore' + k: (M((.0345, .1360, .0720)), M((.0295, .0530, .0850)), .0135), 'wrist' + k: (M((.0290, .0420, .0870)), M((.0285, .0190, .0955)), .0100), 'paw' + k: (M((.0285, .0100, .1030)), M((.0285, .0080, .1200)), .0110),
        'thigh' + k: (M((.0300, .2130, -.1200)), M((.0420, .1500, -.0800)), .0270), 'shin' + k: (M((.0430, .1310, -.0790)), M((.0355, .0860, -.1520)), .0135), 'hock' + k: (M((.0345, .0740, -.1610)), M((.0340, .0200, -.1370)), .0095), 'toe' + k: (M((.0340, .0100, -.1290)), M((.0340, .0080, -.1100)), .0110)}
def skin(P):
    x, y, z = P.T; n, W = weights(P, S, 5); c = {a: i for i, a in enumerate(n)}
    for s, k in ((1, 'L'), (-1, 'R')):
        for q in ('scap', 'hum', 'fore', 'wrist', 'paw', 'thigh', 'shin', 'hock', 'toe'): W[:, c[q + k]] *= sstep(-.004, .010, x * s)
        for q in ('scap', 'hum'): W[:, c[q + k]] *= sstep(.020, .045, z)
        for q in ('thigh', 'shin'): W[:, c[q + k]] *= sstep(-.020, -.045, z)
        W[:, c['hum' + k]] *= sstep(.135, .150, np.where(ax < .018, y, 1))                        # the breast bone stays with the chest
    trunk = [c[q] for q in ('hips', 'spine1', 'spine2', 'spine3', 'chest', 'neck1', 'neck2')]; low = sstep(.135, .118, y); W[:, trunk] *= (1 - low)[:, None]
    t = sstep(-.150, -.176, z) * sstep(.026, .016, taild(P))      # only the tail itself: the buttock below its root stays where it is when the tail goes up
    for i in range(7): W[:, c[f'tail{i + 1}']] *= t
    for q in ('neck1', 'neck2', 'chest', 'spine3', 'spine2'): W[:, c[q]] *= (1 - sstep(.5, .95, head))
    for s, k in ((1, 'L'), (-1, 'R')):
        for q in ('scap', 'hum'): W[:, c[q + k]] *= (1 - sstep(.2, .6, head)) * (1 - sstep(.130, .160, z) * sstep(.215, .235, y))
    for k in 'LR': t = W[:, c['scap' + k]] * (.30 + .45 * sstep(.232, .262, y)); W[:, c['scap' + k]] -= t; W[:, c['chest']] += t      # the skin slides over the blade: it follows only in part
    n = n + ['jaw', 'earL', 'earR']; W = np.concatenate([W, np.zeros((len(P), 3))], 1); W /= W.sum(1, keepdims=True); i = c['head']
    jw = head * sstep(.0012, -.0012, ly - lipz(lz + la * .55)) * sstep(.004, .024, lz) * sstep(.024, .018, la); W[:, -3] = W[:, i] * jw; W[:, i] *= 1 - jw
    for q, s in ((-2, 1), (-1, -1)): k = sstep(-.02, .22, ev) * (np.abs(eq) < 1.6) * (x * s > 0) * (lz < .02); W[:, q] = W[:, i] * k; W[:, i] *= 1 - k
    return n, W
def rope(P, W, nm):
    """the tail bends like a rope: along it the weights change evenly from the middle of one bone to the middle of the next"""
    T_ = np.array(TAIL); a = T_[:-1]; e = T_[1:] - a; L = (e ** 2).sum(1); k = np.clip(((P[:, None] - a) * e).sum(2) / L, 0, 1); d = np.linalg.norm(P[:, None] - a - k[..., None] * e, axis=2); i = d.argmin(1); u = i + k[np.arange(len(P)), i]; on = sstep(-.168, -.194, P[:, 2]) * sstep(.0235, .0165, d.min(1))
    R = np.zeros_like(W); n = np.arange(len(P)); q = np.clip(u - .5, 0, 6); j = np.minimum(q.astype(int), 5); f_ = q - j; ti = np.array([nm.index(f'tail{m + 1}') for m in range(7)]); R[n, ti[j]] = 1 - f_; R[n, ti[j + 1]] += f_; return W * (1 - on)[:, None] + R * on[:, None]
nm, W = skin(P); nm = list(nm)
soft = (1 - .85 * head)[:, None]
for _ in range(14): W = W * (1 - .6 * soft) + (A @ W / deg[:, None]) * .6 * soft      # soft joints without folds
W = rope(P, W, nm)
for k in 'LR':
    for h_, (a, b) in HALF.items(): i, j = nm.index(a if a == 'hips' else a + k), nm.index(b + k); q = np.minimum(W[:, i], W[:, j]); W[:, i] -= q; W[:, j] -= q; W = np.concatenate([W, 2 * q[:, None]], 1); nm.append(h_ + k)
J, w = top4(W, [ix(a) for a in nm]); say('bones')
# ---------------------------------------------------------------- three bent poses: the small models are measured in all of them, so triangles stay where the animal bends
def bend(P, J, w, rot):
    """rot: bone -> turn about x, y, z in degrees. The same thing the game does with the bones"""
    M = {}
    for n, p, h_ in B:
        a = np.radians(rot.get(n, (0, 0, 0))); c, s_ = np.cos(a), np.sin(a); R = np.array([[1, 0, 0], [0, c[0], -s_[0]], [0, s_[0], c[0]]]) @ np.array([[c[1], 0, s_[1]], [0, 1, 0], [-s_[1], 0, c[1]]]) @ np.array([[c[2], -s_[2], 0], [s_[2], c[2], 0], [0, 0, 1]])
        if p: Rp, tp_ = M[p]; hp = np.array(next(b[2] for b in B if b[0] == p), float); t = Rp @ (np.array(h_, float) - hp) + tp_; R = Rp @ R
        else: t = np.array(h_, float)
        M[n] = (R, t)
    Rs = np.stack([M[b[0]][0] for b in B]); ts = np.stack([M[b[0]][1] for b in B]); hs = np.stack([np.array(b[2], float) for b in B]); return sum(w[:, k, None] * (np.einsum('nij,nj->ni', Rs[J[:, k]], P - hs[J[:, k]]) + ts[J[:, k]]) for k in range(4))
both = lambda d: {k + s: v for k, v in d.items() for s in 'LR'}
halves = lambda d: d | {h_ + k: tuple(v / 2 for v in d[b + k]) for h_, (a, b) in HALF.items() for k in 'LR' if b + k in d}
POSES = [dict(both(dict(thigh=(-45, 0, 0), shin=(70, 0, 0), hock=(-55, 0, 0), toe=(25, 0, 0), scap=(18, 0, 0), hum=(40, 0, 0), fore=(-75, 0, 0), wrist=(35, 0, 0), paw=(-15, 0, 0))), **{f'spine{i}': (12, 0, 0) for i in (1, 2, 3)}, chest=(10, 0, 0), neck1=(-20, 0, 0), neck2=(-20, 0, 0), head=(20, 0, 0), **{f'tail{i}': (0, 24, 0) for i in range(1, 8)}),
    dict(both(dict(thigh=(40, 0, 0), shin=(-35, 0, 0), hock=(35, 0, 0), toe=(-30, 0, 0), scap=(-20, 0, 0), hum=(-45, 0, 0), fore=(25, 0, 0), wrist=(-20, 0, 0), paw=(30, 0, 0))), **{f'spine{i}': (-9, 0, 0) for i in (1, 2, 3)}, neck1=(25, 0, 0), neck2=(25, 0, 0), head=(-25, 0, 0), jaw=(20, 0, 0), tail1=(70, 0, 0), **{f'tail{i}': (12, 0, 0) for i in range(2, 8)}),
    dict(thighL=(-40, 0, 0), shinL=(40, 0, 0), humR=(35, 0, 0), foreR=(-90, 0, 0), wristR=(70, 0, 0), pawR=(25, 0, 0), **{f'spine{i}': (0, 14, 0) for i in (1, 2, 3)}, neck1=(0, 30, 0), neck2=(0, 30, 0), head=(0, 30, 0), **{f'tail{i}': (-14, -14, 0) for i in range(1, 8)})]
# ---------------------------------------------------------------- small models: the head counts more, paws a little. Behind the eyes nothing is needed
hole = (np.linalg.norm(np.stack([la, ly, lz], 1) - np.array(EYE) - gz * .0062, axis=1) < ER * .86) & (N @ HD[1] @ gz * 0 + 1 > 0); T = T[~hole[T].all(1)]
Q = P + (head * .60)[:, None] * (P - HD[0]); Q = Q + (sstep(.10, .03, y) * .08)[:, None] * np.stack([x - np.sign(x) * .031, 0 * y, z - np.where(z > 0, .095, -.14)], 1)
def coil(P, Q, turn=.032):
    """the tail is measured rolled up and thicker, so rings of points stay all along it and it can bend round in both models"""
    T_ = np.array(TAIL); a = T_[:-1]; e = T_[1:] - a; L = np.sqrt((e ** 2).sum(1)); k = np.clip(((P[:, None] - a) * e).sum(2) / L ** 2, 0, 1); c = a + k[..., None] * e; i = np.linalg.norm(P[:, None] - c, axis=2).argmin(1); n = np.arange(len(P)); s = np.concatenate([[0], np.cumsum(L)])[i] + k[n, i] * L[i]; off = P - c[n, i]; t = e[i] / L[i, None]
    up = np.stack([0 * t[:, 0], -t[:, 2], t[:, 1]], 1); h = (off * up).sum(1); g = (P - a[-1] - e[-1])[:, None] @ t[..., None]; f = s / turn + np.where(s >= L.sum() - 1e-6, np.clip(g[:, 0, 0], 0, .01) / turn, 0); el = np.arctan2(e[0][1], -e[0][2]); w = 1.1; q = np.stack([off[:, 0] * w + s * .10, turn * (1 - np.cos(f)) + h * w * np.cos(f), -turn * np.sin(f) + h * w * np.sin(f)], 1); ce, se = np.cos(el), np.sin(el)
    q = np.stack([q[:, 0], q[:, 1] * ce - q[:, 2] * se, q[:, 1] * se + q[:, 2] * ce], 1) + T_[0]; on = (sstep(-.176, -.200, P[:, 2]) * (np.abs(P[:, 0]) < .022) * (P[:, 1] > .17))[:, None]; return Q * (1 - on) + q * on
Q = coil(P, Q); body = (1 - head) * (1 - sstep(-.172, -.190, z) * (taild(P) < .021)) * sstep(.035, .075, y)      # the outline of back, shoulder, elbow and hock must look round: there the direction of the surface counts more
for n, a, t in (('P', Q, np.float32), ('T', T, np.uint32), ('A', np.concatenate([N * (.55 + 1.6 * body)[:, None], C, norm(D) * .5] + [bend(P, J, w, halves(q)) for q in POSES], 1), np.float32)): np.ascontiguousarray(a, t).tofile(f'{WORK}/{n}.bin')
print(subprocess.run(['node', os.path.dirname(os.path.abspath(__file__)) + '/lod.mjs', WORK, NEAR, FAR], capture_output=True, text=True, check=True).stdout.strip())
near, far = (np.fromfile(f'{WORK}/{n}.bin', np.uint32) for n in ('S0', 'S1')); used = np.fromfile(f'{WORK}/order.bin', np.uint32); new = np.full(len(P), -1); new[used] = np.arange(len(used)); near, far = new[near], new[far]
P, N, C, D, J, w = P[used], N[used], C[used], D[used], J[used], w[used]; lo = P.min(0); step = (P.max(0) - lo).max() / 65535; b64 = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
w8 = np.floor(w * 255 + .5).astype(int); w8[np.arange(len(w8)), w8.argmax(1)] += 255 - w8.sum(1)
o = dict(n=len(P), q=float(step), o=[round(float(v), 6) for v in lo], p=b64(np.round((P - lo) / step).astype(np.uint16)), nn=b64(np.round(N * 127).astype(np.int8)), d=b64(np.round(D * 127).astype(np.int8)), c=b64(np.round(np.clip(C, 0, 1) * 255).astype(np.uint8)), j=b64(J.astype(np.uint8)), w=b64(w8.astype(np.uint8)), a=b64(near.astype(np.uint16)), b=b64(far.astype(np.uint16)),
    bones=[[b[0], names.index(b[1]) if b[1] else -1, *[round(float(v), 5) for v in b[2]]] for b in B], tip=[round(float(v), 5) for v in TAIL[7]],
    eye=[*[round(float(v), 5) for v in hw(EYE)], round(ER * HS, 5), *[round(float(v), 4) for v in HD[1] @ gz]], head=[*[round(float(v), 5) for v in HD[0]], HS, *[round(float(v), 5) for v in HD[1][:, 2]]])
json.dump(o, open(OUT, 'w'), separators=(',', ':')); say(len(P), 'points', len(near) // 3, 'near', len(far) // 3, 'far', os.path.getsize(OUT) // 1024, 'KB')
m = dict(P=P, N=N, T=near.reshape(-1, 3), C=np.full((len(P), 3), .32) * C[:, :1]); sheet([draw(m, v, (640, 460)) for v in VIEWS], WORK + '/low.jpg', 3); PQ = [bend(P, J, w, halves(q)) for q in POSES]; PQ = [q - np.array((0, q[:, 1].min(), 0)) for q in PQ]; sheet([draw(dict(m, P=q, N=normals(q, m['T'])), v, (640, 460)) for v in (VIEWS[0], VIEWS[1]) for q in PQ], WORK + '/bent.jpg', 3); m['T'] = far.reshape(-1, 3); sheet([draw(m, v, (640, 460), wire=1) for v in VIEWS[:2] + VIEWS[-1:]] + [draw(dict(m, T=near.reshape(-1, 3)), v, (640, 460), wire=1) for v in VIEWS[:2] + VIEWS[-1:]], WORK + '/wire.jpg', 3)
