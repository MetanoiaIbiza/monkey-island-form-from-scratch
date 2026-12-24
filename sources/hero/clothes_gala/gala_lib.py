# numpy helpers for the white-jacket outfit: base data, design pose, skinning, body distance, grids, quick glTF preview
import os, sys, json, base64, struct, io, math
S = '/tmp/vedra'; G = S + '/hero/clothes_gala'; T = G + '/tmp'
sys.path.insert(0, S + '/hero/pylib')
import numpy as np
B = np.load(T + '/base_fit.npz', allow_pickle=True); bones = [str(b) for b in B['bones']]; BI = {b: i for i, b in enumerate(bones)}
CO = B['co']; BF = B['F']; BW = B['W'].astype('f8'); HEAD = B['heads']; TAIL = B['tails']; PAR = B['par']
isb = np.zeros(len(CO), bool); isb[B['g_body']] = True
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
BWN = BW / np.maximum(BW.sum(1, keepdims=True), 1e-9)
ARM = {s: np.array([b.endswith('_' + s) and b.startswith(('upperarm', 'lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb')) for b in bones]) for s in 'lr'}
SX = np.diag([-1., 1, 1, 1])

def orth(M):   # nearest rotation, keeps translation
    M = M.copy(); u, _, v = np.linalg.svd(M[:3, :3]); M[:3, :3] = u @ v; return M

def pose_file(): return np.load(T + '/poses.npz', allow_pickle=True)

def design_pose(mix=1.):
    """arms as in the idle clip (left/right averaged), everything else as in the rest pose. returns (nb,4,4)"""
    fz = G + '/design_pose.npz'     # frozen once (kept beside the scripts), so that later changes of the clips do not move the modelling pose
    if os.path.exists(fz): return np.load(fz)['M']
    P = pose_file(); I = P['idle'].astype('f8'); M = np.repeat(np.eye(4)[None], len(bones), 0); sp = BI['spine_03']; fr = [0, 30, 60]
    for n in bones:
        if not n.endswith('_l') or n.startswith(('thigh', 'calf', 'foot', 'ball')): continue
        l, r = BI[n], BI[n[:-1] + 'r']; A = np.zeros((4, 4))
        for f in fr: inv = np.linalg.inv(I[f, sp]); A += inv @ I[f, l] + SX @ inv @ I[f, r] @ SX
        A = orth(A / (2 * len(fr))); M[l] = A; M[r] = SX @ A @ SX
    # keep joints connected after averaging
    for n in bones:
        if n.endswith(('_l', '_r')) and not n.startswith(('thigh', 'calf', 'foot', 'ball')):
            i = BI[n]; h = np.append(HEAD[i], 1); want = (M[PAR[i]] @ h)[:3]; M[i, :3, 3] += want - (M[i] @ h)[:3]
    np.savez(fz, M=M); return M

def lbs(co, W, M):   # W (n,nb) normalised
    A = np.tensordot(W, M, 1); return np.einsum('nij,nj->ni', A[:, :3, :3], co) + A[:, :3, 3], A
def unlbs(co, W, M):
    A = np.tensordot(W, M, 1); Ai = np.linalg.inv(A); return np.einsum('nij,nj->ni', Ai[:, :3, :3], co) + Ai[:, :3, 3], Ai

def slice_polys(co, tris, z, axis=2):
    """points where the edges of triangles cross the plane"""
    d = co[:, axis] - z; e = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]]); s = d[e[:, 0]] * d[e[:, 1]] < 0; e = e[s]; t = d[e[:, 0]] / (d[e[:, 0]] - d[e[:, 1]])
    return co[e[:, 0]] + (co[e[:, 1]] - co[e[:, 0]]) * t[:, None]

def hull2(p):
    p = p[np.lexsort((p[:, 1], p[:, 0]))]
    def half(q):
        o = []
        for a in q:
            while len(o) > 1 and (o[-1][0] - o[-2][0]) * (a[1] - o[-2][1]) - (o[-1][1] - o[-2][1]) * (a[0] - o[-2][0]) <= 0: o.pop()
            o.append(a)
        return o
    a = half(p); b = half(p[::-1]); return np.array(a[:-1] + b[:-1])

def tri(F): return np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])

def catmull(P, t):
    """interpolating cubic through rows of P at parameters t (index units), clamped ends"""
    P = np.asarray(P, float); n = len(P); t = np.clip(np.asarray(t, float), 0, n - 1); i = np.minimum(t.astype(int), n - 2); f = (t - i)
    ext = lambda k: np.where((k < 0)[(...,) + (None,) * (P.ndim - 1)], 2 * P[0] - P[1], np.where((k > n - 1)[(...,) + (None,) * (P.ndim - 1)], 2 * P[-1] - P[-2], P[np.clip(k, 0, n - 1)]))
    f = f.reshape(f.shape + (1,) * (P.ndim - 1)); a, b, c, d = ext(i - 1), ext(i), ext(i + 1), ext(i + 2)
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)

def interp(x, xp, fp):
    """smooth (pchip like) interpolation of values given at xp (increasing)"""
    xp = np.asarray(xp, float); fp = np.asarray(fp, float); x = np.asarray(x, float); h = np.diff(xp); d = np.diff(fp) / h; m = np.zeros_like(fp)
    m[1:-1] = np.where(d[:-1] * d[1:] > 0, 2 * d[:-1] * d[1:] / np.where(d[:-1] + d[1:] == 0, 1, d[:-1] + d[1:]), 0); m[0], m[-1] = d[0], d[-1]
    i = np.clip(np.searchsorted(xp, x) - 1, 0, len(h) - 1); t = np.clip((x - xp[i]) / h[i], 0, 1); return ((1 + 2 * t) * (1 - t) ** 2) * fp[i] + t * (1 - t) ** 2 * h[i] * m[i] + t * t * (3 - 2 * t) * fp[i + 1] + t * t * (t - 1) * h[i] * m[i + 1]

def smoothstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def resample(P, n, by=None):
    """n points at equal arc length along polyline P (optionally with spacing weights by)"""
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); u = np.linspace(0, 1, n) if by is None else np.asarray(by); return np.stack([np.interp(u * s[-1], s, P[:, k]) for k in range(P.shape[1])], 1)

def vnormals(V, F):
    F = np.asarray(F); a, b, c, d = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]], V[F[:, 3]]; n = np.cross(c - a, d - b); N = np.zeros_like(V)
    for k in range(4): np.add.at(N, F[:, k], n)
    return nrm(N)

def grid_faces(ni, nj, off=0, flip=False, wrap=False):
    i, j = np.meshgrid(np.arange(ni - 1), np.arange(nj if wrap else nj - 1), indexing='ij'); i, j = i.ravel(), j.ravel(); j1 = (j + 1) % nj
    f = np.stack([i * nj + j, i * nj + j1, (i + 1) * nj + j1, (i + 1) * nj + j], 1) + off; return f[:, ::-1] if flip else f

# ---------------- quick preview without Blender -----------------
def write_gltf(path, parts):
    """parts: list of dict(name,V,F(quads or tris),N=None,uv=None,color=(r,g,b),rough,metal,tex=path,normal=path,ds=bool)  -> viewer file (three.js space)"""
    buf = bytearray(); bv = []; acc = []; meshes = []; nodes = []; mats = []; imgs = []; texs = []
    def add(a, tgt=None, ty=None, ct=None, mm=False):
        while len(buf) % 4: buf.append(0)
        o = len(buf); b = a.tobytes(); buf.extend(b); bv.append(dict(buffer=0, byteOffset=o, byteLength=len(b), **({'target': tgt} if tgt else {}))); d = dict(bufferView=len(bv) - 1, componentType=ct, count=len(a), type=ty)
        if mm: d['min'] = a.min(0).tolist(); d['max'] = a.max(0).tolist()
        acc.append(d); return len(acc) - 1
    def tx(p):
        d = open(p, 'rb').read(); 
        while len(buf) % 4: buf.append(0)
        o = len(buf); buf.extend(d); bv.append(dict(buffer=0, byteOffset=o, byteLength=len(d))); imgs.append(dict(bufferView=len(bv) - 1, mimeType='image/png')); texs.append(dict(source=len(imgs) - 1)); return len(texs) - 1
    for p in parts:
        V = np.asarray(p['V'], float); F = np.asarray(p['F']); N = p.get('N')
        if F.shape[1] == 4:
            if N is None: N = vnormals(V, F)
            F = tri(F); 
        elif N is None: N = vnormals(V, np.c_[F, F[:, 2]])
        F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
        c = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1).astype('<f4')
        at = dict(POSITION=add(c(V), 34962, 'VEC3', 5126, True), NORMAL=add(c(N), 34962, 'VEC3', 5126))
        if p.get('uv') is not None: u = np.asarray(p['uv'], '<f4').copy(); u[:, 1] = 1 - u[:, 1]; at['TEXCOORD_0'] = add(u, 34962, 'VEC2', 5126)
        ix = add(F.astype('<u4').ravel(), 34963, 'SCALAR', 5125); pb = dict(baseColorFactor=[*p.get('color', (.8, .8, .8)), p.get('alpha', 1)], roughnessFactor=p.get('rough', .7), metallicFactor=p.get('metal', 0))
        if p.get('tex'): pb['baseColorTexture'] = dict(index=tx(p['tex']))
        if p.get('mr'): pb['metallicRoughnessTexture'] = dict(index=tx(p['mr']))
        m = dict(name=p['name'], pbrMetallicRoughness=pb, doubleSided=bool(p.get('ds', False)))
        if p.get('alpha', 1) < 1: m['alphaMode'] = 'BLEND'
        if p.get('normal'): m['normalTexture'] = dict(index=tx(p['normal']))
        mats.append(m); meshes.append(dict(primitives=[dict(attributes=at, indices=ix, material=len(mats) - 1)])); nodes.append(dict(mesh=len(meshes) - 1, name=p['name']))
    g = dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=meshes, materials=mats, accessors=acc, bufferViews=bv, buffers=[dict(byteLength=len(buf), uri='data:application/octet-stream;base64,' + base64.b64encode(bytes(buf)).decode())])
    if imgs: g['images'] = imgs; g['textures'] = texs
    json.dump(g, open(path, 'w'))
