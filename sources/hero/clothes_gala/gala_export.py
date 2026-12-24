# Collects all garment parts, puts them into the bind pose and writes clothes.blend, mats.json, hide.json
from gala_weights import *
from gala_jacket_tex import assemble_low, TRI, MIR
def bind_part(V, F, UV, N, W):
    """quads in the design pose -> triangles in the bind pose"""
    W = limit4(W); Q, Ri = to_bind(V, None, W); tr = np.array(TRI); T_ = np.concatenate([F[:, t] for t in tr]); U = np.concatenate([UV[:, t] for t in tr]); Nc = np.concatenate([N[:, t] for t in tr]); Nb = nrm(np.einsum('mcij,mcj->mci', Ri[T_], Nc)); ok = (T_[:, 0] != T_[:, 1]) & (T_[:, 1] != T_[:, 2]) & (T_[:, 0] != T_[:, 2]); a = np.linalg.norm(np.cross(V[T_[:, 1]] - V[T_[:, 0]], V[T_[:, 2]] - V[T_[:, 0]]), axis=1); ok &= a > 1e-10; return dict(V=Q, T=T_[ok], UV=U[ok], N=Nb[ok], W=W)
PATCH = float(os.environ.get('PATCH', .011))
def under_edge(V, F, W, idx, prev, nxt, inn, e0, t):
    """Offsets of an inner layer at the border of the skirt (design pose), so that it stays under the cloth in all standing frames: idx = border vertices of the shell, prev / nxt = neighbours
    along the border, inn = neighbour further inside, e0 = wanted offset, t = depth. In every frame at least 45 % of t below the surface and .4 mm behind the edge"""
    W = limit4(W); Q = to_bind(V, None, W)[0]; B = np.linalg.inv(lbs(Q, W, M)[1][idx, :3, :3]); G_, H = [], []
    for c, f, w in STAND + [('throw', 0, 1.), ('throw', 33, 1.)]:
        X, A = lbs(Q, W, CLIPS[c][f])[:2]; R = A[idx, :3, :3] @ B; n = vnormals(X, F)[idx]; g = nrm(X[nxt] - X[prev]); b = nrm(np.cross(g, n)); b *= -np.sign((b * (X[inn] - X[idx])).sum(1, keepdims=True)); G_ += [np.einsum('nji,nj->ni', R, -n), np.einsum('nji,nj->ni', R, -b)]; H += [t * .45, np.minimum(.0004, t * .3)]
    G_, H = np.array(G_), np.array(H); e = e0.copy(); before = (np.einsum('kni,ni->kn', G_, e) - H).min(0)
    for _ in range(300): r = np.maximum(H - np.einsum('kni,ni->kn', G_, e), 0); e = e + np.einsum('kni,kn->ni', G_, r) / len(H) * 2 + (e0 - e) * .004; L_ = np.linalg.norm(e, axis=1); e *= np.minimum(1, (t * 1.6 + .0002) / np.maximum(L_, 1e-9))[:, None]
    after = (np.einsum('kni,ni->kn', G_, e) - H).min(0); print('facets: border of an inner layer, worst margin per vertex before %.1f, after %.1f mm (%d of %d below 0)' % (before.min() * 1e3, after.min() * 1e3, (after < -1e-4).sum(), len(after))); return e
STAND = [('idle', 0, 3.), ('idle', 45, 3.), ('walk', 5, 1.), ('walk', 14, 1.), ('walk', 22, 1.), ('walk', 31, 1.), ('run', 5, .6), ('run', 11, .6), ('run', 17, .6), ('run', 23, .6)]
def inward(V, F, W):
    """unit vectors (design pose) that point to the inner side of the cloth in the standing clips, mean over the frames in STAND"""
    W = limit4(W); Q = to_bind(V, None, W)[0]; B = np.linalg.inv(lbs(Q, W, M)[1][:, :3, :3]); d = np.zeros_like(V); a = []
    for c, f, w in STAND: X, A = lbs(Q, W, CLIPS[c][f])[:2]; R = A[:, :3, :3] @ B; e = nrm(np.einsum('nji,nj->ni', R, -vnormals(X, F))); d += e * w; a.append(e)
    d = nrm(d); g = np.degrees(np.arccos(np.clip((d * -vnormals(V, F)).sum(1), -1, 1))); k = V[:, 2] < 1.12; print('facets: inner direction when standing differs from the design normal by up to %.0f degrees (skirt, mean %.0f)' % (g[k].max(), g[k].mean())); return d
def jacket_part():
    d = np.load(T + '/jacket.npz'); V, F, UV, N, lab = assemble_low(); nT, mF = int(d['nT']), int(d['mF']); n0 = len(d['V']); Fs = F[:len(d['F'])]; Ws, OFF = jacket_weights(V[:n0], Fs, d['L'], d['SL'], nT, mF); tr = Transfer(Fs, Ws, V[:n0]); W = np.zeros((len(V), len(bones))); W[:n0] = Ws; tsel = {k: Transfer(Fs[np.isin(lab[:len(Fs)], v)], Ws, V[:n0]) for k, v in dict(torso=['torso'], sleeve_l=['sleeve_l'], sleeve_r=['sleeve_r']).items()}; o = n0
    rest = F[len(Fs):]; rl = lab[len(Fs):]
    # connected blocks of the added pieces
    par = np.arange(len(V))
    def root(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for f in rest: r = root(f[0]); [par.__setitem__(root(k), r) for k in f[1:]]
    rt = np.array([root(i) for i in range(len(V))]); rt[:n0] = -1
    for g in np.unique(rt[n0:]):
        i = np.where(rt == g)[0]; fl = rl[np.isin(rest, i).any(1)]; k = fl[0] if len(fl) else 'torso'; t = tsel.get(k, tsel['torso']); small = np.ptp(V[i], 0).max() < .022
        if k == 'collar' or k == 'lapel':   # sits on the shell; the high back of the collar follows neck and spine like the shell edge below it
            W[i] = t(V[i])
        else: W[i] = np.repeat(t(V[i].mean(0)[None]), len(i), 0) if small else t(V[i])
    # lining and edge: exactly the weights of the shell vertex above them; the small outward offsets of the skirt apply to all layers
    from mathutils.kdtree import KDTree
    kd = KDTree(n0); [kd.insert(Vector(V[i]), i) for i in range(n0)]; kd.balance(); V = V.copy(); near = np.unique(F[np.isin(lab, ['lining', 'edge'])]); near = near[near >= n0]
    # partner of every vertex of lining and edge wall on the shell, by its place in the grid (the nearest point is ambiguous at the corners)
    q = d['L']; rl = np.full(n0, -1); rl[Fs[:nT].ravel()] = Fs[mF:mF + nT][:, ::-1].ravel(); ml = rl[q]; assert ml.min() >= 0; mp = np.arange(len(V)); il, ie = [np.unique(F[lab == x]) for x in ('lining', 'edge')]; il, ie = il[il >= n0], ie[ie >= n0]; nr = len(il) // 2 // q.shape[1] - 1
    mp[il] = np.concatenate([x[:nr + 1].ravel() for x in (q, ml)]); mp[ie] = np.concatenate([np.repeat(np.concatenate([x[nr:0:-1, 0], x[0]]), 2) for x in (q, ml)]); print('facets: lining and edge to shell at most %.1f mm' % (np.linalg.norm(V[near] - V[mp[near]], axis=1).max() * 1e3))
    for i in near: W[i] = Ws[mp[i]]
    U = V.copy(); 
    for i in range(n0, len(V)):
        if U[i, 2] < 1.12 and lab[np.isin(F, [i]).any(1)][0] in ('lining', 'edge', 'lapel', 'button'): V[i] += OFF[mp[i] if mp[i] != i else kd.find(Vector(U[i]))[1]]
    V[:n0] += OFF
    # Rounded front corner of the hem: when the pelvis tilts it moves up to 2 cm further than the vertex above it. A little more distance keeps the facets there from folding over,
    # and all layers run together towards the corner, so that lining or second side cannot come out beside the shell
    thin = np.ones(n0)
    for g in (d['L'], ml):
        a_ = nrm(-nrm(V[g[0, 1]] - V[g[0, 0]]) - nrm(V[g[1, 0]] - V[g[0, 0]])); mv = {int(g[0, 0]): a_ * .003, int(g[1, 1]): a_ * -.004}
        for i, m_ in mv.items(): V[near[mp[near] == i]] += m_; V[i] += m_
        for (r_, c_), t_ in {(0, 0): .12, (0, 1): .12, (0, 2): .12, (0, 3): .14, (0, 4): .18, (0, 5): .3, (0, 6): .5, (0, 7): .75, (1, 0): .4, (1, 1): .75, (2, 0): .8}.items(): thin[g[r_, c_]] = t_
    # Inward direction of the shell in the standing clips, written back into the design pose. The shell shears where the weights change from pelvis to thigh: an offset along the
    # normal of the design pose would slide sideways there and the inner layers would show beside the hem
    IN, NS = inward(V[:n0], Fs, Ws), vnormals(V[:n0], Fs); lo = (V[:n0, 2] < 1.12)[:, None]; IN = np.where(lo, IN, -NS)
    for i in near:
        j = mp[i]; e = V[i] - V[j]; h = -(e @ NS[j]); V[i] = V[j] + (e + NS[j] * h) + IN[j] * h * thin[j]
    BRD = []      # border of each half: front edge from row 8 down, hem to the side; with neighbours
    for g in (d['L'], ml): c_ = np.concatenate([g[nr:0:-1, 0], g[0, :12]]); i_ = np.concatenate([g[nr:0:-1, 1], [g[1, 1]], g[1, 1:12]]); BRD.append((c_[1:-1], c_[:-2], c_[2:], i_[1:-1]))
    BRD = [np.concatenate(x) for x in zip(*BRD)]; bi = {int(j): k_ for k_, j in enumerate(BRD[0])}; tb = .0032 * thin[BRD[0]]; EB = under_edge(V[:n0], Fs, Ws, *BRD, IN[BRD[0]] * tb[:, None], tb)
    for i in near:
        if int(mp[i]) in bi: V[i] = V[mp[i]] + EB[bi[int(mp[i])]]
    V[ie[::2]] = V[mp[ie[::2]]]      # outer side of the wall = border of the shell
    # All layers split their quads along the same diagonal as the shell. The rounded front corner of the hem is almost a straight line (169 degrees): split past the corner it
    # gives a needle that flips when the skirt moves and shows as a loose sliver, so there the split goes through the corner
    F, UV, N = F.copy(), UV.copy(), N.copy(); cnt = {}; dg = {}
    for q in Fs:
        for e in zip(q, np.roll(q, -1)): e = frozenset(map(int, e)); cnt[e] = cnt.get(e, 0) + 1
    for q in Fs:
        b_ = [cnt[frozenset((int(q[i]), int(q[(i + 1) % 4])))] == 1 for i in range(4)]; c = next((i for i in range(4) if b_[i] and b_[i - 1] and V[q[i], 2] < 1.12), 0); dg[frozenset(map(int, q))] = {int(q[c]), int(q[(c + 2) % 4])}
    for x in np.where(np.isin(lab, ['torso', 'lining']))[0]:
        k = frozenset(int(mp[i]) for i in F[x])
        if k in dg and {int(mp[F[x, 0]]), int(mp[F[x, 2]])} != dg[k]: F[x], UV[x], N[x] = np.roll(F[x], 1), np.roll(UV[x], 1, 0), np.roll(N[x], 1, 0)
    print('facets: lining without partner %d' % sum(frozenset(int(mp[i]) for i in F[x]) not in dg for x in np.where(lab == 'lining')[0]))
    # second side: a copy inside of the shell, turned around. Standing it is hidden; where the cloth turns inside out at the bent hip it lies outside and closes the fold
    k = turned(V, F, N, W, lab); u, inv = np.unique(F[k], return_inverse=True); inv = inv.reshape(-1, 4); nv = np.zeros((len(u), 3)); np.add.at(nv, inv.ravel(), N[k].reshape(-1, 3)); 
    # along the open edges (hem and front edge) it lies close to the lining, so that no loose facets are seen when one looks below the hem
    q = d['L']; e = np.concatenate([catmull(V[q[0]], np.linspace(0, q.shape[1] - 1, 200)), catmull(V[q[:10, 0]], np.linspace(0, 9, 90))]); e[:, 0] = abs(e[:, 0]); g = V[u].copy(); g[:, 0] = abs(g[:, 0]); de = np.linalg.norm(g[:, None] - e[None], axis=2).min(1); dp = .0042 + (PATCH - .0042) * smoothstep(.004, .036, de); assert u.max() < n0; dr = IN[u]; dp = np.where(thin[u] < 1, .0034 * thin[u] + .0007, dp); P2 = V[u] + dr * dp[:, None]; kb = np.array([int(j) in bi for j in u]); jb = np.array([bi[int(j)] for j in u[kb]]); eb = EB[jb]; lb = np.linalg.norm(eb, axis=1, keepdims=True); P2[kb] = V[u[kb]] + eb * (1 + .0007 / lb); R4 = [0, 3, 2, 1]; F2 = inv[:, R4] + len(V)
    V, W, F, UV, N = np.concatenate([V, P2]), np.concatenate([W, W[u]]), np.concatenate([F, F2]), np.concatenate([UV, UV[k][:, R4]]), np.concatenate([N, -N[k][:, R4]]); print('facets with a second side:', len(k))
    return underlay(bind_part(V, F, UV, N, W), UV[np.where(lab == 'torso')[0]]), dict(Ws=Ws, n0=n0, tw=tsel['torso'])
def underlay(jp, uvq, lift=.003, lim_low=.22, lim_walk=.12):
    """White cloth just above the front of the bent hip with the weights of the trousers: there the front panel folds away from the thigh and leaves a gap of a centimetre.
    It ends where the thigh is in the open (seen from many directions) in any clip. Standing it is hidden below the front panel."""
    from mathutils.bvhtree import BVHTree
    q = np.load(T + '/trousers.npz'); TV, TF, TW = q['V'].astype('f8'), q['F'], q['W'].astype('f8'); tn = vnormals3(TV, TF); box = (abs(TV[:, 0]) > .085) & (TV[:, 2] > .885) & (TV[:, 2] < .995) & (TV[:, 1] < -.055); c = np.where(box)[0]
    k = np.arange(200) + .5; fi, th = np.pi * (1 + 5 ** .5) * k, np.arccos(1 - 2 * k / 200); DIR = np.stack([np.cos(fi) * np.sin(th), np.sin(fi) * np.sin(th), np.cos(th)], 1); LOW = [('crouch', 15), ('crouch', 75), ('crouch_in', 12), ('crouch_in', 18), ('pet', 5), ('pet', 30), ('pet', 55), ('pet_in', 14), ('pet_in', 22)]; o = np.zeros(len(TV))
    for cl, i in LOW + [('idle', 20), ('walk', 5), ('walk', 14), ('walk', 22), ('walk', 31), ('run', 5), ('run', 11), ('run', 17), ('run', 23), ('throw', 6), ('throw', 12), ('throw', 20)]:
        Mf = CLIPS[cl][min(i, len(CLIPS[cl]) - 1)]; A, B = lbs(jp['V'], jp['W'], Mf)[0], lbs(TV, TW, Mf)[0]; nb = vnormals3(B, TF); X = np.concatenate([A, B]); F = np.concatenate([jp['T'], TF + len(A)]); bv = BVHTree.FromPolygons([tuple(v) for v in X], [tuple(int(j) for j in f) for f in F])
        for a in c: ds = DIR[DIR @ nb[a] > .1]; p = B[a] + nb[a] * .003; o[a] = max(o[a], sum(bv.ray_cast(Vector(p + d * 1e-4), Vector(d), .5)[0] is None for d in ds) / len(ds) / (lim_low if (cl, i) in LOW else lim_walk))
    # clip the facets at the border o = 1
    P, W, N, f, idx = [], [], [], [], {}
    def vert(a, b=None):
        t = 0. if b is None else np.clip((1 - o[a]) / (o[b] - o[a]), .05, .95); key = (a, -1) if b is None else (a, b)
        if key not in idx: idx[key] = len(P); b = a if b is None else b; P.append((a, b, t))
        return idx[key]
    for tri in TF[box[TF].all(1)]:
        s_ = [x for x in tri if o[x] < 1]
        if len(s_) == 3: f.append([vert(x) for x in tri])
        elif s_:
            poly = []
            for a, b in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
                if o[a] < 1: poly.append(vert(a))
                if (o[a] < 1) != (o[b] < 1): poly.append(vert(a, b) if o[a] < 1 else vert(b, a))
            f += [[poly[0], poly[m], poly[m + 1]] for m in range(1, len(poly) - 1)]
    f = np.array(f); a, b, t = [np.array(x) for x in zip(*P)]; t = t[:, None]; P = TV[a] * (1 - t) + TV[b] * t; W = limit4(TW[a] * (1 - t) + TW[b] * t); n = nrm(tn[a] * (1 - t) + tn[b] * t)
    # The offset has to stay outside in the bent poses as well, where the facets of the hip turn against the skinning matrix: small vector o with n_k . (A_k o) >= lift for all facets around and all poses
    G_, own = [], []
    for cl, i in [(None, 0)] + LOW + [('walk', 5), ('walk', 22), ('run', 5), ('run', 17)]:
        Mf = np.tile(np.eye(4), (len(bones), 1, 1)) if cl is None else CLIPS[cl][min(i, len(CLIPS[cl]) - 1)]; X, A = lbs(P, W, Mf)[:2]; g = nrm(np.cross(X[f[:, 1]] - X[f[:, 0]], X[f[:, 2]] - X[f[:, 0]]))
        for m in range(3): G_.append(np.einsum('nji,nj->ni', A[f[:, m], :3, :3], g)); own.append(f[:, m])
    G_, own = np.concatenate(G_), np.concatenate(own); off = n * lift; cnt = np.bincount(own, minlength=len(P))[:, None]
    for it in range(400):
        r = np.maximum(lift - (G_ * off[own]).sum(1), 0); st = np.zeros_like(off); np.add.at(st, own, G_ * (r / np.maximum((G_ ** 2).sum(1), .05))[:, None]); off = off + st / cnt * 3; L_ = np.linalg.norm(off, axis=1, keepdims=True); off = off * np.minimum(1, .007 / np.maximum(L_, 1e-9))
    r = lift - (G_ * off[own]).sum(1); print('underlay: facets %d, offset %.1f to %.1f mm, constraints below 1 mm: %d of %d' % (len(f), np.linalg.norm(off, axis=1).min() * 1e3, np.linalg.norm(off, axis=1).max() * 1e3, (r > lift - .001).sum(), len(r)))
    np.savez(T + '/underlay.npz', V=P + off, F=f, W=W, o=o); uv0 = uvq[len(uvq) // 2]; lo, hi = uv0.min(0), uv0.max(0); q2 = P[:, [0, 2]]; uv = lo + (.25 + .5 * (q2 - q2.min(0)) / np.ptp(q2, 0)) * (hi - lo); n0 = len(jp['V'])
    return dict(V=np.concatenate([jp['V'], P + off]), T=np.concatenate([jp['T'], f + n0]), UV=np.concatenate([jp['UV'], uv[f]]), N=np.concatenate([jp['N'], n[f]]), W=np.concatenate([jp['W'], W]))
def vnormals3(V, F): n = np.zeros_like(V); g = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); [np.add.at(n, F[:, k], g) for k in range(3)]; return nrm(n)
def turned(V, F, N, W, lab):
    """facets of the skirt that turn inside out in the low poses (fold at the hip) and their neighbours: they get a second, white side so that nobody can look through the fold"""
    T_ = np.where((lab == 'torso') & (V[F][:, :, 2] < 1.12).all(1))[0]; bad = np.zeros(len(T_), bool); Nm = nrm(N[T_].sum(1))
    for c, i in (('crouch', 0), ('crouch', 60), ('pet', 0), ('pet', 20), ('pet', 45), ('pet_in', 14), ('crouch_in', 14), ('throw', 10), ('throw', 20)):
        if c not in CLIPS or i >= len(CLIPS[c]): continue
        X, A = lbs(V, W, CLIPS[c][i])[:2]; q = X[F[T_]]; g = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1]); R = np.tensordot(W[F[T_]].mean(1), CLIPS[c][i][:, :3, :3], 1); bad |= (nrm(g) * nrm(np.einsum('nij,nj->ni', R, Nm))).sum(1) < .15
    m = np.zeros(len(V), bool); m[np.unique(F[T_[bad]])] = True; return T_[m[F[T_]].any(1)]
def shirt_part(jw=None):
    """torso from the body, collar partly from the neck, cuffs from the arm; buttons and the dark strip follow the cloth below them"""
    from gala_shirt import shirt_low
    V, F, UV, N, lab = shirt_low(); tt = Transfer(FT); W = np.zeros((len(V), len(bones))); own = {k: np.unique(F[lab == k]) for k in np.unique(lab)}; i = own['torso']; Wt = tt(V[i]); W[i] = Wt; W = np.where(W.sum(1, keepdims=True) > 0, W, np.eye(len(bones))[BI['spine_03']]); 
    # the shoulders of the shirt lie below the jacket: no arm influence above the arm pit needed, keep what the jacket shell has there
    W[i] = smooth_w(W, F[lab == 'torso'], 5, .5, np.interp(V[:, 2], [1.04, 1.12], [0, 1]))[i]
    # the part tucked into the trousers moves with the trousers, so that it stays inside when the hips bend
    q = np.load(T + '/trousers.npz'); k = i[V[i, 2] < 1.062]; t = smoothstep(1.062, 1.036, V[k, 2])[:, None]; W[k] = W[k] * (1 - t) + Transfer(q['F'], q['W'].astype('f8'), q['V'].astype('f8'))(V[k]) * t
    ts = Transfer(F[lab == 'torso'], W, V)
    tc = Transfer(bodyF[(WA[bodyF] < .3).all(1) & (D[bodyF][:, :, 2] > 1.40).all(1)])
    # the neck carries the collar along: more in front and at the sides (otherwise the neck comes through the collar when the head is raised in the crouch), less at the nape
    ang = np.degrees(np.arctan2(abs(V[:, 0]), -(V[:, 1] + .028)))
    # its back rides with the jacket (not with the shoulders below): otherwise the collar of the jacket comes through it when the arms reach forward
    nb = smoothstep(75, 115, ang)[:, None]; i = own['torso']; i = i[V[i, 2] > 1.50]; g = nb[i] * smoothstep(1.50, 1.54, V[i, 2])[:, None]; W[i] = W[i] * (1 - g) + (jw or ts)(V[i]) * g; base = lambda i: ts(V[i]) * (1 - nb[i]) + (jw or ts)(V[i]) * nb[i]
    for k in ('collar', 'band'): i = own[k]; a, b = base(i), tc(V[i]); fr = smoothstep(110, 70, ang[i]); w = (np.clip((V[i, 2] - 1.485) / (.10 - .04 * fr), 0, 1) * (.55 + .25 * fr))[:, None]; W[i] = a * (1 - w) + b * w
    # the dark strip closes the space between jacket collar and shirt collar in every pose: its outer edge moves with the lapel / jacket collar, its inner edge with the shirt or its collar
    i = own['screen']; g = i.reshape(2, -1, 3); W[i] = ts(V[i]); tcol = Transfer(F[lab == 'collar'], W, V); q = g[:, 15:, 2].ravel(); W[q] = tcol(V[q]); g = g.reshape(-1, 3);      # both sides, 15 rows lapel + 12 rows collar
    W[g[:, 0]] = (jw or ts)(V[g[:, 0]]); W[g[:, 1]] = (W[g[:, 0]] + W[g[:, 2]]) / 2
    i = own['floor'].reshape(2, -1, 2); a, b = i[..., 0].ravel(), i[..., 1].ravel(); W[a] = tcol(V[a]); W[b] = tc(V[b])      # ring inside of the collar: outer edge with the collar, inner edge with the neck
    for k in ('l', 'r'): i = own['cuff_' + k]; t = Transfer(bodyF[(BWN[:, ARM[k]].sum(1)[bodyF] > .02).all(1)]); w = t(V[i]); w[:, [j for j in range(len(bones)) if bones[j] not in ('lowerarm_' + k, 'hand_' + k)]] = 0; w = w / w.sum(1, keepdims=True); c = (V[i].min(0) + V[i].max(0)) / 2; h = w[:, BI['hand_' + k]]; h = np.minimum(h, .35); w[:] = 0; w[:, BI['hand_' + k]] = h; w[:, BI['lowerarm_' + k]] = 1 - h; W[i] = w
    fb = F[lab == 'button']
    for q in range(len(fb) // 11): j = np.unique(fb[q * 11:q * 11 + 11]); W[j] = ts(V[j].mean(0)[None])
    shirt_part.ts = ts; return bind_part(V, F, UV, N, W)
def metal_part(fn, **kw):
    from gala_metal import Mesh
    m = Mesh(); fn(m, **kw); V, F, UV, N, W = m.out(); return bind_part(V, F, UV, N, W)
def hide_ids():
    """vertices of the body that shirt and jacket cover (2 cm inside of the openings at the wrists, at the neck see neck_hidden)"""
    from gala_shirt import neck_hidden
    j = lambda n: (M[BI[n]] @ np.append(HEAD[BI[n]], 1))[:3]; out = set(); WL = {s: BWN[:, ARM[s]].sum(1) for s in 'lr'}; nh = neck_hidden()
    for i in np.where(isb)[0]:
        arm = 'l' if WL['l'][i] > .3 else 'r' if WL['r'][i] > .3 else None
        if arm:
            e, w = j('lowerarm_' + arm), j('hand_' + arm); f = (D[i] - e) @ (w - e) / ((w - e) @ (w - e))
            if WH[i] < .7 and f < (.850 if arm == 'l' else .865): out.add(int(i))
        elif nh[i]: out.add(int(i))
    return sorted(out)
def material(name, color=None, normal=None, mr=None, base=(1, 1, 1), rough=1., metal=1., strength=1., alpha=1.):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = [x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'][0]; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Base Color'].default_value = (*base, 1); m.use_backface_culling = True
    def tex(p, data): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p, check_existing=True); t.image.pack(); t.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return t
    if color: nt.links.new(tex(color, False).outputs['Color'], b.inputs['Base Color'])
    if normal: nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = strength; nt.links.new(tex(normal, True).outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    if mr: sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tex(mr, True).outputs['Color'], sp.inputs['Color']); nt.links.new(sp.outputs['Green'], b.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], b.inputs['Metallic'])
    return m
def mesh_object(name, p, mat):
    me = bpy.data.meshes.new(name); me.from_pydata(p['V'].tolist(), [], p['T'].tolist()); uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', p['UV'].reshape(-1).astype('f4')); me.polygons.foreach_set('use_smooth', np.ones(len(p['T']), bool)); me.normals_split_custom_set([tuple(x) for x in p['N'].reshape(-1, 3)]); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); W = p['W']
    for b in np.where(W.max(0) > 0)[0]:
        g = o.vertex_groups.new(name=bones[b])
        for i in np.where(W[:, b] > 0)[0]: g.add([int(i)], float(W[i, b]), 'REPLACE')
    return o
def reset(): bpy.ops.wm.read_factory_settings(use_empty=True)
if __name__ == '__main__':
    import time; t0 = time.time(); jp, info = jacket_part(); print('jacket', len(jp['V']), 'verts', len(jp['T']), 'tris', round(time.time() - t0, 1)); reset(); X = G + '/textures/'
    mesh_object('hero_jacket', jp, material('hero_jacket', X + 'jacket_color.png', X + 'jacket_normal.png', X + 'jacket_mr.png')); json.dump({'gala': hide_ids()}, open(G + '/hide.json', 'w')); mats = {'hero_jacket': dict(maxTex=1024, maxNormal=1024, q=88), 'hero_shirt_black': dict(maxTex=1024, maxNormal=1024, q=86)}
    sp = shirt_part(info['tw']); print('shirt', len(sp['V']), 'verts', len(sp['T']), 'tris'); mesh_object('hero_shirt_black', sp, material('hero_shirt_black', X + 'shirt_color.png', X + 'shirt_normal.png', X + 'shirt_mr.png'))
    from gala_metal import watch, rings, pendant
    for nm, fn, kw in (('hero_pendant', pendant, dict(Wfun=shirt_part.ts)), ('hero_watch', watch, {}), ('hero_rings', rings, {})): q = metal_part(fn, **kw); print(nm, len(q['V']), 'verts', len(q['T']), 'tris'); mesh_object(nm, q, material(nm, X + 'metal_color.png', X + 'metal_normal.png', X + 'metal_mr.png')); mats[nm] = dict(maxTex=512, maxNormal=512, q=86, rough={'hero_pendant': 1., 'hero_watch': .99, 'hero_rings': .98}[nm])      # different factors: the packer merges materials that are equal and would drop the names
    # the skin below only one of the outfits (made by assemble.py) needs its own values too: when they are equal to hero_skin the packer merges the three materials and the arms can no longer be switched off
    mats.update(hero_skin_island=dict(maxTex=2048, q=88, rough=.663), hero_skin_gala=dict(maxTex=2048, q=88, rough=.657))
    old = json.load(open(G + '/mats.json')) if os.path.exists(G + '/mats.json') else {}; mats.update({k: v for k, v in old.items() if k.startswith(('hero_glasses', 'hero_cap', 'hero_hat'))})
    json.dump(mats, open(G + '/mats.json', 'w'), indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=G + '/clothes.blend', compress=True); print('saved', round(time.time() - t0, 1), 's')
