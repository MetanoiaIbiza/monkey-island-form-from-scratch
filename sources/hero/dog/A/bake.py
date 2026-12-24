"""step 4: paints coat, nose and eye textures from functions of the position in space -> tex/*.png"""
import time; from surf import *; from kit import _raster; from pattern import black_sd; from remesh import edges; from scipy.spatial import cKDTree; from PIL import Image
t0 = time.time(); SF = Surf(); SZ = int(os.environ.get('SZ', '2048')); os.makedirs(A + '/tex', exist_ok=True); z = np.load(A + '/cache/mesh.npz'); V, T, L, N = z['V'], z['T'], z['L'], z['N']; uv = np.load(A + '/cache/uv.npz')['uv']
def log(*a): print(*a, round(time.time() - t0, 1), 's', flush=True)
NECK_C = np.array([0, -.302, .598]); NECK_T = np.array([0, -.828, .561])
nrm = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12); dot = lambda a, b: (a * b).sum(-1)

def uvraster(uv, W):
    P = np.concatenate([uv.reshape(-1, 2) * [W, -W] + [0, W], np.ones((len(uv) * 3, 1))], 1); TT = np.arange(len(P)).reshape(-1, 3); zb = np.zeros((W, W)); ib = np.full((W, W), -1, np.int64); bc = np.zeros((W, W, 3)); _raster(P, TT, W, W, zb, ib, bc); m = ib >= 0; return m, ib[m], bc[m]
def frame(V, T, uv, t, NL):
    """tangent frame three.js derives from the uv gradients (blender uv, v up)"""
    d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]; e1, e2 = V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]; det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]; det = np.where(np.abs(det) < 1e-14, 1e-14, det)[:, None]; Pu = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) / det; Pv = (e2 * d1[:, :1] - e1 * d2[:, :1]) / det; s = np.sign(det)
    Tn = np.cross(Pv[t], NL) * s[t]; Bn = np.cross(NL, Pu[t]) * s[t]; k = 1 / np.sqrt(np.maximum(dot(Tn, Tn), dot(Bn, Bn)) + 1e-30)[:, None]; return Tn * k, Bn * k
def tangent_normal(nt, NL, Tn, Bn):
    a, b, c = dot(Tn, Tn), dot(Tn, Bn), dot(Bn, Bn); p, q = dot(nt, Tn), dot(nt, Bn); d = a * c - b * b + 1e-12; m = np.stack([(c * p - b * q) / d, (a * q - b * p) / d, np.maximum(dot(nt, NL), .15)], -1); return nrm(m)
def fill(img, m):
    from scipy.ndimage import distance_transform_edt
    i = distance_transform_edt(~m, return_distances=False, return_indices=True); return img[i[0], i[1]]
def put(m, v): im = np.zeros(m.shape + v.shape[1:], np.float32); im[m] = v; return fill(im, m)
def save(name, im): Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{A}/tex/{name}.png')
def half(im): h, w = im.shape[:2]; return im.reshape(h // 2, 2, w // 2, 2, -1).mean((1, 3))

# ---------------------------------------------------------------- hair direction
TAILC = catmull([(0, .285, .512), (0, .33, .505), (0, .43, .478), (0, .53, .440), (0, .605, .380)], 60)[0]; TAILT = nrm(np.gradient(TAILC, axis=0))
def flow(P, L):
    """unit direction of the coat, root -> tip of the hair (not yet laid onto the surface)"""
    x, y, zz = P.T; ax = np.abs(x); sx_ = np.sign(x); o = np.zeros_like(P); side = sstep(.02, .09, ax)
    o[:, 1] = 1; o[:, 2] = -.10 - .45 * side                                                                                   # back and flanks
    tn = (P - NECK_C) @ NECK_T
    def mix(w, d): nonlocal o; o = o * (1 - w[:, None]) + d * w[:, None]
    mix(sstep(-.10, .0, tn) * (zz > .40), np.stack([x * 1.5, np.full(len(P), .72), np.full(len(P), -.62)], 1))                    # neck
    mix(sstep(-.225, -.30, y) * sstep(.60, .52, zz), np.stack([x * 2.5, np.full(len(P), .25), np.full(len(P), -1.)], 1))         # breast
    for q_ in S2:                                                                                                             # two whorls beside the breast bone: the hair runs away from them on all sides and meets the hair of the throat in a crest above them
        r_ = P - np.array([q_ * .054, -.288, .434]); d_ = np.linalg.norm(r_, axis=1); r_ = r_ / (d_[:, None] + 1e-6); mix(sstep(.074, .034, d_) * (y < -.19), r_ + .55 * np.cross(np.tile(nrm(np.array([q_ * .35, -1., -.15])), (len(P), 1)), r_) * q_)
    mix(sstep(.36, .27, zz) * sstep(.015, .045, ax) * (y < .05), np.stack([0 * x, np.full(len(P), .10), np.full(len(P), -1.)], 1))  # front legs
    mix(sstep(.10, .20, y) * sstep(.48, .33, zz) * sstep(.015, .045, ax), np.stack([0 * x, np.full(len(P), .42), np.full(len(P), -1.)], 1)); mix(sstep(.045, .025, zz), np.stack([0 * x, np.full(len(P), -1.), np.full(len(P), -.35)], 1))      # hind legs, paws
    k = y > .30
    if k.any(): i = cKDTree(TAILC).query(P[k])[1]; w = np.zeros(len(P)); w[k] = sstep(.30, .36, y[k]) * (zz[k] > .33); d = np.zeros_like(P); d[k] = TAILT[i]; mix(w, d)
    hx, f, u = Hinv(P); wh = sstep(.0, .045, tn) * (zz > .5)
    if (wh > 0).any():
        d = nrm(np.stack([hx, -(f - .262), u - .004 + .012 * sstep(.20, .25, f)], 1)); d[:, 2] -= .42 * sstep(.030, .062, np.abs(hx)) * sstep(.06, .02, u) + .30 * sstep(-.02, -.045, u); d[:, 2] += .10 * sstep(.17, .13, f); mix(wh, d)
    e = (L >= 2) & (L <= 5); o[e] = np.stack([sx_[e] * .05, np.full(e.sum(), -.16), np.full(e.sum(), -1.)], 1); return nrm(o)
def lay(d, n): return nrm(d - n * dot(d, n)[:, None])
def strands(Q, D, freq, length, n, o): s = np.linspace(-.5, .5, n) * length; w = np.cos(s / length * np.pi) ** 1.0; a = sum(w[i] * noise(Q + D * s[i], freq, o) for i in range(n)) / np.sqrt((w ** 2).sum()); return a
@njit(parallel=True, cache=True, fastmath=True)
def spots(P, cell, r0, r1, prob, seed):
    """soft round dots scattered in space: 0..1"""
    out = np.zeros(P.shape[0], np.float32)
    for i in prange(P.shape[0]):
        a = math.floor(P[i, 0] / cell); b = math.floor(P[i, 1] / cell); c = math.floor(P[i, 2] / cell); v = 0.
        for da in range(-1, 2):
            for db in range(-1, 2):
                for dc in range(-1, 2):
                    A_ = a + da; B_ = b + db; C_ = c + dc; h = math.sin(A_ * 127.1 + B_ * 311.7 + C_ * 74.7 + seed) * 43758.5453; h -= math.floor(h)
                    if h > prob: continue
                    h2 = math.sin(A_ * 269.5 + B_ * 183.3 + C_ * 246.1 + seed) * 43758.5453; h2 -= math.floor(h2); h3 = math.sin(A_ * 113.5 + B_ * 271.9 + C_ * 124.6 + seed) * 43758.5453; h3 -= math.floor(h3); h4 = math.sin(A_ * 419.2 + B_ * 371.9 + C_ * 53.1 + seed) * 43758.5453; h4 -= math.floor(h4)
                    d = math.sqrt((P[i, 0] - (A_ + h2) * cell) ** 2 + (P[i, 1] - (B_ + h3) * cell) ** 2 + (P[i, 2] - (C_ + h4) * cell) ** 2); r = r0 + (r1 - r0) * h / prob; q = min(max((r - d) / (.55 * r) + .4, 0.), 1.); v = max(v, q)
        out[i] = v
    return out
def seg_sd(P, C, R):
    """distance to a polyline with radius"""
    best = np.full(len(P), 1.)
    for i in range(len(C) - 1): d = C[i + 1] - C[i]; t = np.clip((P - C[i]) @ d / (d @ d), 0, 1); best = np.minimum(best, np.linalg.norm(P - C[i] - d * t[:, None], axis=1) - (R[i] * (1 - t) + R[i + 1] * t))
    return best
hc = lambda *p: np.array([H(*q) for q in p])

# ---------------------------------------------------------------- occlusion on the dense mesh
def occlusion():
    ck = A + '/cache/ao.npz'
    if 'reuse' in sys.argv and os.path.exists(ck): q = np.load(ck); return q['v'], q['a']
    import trimesh; from trimesh.ray.ray_pyembree import RayMeshIntersector
    g = grid_all(.0025); X, Y, Z = np.meshgrid(g.ax(0), g.ax(1), g.ax(2), indexing='ij'); q = np.stack([X, Y, Z], -1).reshape(-1, 3); val = SF.B.f.reshape(-1).copy(); k = (val < .02) & (((q[:, 1] < -.315) & (q[:, 2] > .52)) | (q[:, 2] < .072)); val[k] = SF.d(q[k]); g.f = val.reshape(g.f.shape); v, f = march(g); n = SF.n(v); ray = RayMeshIntersector(trimesh.Trimesh(v, f, process=False)); rs = np.random.RandomState(3); M = 40; hit = np.zeros(len(v)); r = np.sqrt((np.arange(M) + .5) / M); ph = np.arange(M) * 2.39996; a = nrm(np.cross(n, np.where(np.abs(n[:, 2:]) < .9, [[0, 0, 1.]], [[1., 0, 0]]))); b = np.cross(n, a); rot = rs.rand(len(v)) * 6.283
    for i in range(M):
        d = a * (r[i] * np.cos(ph[i] + rot))[:, None] + b * (r[i] * np.sin(ph[i] + rot))[:, None] + n * math.sqrt(1 - r[i] ** 2); _, ri, loc = ray.intersects_location(v + n * .0012, d, multiple_hits=False) if False else (None, None, None); h = ray.intersects_first(v + n * .0012, d) >= 0; hit += h
    a = 1 - hit / M; E, _, _ = edges(f); dg = np.bincount(E.ravel(), minlength=len(v))
    for _ in range(4): s = np.bincount(E[:, 0], a[E[:, 1]], len(v)) + np.bincount(E[:, 1], a[E[:, 0]], len(v)); a = .4 * a + .6 * s / dg
    np.savez(ck, v=v, a=a); return v, a

# ================================================================ coat
m, t, b = uvraster(uv, SZ); P = (V[T[t]] * b[:, :, None]).sum(1); NL = nrm((N[T[t]] * b[:, :, None]).sum(1)); lab = L[t]; Q = SF.proj(P, 2); far = np.linalg.norm(Q - P, axis=1) > .005; Q[far] = P[far]; NH = SF.n(Q); bad = dot(NH, NL) < .2; NH[bad] = NL[bad]; log('texels', len(P))
PREP = A + '/cache/bake_prep.npz'; pz = np.load(PREP) if ('paint' in sys.argv or 'relief' in sys.argv) and os.path.exists(PREP) else None      # bake.py prep: slow fields only; bake.py paint: colour; bake.py relief: normals, roughness, nose, eyes; without a word: everything
if pz is not None and len(pz['AO']) != len(P): pz = None
if pz is None: av, aa = occlusion(); d_, i_ = cKDTree(av).query(P, 3, workers=3); w_ = 1 / (d_ + 1e-4); AO = (aa[i_] * w_).sum(1) / w_.sum(1); log('occlusion', AO.min().round(2), AO.mean().round(2))
else: AO = pz['AO'].astype(float)
x, f, u = Hinv(Q); s_ = np.where(x >= 0, 1., -1.); ax = np.abs(x); tn = (Q - NECK_C) @ NECK_T; ishead = (tn > -.01) & (Q[:, 2] > .5); face = sstep(.02, .10, tn) * ishead
D = lay(flow(Q, lab), NH); an = .22 * noise(Q, 55) + .20 * noise(Q, 170, (3., 9., 2.)) + .10 * noise(Q, 420, (8., 1., 4.)); D = D * np.cos(an)[:, None] + np.cross(NH, D) * np.sin(an)[:, None]
# hair scale: 1.05 on the body, .74 on the face                                                                                                          # hairs are finer and shorter on the face
def st1(sc, freq, length, n, o): s = np.linspace(-.5, .5, n); w = np.cos(s * np.pi); r = sum(w[i] * noise((Q + D * (s[i] * length * sc)) / sc, freq, o) for i in range(n)); return r / r.std()
def st(freq, length, n, o):                                                                                                      # two fixed scales, blended: no stretching where the scale changes
    r = st1(1.05, freq, length, n, o); k = face > .001; q = np.zeros(len(Q)); q[k] = st1f(.74, freq, length, n, o, k); w = np.sqrt((1 - face) ** 2 + face ** 2); return (r * (1 - face) + q * face) / w
def st1f(sc, freq, length, n, o, k): s = np.linspace(-.5, .5, n); w = np.cos(s * np.pi); r = sum(w[i] * noise((Q[k] + D[k] * (s[i] * length * sc)) / sc, freq, o) for i in range(n)); return r / r.std()
if pz is None: h1 = st(1500, .011, 19, (31.7, 17.3, 5.1)); h2 = st(640, .017, 11, (11.1, 7.7, 2.9)); h3 = st(230, .030, 9, (5.1, 1.7, 8.3)); h1 /= h1.std(); h2 /= h2.std(); h3 /= h3.std()
else: h1, h2, h3 = [pz[k_].astype(float) for k_ in ('h1', 'h2', 'h3')]
h = np.clip(.5 + .22 * (.75 * h1 + .55 * h2 + .30 * h3), 0, 1); hr = np.clip(.5 + .28 * (.62 * h1 + .75 * h2), 0, 1); log('hair')

# ---- black and white: the colour is decided at the root of the hair, up to 9 mm (body) / 4 mm (face) upstream -> ragged edges in the direction of the coat
ln = (.0062 - .0036 * face) * (.05 + .95 * hr); e = (lab >= 2) & (lab <= 5); sd0 = black_sd(Q - D * ln[:, None]) if pz is None else pz['sd0'].astype(float)
if 'prep' in sys.argv: np.savez(PREP, AO=AO.astype(np.float32), h1=h1.astype(np.float32), h2=h2.astype(np.float32), h3=h3.astype(np.float32), sd0=sd0.astype(np.float32)); log('prepared'); sys.exit()
COL = A + '/cache/bake_col.npz'; claw = lambda cy, cx: (lambda kq: (kq, 2 * (kq // 2), (slice(cy - kq // 2, cy + kq // 2), slice(cx - kq // 2, cx + kq // 2)), np.meshgrid(np.clip((np.arange(2 * (kq // 2)) + .5 - 4) / (kq - 8), 0, 1), np.clip((2 * (kq // 2) - np.arange(2 * (kq // 2)) - .5 - 4) / (kq - 8), 0, 1))))(SZ // 40)
mixc = lambda a, b, k: a * (1 - k[:, None]) + b * k[:, None]; one = np.ones(len(Q)); ulin = lambda v: np.where(v <= .04045, v / 12.92, ((np.maximum(v, 0) + .055) / 1.055) ** 2.4); mixs_ = lambda a, b, k: ulin(mixc(srgb(a), srgb(b), k))
if 'relief' not in sys.argv:
    sd = sd0 + .0016 * fbm(Q, 95, 2) * (1 - .4 * face) + .0004 * h1; sd[e] = -.02
    el = seg_sd(Q, np.array([(.0385, -.183, .2915), (.0352, -.140, .2840)]), [.0085, .0105]) + .003 * fbm(Q, 160, 2) + .002 * (hr - .5); sd = np.minimum(sd, el)          # one small separate spot
    bl = sstep(.0010, -.0010, sd); log('pattern', bl.mean().round(3))
    AO = 1 - (1 - AO) * (1 - .88 * sstep(-.36, -.31, Q[:, 1]) * sstep(-.03, -.09, Q[:, 1]) * sstep(.42, .37, Q[:, 2]) * (Q[:, 2] > .255) * sstep(.085, .050, ax))                    # the underside of the breast shows to the front when the dog sits: no shadow of the standing pose there
    lo = fbm(Q, 14, 3); W = mixc(np.tile(lin('#cdc4ba'), (len(Q), 1)), np.tile(lin('#ece7df'), (len(Q), 1)), np.clip(.18 + .92 * h ** .8, 0, 1)); W *= (1 + .05 * lo)[:, None]; W = mixc(W, W * np.array([1.03, .985, .93]), sstep(-.3, .6, fbm(Q, 22, 2, (4., 2., 9.))) * .8)
    br = np.clip(.45 + .55 * fbm(Q, 11, 3, (7., 3., 1.)), 0, 1); Bk = mixc(np.tile(lin('#171415'), (len(Q), 1)), mixc(np.tile(lin('#332e2f'), (len(Q), 1)), mixc(np.tile(lin('#463930'), (len(Q), 1)), np.tile(lin('#38302e'), (len(Q), 1)), face), br), np.clip(h, 0, 1) ** 1.6)
    # bare or thin places: belly, inside of the thighs
    bel = sstep(-.55, -.9, NH[:, 2]) * sstep(-.02, .10, Q[:, 1]) * sstep(.42, .34, Q[:, 2]) * (Q[:, 2] > .2); inn = sstep(.35, .75, -NH[:, 0] * s_) * sstep(.12, .17, Q[:, 1]) * sstep(.25, .31, Q[:, 2]) * sstep(.43, .38, Q[:, 2]); sk = np.clip(np.maximum(bel, inn * .8), 0, 1) * (.75 + .25 * h); bly = sstep(.064, .026, ax) * sstep(.030, .105, Q[:, 1]) * sstep(.20, .16, Q[:, 1]) * sstep(.40, .355, Q[:, 2]) * sstep(-.35, -.75, NH[:, 2]) * (Q[:, 2] > .2)
    skin = mixc(np.tile(lin('#6f594e'), (len(Q), 1)), np.tile(lin('#a88c7d'), (len(Q), 1)), np.clip(.15 + .75 * h + .25 * fbm(Q, 40, 2, (6., 2., 4.)), 0, 1)); thin = np.clip(np.maximum(inn, bly), 0, 1); W = mixc(W, skin, sstep(.05, .75, thin) * (.80 + .16 * (1 - h)))
    bl = bl * (1 - sstep(.42, .62, inn * sstep(.45, -.15, NH[:, 1]) + .30 * (hr - .5) + .25 * fbm(Q, 60, 2))) * (1 - .92 * sstep(.38, .66, bly + .34 * (hr - .5) + .30 * fbm(Q, 55, 2, (3., 3., 1.))))
    # faint spots of the skin under the light coat, small dots on the legs
    gs = spots(Q, .034, .004, .0085, .34, 2.); W = mixc(W, np.tile(lin('#9f9a9b'), (len(Q), 1)), gs * .16 * sstep(-.13, -.20, Q[:, 1]) * (1 - face * .6))
    leg = sstep(.31, .24, Q[:, 2]) * (Q[:, 2] > .012); dens = leg * (.55 + .45 * sstep(.22, .05, Q[:, 2])); QS = Q * [1, 1, .50] + .0009 * np.stack([noise(Q, 300), noise(Q, 310, (3., 1., 7.)), 0 * h], 1); ti = np.maximum(spots(QS, .0058, .0005, .0013, .46, 5.), .75 * spots(QS, .0100, .0010, .0020, .28, 9.)); W = mixs_(W, np.tile(lin('#7b736f'), (len(Q), 1)), ti * dens * np.clip(.30 + .75 * (hr - .30), 0, .72)); W = mixc(W, np.tile(lin('#a59d97'), (len(Q), 1)), dens * sstep(.10, .55, fbm(Q, 60, 3, (2., 8., 5.)) + .25 * (hr - .5)) * .36)
    tuft = np.clip(.5 + .38 * (.36 * h3 + .66 * h2 + .34 * h1), 0, 1); body_ = 1 - face; W = mixs_(W, np.tile(lin('#8f847b'), (len(Q), 1)), (1 - tuft) ** 1.25 * (.32 * body_ * (.45 + .55 * sstep(.14, .30, Q[:, 2])) + .13 * face)); W = mixs_(W, np.tile(lin('#f6f2ec'), (len(Q), 1)), sstep(.55, .95, tuft) * .36 * body_)      # tufts 2 to 4 mm wide: the short white hair parts and shows its darker root
    shade = np.maximum(.42 * sstep(-.05, -.55, NH[:, 2]) * sstep(-.33, -.27, Q[:, 1]) * sstep(.25, .28, Q[:, 2]) * sstep(.40, .34, Q[:, 2]) * sstep(.10, .06, ax), sstep(.05, .65, -NH[:, 0] * s_) * (ax > .02) * sstep(.10, .19, Q[:, 2]) * sstep(.37, .31, Q[:, 2])) * sstep(-.07, -.12, Q[:, 1]); W = mixs_(W, np.tile(lin('#85776d'), (len(Q), 1)), shade * np.clip(.25 + .20 * fbm(Q, 30, 3, (1., 9., 4.)) - .24 * (tuft - .5), 0, .6))      # grey-brown under the breast and on the inside of the front legs
    C = mixc(W, Bk, bl)
    # ---- muzzle
    CR, JD = mouth(); lipc = SF.proj(catmull(CR[::4], 420)[0], 8); ld = cKDTree(lipc).query(Q)[0]; below = (sample(JD, Q) < 0) & (f > .131) & (f < .26) & (np.abs(x) < .055) & (u < -.028) & (face > .5)       # under the line of the mouth: lower jaw
    ulin = lambda v: np.where(v <= .04045, v / 12.92, ((np.maximum(v, 0) + .055) / 1.055) ** 2.4); mixs = lambda a, b, k: ulin(mixc(srgb(a), srgb(b), k))                      # mixed as the eye sees it: soft greys
    wx = np.interp(u, [-.046, -.036, -.026, -.014, -.003, .006, .013, .0175], [.0320, .0318, .0300, .0274, .0257, .0246, .0215, .0130]); sd_ = np.maximum(np.maximum(ax - wx, (u - .0172) * 1.4), (np.interp(u, [-.045, -.02, .0, .015], [.2225, .2200, .2185, .2240]) - f) * .75) + .0022 * fbm(Q, 120, 3)      # dark skin round nose and front of the lip: distance to its edge
    hw = np.interp(u, [-.045, -.030, -.012, .000, .008, .0175], [.0095, .0090, .0075, .0052, .0038, .0030]); dz = sstep(hw, -hw, sd_) * face * (~below); dn = np.minimum(cKDTree(z['NV']).query(Q, distance_upper_bound=.03)[0], .03)
    hs = np.zeros(len(Q)); k = dz > .002; hs[k] = st1f(.74, 1650, .0048, 11, (3.3, 7.1, 9.7), k)[...].clip(-2, 2) * .5                                                      # short fine hairs of the muzzle, -1 .. 1
    sp_ = np.maximum(spots(Q, .0040, .0005, .0011, .55, 6.), spots(Q, .0070, .0009, .0018, .35, 7.)) * sstep(.0150, .0010, sd_) * face * (~below) * (1 - bl)
    a = np.maximum(np.clip(dz - .55 * dz * (1 - dz) * hs, 0, 1), .60 * sstep(.0019, .0002, dn) * face * (~below))
    core = np.clip(.70 * sstep(.25, .92, dz) + .30 * np.exp(-(ax / .0115) ** 2) * sstep(.012, -.004, u) + .40 * sstep(.0090, .0010, dn) + .32 * sstep(.0080, .0015, ld) - .09 * hs, 0, 1) * (a > .02)
    DK = mixs(np.tile(lin('#625a5c'), (len(Q), 1)), np.tile(lin('#1b1719'), (len(Q), 1)), core); C = mixc(C, np.tile(lin('#6a6162'), (len(Q), 1)), sp_ * .34); C = mixs(C, DK, a * .97)
    mz = face * sstep(.150, .185, f) * (1 - bl); fk = np.maximum(spots(Q, .0052, .00045, .0011, .34, 1.), .9 * spots(Q, .0100, .0008, .0019, .22, 3.)); C = mixc(C, np.tile(lin('#5f5653'), (len(Q), 1)), fk * mz * (1 - a) * (.24 + .46 * sstep(.185, .225, f)))
    wh = []
    for q_ in S2:
        for r_, (uu, ff, n_) in enumerate(((-.0085, .2280, 4), (-.0155, .2300, 5), (-.0225, .2290, 6), (-.0295, .2250, 5))): wh += [H(q_ * .04, ff - .0072 * k_ - .0015 * (r_ % 2), uu - .0011 * k_) for k_ in range(n_)]
    wh = np.array(wh); wh = wh + np.random.RandomState(5).normal(0, .0011, wh.shape); wp = SF.proj(wh, 10); dw = cKDTree(wp).query(Q)[0]; C = mixc(C, np.tile(lin('#3b3331'), (len(Q), 1)), sstep(.0010, .0003, dw) * .52 * (dw < .003))
    C = mixc(C, np.tile(lin('#d9b3a6'), (len(Q), 1)), .22 * mz * (1 - a) * sstep(.17, .21, f) * sstep(.1, .5, fbm(Q, 75, 2, (1., 6., 3.))))                                             # skin shimmers through
    LD = np.tile(lin('#1c1616'), (len(Q), 1)); lw = np.interp(f, [.13, .15, .19, .225, .245], [1.0, .75, .62, .85, 1.0]); C = mixc(C, LD, sstep(.0028, .0006, ld / lw + .0003 * h1) * .93 * np.interp(f, [.134, .146, .165, .205, .222], [1., .95, .50, .50, 1.]))
    lk = np.linalg.norm(np.diff(lipc, axis=0), axis=1).cumsum()
    for q_ in S2: cw = lipc[::-1] if q_ > 0 else lipc; sl2 = np.concatenate([[0], np.linalg.norm(np.diff(cw, axis=0), axis=1).cumsum()]); cw = SF.proj(np.stack([np.interp([.001, .008, .016, .025], sl2, cw[:, i]) for i in range(3)], 1) + [0, 0, -.0022], 6); C = mixc(C, LD, sstep(.0014, -.0012, seg_sd(Q, cw, [.0004, .0027, .0023, .0004]) + .0010 * noise(Q, 420) + .0005 * h1) * .86)                          # dark lower lip at the corner of the mouth
    chn = below * sstep(.186, .208, f); d0 = .0014 + .0046 * chn; j_ = ld + .0007 * (hr - .5) + .0005 * fbm(Q, 210, 2)                      # bare dark edge of the lower lip, wide only at the front, then a thin pink line, then white hair
    C = mixc(C, np.tile(lin('#c9b2a6'), (len(Q), 1)), chn * .35); C = mixc(C, np.tile(lin('#a4776a'), (len(Q), 1)), chn * np.exp(-((j_ - d0 - .0020) / .0022) ** 2) * .50); C = mixc(C, np.tile(lin('#2b201e'), (len(Q), 1)), below * sstep(d0 + .0020, d0 - .0022, j_) * (.62 + .30 * chn))
    # ---- eyes: dark rims, moist inner corner
    for q_ in S2:
        a1, a2, r = eye_angles(Q, q_); k = r < .040
        if not k.any(): continue
        c, M, g = eye(q_); rim = np.radians(almond_sd(a1[k], a2[k])) * r[k]; ins = r[k] < ER * HS + .0022; ic = np.exp(-((a1[k] + 48) / 12) ** 2 - ((a2[k] + 7) / 10) ** 2); al = np.maximum(sstep(.0032, .0002, rim - .0016 * ic + .0002 * h1[k]), (rim < 0) * 1.); cc = C[k]; cc = mixc(cc, np.tile(lin('#171212'), (k.sum(), 1)), al * .97); co = np.array([c + M @ (np.array(p_) * HS) for p_ in ((-.0098, -.0022, .0100), (-.0136, -.0046, .0110), (-.0158, -.0062, .0112))]); te = SF.proj(np.array([c + M @ (np.array(p_) * HS) for p_ in ((-.0135, -.0060, .0110), (-.0165, -.0130, .0115), (-.0185, -.0210, .0110), (-.0190, -.0280, .0100))]), 6); co = SF.proj(co, 6); dk = seg_sd(Q[k], co, [.0026, .0017, .0004])
        halo = sstep(.0120, .0008, rim) * (.62 if q_ < 0 else .0) * (1 - bl[k]) * (1 - al) * (.70 + .30 * sstep(8., -8., a2[k])); cc = mixs_(cc, np.tile(lin('#5a4a45'), (k.sum(), 1)), halo * (.55 + .55 * hr[k]))
        if q_ > 0: low = sstep(2., -8., a2[k]); cc = mixc(cc, np.tile(lin('#43383a'), (k.sum(), 1)), al * .12); cc = mixc(cc, np.tile(lin('#746a6e'), (k.sum(), 1)), np.exp(-((rim - .0010) / .0009) ** 2) * (.04 + .24 * low)); cc = mixc(cc, np.tile(lin('#4a3c36'), (k.sum(), 1)), np.exp(-((rim - .0052) / .0026) ** 2) * (.14 + .24 * hr[k]))
        if q_ < 0: cc = mixc(cc, np.tile(lin('#b08a7c'), (k.sum(), 1)), sstep(.0130, .0010, seg_sd(Q[k], co + [0, 0, -.004], [.001, .001, .001])) * .36 * (1 - al))
        if q_ < 0: cc = mixc(cc, np.tile(lin('#8c6554'), (k.sum(), 1)), sstep(.0085, -.0040, seg_sd(Q[k], te, [.0026, .0028, .0024, .0010]) + .0013 * h1[k]) * .52 * (1 - al))                 # darker hair below the inner corner of the eye
        cc = mixc(cc, np.tile(lin('#3a2c29'), (k.sum(), 1)), sstep(.0036, -.0008, dk + .0005 * h1[k]) * (.50 if q_ < 0 else .25) * (1 - al)); cc = mixc(cc, np.tile(lin('#8b7a76'), (k.sum(), 1)), np.exp(-((r[k] - ER * HS * 1.045) / .0008) ** 2) * sstep(.0006, -.0006, rim) * sstep(4., -10., a2[k]) * .34)                 # shadow of the inner corner, moist line on the lower lid
        C[k] = cc
    # ---- ears: thin hair and skin on the inside; pads
    inside = (lab == 3) | (lab == 5); C[inside] = mixc(C[inside], np.tile(lin('#5e4640'), (inside.sum(), 1)), .55 * sstep(-.2, .5, fbm(Q[inside], 40, 2)) + .15)
    out_ = (lab == 2) | (lab == 4); drm = np.minimum(cKDTree(z['RIM']).query(Q, distance_upper_bound=.02)[0], .02); C = mixs_(C, np.tile(lin('#4b4443'), (len(Q), 1)), out_ * (.10 + .30 * hr) * sstep(.735, .665, Q[:, 2])); C = mixs_(C, np.tile(lin('#6f6461'), (len(Q), 1)), (out_ | inside) * np.exp(-(drm / .0021) ** 2) * (.22 + .50 * hr))      # frosted hair on the flap, light edge
    pdv = np.full(len(Q), 9.); low_ = Q[:, 2] < .016
    for q_ in S2:
        for n_ in PAWS: k = low_ & (Q[:, 0] * q_ > 0) & ((Q[:, 1] < 0) == (n_ == 'fpaw')); pdv[k] = pads(Q[k], q_, n_)
    und_ = sstep(-.20, -.60, NH[:, 2]) * low_; pad = sstep(.0012, -.0010, pdv + .0008 * noise(Q, 300)) * und_; C = mixc(C, np.tile(lin('#a3958b'), (len(Q), 1)), und_ * .55); C = mixc(C, lin('#2c2626') * (1 + .25 * noise(Q, 900))[:, None], pad)
    TV = np.concatenate(toe_valleys()); dv, iv = cKDTree(TV).query(Q, distance_upper_bound=.012); dv = np.minimum(dv, .012); ft = (iv % 60) / 59.; gro = sstep(.0030, .0002, dv + .0006 * h1) * (1 - .72 * ft) * (Q[:, 2] < .075); C = mixc(C, np.tile(lin('#4a403e'), (len(Q), 1)), gro * .78)
    C *= (.62 + .38 * np.clip(AO / .85, 0, 1) ** 1.2)[:, None]; 
    # free square of the atlas for the claws: horn, dark at the root, paler at the tip
    from scipy.ndimage import uniform_filter
    kq = SZ // 40; fr_ = uniform_filter(m.astype(np.float32), kq + 16, mode='constant', cval=1.) < 1e-6; yy, xx = np.nonzero(fr_); j_ = np.argmax(xx + yy); cy, cx = yy[j_], xx[j_]; np.savez(A + '/cache/claw_uv.npz', r=np.array([(cx - kq / 2 + 4) / SZ, 1 - (cy + kq / 2 - 4) / SZ, (kq - 8) / SZ, (kq - 8) / SZ])); cimg = put(m, C); nk = 2 * (kq // 2); sl_ = (slice(cy - nk // 2, cy + nk // 2), slice(cx - nk // 2, cx + nk // 2)); pu, pv = np.meshgrid(np.clip((np.arange(nk) + .5 - 4) / (kq - 8), 0, 1), np.clip((nk - np.arange(nk) - .5 - 4) / (kq - 8), 0, 1)); ramp = lambda t, *q: np.stack([np.interp(t, [a_ for a_, _ in q], [lin(c_)[i] for _, c_ in q]) for i in range(3)], -1)
    pc_ = np.where((pu < .5)[..., None], ramp(pv, (0, '#393130'), (.6, '#5a4f4a'), (1, '#7d7067')), np.where((pv < .5)[..., None], ramp(pv / .46, (0, '#171212'), (.10, '#231b19'), (.30, '#6f625b'), (.62, '#94877e'), (1, '#5b4f49')), ramp((pv - .54) / .46, (0, '#141010'), (.2, '#1b1616'), (.6, '#262020'), (1, '#181414')))); cimg[sl_] = pc_; save('coat_c', srgb(cimg)); log('colour')
    np.savez(COL, bl=bl, a=a, ld=ld, lo=lo, pad=pad, gro=gro, body_=body_, AO=AO, c=np.array([cy, cx]))
    if 'paint' in sys.argv: sys.exit()
else: cz_ = np.load(COL); bl, a, ld, lo, pad, gro, body_, AO = [cz_[k_] for k_ in ('bl', 'a', 'ld', 'lo', 'pad', 'gro', 'body_', 'AO')]; kq, nk, sl_, (pu, pv) = claw(int(cz_['c'][0]), int(cz_['c'][1]))
# ---- normals: sculpture + hair relief
dark = np.maximum(bl, a * .8); lid_ = np.zeros(len(Q))
for q_ in S2: a1, a2, r = eye_angles(Q, q_); k = r < .030; lid_[k] = np.maximum(lid_[k], sstep(.0040, .0014, np.abs(np.radians(almond_sd(a1[k], a2[k]))) * r[k]))
eps = .00045
def hh(R_): return .62 * sum(noise(R_ + D * s, 900, (31.7, 17.3, 5.1)) for s in np.linspace(-.004, .004, 5)) / 2.2 + 1.3 * sum(noise(R_ + D * s, 330, (11.1, 7.7, 2.9)) for s in np.linspace(-.008, .008, 5)) / 2.2 + 1.5 * body_ * sum(noise(R_ + D * s, 190, (5.1, 1.7, 8.3)) for s in np.linspace(-.012, .012, 5)) / 2.2
side = np.cross(NH, D); gr = (hh(Q + side * eps) - hh(Q - side * eps)) / (2 * eps); amp = .00016 * (1 - .35 * face) * (1 + (.7 + .8 * face) * dark) * np.where(lab >= 11, .3, 1.) * np.where(sstep(.0030, .0013, ld) > .3, .2, 1); nt = nrm(NH - side * np.clip(gr * amp, -.45, .45)[:, None]); Tn, Bn = frame(V, T, uv, t, NL); tnm = tangent_normal(nt, NL, Tn, Bn); im = put(m, tnm); im[sl_] = (0, 0, 1.); im = nrm(half(im)); save('coat_n', im * .5 + .5)
soft_ = np.zeros(len(Q))
for q_ in S2: c_ = eye(q_)[0]; soft_ = np.maximum(soft_, np.maximum(sstep(.030, .008, np.linalg.norm(Q - hc((q_ * .0560, .0700, .1040))[0], axis=1)), .8 * sstep(.044, .022, np.linalg.norm(Q - c_, axis=1))))
ro = .65 - .04 * dark + (.10 + .12 * dark) * (.5 - h) + .04 * lo + .17 * soft_ * dark; ro = ro * (1 - pad) + .76 * pad; ro = ro - .16 * sstep(.0030, .0013, ld); orm = np.stack([np.clip(AO / .92, 0, 1) * (1 - dark * (1 - (.40 + .42 * h))) * (1 - .80 * lid_) * (1 - .55 * gro) * (1 - .35 * soft_ * dark), np.clip(ro + .16 * lid_, .4, .88), np.zeros(len(Q))], 1); oi = put(m, orm); oi[sl_] = np.where((pu < .5)[..., None], (1., .42, 0), (.45, .74, 0)); save('coat_orm', half(oi))      # the black coat shows less of the sky: streaks of sheen instead of a haze; log('normal and roughness')

# ================================================================ nose
NV, NT, NN = z['NV'], z['NT'], z['NN']; Nf = load('nose'); cN = np.array(H(0, .2215, .0020))
def nose_uv(V): d = nrm(V - cN); th = np.arccos(np.clip(-d[:, 1], -1, 1)); r = th / np.radians(125); q = nrm(np.stack([d[:, 0], d[:, 2] + 1e-9], 1)); return .5 + .49 * r[:, None] * q
nuv = nose_uv(NV)[NT]; np.savez(A + '/cache/nose_uv.npz', uv=nuv); m, t, b = uvraster(nuv, 512); P = (NV[NT[t]] * b[:, :, None]).sum(1); NL = nrm((NN[NT[t]] * b[:, :, None]).sum(1)); Q = project(Nf, P, 2, .0008); NH = normal(Nf, Q, .0008)[0]; x, f, u = Hinv(Q)
peb = .55 * spots(Q, .0012, .0005, .0008, .9, 4.); N0 = grid_nose(.0008); nose(N0, False); hole = sstep(.0007, .0026, -sample(N0, Q)); ao = np.clip(1 - 6 * np.clip(.004 - sample(Nf, Q + NH * .004), 0, 1) / .004 * .12, .3, 1); C = mixc(np.tile(lin('#1d1a1b'), (len(Q), 1)), np.tile(lin('#322d2e'), (len(Q), 1)), peb); C = mixc(C, np.tile(lin('#070506'), (len(Q), 1)), np.clip(hole * 1.2, 0, 1)); C *= ao[:, None]; save('nose_c', srgb(put(m, C)))
e1 = nrm(np.cross(NH, np.tile([0, 0, 1.], (len(NH), 1)))); e2 = np.cross(NH, e1); e_ = .0002; g1 = (spots(Q + e1 * e_, .0012, .0005, .0008, .9, 4.) - spots(Q - e1 * e_, .0012, .0005, .0008, .9, 4.)) / (2 * e_); g2 = (spots(Q + e2 * e_, .0012, .0005, .0008, .9, 4.) - spots(Q - e2 * e_, .0012, .0005, .0008, .9, 4.)) / (2 * e_); nt = nrm(NH - (e1 * g1[:, None] + e2 * g2[:, None]) * .00006); Tn, Bn = frame(NV, NT, nuv, t, NL); save('nose_n', nrm(put(m, tangent_normal(nt, NL, Tn, Bn))) * .5 + .5); save('nose_orm', half(put(m, np.stack([ao * (1 - .92 * hole), .40 + .16 * peb + .58 * hole, 0 * ao], 1)))); log('nose')

# ================================================================ eyes: polar map around the gaze, 0..100 degrees
W_ = 512; yy, xx = np.mgrid[0:W_, 0:W_]; X = (xx + .5) / W_ * 2 - 1; Y = 1 - (yy + .5) / W_ * 2; r = np.hypot(X, Y); th = r * 100; ph = np.arctan2(Y, X); PQ = np.stack([np.cos(ph) * 2.2, np.sin(ph) * 2.2, th * .012], -1).reshape(-1, 3)
fib = (noise(PQ, 9) * .6 + noise(PQ, 21) * .4).reshape(W_, W_); IR, PU = 43., 20.5
def eyetex(s):
    c, M, g = eye(s); gz = g / np.linalg.norm(g); rgt = nrm(np.cross((0, 0, 1.), gz)); up = np.cross(gz, rgt); d = gz * np.cos(np.radians(th))[..., None] + (rgt * np.cos(ph)[..., None] + up * np.sin(ph)[..., None]) * np.sin(np.radians(th))[..., None]        # direction in world space; texture x = to the dog's left
    k = np.clip((th - PU) / (IR - PU), 0, 1); iris = lin('#44291a') * (1 - k[..., None]) + lin('#24160f') * k[..., None]; iris = iris * (1 + .34 * fib * (1 - .4 * k))[..., None]; iris = iris * (1 - .72 * sstep(.72, 1.0, k))[..., None]; iris = iris * (1 - .45 * sstep(.16, .0, k))[..., None]; wht = np.array(lin('#241b19')) * (1 + .15 * fib)[..., None]; C = np.where((th < IR)[..., None], iris, wht); e = sstep(IR - 2.5, IR + 2.5, th)[..., None]; C = C * (1 - e) + wht * .55 * e; C = C * sstep(PU - 1.6, PU + 1.4, th + .8 * fib)[..., None] + lin('#050404') * (1 - sstep(PU - 1.6, PU + 1.4, th + .8 * fib))[..., None]
    q = d @ M; a = np.degrees(np.arctan2(q[..., 0], q[..., 2])); b = np.degrees(np.arcsin(np.clip(q[..., 1], -1, 1))); uu, ll = almond(a); sh = sstep(-3, 26, uu - b); C = C * (.26 + .74 * sh)[..., None] * (.55 + .45 * sstep(-2, 9, b - ll))[..., None]                                     # shadow of the lids
    hx_, hy_ = -9.5, 11.; dh = np.hypot(th * np.cos(ph) - hx_, th * np.sin(ph) - hy_); C = C + sstep(4.4, 1.4, dh)[..., None] * .80 * np.array([1, .98, .94]); dh = np.hypot(th * np.cos(ph) - 10, th * np.sin(ph) + 11); C = C + (np.exp(-(dh / 8) ** 2) * sstep(PU - 1., PU + 6., th))[..., None] * lin('#7d5436') * .34; return srgb(C)
save('eyes', np.concatenate([eyetex(1), eyetex(-1)], 1)); log('eyes')                                                   # left half: his left eye
