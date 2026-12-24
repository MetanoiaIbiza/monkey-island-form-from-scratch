# common parts of the upper body garments: simulation pose, colliders, start placement of pattern pieces around the body
from base_data import *
from cloth import *
from shirt_art import SLEEVE
ARM = 28.                                   # upper arms are lowered by this angle for the simulation (idle: 35)
def sim_pose(B): return pose_mats(B, {'upperarm_l': rot_y(ARM), 'upperarm_r': rot_y(-ARM)})
LO, HI, HH = (-.47, -.29, .74), (.47, .25, 1.67), .006

def smooth_body(B, co, it=6):
    """relax small skin detail (the cloth never follows it)"""
    n = len(co); E = np.concatenate([B.tri[:, [0, 1]], B.tri[:, [1, 2]], B.tri[:, [2, 0]]]); E = np.unique(np.sort(E, 1), axis=0); A = sparse.csr_matrix((np.ones(len(E) * 2), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(n, n)); d = np.asarray(A.sum(1)).ravel(); d[d == 0] = 1
    x = co.copy()
    for k in range(it):
        for lam in (.5, -.52): x = x + lam * ((A @ x) / d[:, None] - x)
    x[~B.isbody] = co[~B.isbody]; return x

def arm_frame(M, B, side):
    s = 'l' if side > 0 else 'r'; a = lambda b: (M[B.bi[b]] @ np.r_[B.rest[b][:3, 3], 1])[:3]; A0, A1 = a('upperarm_' + s), a('lowerarm_' + s); d = A1 - A0; d /= np.linalg.norm(d); f = np.array([0, -1., 0]); f -= f @ d * d; f /= np.linalg.norm(f); lat = np.cross(f, d) * side; lat *= np.sign(lat[0] * side); return A0, d, f, lat   # joint, along the arm, forward, lateral

CROOK = .024                                # so far the sleeve hem is pushed up in the crook of the elbow
def crook(an):
    """0..1 over the angle around the arm (radians, 0 = outer side, 90 degrees = front): where the bent forearm pushes the sleeve up"""
    t = np.clip((92 - np.abs(np.degrees(an) - 85)) / 50, 0, 1); return t * t * (3 - 2 * t)

def arm_along(M, B, P):
    """distance along the upper arm and the limit above which its skin is hidden (about 3 cm inside the sleeve hem, which hangs lower on the inner side)"""
    o, li = np.zeros(len(P)), np.zeros(len(P))
    for s_ in (1, -1):
        j, d, f, lat = arm_frame(M, B, s_); q = P - j; a = q @ d; r = q - a[:, None] * d; an = np.arctan2(r @ f, r @ lat); m = P[:, 0] * s_ > 0; o[m] = a[m]; li[m] = (SLEEVE + .008 - .008 * np.cos(an) - CROOK * crook(an))[m]
    return o, li

def armpit(sdf, c=(.236, -.020, 1.276), rad=(.050, .095), sig=.022, off=.010):
    """fills the narrow crease between arm and chest: the cloth stays below it instead of being caught in it"""
    bl = sdf.blur(sig).g - np.float32(off); ax = [sdf.org[k] + np.arange(sdf.g.shape[k]) * sdf.h for k in range(3)]; X, Y, Z = np.meshgrid(*ax, indexing='ij'); d = np.sqrt((np.abs(X) - c[0]) ** 2 + ((Y - c[1]) * .8) ** 2 + (Z - c[2]) ** 2); w = np.clip((rad[1] - d) / (rad[1] - rad[0]), 0, 1); w = (w * w * (3 - 2 * w)).astype('f4'); return SDF(sdf.org, sdf.h, sdf.g * (1 - w) + np.minimum(bl, sdf.g) * w)

def gap_field(B, body):
    """field between arms and torso: negative = nearer to the torso, positive = nearer to the arm (about metres in the gap)"""
    arm = B.W[:, [i for b, i in B.bi.items() if b.split('_')[0] in ('upperarm', 'lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb')]].sum(1); N = vert_normals(body, B.tri); a = arm[B.tri].mean(1) > .5; A, T = make_sdf(body, B.tri[a], LO, HI, HH, N=N), make_sdf(body, B.tri[~a], LO, HI, HH, N=N); return SDF(A.org, A.h, (.5 * (T.g - A.g)).astype('f4')).blur(.004)

def trousers_sdf(extra=.0045):
    """collider of trousers, belt and buckle for the upper garments. extra: cloth distance above the belt"""
    d = np.load('tmp/trousers_hi.npz'); x, q = d['x'], d['vid'][d['qn']]; T = np.concatenate([q[:, [0, 1, 2]], q[:, [0, 2, 3]]]); s = make_sdf(x, T, LO, HI, HH); ax = [s.org[k] + np.arange(s.g.shape[k]) * HH for k in range(3)]; z = ax[2]; top = np.clip((z - .978) / .012, 0, 1); rel = np.zeros(180)
    if os.path.exists('tmp/fin_trousers.npz'):          # height of belt, loops and buckle above the cloth, per direction (2 degrees)
        f = np.load('tmp/fin_trousers.npz'); P = sample_tris(f['V'], f['V'] * 0 + 1, f['T'], .004)[0]; P = P[(P[:, 2] > .985) & (P[:, 2] < 1.036)]; D = s(P)[0]; k = ((np.degrees(np.arctan2(P[:, 0], -(P[:, 1] + .02))) + 180) / 2).astype(int) % 180; np.maximum.at(rel, k, np.clip(D, 0, .016)); from scipy.ndimage import maximum_filter1d, gaussian_filter1d; rel = gaussian_filter1d(maximum_filter1d(rel, 5, mode='wrap'), 1.2, mode='wrap')
    X, Y = np.meshgrid(ax[0], ax[1], indexing='ij'); k = ((np.degrees(np.arctan2(X, -(Y + .02))) + 180) / 2); i = np.floor(k).astype(int) % 180; w = k - np.floor(k); h = rel[i] * (1 - w) + rel[(i + 1) % 180] * w
    s.g = s.g - ((h + extra)[:, :, None] * top[None, None]).astype('f4'); s.g[:, :, z > 1.044] = np.maximum(s.g[:, :, z > 1.044], .03); return s

def corridor(x, grow=.003, reach=.075):
    """which points lie under a leather strap: (inside 0..1, slack of the strap at this place)"""
    d = np.load('tmp/straps_path.npz'); ins = np.zeros(len(x)); hgt = np.zeros(len(x))
    for k in range(int(d['n'])):
        P, w = d[f'P{k}'], d[f'w{k}']; q = np.linspace(0, len(P) - 1, (len(P) - 1) * 4 + 1); P = np.stack([np.interp(q, np.arange(len(P)), P[:, a]) for a in range(3)], 1); w = np.interp(q, np.arange(len(w)), w); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); D, i = cKDTree(P).query(x); v = x - P[i]; c = P - [0, -.02, 0]; N = c * [1, 1, 0]; N[:, 2] = np.clip((P[:, 2] - 1.42) / .10, 0, 1) * .25; N -= (N * T).sum(1, keepdims=True) * T; N /= np.linalg.norm(N, axis=1, keepdims=True); Bn = np.cross(T, N); lat = np.abs((v * Bn[i]).sum(1)); h = (v * N[i]).sum(1); t = np.clip((w[i] + grow + .004 - lat) / .004, 0, 1) * (D < reach) * (np.abs(h) < reach * .9); e = np.interp(q, np.arange(len(d[f'e{k}'])), d[f'e{k}']); m = t > ins; ins[m] = t[m]; hgt[m] = e[i][m]
    return ins, hgt

def dome(px, pz, front, w, a, bf, bb, yc=-.025, z0=1.36, hps=(.088, 1.55), tip=(.226, 1.492), up=.012, ysh=-.018):
    """start position of a torso pattern point (px >= 0 half width coordinate, pz height)"""
    phi = np.clip(px / w, 0, 1.15) * np.pi / 2; x = a * np.sin(phi); b = bf if front else -bb
    zs = np.interp(x, [0, hps[0], tip[0], .3], [hps[1] + .01, hps[1], tip[1], tip[1] - .05]) + up; t = np.clip((pz - z0) / (zs - z0), 0, 1); z = np.where(pz > z0, z0 + (zs - z0) * np.sin(t * np.pi / 2), pz); k = np.where(pz > z0, np.cos(t * np.pi / 2), 1.)
    y = yc - b * np.cos(phi); y = ysh + (y - ysh) * k; return np.stack([x, y, z], -1)

def sleeve_start(A0, d, f, lat, hole, nv, s_lat, s_med, R):
    """start tube of a sleeve: from the armhole loop (points from the back underarm over the shoulder to the front underarm) to a tilted ring around the arm; returns (nu+1, nv+1, 3), row 0 = hem"""
    u = arclen(hole); u = u / u[-1]; th = u * 2 * np.pi; r = -np.cos(th)[:, None] * lat + np.sin(th)[:, None] * -f; s = s_med + (s_lat - s_med) * (.5 - .5 * np.cos(th))
    ring = A0 + s[:, None] * d + R * r; k = np.linspace(0, 1, nv + 1)[None, :, None]; bul = np.sin(k * np.pi) * .012 * r[:, None]; return ring[:, None] * (1 - k) + hole[:, None] * k + bul

def skin_parts(B, M, sleeve=.62):
    """head, neck, forearms and hands of the posed body for previews (never the dressed regions)"""
    arm = B.W[:, [i for b, i in B.bi.items() if b.split('_')[0] in ('lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb')]].sum(1); hd = B.W[:, [B.bi['head'], B.bi['neck_01']]].sum(1); ok = B.isbody & ((arm > .75) | (hd > .8)); x = lbs(B.co, B.W, M); t = B.tri[ok[B.tri].all(1)]; return x, t

def save_hi(path, m, x, r, **kw):
    np.savez_compressed(path, x=x, uvn=m.uvn, vid=m.vid, qn=m.qn, qpiece=m.qpiece, names=np.array([p['name'] for p in m.p]), shapes=np.array([p['ids'].shape for p in m.p]), offs=np.array([p['ids'][0, 0] for p in m.p]), flips=np.array([p['flip'] for p in m.p]), r=r, **kw)
def hi_part(m, x, name, color, **kw):
    """preview part with split uv"""
    V = x[m.vid]; T = np.concatenate([m.qn[:, [0, 1, 2]], m.qn[:, [0, 2, 3]]]); Tw = m.vid[T]; N = vert_normals(x, Tw)[m.vid]; return dict(name=name, V=V, T=T, N=N, UV=m.uvn, color=color, **kw)
