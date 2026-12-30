# engraver.py: turns a scene of simple 3D things into a copper engraving. Every line is a real stroke with its own path, swelling width and moment in time.
# The order of work: 1. what stands at each place (geometry) 2. how dark it is (one strong light from the upper left, open sky, local colour) 3. in every region a calm direction for the lines and an even spacing (poisson) 4. the lines: one direction in half light, a second and a third in the shadows, dashes and dots towards the light 5. outlines, heavy on the shadow side, thin or broken in the light 6. the moment of every stroke 7. ink
import numpy as np, ctypes as C, os, math, sys, time, hashlib, pickle; np.seterr(all="ignore")
from scipy import ndimage as ND
from PIL import Image
from geo import *
HERE = os.path.dirname(os.path.abspath(__file__)); WIP = os.environ.get('PLATE_WIP', os.path.join(HERE, 'wip')); SO = os.path.join(WIP, 'engrave.so')
if not os.path.exists(SO) or os.path.getmtime(SO) < os.path.getmtime(HERE + '/engrave.c'): os.makedirs(WIP, exist_ok=True); os.system(f'gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC -w {HERE}/engrave.c -o {SO} -lm')
L = C.CDLL(SO); L.bvh_new.restype = C.c_void_p; T0 = time.time()
def ptr(a): return None if a is None else a.ctypes.data_as(C.c_void_p)
def f4(a): return np.ascontiguousarray(a, np.float32)
def i4(a): return np.ascontiguousarray(a, np.int32)
def u1(a): return np.ascontiguousarray(a, np.uint8)
def log(*a): print(f'{time.time() - T0:6.1f}s', *a, flush=True)
W, GS, RS = int(os.environ.get('PLATE_W', 1400)), 2, 3      # size of the picture; how much finer the geometry is looked at; how much finer the ink is drawn
KD = float(os.environ.get('PLATE_D', 1.12)); U = W / 1400                               # scenes are always written for 1400 units, whatever the size; line distances and widths are in real pixels, so a smaller plate gets coarser lines
STYLE = dict(g='main', alb=.95, dir=('ring', (0, 1, 0)), d=6.6, sm=5, x=58, x3=-48, l2=.46, l3=.74, gain=1., bias=0., gam=1., amb=.30, refl=.16, key=1., c=1., ci=.75, edge=.7, jump=5., halo=1., wmax=.52, hand=1., tone=None, merge=False, hatch=True, dash=1., lost=1., cast=True, sharp=False, self_halo=True, inside=None, phi=None)
class Cam:
    def __init__(s, pos, at, fov=40., up=(0, 1, 0), shift=(0, 0)):
        """fov: degrees across the whole square picture; shift: moves the picture (in pixels) without turning the camera"""
        s.p = V(*pos); f = nrm(V(*at) - s.p); r = nrm(np.cross(f, V(*up))); s.R = np.stack([r, np.cross(r, f), f]); s.f = W / 2 / math.tan(math.radians(fov) / 2); s.c = (W / 2 + shift[0] * U, W / 2 + shift[1] * U)
    def view(s, P): return (np.asarray(P, float) - s.p) @ s.R.T
    def proj(s, P): q = s.view(P); z = np.maximum(q[..., 2], 1e-6); return np.stack([s.c[0] + s.f * q[..., 0] / z, s.c[1] - s.f * q[..., 1] / z, q[..., 2]], -1)
    def ray(s, x, y): """the way through a picture point (in units)"""; return nrm(np.stack([(np.asarray(x, float) * U - s.c[0]) / s.f, -(np.asarray(y, float) * U - s.c[1]) / s.f, np.ones(np.shape(x))], -1) @ s.R)
    def at(s, P): """where a place in space stands in the picture (in units) and how far away it is"""; q = s.proj(P); return q * [1 / U, 1 / U, 1]
    def back(s, x, y, z): """the place in space at distance z behind the picture point"""; return s.p + np.stack([(np.asarray(x, float) * U - s.c[0]) / s.f * z, -(np.asarray(y, float) * U - s.c[1]) / s.f * z, np.ones(np.shape(x)) * z], -1) @ s.R
    def world(s, d): """a direction given as (right, up, towards us)"""; d = V(*d); return nrm(np.array([d[0], d[1], -d[2]]) @ s.R)
class Scene:
    def __init__(s, name, cam, sun=(-.62, .62, .48), expo=1.5): s.name, s.cam, s.expo = name, cam, expo; s.sun = cam.world(sun); s.sun2 = nrm(np.array([sun[0], -sun[1]])); s.fire = None; s.st, s.obj, s.lines, s.inks, s.groups, s.sky, s.seed = {}, [], [], [], [], None, 1; s.alpha = {}
    def style(s, part, base=None, **k): s.st[part] = {**STYLE, **(s.st[base] if base else {}), **k}; return s
    def add(s, m, part, **k):
        """a mesh as one object; k changes the style for this one only"""
        if part not in s.st: s.style(part)
        if len(m.p): s.obj.append((m, part if not k else s._own(part, k))); return s
    def _own(s, part, k): n = f'{part}*{len(s.st)}'; s.st[n] = {**s.st[part], **k}; return n
    def line(s, P, w=1.1, part=None, g=None, lift=.004, taper=(.5, .5), over=0., vis=True, t=None, hand=1., tone=0.): """a line in space, hidden where something stands in front. w: width in pixels (one or per point); over: width of the clean border that sets it free from what is behind; lift: how much (share of the distance) it may lie behind a surface and still be seen"""; s.lines.append(dict(P=np.asarray(P, float), w=w, g=g or (s.st[part]['g'] if part else 'main'), lift=lift, taper=taper, over=over, vis=vis, t=t, hand=hand, tone=tone)); return s
    def ink(s, p, w=1.1, g='main', taper=(.6, .6), over=0., z=None, erase=False, hand=1., t=None, late=False): """a stroke straight on the picture; z: hidden where something stands nearer than this"""; s.inks.append(dict(p=np.asarray(p, float), w=w, g=g, taper=taper, over=over, z=z, erase=erase, hand=hand, t=t, late=late)); return s
# ------------------------------------------------------------------ 1. geometry
def geometry(sc):
    n = W * GS; cam = sc.cam; P = np.concatenate([m.p for m, _ in sc.obj]); ob = np.repeat(np.arange(len(sc.obj)), [len(m.p) for m, _ in sc.obj]); N = np.concatenate([m.n for m, _ in sc.obj]); G = np.concatenate([m.g if m.g is not None else np.zeros_like(m.p) for m, _ in sc.obj]); UV = np.concatenate([m.uv if m.uv is not None else np.zeros((len(m.p), 3, 2)) for m, _ in sc.obj]); tt = np.full(len(P), -1, np.int32); texs, to, tw, th, k = [], [], [], [], 0
    for i, (m, _) in enumerate(sc.obj):
        a = getattr(m, 'hole', None)
        if a is not None: tt[ob == i] = len(to); to.append(k); tw.append(a.shape[1]); th.append(a.shape[0]); texs.append(u1(a).reshape(-1)); k += a.size
    q = cam.proj(P); ok = (q[..., 2] > .02).all(1); q2 = q.copy(); q2[~ok] = 0; q2[~ok, :, 2] = 1; q2[~ok, :, 0] = -1e6; xy = f4(q2[..., :2] * GS); z = f4(q2[..., 2]); tid = np.empty((n, n), np.int32); b0, b1, zb = [np.empty((n, n), np.float32) for _ in range(3)]
    L.raster(n, n, len(P), ptr(xy), ptr(z), ptr(tt), ptr(f4(UV)), ptr(np.concatenate(texs) if texs else u1([0])), ptr(i4(to or [0])), ptr(i4(tw or [1])), ptr(i4(th or [1])), ptr(tid), ptr(b0), ptr(b1), ptr(zb)); oid = np.where(tid >= 0, ob[np.maximum(tid, 0)], -1).astype(np.int32)
    fn = nrm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])); return dict(P=P, N=N, G=G, UV=UV, ob=ob, fn=fn, tid=tid, b0=b0, b1=b1, z=zb, oid=oid)
def sample(gb, A, st=GS, ty=float):
    """values of the corners A (t, 3, k) at every pixel of the picture"""
    t = gb['tid'][::st, ::st]; m = t >= 0; b0, b1 = gb['b0'][::st, ::st][m], gb['b1'][::st, ::st][m]; a = A[t[m]]; o = np.zeros(t.shape + (A.shape[2],), np.float32); o[m] = a[:, 0] * b0[:, None] + a[:, 1] * b1[:, None] + a[:, 2] * (1 - b0 - b1)[:, None]; return o
# ------------------------------------------------------------------ 2. how dark
def darkness(sc, bv, P, N, eps, o, st, ns=6, na=14):
    """0 = bare paper, 1 = black, for points P with directions N. sun (sc.sunk = its strength) and, at night, a fire (sc.fire = dict(p, r, reach, pow, k))"""
    n = len(P); get = lambda k: np.array([s[k] for s in st], np.float32)[o]; so, ao = np.zeros(n, np.float32), np.ones(n, np.float32); P4, N4, e4 = f4(P), f4(N), f4(eps); far = getattr(sc, 'far', 2.5); key = 0; fi = sc.fire; w = getattr(sc, 'sunk', 0. if fi else 1.)
    if w > 0 or not fi: L.light(bv, n, ptr(P4), ptr(N4), ptr(e4), ptr(f4(sc.sun)), 0, C.c_float(getattr(sc, 'soft', .03)), ns, na, C.c_float(far), ptr(so), ptr(ao)); key = w * np.maximum((N * sc.sun).sum(1), 0) ** .85 * so
    if fi:
        s2, a2 = np.zeros(n, np.float32), np.ones(n, np.float32); L.light(bv, n, ptr(P4), ptr(N4), ptr(e4), ptr(f4(fi['p'])), 1, C.c_float(fi['r']), ns, na if w <= 0 else 0, C.c_float(far), ptr(s2), ptr(a2)); ao = a2 if w <= 0 else ao
        d = np.asarray(fi['p']) - P; r = np.linalg.norm(d, axis=1); nl = (N * d).sum(1) / np.maximum(r, 1e-6); key = key + fi.get('k', 1.) * np.minimum(fi.get('top', 1.6), (fi['reach'] / np.maximum(r, 1e-3)) ** fi.get('pow', 1.1)) * np.maximum(nl * .85 + .15, 0) * s2 * (nl > -.1)
    R = sc.cam.world((.75, -.35, .35)); lum = get('alb') * (get('amb') * ao * (.72 + .28 * N[:, 1]) + get('refl') * ao * np.maximum((N * R).sum(1), 0) + get('key') * key) * sc.expo; sc.lastso = so if w > 0 or not fi else s2; sc.lastao = ao; return np.clip((1 - np.clip(lum, 0, 1) ** get('gam')) * get('gain') + get('bias'), 0, 1)
def tones(sc, gb, F, ns=6, na=14):
    m = F['oid'] >= 0; st = [sc.st[p] for _, p in sc.obj]; cast = np.array([s['cast'] for s in st])[gb['ob']]; bv = C.c_void_p(L.bvh_new(int(cast.sum()), ptr(f4(gb['P'][cast]).reshape(-1)))); D = np.zeros((W, W), np.float32); S, A = np.ones((W, W), np.float32), np.ones((W, W), np.float32); D[m] = darkness(sc, bv, F['P'][m], F['N'][m], F['z'][m] / sc.cam.f * 1.5, F['oid'][m], st, ns, na); L.bvh_free(bv); S[m] = sc.lastso; A[m] = sc.lastao; return D, S, A
# ------------------------------------------------------------------ helpers for lines: x, y, start of every line
def near(a, x, y): return a[np.clip(y.astype(int), 0, W - 1), np.clip(x.astype(int), 0, W - 1)]
def bil(a, x, y): x, y = np.clip(x - .5, 0, W - 1.001), np.clip(y - .5, 0, W - 1.001); i, j = x.astype(int), y.astype(int); f, g = x - i, y - j; return (a[j, i] * (1 - f) + a[j, i + 1] * f) * (1 - g) + (a[j + 1, i] * (1 - f) + a[j + 1, i + 1] * f) * g
def arcs(x, y, st):
    """length along every line and the number of the line for every point"""
    ln = np.repeat(np.arange(len(st) - 1), np.diff(st)); d = np.concatenate([[0], np.hypot(np.diff(x), np.diff(y))]); d[st[:-1][st[:-1] < len(d)]] = 0; c = np.cumsum(d); return c - c[st[:-1]][ln], ln
def normals(x, y, st):
    tx = np.gradient(x); ty = np.gradient(y); a = st[:-1]; b = st[1:] - 1; tx[a] = x[np.minimum(a + 1, b)] - x[a]; ty[a] = y[np.minimum(a + 1, b)] - y[a]; tx[b] = x[b] - x[np.maximum(b - 1, a)]; ty[b] = y[b] - y[np.maximum(b - 1, a)]; l = np.hypot(tx, ty) + 1e-9; return -ty / l, tx / l
def runs(on, st, s):
    """for every point: distance to the beginning and to the end of its unbroken piece, number of the piece"""
    n = len(on); brk = np.ones(n, bool); brk[1:] = on[1:] != on[:-1]; brk[st[:-1]] = True; rid = np.cumsum(brk) - 1; a = np.nonzero(brk)[0]; b = np.concatenate([a[1:], [n]]) - 1; return s - s[a][rid], s[b][rid] - s, rid, s[b] - s[a]
def rnd(i, seed): return (_h(i, seed) + 1) / 2
from geo import _h
def tremble(x, y, st, s, ln, amp, seed):
    """the hand is never quite steady: slow wandering and a fine shiver, different for every line"""
    nx, ny = normals(x, y, st); o = amp * (.62 * noise1(s / 74 + ln * 17.31, seed) + .32 * noise1(s / 23 + ln * 5.77, seed + 1)); return x + nx * o, y + ny * o
# ------------------------------------------------------------------ 3. and 4. shading
def cover(D, l2, l3, wm):
    """how much of the space each of the three directions fills so that together they are as dark as wanted"""
    c1 = np.where(D < .5, D * .92, .46 + (D - .5) * .3); c1 = np.minimum(c1, wm + np.maximum(D - .88, 0) * 1.6); c2 = np.clip((D - l2) / (.95 - l2), 0, 1) * .46 + (D > l2) * .07; c3 = np.clip((D - l3) / (1.02 - l3), 0, 1) * .44 + (D > l3) * .06; return c1, c2 * (D > l2), c3 * (D > l3)
def shade(sc, F, D, seed=3):
    """all shading lines: list of (x, y, r, start, group, layer, object)"""
    st = [sc.st[p] for _, p in sc.obj] + [sc.sky['st'] if sc.sky else {**STYLE, 'hatch': False}]; ns = len(st); oid = np.where(F['oid'] < 0, ns - 1, F['oid']).astype(np.int32); has = np.array([s['hatch'] for s in st]); reg = np.where(has[oid], oid, -1).astype(np.int32); cut = F['cut']; tx, ty = F['tx'], F['ty']; out = []
    sm = np.array([s['sm'] for s in st]);
    for v in sorted(set(sm[has])):      # calm down the directions, each kind of thing with its own patience (sm = radius in pixels)
        it = int(round((v * 2) ** 2)); r2 = np.where((sm[oid] == v) & (reg >= 0), reg, -1).astype(np.int32); a = f4(np.stack([tx, ty]));
        if it: L.blur_reg(W, W, ptr(r2), ptr(cut), 2, ptr(a), it)
        k = r2 >= 0; tx = np.where(k, a[0], tx); ty = np.where(k, a[1], ty)
    l = np.hypot(tx, ty) + 1e-12; tx, ty = tx / l, ty / l; log('directions calm'); dm = F['d']; hm = np.array([s['hand'] for s in st])[oid]; wt = np.ones((W, W), np.float32); fresh = F.get('fresh'); wt = f4(wt)
    L2, L3, WM = [np.array([s[k] for s in st], np.float32)[oid] for k in ('l2', 'l3', 'wmax')]; cs = cover(D, L2, L3, WM); area = np.bincount(oid.ravel(), minlength=ns)
    for la in range(3):
        an = np.radians(np.array([(0, s['x'], s['x3'])[la] for s in st], np.float32))[oid]; c = cs[la]; use = reg.copy(); mx = np.zeros(ns); np.maximum.at(mx, oid.ravel(), c.ravel()); use[(mx < .02)[oid]] = -1
        if not (use >= 0).any(): continue
        ax, ay = tx * np.cos(an) - ty * np.sin(an), tx * np.sin(an) + ty * np.cos(an); d = dm * (1., 1.06, 1.0)[la]; gx, gy = f4(-ay / d), f4(ax / d); phi = np.zeros((W, W), np.float32); L.poisson(W, W, ptr(use), ptr(cut), ptr(gx), ptr(gy), ptr(wt), ptr(phi), 220); la == 0 and [phi.__setitem__(oid == i, q['phi'](F['P'][oid == i], F['xx'][oid == i] / U, F['yy'][oid == i] / U, KD * getattr(sc, 'kd', 1.))) for i, q in enumerate(st) if q.get('phi') is not None and (oid == i).any()]; px = np.zeros_like(phi); py = np.zeros_like(phi); same = (use[:, 1:] == use[:, :-1]) & ((cut[:, :-1] & 1) == 0); dx = np.where(same, phi[:, 1:] - phi[:, :-1], 0); wx = same.astype(np.float32); px[:, 1:] += dx; px[:, :-1] += dx; q = np.zeros_like(phi); q[:, 1:] += wx; q[:, :-1] += wx; px /= np.maximum(q, 1); same = (use[1:] == use[:-1]) & ((cut[:-1] & 2) == 0); dy = np.where(same, phi[1:] - phi[:-1], 0); wx = same.astype(np.float32); q[:] = 0; py[1:] += dy; py[:-1] += dy; q[1:] += wx; q[:-1] += wx; py /= np.maximum(q, 1); sp = 1 / np.maximum(np.hypot(px, py), 1e-3); sp = np.clip(sp, .25 * d, 3 * d); log(f'layer {la + 1} solved')
        for kind, (mul, off) in enumerate(((.5, 0), (.5, .5), (1., .5))):      # even lines, odd lines, lines between them where the spacing gets too wide
            ph = f4(phi * mul + off); mp, ml = 3200000, 300000; xy = np.empty(mp * 2, np.float32); s0 = np.zeros(ml, np.int32); lev = np.zeros(ml, np.int32); r3 = use
            if kind == 2:
                if not (sp > 1.5 * d)[use >= 0].any(): continue
                r3 = np.where(sp > 1.35 * d, use, -1).astype(np.int32)
            n = L.isolines(W, W, ptr(r3), ptr(cut), ptr(ph), ptr(xy), ptr(s0), ptr(lev), mp, ml)
            if n <= 0: continue
            s0 = s0[:n + 1].copy(); lev = lev[:n]; xy = xy[:s0[-1] * 2].reshape(-1, 2).astype(float); x, y = xy[:, 0].copy(), xy[:, 1].copy(); s, ln = arcs(x, y, s0); o = near(oid, x, y); rat = near(sp, x, y) / near(d, x, y); s_eff = near(sp, x, y) * np.where(rat > 1.5, .5, np.where(rat < .6, 2., 1.)); on = np.ones(len(x), bool)
            if kind == 1: on = rat > .6
            if kind == 2: on = rat > 1.5
            sd = seed + la * 11 + kind; cc = bil(c, x, y); lid = lev[ln] * 3 + kind + o * 977; cc = cc * (1 + .16 * noise1(s / 46 + lid * 9.7, sd)) ; cc = np.where(cc > 0, cc + .012 * noise1(s / 15 + lid * 3.3, sd + 5), 0)
            hair = 1.0; w = cc * s_eff; w = np.minimum(w, s_eff * .80)
            # towards the light the line breaks into dashes, then dots, then nothing
            duty = np.clip((cc - .035) / (.135 - .035), 0, 1); per = 19 + 9 * rnd(lid, sd + 7); tri = np.abs(((s + rnd(lid, sd + 8) * 40 + (lev[ln] & 1) * per * .5) / per) % 1 - .5) * 2; dash = np.array([q['dash'] for q in st])[o] > 0; brk = np.where(dash, tri < duty * 1.12, cc > .075); full = duty > .93
            on &= (cc > .035) & (brk | full) & np.array([q['hatch'] for q in st])[o]
            w = np.maximum(w, hair); a, b, rid, rl = runs(on, s0, s); q = rnd(rid, sd + 9); la0 = np.minimum(5 + 16 * q, rl[rid] * .5); lb0 = np.minimum(6 + 20 * rnd(rid, sd + 10), rl[rid] * .5); ends = near(F['rim'], x, y); tp = np.minimum(np.clip((a + .6) / la0, 0, 1) ** .7, np.clip((b + .6) / lb0, 0, 1) ** .7)
            # at an outline a line may end blunt, only free ends are pointed
            ra = np.nonzero(np.concatenate([[True], rid[1:] != rid[:-1]]))[0]; rb = np.concatenate([ra[1:], [len(x)]]) - 1; hardA, hardB = ends[ra][rid] > 0, ends[rb][rid] > 0; ta = np.where(hardA, np.clip((a + 1.6) / 3.2, 0, 1), np.clip((a + .6) / la0, 0, 1) ** .7); tb = np.where(hardB, np.clip((b + 1.6) / 3.2, 0, 1), np.clip((b + .6) / lb0, 0, 1) ** .7); w = w * np.minimum(ta, tb); on &= rl[rid] > 2.2
            r = np.where(on, np.maximum(w, .30) / 2, 0); x, y = tremble(x, y, s0, s, lid, near(hm, x, y) * .34, sd + 20); k = np.ones(len(x), bool); idx = np.arange(len(x)) - s0[:-1][ln]; k = (idx % 2 == 0) | (idx == np.diff(s0)[ln] - 1) | ~full; out.append(pack(x, y, r, s0, ln, k, o, la + 1, lev))
        log(f'layer {la + 1}:', sum(len(q['start']) - 1 for q in out if q['layer'] == la + 1), 'lines')
    return out
def pack(x, y, r, s0, ln, k, o, layer, lev=None):
    n = np.bincount(ln[k], minlength=len(s0) - 1); return dict(x=x[k], y=y[k], r=r[k], start=np.concatenate([[0], np.cumsum(n)]).astype(np.int32), o=o[k], layer=layer, lev=lev)
# ------------------------------------------------------------------ 5. outlines
def smooth_chain(p, sg, closed):
    n = len(p); k = int(sg * 3) + 1; g = np.exp(-.5 * (np.arange(-k, k + 1) / sg) ** 2); g /= g.sum()
    if closed: q = np.concatenate([p[-k:] if k <= n else np.resize(p, (k, 2)), p, p[:k] if k <= n else np.resize(p, (k, 2))])
    else: a = 2 * p[:1] - p[1:k + 1][::-1]; b = 2 * p[-1:] - p[-k - 1:-1][::-1]; a = np.concatenate([np.repeat(a[:1] if len(a) else p[:1], k - len(a), 0), a]); b = np.concatenate([b, np.repeat(b[-1:] if len(b) else p[-1:], k - len(b), 0)]); q = np.concatenate([a, p, b])
    return np.stack([np.convolve(q[:, 0], g, 'valid'), np.convolve(q[:, 1], g, 'valid')], 1)
def outlines(sc, gb, F, D, seed=71):
    n = W * GS; oid, z = gb['oid'], gb['z']; st = [sc.st[p] for _, p in sc.obj] + [dict(STYLE, c=0, ci=0, jump=9, merge=True)]; ns = len(st) - 1; oi = np.where(oid < 0, ns, oid); grp = {p: i for i, p in enumerate(dict.fromkeys(p for _, p in sc.obj))}; part = np.array([grp[p] for _, p in sc.obj] + [-1]); merge = np.array([s['merge'] for s in st]); jm = np.array([s['jump'] for s in st], np.float32)
    fn = gb['fn'].astype(np.float32); t = gb['tid']; tm = np.maximum(t, 0); fnz = fn[tm]; Px = np.zeros((n, n, 3), np.float32); c = sc.cam; yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); X = ((xx + .5) / GS - c.c[0]) / c.f; Y = -((yy + .5) / GS - c.c[1]) / c.f; zz = np.where(t >= 0, z, 0); Px[..., 0] = X * zz; Px[..., 1] = Y * zz; Px[..., 2] = zz; fv = (fnz @ c.R.T.astype(np.float32)); del fnz, xx, yy, X, Y
    def border(ax):
        a = [slice(None), slice(None)]; b = [slice(None), slice(None)]; a[ax] = slice(0, -1); b[ax] = slice(1, None); a, b = tuple(a), tuple(b); oa, ob_ = oi[a], oi[b]; diff = oa != ob_; same_part = (part[oa] == part[ob_]) & merge[oa]; dd = Px[b] - Px[a]; pa = np.abs((fv[a] * dd).sum(-1)); pb = np.abs((fv[b] * dd).sum(-1)); px = np.minimum(zz[a], zz[b]) / (c.f * GS); jump = ~diff & (oa != ns) & (np.minimum(pa, pb) > px * jm[oa] * GS); f = np.zeros((n, n), np.uint8); f[a] = (diff & ~same_part) | jump; k = np.zeros((n, n), np.uint8); k[a] = jump | (diff & same_part); return f, k
    ch, kh = border(1); cv, kv = border(0); F['cutfull'] = (kh, kv); del Px, fv
    ml = 400000; out = np.empty(n * n // 2, np.int32); s0 = np.zeros(ml, np.int32); nl = L.chains(n, n, ptr(ch), ptr(cv), ptr(out), ptr(s0), ml); log('outlines:', nl, 'pieces'); res = []; lt = sc.sun2; lens = np.diff(s0[:nl + 1])
    for l in range(nl):
        if lens[l] < 7: continue
        e = out[s0[l]:s0[l + 1]]; bk = (e >> 30) & 1; q = e & ((1 << 30) - 1); i = q // 2; hor = q & 1; x, y = i % n, i // n      # hor = 0: border between (x, y) and (x + 1, y)
        ax, ay = np.where(hor, x, x + 1), np.where(hor, y + 1, y); bx, by = np.where(hor, x + 1, x + 1), np.where(hor, y + 1, y + 1); px = np.where(bk, bx, ax); py = np.where(bk, by, ay); lx = np.where(bk, ax, bx)[-1]; ly = np.where(bk, ay, by)[-1]; p = np.stack([np.append(px, lx), np.append(py, ly)], 1).astype(float) / GS; closed = np.abs(p[0] - p[-1]).sum() < .01
        A = (y, x); B = (np.where(hor, y + 1, y), np.where(hor, x, x + 1)); za, zb_ = z[A], z[B]; af = za <= zb_; fo = np.where(af, oi[A], oi[B]); bo = np.where(af, oi[B], oi[A]); jumpk = fo == bo; nx = np.where(hor, 0., 1.) * np.where(af, 1, -1); ny = np.where(hor, 1., 0.) * np.where(af, 1, -1); dz = np.abs(za - zb_) / np.minimum(za, zb_)
        # one stroke belongs to one thing
        brk = np.nonzero(fo[1:] != fo[:-1])[0] + 1
        if len(brk):      # specks of one or two pixels do not cut a line
            seg = np.split(np.arange(len(fo)), brk); keep = []
            for sg in seg:
                if len(sg) < 5 and keep: fo[sg] = fo[keep[-1][-1]]; keep[-1] = np.concatenate([keep[-1], sg])
                elif keep and fo[sg[0]] == fo[keep[-1][0]]: keep[-1] = np.concatenate([keep[-1], sg])
                else: keep.append(sg)
        else: keep = [np.arange(len(fo))]
        ps = smooth_chain(p, 3.2 if len(p) > 24 else 1.6, closed)
        for sg in keep:
            if len(sg) < 6: continue
            f = int(np.bincount(fo[sg]).argmax()); s = st[f]
            if f == ns: continue
            nn = smooth_chain(np.stack([nx[sg], ny[sg]], 1), 6, False) if len(sg) > 8 else np.stack([nx[sg], ny[sg]], 1); nn = nrm(nn); li = nn @ lt; sh = np.clip(.5 - .5 * li, 0, 1); inner = jumpk[sg].mean() > .5; w = (s['ci'] if inner else s['c']) * (.55 + 1.25 * sh ** 1.3)
            if inner: w = w * np.clip(.35 + (dz[sg] * F['zref'] ) * 9, .35, 1.15)
            q = ps[sg[0]:sg[-1] + 2]; w = np.append(w, w[-1]); res.append((q[:, 0], q[:, 1], w, f, inner, sh))
    log('outlines:', len(res), 'strokes'); return res
def contour_strokes(sc, F, D, res, seed=91):
    X, Y, R, O, S = [], [], [], [], [0]; st = [sc.st[p] for _, p in sc.obj]
    for i, (x, y, w, f, inner, sh) in enumerate(res):
        s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))]); ln = s[-1]
        if ln < 5: continue
        s_ = st[f]; lid = i * 7 + f; w = w * (1 + .20 * noise1(s / 31 + lid * 3.7, seed) + .08 * noise1(s / 9 + lid, seed + 1)); lost = .60 * s_['lost']; t0 = noise1(s / 38 + lid * 1.9, seed + 2) * .13
        if inner or s_['lost'] > 1: w = np.where(w * (1 + t0) < lost * (.62 if inner else .5), 0, w)
        else: w = np.maximum(w, .85 * min(1, s_['c']))
        a = min(12, ln * .4); fr = .25 if inner else .62; w = w * np.minimum(fr + (1 - fr) * np.clip(s / a, 0, 1), fr + (1 - fr) * np.clip((ln - s) / a, 0, 1)); w = np.where((w > 0) & (w < .7), .7, w); x, y = tremble(x, y, np.array([0, len(x)]), s, np.full(len(x), lid), .30 * s_['hand'], seed + 5); k = np.arange(0, len(x), 3); k = np.unique(np.append(k, len(x) - 1)); X.append(x[k]); Y.append(y[k]); R.append(w[k] / 2); O.append(np.full(len(k), f)); S.append(S[-1] + len(k))
    if not X: return dict(x=np.zeros(0), y=np.zeros(0), r=np.zeros(0), start=np.zeros(1, np.int32), o=np.zeros(0, int), layer=0, lev=None)
    return dict(x=np.concatenate(X), y=np.concatenate(Y), r=np.concatenate(R), start=np.array(S, np.int32), o=np.concatenate(O), layer=0, lev=None)
def space_lines(sc, gb, F, seed=131):
    """lines in space, sharp edges and strokes straight on the picture: list of (x, y, half width, group, over)"""
    n = W * GS; z = gb['z']; out = []; zmin = ND.minimum_filter(z, 3); zmax = np.where(z > 1e29, 1e30, z); zmax = ND.maximum_filter(zmax, 3); todo = list(sc.lines)
    for m, p in sc.obj:
        e = sc.st[p]['edge']
        if e > 0: todo += [dict(P=c, w=1.15 * e, g=sc.st[p]['g'], lift=.0035, taper=(.7, .7), over=0, vis=True, t=None, hand=sc.st[p]['hand'], tone=0, crease=True) for c in m.cl if len(c) > 1]
    for i, q in enumerate(todo):
        P = q['P']; u = sc.cam.proj(P)
        if (u[:, 2] < .02).any(): continue
        d = np.concatenate([[0], np.cumsum(np.hypot(np.diff(u[:, 0]), np.diff(u[:, 1])))]); ln = d[-1]
        if ln < 2.5: continue
        k = max(3, int(ln / 1.4) + 1); v = np.linspace(0, ln, k); x, y = np.interp(v, d, u[:, 0]), np.interp(v, d, u[:, 1]); iz = np.interp(v, d, 1 / u[:, 2]); zz = 1 / iz; w = np.broadcast_to(np.asarray(q['w'], float), len(P)); w = np.interp(v, d, w); ix, iy = np.clip((x * GS).astype(int), 0, n - 1), np.clip((y * GS).astype(int), 0, n - 1); inside = (x > -20) & (x < W + 20) & (y > -20) & (y < W + 20); vis = inside.copy()
        if q['vis']: vis &= zz <= zmax[iy, ix] * (1 + q['lift']) if not q.get('crease') else zz <= zmin[iy, ix] * (1 + q['lift']) + (zmax[iy, ix] - zmin[iy, ix] > 0) * 0
        if q.get('crease'): vis |= inside & (zz <= z[iy, ix] * (1 + q['lift']))
        if q.get('tone', 0) > 0: dd = F['D'][np.clip(y.astype(int), 0, W - 1), np.clip(x.astype(int), 0, W - 1)]; w = np.where(dd > q['tone'], w * (.72 + .75 * dd), 0)      # only where it is darker than tone
        w = np.where(vis, w, 0); piece(out, x, y, w, v, q, i, seed)
    for i, q in enumerate(sc.inks):
        p = q['p'] * U; d = np.concatenate([[0], np.cumsum(np.hypot(np.diff(p[:, 0]), np.diff(p[:, 1])))]); ln = d[-1]; k = max(2, int(ln / 1.6) + 1); v = np.linspace(0, ln, k); x, y = np.interp(v, d, p[:, 0]), np.interp(v, d, p[:, 1]); w = np.interp(v, d, np.broadcast_to(np.asarray(q['w'], float), len(p)))
        if q['z'] is not None: ix, iy = np.clip((x * GS).astype(int), 0, n - 1), np.clip((y * GS).astype(int), 0, n - 1); w = np.where(z[iy, ix] < q['z'], 0, w)
        piece(out, x, y, w, v, q, 5000 + i, seed)
    log('free lines:', len(out)); return out
def piece(out, x, y, w, v, q, i, seed):
    on = w > 0
    if not on.any(): return
    e = np.nonzero(np.diff(np.concatenate([[0], on.astype(int), [0]])))[0]; last = None; rs = []
    for a, b in zip(e[::2], e[1::2]):      # gaps of a few pixels are closed
        if rs and v[a] - v[rs[-1][1] - 1] < 4: rs[-1][1] = b
        else: rs.append([a, b])
    for a, b in rs:
        if v[b - 1] - v[a] < 2.2: continue
        s = v[a:b] - v[a]; ln = s[-1]; ww = np.where(w[a:b] > 0, w[a:b], w[a:b].max()); ta, tb = q['taper']; L0 = min(16, ln * .45); free_a, free_b = a == 0, b == len(x); ta = ta if free_a else .8; tb = tb if free_b else .8; ww = ww * np.minimum(ta + (1 - ta) * np.clip(s / L0, 0, 1), tb + (1 - tb) * np.clip((ln - s) / L0, 0, 1)) * (1 + .15 * noise1(s / 27 + i * 3.1, seed)); ww = np.maximum(ww, .5); xx, yy = tremble(x[a:b], y[a:b], np.array([0, b - a]), s, np.full(b - a, i * 13 + 5), .28 * q['hand'], seed + 3); out.append(dict(x=xx, y=yy, r=ww / 2, g=q['g'], over=q['over'], erase=q.get('erase', False), t=q['t'], late=q.get('late', False)))
# ------------------------------------------------------------------ everything together
def fields(sc, gb):
    F = {}; F['oid'] = gb['oid'][::GS, ::GS].copy(); F['z'] = gb['z'][::GS, ::GS].copy(); P = sample(gb, gb['P'].astype(np.float32)); N = nrm(sample(gb, gb['N'].astype(np.float32))).astype(np.float32); G = sample(gb, gb['G'].astype(np.float32)); m = F['oid'] >= 0; t = gb['tid'][::GS, ::GS]; fn = np.zeros((W, W, 3), np.float32); fn[m] = gb['fn'][t[m]]; vd = np.zeros((W, W, 3), np.float32); vd[m] = nrm(P[m] - sc.cam.p); back = (fn * vd).sum(-1) > 0; F['back'] = back; N[back] *= -1; fn[back] *= -1      # an open sheet seen from behind
    k = (N * vd).sum(-1); bad = m & (k > -.02); N[bad] = nrm(N[bad] - vd[bad] * (k[bad] + .03)[:, None]); F.update(P=P, N=N, G=G, fn=fn, vd=vd); st = [sc.st[p] for _, p in sc.obj]; o = F['oid']; F['zref'] = 1.
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32); F['xx'], F['yy'] = xx + .5, yy + .5; T = np.zeros((W, W, 3), np.float32); tx, ty = np.zeros((W, W), np.float32), np.zeros((W, W), np.float32); flat = np.zeros((W, W), bool); dm = np.full((W, W), 6.6, np.float32); by = {}
    for i, s in enumerate(st): by.setdefault((repr(s['dir']) if not callable(s['dir'][-1]) else id(s['dir'][-1]), s['d'] if not callable(s['d']) else id(s['d'])), []).append(i)
    for (_, _), ids in by.items():
        s = st[ids[0]]; k = np.isin(o, ids)
        if not k.any(): continue
        n, p, g = N[k], P[k], G[k]; kind = s['dir'][0]; a = s['dir'][1] if len(s['dir']) > 1 else None; dm[k] = KD * getattr(sc, 'kd', 1.) * (s['d'](p, xx[k] / U, yy[k] / U) if callable(s['d']) else s['d'])
        if kind == 'ring': T[k] = np.cross(n, nrm(a))
        elif kind == 'along': a = nrm(a); T[k] = a - n * (n @ a)[:, None]
        elif kind == 'grain': T[k] = g
        elif kind == 'across': T[k] = np.cross(n, g)
        elif kind == 'vec': T[k] = a(p, n, xx[k] / U, yy[k] / U)
        elif kind == 'screen': q = np.radians(a(p, n, xx[k] / U, yy[k] / U) if callable(a) else a); tx[k] = np.cos(q); ty[k] = -np.sin(q); flat[k] = True
        if kind != 'screen' and len(s['dir']) > 2 and s['dir'][2]: q = math.radians(s['dir'][2]); T[k] = T[k] * math.cos(q) + np.cross(n, T[k]) * math.sin(q)      # turned on the surface
    q = P[m & ~flat]; w = T[m & ~flat]; R = sc.cam.R; v = (q - sc.cam.p) @ R.T; u = w @ R.T; z = v[:, 2]; tx[m & ~flat] = (u[:, 0] * z - v[:, 0] * u[:, 2]) / z; ty[m & ~flat] = -(u[:, 1] * z - v[:, 1] * u[:, 2]) / z; F.update(tx=tx, ty=ty, d=dm); return F
def engrave(sc, ns=6, na=14, quick=False):
    log('scene', sc.name, sum(len(m.p) for m, _ in sc.obj), 'triangles,', len(sc.obj), 'things'); gb = geometry(sc); log('geometry'); F = fields(sc, gb); D, S, A = tones(sc, gb, F, ns, na); log('light'); st = [sc.st[p] for _, p in sc.obj]; o = F['oid']; res = outlines(sc, gb, F, D); kh, kv = F['cutfull']; cut = np.zeros((W, W), np.uint8); cut |= ((kh[::2, ::2] | kh[::2, 1::2]) > 0).astype(np.uint8); cut |= ((kv[::2, ::2] | kv[1::2, ::2]) > 0).astype(np.uint8) * 2; F['cut'] = cut
    a = f4(D)[None].copy(); L.blur_reg(W, W, ptr(o), ptr(cut), 1, ptr(a), 14); D = np.where(np.array([s['sharp'] for s in st] + [False])[o], D, a[0])      # the light without the grain of its samples
    for i, s in enumerate(st):
        if s['tone'] is not None: k = o == i; D[k] = np.clip(s['tone'](D[k], F['P'][k], F['N'][k], F['xx'][k] / U, F['yy'][k] / U), 0, 1) if k.any() else 0
        if s['inside'] is not None: k = (o == i) & F['back']; D[k] = np.maximum(D[k], s['inside'])      # we look into a sleeve
    if sc.sky: k = o < 0; r = sc.sky; X_, Y_ = F['xx'] / U, F['yy'] / U; D[k] = np.clip(r['tone'](X_, Y_)[k], 0, 1); q = np.radians(r['ang'](X_, Y_)[k] if callable(r.get('ang')) else r.get('ang', 0)); F['tx'][k] = np.cos(q); F['ty'][k] = -np.sin(q); F['d'][k] = KD * getattr(sc, 'kd', 1.) * (r['d'](X_, Y_)[k] if callable(r.get('d')) else r.get('d', 6.6))
    # a nearer thing keeps a narrow clean border in front of farther ones
    z = np.where(o < 0, 1e9, F['z']); ha = np.array([s['halo'] for s in st] + [0], np.float32); self_ = np.array([s.get('self_halo', True) for s in st] + [False])[o]; far_ = np.zeros((W, W), bool); hk = getattr(sc, 'halo', 1.06)
    for dy, dx in [(j, i) for j in range(-3, 4) for i in range(-3, 4) if 0 < math.hypot(i, j) < 2.6]:
        A = (slice(max(0, dy), W + min(0, dy)), slice(max(0, dx), W + min(0, dx))); B = (slice(max(0, -dy), W + min(0, -dy)), slice(max(0, -dx), W + min(0, -dx))); far_[A] |= (z[A] > z[B] * hk) & ((o[A] != o[B]) | self_[A]) & (ha[o[B]] > 0)
    D = np.where(far_ & (D < .93), 0, D); edge = np.zeros((W, W), np.uint8); edge[:, :-1] |= (o[:, 1:] != o[:, :-1]) | (cut[:, :-1] & 1 > 0); edge[:-1] |= (o[1:] != o[:-1]) | (cut[:-1] & 2 > 0); F['rim'] = ND.binary_dilation(edge, iterations=3).astype(np.uint8); F['D'] = D
    if getattr(sc, 'after', None): D = sc.after(sc, F, D)
    F['D'] = D; hs = shade(sc, F, D) if not quick else []; cs = contour_strokes(sc, F, D, res); fs = space_lines(sc, gb, F); return dict(F=F, hatch=hs, contour=cs, free=fs, D=D, S=S, A=A)
def ink(sc, e, scale=RS, only=None):
    """strokes -> ink (0..1, 1 = black) at the size of the picture, and the moment of each place"""
    n = W * scale; cov = np.zeros((n, n), np.uint8)
    def go(x, y, r, s, v): L.strokes(n, n, len(s) - 1, ptr(i4(s)), ptr(f4(x * scale)), ptr(f4(y * scale)), ptr(f4(r * scale)), ptr(f4(np.zeros(len(x)))), ptr(u1(np.full(len(s) - 1, v))), ptr(cov), 4, None)
    for h in e['hatch']: go(h['x'], h['y'], h['r'], h['start'], 1)
    c = e['contour']; go(c['x'], c['y'], c['r'], c['start'], 1)
    fs = [q for q in e['free'] if not q['late']]
    for grp in (fs, [q for q in e['free'] if q['late']]):
        if not grp: continue
        ov = [q for q in grp if q['over'] > 0 or q['erase']]
        if ov: s = np.concatenate([[0], np.cumsum([len(q['x']) for q in ov])]); go(np.concatenate([q['x'] for q in ov]), np.concatenate([q['y'] for q in ov]), np.concatenate([q['r'] + (0 if q['erase'] else q['over']) for q in ov]), s, 0)
        up = [q for q in grp if not q['erase']]; s = np.concatenate([[0], np.cumsum([len(q['x']) for q in up])]); go(np.concatenate([q['x'] for q in up]), np.concatenate([q['y'] for q in up]), np.concatenate([q['r'] for q in up]), s, 1)
    a = cov.reshape(W, scale, W, scale).astype(np.float32).mean((1, 3)) / 255; log('ink'); return a
def look(a, path, w=None, crop=None, paper=(226, 205, 165), inkc=(58, 36, 22)):
    """a quick look on plain paper"""
    if crop: x0, y0, x1, y1 = crop; a = a[y0:y1, x0:x1]
    p, k = np.array(paper, float), np.array(inkc, float); im = Image.fromarray((p * (1 - a[..., None]) + k * a[..., None]).astype(np.uint8))
    if w: im = im.resize((w, round(w * im.size[1] / im.size[0])), Image.LANCZOS if w < im.size[0] else Image.BICUBIC)
    im.save(path, quality=90); log('saved', path)
# ------------------------------------------------------------------ a fast look at a scene, without lines: grey tone and outlines, 700 px
def preview(sc, path, n=700, rays=(1, 3), parts=False):
    cam = sc.cam; k = n / W; k14 = n / 1400; P = np.concatenate([m.p for m, _ in sc.obj]); N = np.concatenate([m.n for m, _ in sc.obj]); ob = np.repeat(np.arange(len(sc.obj)), [len(m.p) for m, _ in sc.obj]); UV = np.concatenate([m.uv if m.uv is not None else np.zeros((len(m.p), 3, 2)) for m, _ in sc.obj]); tt = np.full(len(P), -1, np.int32); texs, to, tw, th, q0 = [], [], [], [], 0
    for i, (m, _) in enumerate(sc.obj):
        a = getattr(m, 'hole', None)
        if a is not None: tt[ob == i] = len(to); to.append(q0); tw.append(a.shape[1]); th.append(a.shape[0]); texs.append(u1(a).reshape(-1)); q0 += a.size
    q = cam.proj(P); ok = (q[..., 2] > .02).all(1); q[~ok] = 0; q[~ok, :, 2] = 1; q[~ok, :, 0] = -1e6; tid = np.empty((n, n), np.int32); b0, b1, zb = [np.empty((n, n), np.float32) for _ in range(3)]
    L.raster(n, n, len(P), ptr(f4(q[..., :2] * k)), ptr(f4(q[..., 2])), ptr(tt), ptr(f4(UV)), ptr(np.concatenate(texs) if texs else u1([0])), ptr(i4(to or [0])), ptr(i4(tw or [1])), ptr(i4(th or [1])), ptr(tid), ptr(b0), ptr(b1), ptr(zb)); m = tid >= 0; t = tid[m]; B = np.stack([b0[m], b1[m], 1 - b0[m] - b1[m]], 1)[..., None]; p = (P[t] * B).sum(1); nn = nrm((N[t] * B).sum(1)); v = nrm(p - cam.p); f = nrm(np.cross(P[t][:, 1] - P[t][:, 0], P[t][:, 2] - P[t][:, 0])); bk = (f * v).sum(1) > 0; nn = np.where(bk[:, None], -nn, nn); st = [sc.st[s] for _, s in sc.obj]; o = ob[t]; cast = np.array([s['cast'] for s in st])[ob]
    bv = C.c_void_p(L.bvh_new(int(cast.sum()), ptr(f4(P[cast]).reshape(-1)))); D = np.zeros((n, n)); D[m] = darkness(sc, bv, p, nn, zb[m] / (cam.f * k) * 1.5, o, st, *rays); L.bvh_free(bv); yy, xx = np.nonzero(m); d_ = D[m]
    for i, q in enumerate(st):
        if q['tone'] is not None:
            w = o == i
            if w.any(): d_[w] = np.clip(q['tone'](d_[w], p[w], nn[w], xx[w] / k14, yy[w] / k14), 0, 1)
        if q['inside'] is not None: w = (o == i) & bk; d_[w] = np.maximum(d_[w], q['inside'])
    D[m] = d_; g = np.where(m, 1 - D * .9, .97)
    if sc.sky: yy, xx = np.mgrid[0:n, 0:n] / k14; g = np.where(m, g, 1 - .9 * np.clip(sc.sky['tone'](xx, yy), 0, 1))
    oid = np.full((n, n), -1); oid[m] = o; e = np.zeros((n, n), bool); e[:, 1:] |= oid[:, 1:] != oid[:, :-1]; e[1:] |= oid[1:] != oid[:-1]; g[e] *= .25; im = Image.fromarray((g * 255).clip(0, 255).astype(np.uint8)).convert('RGB'); from PIL import ImageDraw; d = ImageDraw.Draw(im); a = n / 1400
    for box, c in (((140, 2, 1260, 1398), (230, 90, 60)), ((2, 262, 1398, 1138), (60, 110, 230)), ((210, 266, 1190, 1134), (60, 170, 90))): d.rectangle([x * a for x in box], outline=c)
    im.save(path, quality=88); log('preview', path); return D, oid
def run(sc, look_w=None):
    """what every plate script does: no word = a fast grey look, 'proof' = small and quick with lines, 'full' = the plate"""
    a = sys.argv[1:] or ['pv']; T_ = os.environ.get('PLATE_TEST', os.path.join(HERE, 'test')); n = sc.name
    if a[0] == 'pv': preview(sc, f'{T_}/pv_{n}.jpg', 1000, (2, 3)); return
    e = engrave(sc, *((3, 6) if a[0] == 'proof' else (6, 14))); k = ink(sc, e, 3); np.save(f'{WIP}/{n}_{W}.npy', (k * 255).astype(np.uint8)); look(k, f'{T_}/{n}_{a[0]}.jpg'); pickle.dump(dict(sc=dict(name=n, order=getattr(sc, 'order', ''), last=getattr(sc, 'last', '')), hatch=e['hatch'], contour=e['contour'], free=e['free'], oid=e['F']['oid'], groups=[sc.st[p]['g'] for _, p in sc.obj]), open(f'{WIP}/{n}_{W}.pkl', 'wb'), protocol=4); log('done')
