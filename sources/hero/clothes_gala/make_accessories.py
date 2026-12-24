# Glasses, white flat cap and black felt hat for one head. Every size is measured on the head mesh, so it can be run again for the final head.
#   python make_accessories.py --head heads/A      -> accessories.blend, textures/acc_*.png, entries in mats.json (all in this folder)
import argparse
ap = argparse.ArgumentParser(); ap.add_argument('--head', default='heads/A', help='folder with head_shape.npz and head.blend (absolute, or relative to the hero folder)'); ap.add_argument('--out', default=None); ap.add_argument('--notex', action='store_true', help='keep the textures of the last run'); ap.add_argument('--only', default='glasses,cap,hat')
A = ap.parse_args()
from acc_lib import *
OUT = A.out or G; TEX = OUT + '/textures/'; os.makedirs(TEX, exist_ok=True); ONLY = A.only.split(','); MATS = {}; BUILD = []; WARN = []
UP = np.array([0., 0, 1])
def bil(tab, xs, ys, x, y):
    """bilinear table lookup; x wraps (degrees), y is clamped"""
    n = len(xs); fx = (np.asarray(x) % 360) / (xs[1] - xs[0]); i = fx.astype(int) % n; fx = fx - np.floor(fx); fy = np.clip((np.asarray(y) - ys[0]) / (ys[1] - ys[0]), 0, len(ys) - 1 - 1e-6); j = fy.astype(int); fy = fy - j; i1 = (i + 1) % n; return tab[i, j] * (1 - fx) * (1 - fy) + tab[i1, j] * fx * (1 - fy) + tab[i, j + 1] * (1 - fx) * fy + tab[i1, j + 1] * fx * fy
def head_table(H, fr, lo=-.04, hi=.085):
    """radius of the head (skin without ears, short side hair included) around the axis of a hat frame: function of angle in degrees and height"""
    ws = np.arange(lo, hi + 1e-9, .005); xs = np.arange(0, 360, 5.); R = np.zeros((72, len(ws)))
    for j, w in enumerate(ws):
        for i, t in enumerate(np.radians(xs)):
            d = fr.eu * np.sin(t) + fr.ef * np.cos(t); o = fr.c + fr.en * w; h = H.noear.ray_cast(Vector(o + d * .3), Vector(-d))
            if h[0] is not None: R[i, j] = max((np.array(h[0]) - o) @ d, 0)
    if 'hero_hair' in H.parts:
        q = fr.local(H.parts['hero_hair']); a = np.degrees(np.arctan2(q[:, 0], q[:, 1])) % 360; r = np.hypot(q[:, 0], q[:, 1]); i = np.round(a / 5).astype(int) % 72; j = np.round((q[:, 2] - lo) / .005).astype(int); k = (j >= 0) & (j < len(ws))
        for a_, b_, r_ in zip(i[k], j[k], r[k]): R[a_, b_] = min(max(R[a_, b_], r_), R[a_, b_] + .005)
    R = np.maximum(R, R[(-np.arange(72)) % 72]); return lambda deg, w: bil(R, xs, ws, deg, w)
def about(v0, U, V):
    """outline points -> radius around the point (0, v0) as function of the angle (radians, 0 = front, positive = left)"""
    a = np.arctan2(U, V - v0); r = np.hypot(U, V - v0); k = np.argsort(a); return lambda t: np.interp(t, a[k], r[k], period=2 * np.pi)
def spline_rows(C, t):
    """C (K, n, c) control rows, smooth curve through them (centripetal, no overshoot at narrow spacing) evaluated at t (K' values in 0..K-1)"""
    K = len(C); d = np.maximum(np.sqrt(np.linalg.norm(np.diff(C, axis=0), axis=2)).mean(1), 1e-4); x = np.concatenate([[0], np.cumsum(d)]); s = np.diff(C, axis=0) / d[:, None, None]; m = np.zeros_like(C); m[1:-1] = (s[:-1] * d[1:, None, None] + s[1:] * d[:-1, None, None]) / (d[1:] + d[:-1])[:, None, None]; m[0], m[-1] = s[0], s[-1]
    i = np.minimum(t.astype(int), K - 2); f = (t - i); h = d[i]; f, h = f[:, None, None], h[:, None, None]; return C[i] * (2 * f ** 3 - 3 * f ** 2 + 1) + C[i + 1] * (3 * f ** 2 - 2 * f ** 3) + h * (m[i] * (f ** 3 - 2 * f ** 2 + f) + m[i + 1] * (f ** 3 - f ** 2))
def noise3(P, freq, seed, n=40):
    """smooth random field in space, about -1..1"""
    r = np.random.default_rng(seed); k = nrm(r.normal(size=(n, 3))) * freq * r.uniform(.6, 1.4, (n, 1)); ph = r.uniform(0, 2 * np.pi, n); return np.cos(P @ k.T * 2 * np.pi + ph).sum(-1) / np.sqrt(n / 2) * .6
def pole_normals(V, F, C, pole_rows=1):
    N = vnormals(V, F); N[:C] = nrm(N[:C].sum(0)) if pole_rows else N[:C]; return N

# ---------------------------------------------------------------- glasses
def glasses(H):
    m = H.m; ex, ey, ez = m['eye']; W, HH = .0475, .0440; cx = max(.0325, ex + .0030); zc = ez - .0077; tilt, wrap, Rl = np.radians(7.5), np.radians(5.5), .100
    # height: low enough on the nose that the brows show above the rim
    # soft irregular octagon, inner side at x = 0, top at y = 0
    q = np.array([(.255, .045), (.53, .0), (.79, .045), (.985, .275), (1., .62), (.79, .945), (.52, 1.), (.30, .972), (.075, .70), (.0, .31)]); q = np.stack([q[:, 0] - .5, .5 - q[:, 1]], 1); a, b = q + (np.roll(q, 1, 0) - q) * .30, q + (np.roll(q, -1, 0) - q) * .30; q = np.stack([a, .25 * a + .5 * q + .25 * b, b], 1).reshape(-1, 2)
    oc = (q - (q.max(0) + q.min(0)) / 2) / np.ptp(q, 0) * [W, HH]; n = len(oc)
    ea = np.array([np.cos(wrap), np.sin(wrap), 0]); eb = np.array([0, -np.sin(tilt), np.cos(tilt)]); en = nrm(np.cross(eb, ea)); en = en if en[1] < 0 else -en; eb = nrm(np.cross(en, ea)); eb = eb if eb[2] > 0 else -eb; C = np.array([cx, 0., zc]); mir = np.array([-1., 1, 1])
    def pt(ab, off=0.): ab = np.asarray(ab, float); r2 = (ab ** 2).sum(-1, keepdims=True); return C + ab[..., :1] * ea + ab[..., 1:] * eb + en * (off - r2 / (2 * Rl))
    # depth: free of skin, brows and lashes on both sides
    need = m['cornea_y'] - .0115; g = np.stack(np.meshgrid(np.linspace(-1.03, 1.03, 21), np.linspace(-1.03, 1.03, 21)), -1).reshape(-1, 2) * [W / 2, HH / 2]; from_ = np.concatenate([g[np.array([inside(p, oc * 1.03) for p in g])], oc * 1.035]); off = pt(from_); s_ = []
    for sg in (1, -1): s_ += [H.front(sg * p[0], p[2]) - p[1] - .0022 for p in off]
    need = min(need, min(s_))
    for k in ('hero_brows', 'hero_lashes'):
        if k in H.parts:
            P = H.parts[k] * [1, 1, 1]; P = np.abs(P * [1, 0, 0]) + P * [0, 1, 1]; ab = (P - C); a, b = ab @ ea * 1., (P - C)[:, 2]; ok = np.array([inside((x, y), oc * 1.06) for x, y in zip(a, b)]);
            if ok.any(): need = min(need, (P[ok, 1] - pt(np.stack([a[ok], b[ok]], 1))[:, 1]).min() - (.0012 if k == 'hero_brows' else .0014))
    C[1] = need; Y = pt([0., 0.])[1]; print('  glasses: lens centre', np.round(C, 4), 'distance to the eye %.1f mm' % ((m['cornea_y'] - Y) * 1e3)); fm = Mesh(); lens = Mesh(); gold, tip, pad_ = (.25, .5), (.75, .75), (.75, .25); cu = lambda c0: (lambda s, j: c0); side = {1: (lambda P: P), -1: (lambda P: P * mir)}
    rim = pt(oc); r_rim = .00086; top = .27 * HH
    ia, oa = np.argmin(oc[:, 0] + 9 * (abs(oc[:, 1] - top) > .004)), np.argmin(-oc[:, 0] + 9 * (abs(oc[:, 1] - top) > .004)); Pi, Po = rim[ia], rim[oa]; er = m['ear_rest']; mt = []
    for sg in (1, -1):
        S = side[sg]; cen = S(C[None])[0]; P = S(rim); V, F, U = tube(P, r_rim, 4, nrm(P - cen), cu(gold), closed=True); fm.add(V, F, U, smooth=80)
        # lens: rim ring, middle ring, centre
        rr = np.concatenate([oc * .988, oc[::2] * .55, [[0, 0]]]); V = S(pt(rr, .0002)); F = [];
        for i in range(0, n, 2): a, b, c_, o = i, i + 1, (i + 2) % n, n + i // 2; o2 = n + (i // 2 + 1) % (n // 2); F += [[a, b, o, o], [b, o2, o, o], [b, c_, o2, o2], [o, o2, n + n // 2, n + n // 2]]
        F = np.array(F); uv = np.stack([sg * rr[:, 0] / W + .5, rr[:, 1] / HH + .5], 1); Nl = nrm(en + (rr[:, :1] * ea + rr[:, 1:] * eb) / Rl); Nl = Nl if sg == 1 else Nl * mir; nn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); fl = (nn * Nl[F[:, 0]]).sum(1) < 0; F[fl] = F[fl][:, [1, 0, 2, 2]]; lens.add(V, F, uv[F], N=Nl[F])
        # end piece, hinge, temple
        E = S(Po[None])[0]; e1 = E + [sg * .0042, .0004, 0]; V, F, U = sweep(np.array([E - [sg * .0002, 0, 0], e1]), UP, lambda i: np.array([[-.0007, -.0014], [.0007, -.0014], [.0007, .0014], [-.0007, .0014]]), cu(gold)); fm.add(V, F, U, smooth=30)
        T0 = e1 + [sg * .0002, .0006, 0]; ear = np.array([sg * er[0], er[1], er[2]]); rt, rp = .0009, .0016; ys = np.linspace(T0[1], ear[1], 9); f = (ys - ys[0]) / (ys[-1] - ys[0]); path = np.stack([T0[0] + (ear[0] - T0[0]) * f ** .85, ys, T0[2] + (ear[2] + rp + .0002 - T0[2]) * f], 1)
        for i in range(1, 9): path[i, 0] = sg * max(abs(path[i, 0]), H.side(path[i, 1], path[i, 2], sg) + (rt if f[i] < .8 else rp) + .0011)
        path[1:-1, 0] = (path[1:-1, 0] * 2 + path[:-2, 0] + path[2:, 0]) / 4; back = m['ear_back']
        # the tip lies in the groove between ear and skull: at each height it slides forward until it touches the back of the ear
        def groove(z):
            for y in np.arange(m['ear_y'][1] + .012, m['ear_y'][0], -.0004):
                if H.dist([sg * (H.side(y, z, sg) + rp + .0004), y, z]) < rp: return y + .0006
            return back + .0010
        dz = np.array([-.0045, -.0110, -.0180, -.0250, -.0310]); g0 = np.array([groove(ear[2] + d) for d in dz]); g1 = g0.copy(); g1[1:-1] = (g0[:-2] + 2 * g0[1:-1] + g0[2:]) / 4; g1 = np.maximum(g1, g0)
        for y, d in zip(g1, dz): path = np.append(path, [[sg * (H.side(y, ear[2] + d, sg) + rp + .0004), y, ear[2] + d]], 0)
        print('  glasses: tip %s behind the rear edge of the ear' % ', '.join('%.1f' % ((y - m['ear_y'][1]) * 1e3) for y in g1), 'mm')
        for i in range(1, len(path)):      # nothing may enter the skin
            for _ in range(12):
                d = H.dist(path[i]); lim = (rt if i < 7 else rp) * .9
                if d >= lim: break
                path[i, 0] += sg * max(lim - d, .0002)
        mt.append(min(H.dist(p) for p in path[1:])); a_ = path[:8]; pp = np.concatenate([catmull(path, 23)]); i7 = np.argmin(np.linalg.norm(pp - path[7], axis=1)); rad = np.where(np.arange(len(pp)) <= i7, rt, rp); wd = np.array([[-1., -1.25], [1, -1.25], [1, 1.25], [-1, 1.25]])
        V, F, U = sweep(pp[:i7 + 1], UP, lambda i: wd * rt * .95, cu(gold)); fm.add(V, F, U, smooth=50); tp = pp[i7:]; V, F, U = sweep(tp, np.where(np.arange(len(tp))[:, None] < 6, UP, np.array([0, .9, .5])), lambda i: wd * rp * (.80 if i == 0 else .75 if i == len(tp) - 1 else 1.), cu(tip)); fm.add(V, F, U, smooth=80)
        # nose pad on the flank of the nose, held by a thin bent wire
        zs = ez - .0125; yp = Y + .0062; xs = np.arange(.004, .022, .0002); fy = np.array([H.front(sg * x, zs) for x in xs]); k = np.argmax(fy > yp); x = xs[k]; sp = np.array([sg * x, fy[k], zs]); hq = H.bvh.find_nearest(Vector(sp)); nn = np.array(hq[1]); nn = nrm(nn + [sg * .25, -.10, 0]); up = nrm(np.array([sg * .10, .16, 1.]) - nn * (nn @ [sg * .10, .16, 1.])); sd = np.cross(up, nn); po = sp + nn * .0007; a = np.arange(8) / 8 * 2 * np.pi; ring = lambda h, k_: po + nn * h + np.outer(np.cos(a) * k_, sd) * .0029 + np.outer(np.sin(a) * k_, up) * .0053; V = np.concatenate([ring(0, 1.), ring(.0011, .92), [po + nn * .0015]]); F = [[i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i] for i in range(8)] + [[8 + i, 8 + (i + 1) % 8, 16, 16] for i in range(8)]; F = np.array(F); U = np.full((16, 4, 2), pad_); F, U = outward(V, F, U, po - nn * .001); fm.add(V, F, U, smooth=70)
        w0 = S(rim[np.argmin(oc[:, 0] + 9 * (abs(oc[:, 1] - .05 * HH) > .0035))][None])[0]; w2 = po + nn * .0014; w1 = (w0 + w2) / 2 + [sg * -.0002, .0016, .0012]; pw = catmull([w0, w1, w2], 5); V, F, U = tube(pw, .00050, 3, UP, cu(gold), caps=False); fm.add(V, F, U, smooth=80)
    # bridge
    a = Pi + [0, 0, 0]; mid = np.array([0, min(a[1] - .0012, H.front(0, a[2] + .0016) - .0022), a[2] + .0018]); q1 = np.array([a[0] * .60, (a[1] * .45 + mid[1] * .55), a[2] + .0014]); B = np.array([a, q1, mid, q1 * mir, a * mir]); V, F, U = tube(catmull(B, 9), .00088, 4, UP, cu(gold), caps=False); fm.add(V, F, U, smooth=80)
    print('  glasses: temple distance to the skin %.1f / %.1f mm' % (mt[0] * 1e3, mt[1] * 1e3))
    if not A.notex: glasses_tex()
    BUILD.append(('hero_glasses_frame', fm.out(), dict(color=TEX + 'acc_glasses_color.png', mr=TEX + 'acc_glasses_mr.png'))); BUILD.append(('hero_glasses_lens', lens.out(), dict(color=TEX + 'acc_lens.png', alpha=True)))
    MATS['hero_glasses_frame'] = dict(maxTex=64, q=92, rough=.97, metal=1.); MATS['hero_glasses_lens'] = dict(alphaMode='BLEND', doubleSided=True, rough=.05, metal=.0, maxTex=256, q=90)
def inside(p, poly):
    x, y = p; a, b = poly, np.roll(poly, -1, 0); c = (a[:, 1] > y) != (b[:, 1] > y);
    with np.errstate(divide='ignore', invalid='ignore'): xi = (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / (b[:, 1] - a[:, 1]) + a[:, 0]
    return bool((c & (x < xi)).sum() % 2)
def glasses_tex():
    n = 64; c = np.zeros((n, n, 3)); mr = np.zeros((n, n, 3)); mr[..., 0] = 1; c[:, :32] = np.array([250, 206, 160]) / 255; mr[:, :32, 1], mr[:, :32, 2] = .24, .52; c[32:, 32:] = np.array([64, 38, 25]) / 255; mr[32:, 32:, 1] = .35; c[:32, 32:] = np.array([196, 168, 146]) / 255; mr[:32, 32:, 1] = .30; save_png(TEX + 'acc_glasses_color.png', c); save_png(TEX + 'acc_glasses_mr.png', mr)
    n = 256; y, x = np.mgrid[0:n, 0:n] / (n - 1.); g = smoothstep(.05, .95, y)[..., None]; col = np.array([112, 62, 34]) * (1 - g) + np.array([40, 27, 23]) * g; al = .69 + .15 * smoothstep(.0, .95, y)
    # sky: bright upper field with a soft, slightly curved lower edge and a weak streak
    hz = .60 + .10 * (x - .35) ** 2 * 3 - .05 * x; sky = smoothstep(hz - .02, hz + .10, y) * (.50 + .50 * smoothstep(1.05, .55, y)) * smoothstep(-.02, .22, x) * smoothstep(1.03, .70, x); d = (x * .86 + y * .5); streak = np.exp(-((d - .50) / .055) ** 2) * .30 + np.exp(-((d - .63) / .018) ** 2) * .22; k = np.clip(sky * .27 + streak * (1 - sky) * .30, 0, 1)[..., None]; col = col * (1 - k) + np.array([176, 200, 226]) * k; al = np.clip(al + k[..., 0] * .16, 0, .93); save_png(TEX + 'acc_lens.png', np.concatenate([col / 255, al[..., None]], -1))

# ---------------------------------------------------------------- flat cap
def cap(H):
    m = H.m; fr = Frame(H, m['eye'][2] + .0590, 13.); hd = head_table(H, fr); deg = np.arange(0, 360, 3.); rad = np.radians; dip = lambda d: -.0125 * np.sin(rad(d)) ** 2 - .003 * smoothstep(120, 180, np.abs((d + 180) % 360 - 180)); print('  cap: ears %.1f mm below the rim, inner length %.1f cm' % ((fr.local([[m['ear_rest'][0], m['ear_rest'][1], m['ear_top']]])[0, 2] - dip(90)) * -1e3, fr.circ * 100))
    rr = gaussian_filter1d(hd(deg, dip(deg)), 2, mode='wrap') + .0030; v0 = -.004; U, Vv = rr * np.sin(rad(deg)), rr * np.cos(rad(deg)); RA = about(v0, U, Vv); GA = about(v0, U, Vv); dg = lambda t: np.degrees(np.arctan2(RA(t) * np.sin(t), v0 + RA(t) * np.cos(t)))      # angle around the frame centre of the rim point in direction t of the apex
    Lmax, end = .0445, 84.; Lp = lambda a: Lmax * np.clip(np.cos(np.clip(np.abs(a) / end, 0, 1) * np.pi / 2), 0, 1) ** .72; slope = np.tan(np.radians(27.)); peak = lambda a, x: -x * slope - 2.2 * x ** 2; Ht = max(.0865, fr.local(m['top'][None])[0, 2] + .0165)
    qs = np.array([0, .24, .45, .62, .76, .87, .95, 1.])
    def body(T, S_):
        a = (S_[0] + 180) % 360 - 180; t = rad(a); R = RA(t); ad = np.abs(a); wr = dip(dg(t)); k = smoothstep(58, 84, ad); lp = Lp(a); bk = smoothstep(95, 165, ad)
        rs, ws = R + .0135 + .004 * bk, wr + .0215 + .004 * bk; rf, wf = R + np.maximum(lp - .0090, 0), wr + peak(a, np.maximum(lp - .0090, 0)) + .0030; rm, we = rf * (1 - k) + rs * k, wf * (1 - k) + ws * k; p, e = 1.95 * (1 - k) + (2.5 - .2 * bk) * k, .80 * (1 - k) + (.62 + .04 * bk) * k; hh = Ht + .0 * a; ct = []
        for q in qs: ct.append(np.stack([q * rm, we + (hh - we) * (1 - q ** p) ** e], -1))
        side_ = [(rm - .0012, we - .0070), (R + .0075, wr + .0095), (R + .0042, wr + .0060), (R + .0036, wr + .0002), (R - .0045, wr + .0012)]; xs = np.maximum(lp - .0090, 0); fr_ = [(rf - .0020, wf - .0022), (R + xs * .72, wr + peak(a, xs * .72) + .0006), (R + xs * .42, wr + peak(a, xs * .42) + .0006), (R + xs * .15, wr + peak(a, xs * .15) + .0006), (R - .0045, wr + .0012)]
        for (r1, w1), (r2, w2) in zip(side_, fr_): ct.append(np.stack([r1 * k + r2 * (1 - k), w1 * k + w2 * (1 - k)], -1))
        X = spline_rows(np.array(ct), T[:, 0]); r, w = X[..., 0], X[..., 1]; u, v = r * np.sin(t), v0 + r * np.cos(t); P = np.stack([u, v, w], -1)
        # soft folds: tension from the ends of the peak, a little slack at the back, nothing near the rim
        f = smoothstep(0, 1.6, T) * (1 - smoothstep(6.2, 8.2, T)); d = noise3(P * [1, 1, 1.3], 11., 5) * .0016 + noise3(P, 24., 8) * .0005
        for sg in (1, -1): c = np.array([sg * .080, .045, .012]); q = P - c; an = np.arctan2(q[..., 2], -q[..., 1] * .9 - sg * q[..., 0] * .55); ds = np.linalg.norm(q, axis=-1); d = d + .0008 * np.sin(an * 5.5 + sg) * np.exp(-((ds - .044) / .032) ** 2)
        n = nrm(np.stack([u, v * .8, np.maximum(w, .0) * 1.1 + .02], -1)); P = P + n * (d * f)[..., None]
        a2 = np.degrees(np.arctan2(P[..., 0], P[..., 1])); rc = np.hypot(P[..., 0], P[..., 1]); lim = hd(a2, P[..., 2]) + .0035; gr = np.where((T > .5) & (T < 9.5) & (lim > rc) & (rc > .01), np.minimum(lim / np.maximum(rc, .01), 1.25), 1.); P[..., 0] *= gr; P[..., 1] *= gr
        return fr.world(P)
    C = 36; ts = np.arange(len(qs) + 5.); gb = Grid(body, ts, np.linspace(360, 0, C + 1), N=6, wrap=True, pole=True); Hn = gb.fine_normals(); V, F, i, j = gb.low(); N = pole_normals(V, F, C); assert (Hn[6:36] * (gb.H[6:36] - gb.H[0, 0] + [0, 0, .06])).sum(-1).mean() > 0, 'cap normals'
    # flat texture coordinates: arc length from the apex
    inc = np.linalg.norm(np.diff(gb.H, axis=0), axis=2); inc *= np.where(gb.T[1:] > 7.3, .04 + .96 * smoothstep(58, 84, np.abs((gb.S[1:] + 180) % 360 - 180)), 1.); ar = np.concatenate([[np.zeros(gb.H.shape[1])], np.cumsum(inc, 0)]); ar = gaussian_filter1d(ar, 4, axis=1, mode='wrap'); an = rad(gb.S); XY = np.stack([ar * np.sin(an), ar * np.cos(an)], -1); size = .466; lo = XY.reshape(-1, 2).min(0); wh = np.ptp(XY.reshape(-1, 2), axis=0); o1 = np.array([(size - wh[0]) / 2, size - wh[1] - .003]) - lo; uvn = ((XY + o1) / size)[::6, ::6]; k2 = lambda i, j, q: np.stack([q[i, j], q[i, j + 1], q[i + 1, j + 1], q[i + 1, j]], 1); Ub = k2(i, j, uvn)
    # peak: underside, thick ribbed edge, strip of the top side below the body
    rl = .0027; NP = 18; ea_ = end - 1.
    def visor(T, S_):
        a = S_[0]; t = rad(a); R = RA(t); lp = Lp(a) + .0015; wr = dip(dg(t)); r_ = np.minimum(rl, .0011 + lp * .07); th = np.minimum(.0011, .0006 + lp * .02); xe = np.maximum(lp - r_, .0005); ct = [(R - .0040, wr + peak(a, 0) - th * .2)] + [(R + xe * f_, wr + peak(a, xe * f_) - th) for f_ in (.30, .66, .90)]; c = (R + xe, wr + peak(a, xe) + .0004); di = np.arctan2(-slope - 4.4 * xe, 1.)
        for q in (-100, -35, 30, 90): g_ = np.radians(q) + di; ct.append((c[0] + r_ * np.cos(g_), c[1] + r_ * np.sin(g_)))
        ct += [(R + np.maximum(xe - .0065, 0), wr + peak(a, np.maximum(xe - .0065, 0)) + .0014), (R + np.maximum(xe - .0130, 0) * .9, wr + peak(a, np.maximum(xe - .0130, 0)) + .0004)]; X = spline_rows(np.array([np.stack(x, -1) for x in ct]), T[:, 0]); r, w = X[..., 0], X[..., 1]; return fr.world(np.stack([r * np.sin(t), v0 + r * np.cos(t), w], -1))
    gv = Grid(visor, np.arange(10.), np.linspace(ea_, -ea_, NP + 1), N=6); Hv = gv.fine_normals(); V2, F2, i2, j2 = gv.low(); c_ = gv.H[24:36].reshape(-1, 3).mean(0); s_ = np.sign((Hv[5] * [0, 0, -1]).sum(-1).mean())
    if s_ < 0: Hv = -Hv; F2 = F2[:, ::-1]; flip = True
    else: flip = False
    N2 = vnormals(V2, F2); al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(gv.H[36], axis=0), axis=1))]); sc = np.linalg.norm(np.diff(gv.H, axis=0), axis=2); sv = np.concatenate([[0], np.cumsum(sc[:, gv.H.shape[1] // 2])]); sqz = min(1., (size - .012) / al[-1]); XV = np.stack(np.meshgrid((al - al[-1] / 2) * sqz, sv), -1); o2 = np.array([size / 2, .0030]); uvv = ((XV + o2) / size)[::6, ::6]; Uv = k2(i2, j2, uvv); Uv = Uv[:, ::-1] if flip else Uv
    print('  cap: body chart %.0f x %.0f mm, peak %.0f x %.0f mm in %.0f mm' % (*wh * 1e3, al[-1] * 1e3, sv[-1] * 1e3, size * 1e3), 'free row', round(float((XY + o1)[..., 1].min() - (XV + o2)[..., 1].max()) * 1e3, 1), 'mm')
    M_ = Mesh(); M_.add(V, F, Ub, N=N[F]); M_.add(V2, F2, Uv, N=N2[F2]); BUILD.append(('hero_cap', M_.out(), dict(color=TEX + 'acc_cap_color.png', normal=TEX + 'acc_cap_normal.png'))); MATS['hero_cap'] = dict(maxTex=1024, maxNormal=1024, q=80, rough=.93, metal=0)
    # the cap must stay outside of head and hair
    P = np.concatenate([gb.H[6:9 * 6].reshape(-1, 3)]); L_ = fr.local(P); print('  cap: smallest distance to the head %.1f mm' % ((np.hypot(L_[:, 0], L_[:, 1]) - hd(np.degrees(np.arctan2(L_[:, 0], L_[:, 1])), L_[:, 2])).min() * 1e3))
    if A.notex: return
    n = 1024; bk = Bake(n); px = size / n; tv = BVHTree.FromPolygons([tuple(p) for p in V2], [tuple(int(q) for q in f) for f in tri(F2)]); tb = BVHTree.FromPolygons([tuple(p) for p in V], [tuple(int(q) for q in f) for f in tri(F) if len(set(f)) == 3]); ob = occlusion(gb.H[::2, ::2], Hn[::2, ::2], [tb, tv, H.bvh], 40, .06); ov = occlusion(gv.H[::2, ::2], Hv[::2, ::2], [tb, tv, H.bvh], 40, .06)
    up2 = lambda q, sh: np.stack([np.repeat(np.repeat(q, 2, 0), 2, 1)[:sh[0], :sh[1]]], -1); ob, ov = gaussian_filter(up2(ob, gb.H.shape[:2]), (2, 2, 0)), gaussian_filter(up2(ov, gv.H.shape[:2]), (2, 2, 0)); bk.draw(V, F, N[F], Ub, gb, Hn, (i, j), 1, dict(ao=ob, t=gb.T[..., None], a=((gb.S + 180) % 360 - 180)[..., None] * 0 + np.abs((gb.S + 180) % 360 - 180)[..., None]))
    if flip:      # corner order of the reversed faces
        F2o, Uo = F2[:, ::-1], Uv[:, ::-1]; bk.draw(V2, F2o, N2[F2o], Uo, gv, Hv, (i2, j2), 2, dict(ao=ov, t=gv.T[..., None], a=np.abs(gv.S)[..., None]))
    else: bk.draw(V2, F2, N2[F2], Uv, gv, Hv, (i2, j2), 2, dict(ao=ov, t=gv.T[..., None], a=np.abs(gv.S)[..., None]))
    y, x = (np.mgrid[0:n, 0:n] + .5) * px; X1, Y1 = x - o1[0], y - o1[1]; X2, Y2 = (x - o2[0]) / sqz, y - o2[1]; b_, v_ = bk.id == 1, bk.id == 2; t, ang = bk.at['t'][..., 0], bk.at['a'][..., 0]; jit = noise(n, 9, 2) * .00016
    # knit: rows parallel to the front edge, small V stitches
    rf = ar[42, gb.C * 3 * 2 // 2 * 0]; pr, pc = .00285, .0022; s1 = np.clip(X1 / rf, -.94, .94); row = (Y1 - rf * (np.sqrt(1 - s1 ** 2) - 1) + jit) / pr; colm = rf * np.arcsin(s1) / pc; fy = row - np.floor(row); st = .5 + .5 * np.cos(2 * np.pi * (colm + .5 * np.abs(2 * fy - 1) + .5 * (np.floor(row) % 2))); kn = np.sin(np.pi * fy) ** .55 * (.45 + .55 * st)
    under = smoothstep(8.6, 9.6, t) * smoothstep(60, 84, ang); rib = .5 + .5 * np.cos(2 * np.pi * np.degrees(np.arctan2(X1, Y1)) / 360 * 210); h1 = (kn * (1 - under) * .00046 + under * rib * .00022); h1 = h1 - .0006 * np.exp(-((t - 9.05) / .16) ** 2) * smoothstep(60, 84, ang)
    # peak: smooth cloth with parallel stitch rows, two rows of ribs on the edge
    q0 = np.interp(3.45, np.arange(len(sv)) / 6, sv); q1 = np.interp(7.4, np.arange(len(sv)) / 6, sv); lin = np.zeros((n, n)); edge = smoothstep(q0 - .0006, q0 + .0004, Y2)
    for k in range(5): yy = q0 - .0040 - k * .0062; dash = (np.abs(((X2 + k * .0011) / .0036) % 1 - .5) < .34); lin = np.maximum(lin, np.exp(-((Y2 - yy) / .00042) ** 2) * (.45 + .55 * dash))
    fz = (Y2 - q0) / (q1 - q0) * 2.; hb = np.sin(np.pi * np.clip(fz % 1, 0, 1)) ** .6 * (.40 + .60 * (.5 + .5 * np.cos(2 * np.pi * (X2 / .00245 + .5 * np.floor(fz))))); wv = noise(n, .8, 4) * .5 + .5 * np.sin(X2 / .0011 * 2 * np.pi) * np.sin(Y2 / .0011 * 2 * np.pi); h2 = (1 - edge) * (wv * .000035 - lin * .00035) + edge * hb * .00075
    h = np.where(b_, h1, np.where(v_, h2, 0)); mask = bk.id > 0; h = np.where(mask, h, h.mean()); bk.add_height(gaussian_filter(h, .55), px); nor = dilate(bk.nor, mask, 10); nor[~dilate(mask[..., None].astype('f4'), mask, 10)[..., 0].astype(bool)] = [0, 0, 1]
    ao = bk.at['ao'][..., 0]; ao = np.where(mask, ao, 1); a_ = np.clip((ao - .10) / .80, 0, 1) ** .9; white = rgb(243, 242, 238); warm = rgb(232, 224, 212); shade = np.array([.60, .60, .66]); c = np.where(b_[..., None], white * (1 - under[..., None]) + warm * under[..., None], np.where((v_ & (edge < .5))[..., None], warm, white)); c = c * (shade + (1 - shade) * a_[..., None]); gr = np.where(b_, (1 - kn) * .20 * (1 - under) + (1 - rib) * .10 * under, np.where(v_, (1 - edge) * lin * .24 + edge * (1 - hb) * .22, 0)); c = c * (1 - gr[..., None] * np.array([.95, 1., 1.05])); c = c * (1 + (noise(n, 20, 3) * .010)[..., None]); c = dilate(c.astype('f4'), mask, 10); far = ~dilate(mask[..., None].astype('f4'), mask, 10)[..., 0].astype(bool); c[far] = white * .9
    save_png(TEX + 'acc_cap_color.png', L2S(c)); save_png(TEX + 'acc_cap_normal.png', nor * .5 + .5)

# ---------------------------------------------------------------- felt hat
UNDER = 4.5     # brightness of the felt below the brim compared with the felt above: replaces the light that the ground throws up
def hat(H):
    m = H.m; fr = Frame(H, m['eye'][2] + .0555, 15.); hd = head_table(H, fr); rad = np.radians; deg = np.arange(0, 360, 3.); sad = lambda d: -.0035 * np.cos(2 * rad(d)) - .0035; rr = gaussian_filter1d(np.maximum(hd(deg, sad(deg)), hd(deg, sad(deg) + .006)), 2, mode='wrap') + .0045; R0 = about(0., rr * np.sin(rad(deg)), rr * np.cos(rad(deg)))
    print('  hat: ears %.1f mm below the rim, inner length %.1f cm' % ((fr.local([[m['ear_rest'][0], m['ear_rest'][1], m['ear_top']]])[0, 2] - sad(90)) * -1e3, fr.circ * 100))
    ph = rad(np.arange(0, 360, 3.)); tu, tv_ = .0415 * np.sin(ph) * (1 - .27 * np.cos(ph) - .10 * np.cos(ph) ** 2), .002 + .0765 * np.cos(ph); RT = about(0., tu, tv_); HT = max(.1000, fr.local(m['top'][None])[0, 2] + .030); BW = lambda a: .0760 - .0050 * np.sin(rad(a)) ** 2 - .003 * smoothstep(110, 180, np.abs(a)); bh = .0330
    def crown(x, a):
        """radius of the crown wall at height x (0..1) of the ridge"""
        t = rad(a); r0, rt = R0(t), RT(t); g = np.clip(.30 * x + .70 * x ** 1.9, 0, 1); r = r0 + (rt - r0) * g; aa = np.abs(a); r = r - .0100 * np.exp(-((aa - 40) / 21.) ** 2 - ((x - .70) / .20) ** 2) + .0015 * np.exp(-(aa / 14.) ** 2 - ((x - .72) / .2) ** 2); return r
    def surf(T, S_):
        a = (S_[0] + 180) % 360 - 180; t = rad(a); ca = np.cos(t); base = sad(a); r0 = R0(t); hr = HT + .0030 * ca - .002 * (1 - ca) * .5; w = lambda x: base * (1 - x) ** 2 + x * hr; cw = lambda x: crown(x, a); rg = cw(.93); ct = []
        dent = lambda q: (.0275 * (1 - smoothstep(0, 1, q)) + .004)      # depth of the crease below the ridge
        ct.append((0 * a, hr * 0 + HT - dent(0.) + 0 * a)); ct.append((rg * .36, hr - dent(.30))); ct.append((rg * .66, hr - dent(.82)))
        ct += [(rg * .885, hr + .0002), (rg * 1.0, hr - .0060)]                                                      # ridge
        ct += [(cw(.84), w(.84)), (cw(.70), w(.70)), (cw(.56), w(.56)), (cw(.43), w(.43))]                           # wall
        xb = bh / hr; ct += [(cw(xb + .012), w(xb + .012)), (cw(xb) + .0016, w(xb)), (cw(.03) + .0016, w(.03)), (r0 + .0008, base + .0004)]   # ribbon
        bw = BW(a); aa = np.abs(a); lift = lambda q: base * (1 - q) + .0150 * np.sin(t) ** 2 * q ** 2.2 - .0110 * np.clip(ca, 0, 1) ** 2 * q ** 1.6 - .0035 * np.clip(-ca, 0, 1) ** 2 * q ** 1.5 - .0025 * np.sin(np.pi * q); th = .0012
        ct += [(r0 + bw * q, lift(q) + th) for q in (.10, .45, .80, .985)]; ct += [(r0 + bw + .0010, lift(1.))]; ct += [(r0 + bw * q, lift(q) - th) for q in (.985, .60, .0)]; ct += [(r0 - .0005, base + .0120), (np.maximum(hd(a, base + .013) - .0015, .03), base + .0130)]
        X = spline_rows(np.array([np.stack(x, -1) for x in ct]), T[:, 0]); r, z = X[..., 0], X[..., 1]; P = np.stack([r * np.sin(t), r * np.cos(t), z], -1); f = smoothstep(.2, 2., T) * (1 - smoothstep(8.4, 9.2, T)); brim = smoothstep(13, 14.5, T) * (1 - smoothstep(18.4, 19., T)); d = noise3(P, 13., 3) * .0011 * f; n = nrm(np.stack([P[..., 0], P[..., 1], np.where(f > 0, .02, 0)], -1)); P = P + n * d[..., None]; P[..., 2] += noise3(P, 9., 6) * .0016 * brim
        # flat bow on the left side
        a2 = a[None]; bow = smoothstep(10.0, 10.25, T) * (1 - smoothstep(11.0, 11.3, T)) * smoothstep(69., 70.5, a2) * (1 - smoothstep(106., 107.5, a2)); kn = smoothstep(83., 84., a2) * (1 - smoothstep(92., 93., a2)); P[..., :2] += nrm(P[..., :2]) * (bow * (.0012 + .0012 * kn))[..., None]
        a3 = np.degrees(np.arctan2(P[..., 0], P[..., 1])); rc = np.hypot(P[..., 0], P[..., 1]); lim = hd(a3, P[..., 2]) + .0040; go = (T > 4.5) & (T < 12.5) & (lim > rc); g = np.where(go, lim / np.maximum(rc, .02), 1.); P[..., 0] *= g; P[..., 1] *= g; return fr.world(P)
    C = 48; K = 24; gh = Grid(surf, np.arange(23.), np.linspace(360, 0, C + 1), N=6, wrap=True, pole=True); Hn = gh.fine_normals(); V, F, i, j = gh.low(); N = pole_normals(V, F, C); ar = np.concatenate([[np.zeros(gh.H.shape[1])], np.cumsum(np.linalg.norm(np.diff(gh.H, axis=0), axis=2), 0)]); ar = gaussian_filter1d(ar, 5, axis=1, mode='wrap'); e_ = 17 * 6      # row of the brim edge
    mirror_ = np.where(np.arange(len(ar))[:, None] <= e_, ar, 2 * ar[e_][None] - ar); mirror_ = np.maximum(mirror_, 0); an = rad(gh.S); XY = np.stack([mirror_ * np.sin(an), mirror_ * np.cos(an)], -1); lo, hi = XY.reshape(-1, 2).min(0), XY.reshape(-1, 2).max(0); size = float((hi - lo).max()) + .008; o1 = np.array([size, size]) / 2 - (lo + hi) / 2; uvn = ((XY + o1) / size)[::6, ::6]; k2 = lambda q: np.stack([q[i, j], q[i, j + 1], q[i + 1, j + 1], q[i + 1, j]], 1); U = k2(uvn)
    # the underside of the brim gets its own small felt square in the free corner of the texture, repeated back and forth around the hat
    und = (i >= 17) & (i < 20); q0, sd = .006, .070 / size; wave = lambda c: (4 - np.abs(c % 8 - 4)) / 4.; vr = np.array([1., .985, .60, 0.])
    for k_, (di, dj) in enumerate(((0, 0), (0, 1), (1, 1), (1, 0))): U[und, k_] = np.stack([q0 + sd * wave(j[und] + dj), q0 + sd * vr[i[und] + di - 17]], 1)
    print('  hat: texture %.0f mm, crown %.0f mm high' % (size * 1e3, HT * 1e3)); L_ = fr.local(gh.H[5 * 6:12 * 6].reshape(-1, 3)); print('  hat: smallest distance to the head %.1f mm' % ((np.hypot(L_[:, 0], L_[:, 1]) - hd(np.degrees(np.arctan2(L_[:, 0], L_[:, 1])), L_[:, 2])).min() * 1e3)); M_ = Mesh(); M_.add(V, F, U, N=N[F]); BUILD.append(('hero_hat', M_.out(), dict(color=TEX + 'acc_hat_color.png', normal=TEX + 'acc_hat_normal.png', mr=TEX + 'acc_hat_mr.png'))); MATS['hero_hat'] = dict(maxTex=1024, maxNormal=1024, q=78, rough=1., metal=1.)
    if A.notex: return
    n = 1024; px = size / n; bk = Bake(n); up_ = i < 17; tb = BVHTree.FromPolygons([tuple(p) for p in V], [tuple(int(q) for q in f) for f in tri(F) if len(set(f)) == 3]); ob = occlusion(gh.H[:e_ + 1:2, ::2], Hn[:e_ + 1:2, ::2], [tb], 40, .08); ob = np.repeat(np.repeat(ob, 2, 0), 2, 1); ob = np.pad(ob, ((0, max(gh.H.shape[0] - ob.shape[0], 0)), (0, 0)), mode='edge')[:gh.H.shape[0], :gh.H.shape[1]]; ob = gaussian_filter(ob, 1.5)[..., None]; a_ = ((gh.S + 180) % 360 - 180)[..., None]; bk.draw(V, F[up_], N[F[up_]], U[up_], gh, Hn, (i[up_], j[up_]), 1, dict(ao=ob, t=gh.T[..., None], c=np.cos(rad(a_)), s=np.sin(rad(a_))))
    t = bk.at['t'][..., 0]; an = np.degrees(np.arctan2(bk.at['s'][..., 0], bk.at['c'][..., 0])); mask = bk.id > 0; rib = smoothstep(9.75, 9.95, t) * (1 - smoothstep(11.7, 11.95, t)); fib = noise(n, .75, 1) * .6 + noise(n, 1.8, 2) * .5; h = fib * .000050 * (1 - rib); y, x = (np.mgrid[0:n, 0:n] + .5) * px - np.array([size / 2 - o1[1] * 0, size / 2])[:, None, None] * 0; rows = np.sin(2 * np.pi * (t - 9.85) * 11.); h = h + rib * rows * .00007; edge_line = np.exp(-((t - 15.86) / .035) ** 2); dash = (np.abs((an / 360 * 330) % 1 - .5) < .33); h = h - edge_line * (.4 + .6 * dash) * .00045 * (1 - rib)
    bow = rib * smoothstep(69., 70.5, an) * (1 - smoothstep(106., 107.5, an)); kn = rib * smoothstep(83., 84., an) * (1 - smoothstep(92., 93., an)); eb = bow * np.maximum(np.exp(-((an - 70.) / .8) ** 2) + np.exp(-((an - 107.) / .8) ** 2), np.exp(-((an - 83.5) / .8) ** 2) + np.exp(-((an - 92.5) / .8) ** 2)); h = h - eb * .0004; h = np.where(mask, h, 0); bk.add_height(gaussian_filter(h, .5), px); nor = dilate(bk.nor, mask, 10); far = ~dilate(mask[..., None].astype('f4'), mask, 10)[..., 0].astype(bool); nor[far] = [0, 0, 1]; ao = np.where(mask, bk.at['ao'][..., 0], 1); a1 = np.clip((ao - .1) / .8, 0, 1)
    felt, satin = rgb(35, 33, 34), rgb(19, 19, 22); c = felt * (1 - rib[..., None]) + satin * rib[..., None]; c = c * (.62 + .38 * a1[..., None]) * (1 + (fib * .10 + noise(n, 14, 5) * .05)[..., None] * (1 - rib[..., None])); c = c * (1 - eb[..., None] * .5) * (1 + edge_line[..., None] * dash[..., None] * 2.2); bind = smoothstep(16.0, 16.2, t); c = c * (1 + bind[..., None] * .55); c = dilate(c.astype('f4'), mask, 10); c[far] = felt
    vy, ux = (np.mgrid[0:n, 0:n] + .5) / n; vy, ux = (vy - q0) / sd, (ux - q0) / sd; pa = (abs(vy - .5) < .54) & (abs(ux - .5) < .54); ln = np.exp(-((vy - .950) / .011) ** 2); ds = np.abs((ux * 23) % 1 - .5) < .33; hp = gaussian_filter(fib * .00005 - ln * (.4 + .6 * ds) * .00035, .5); nq = nrm(np.stack([-(np.roll(hp, -1, 1) - np.roll(hp, 1, 1)) / (2 * px), -(np.roll(hp, -1, 0) - np.roll(hp, 1, 0)) / (2 * px), np.ones_like(hp)], -1))
    cu = felt * UNDER * ((.45 + .55 * smoothstep(0, .55, vy)) * (1 + fib * .10 + noise(n, 14, 7) * .05) * (1 + ln * ds * 1.6))[..., None]; c[pa] = cu[pa]; nor[pa] = nq[pa]; save_png(TEX + 'acc_hat_color.png', L2S(np.clip(c, 0, 1))); save_png(TEX + 'acc_hat_normal.png', nor * .5 + .5); ro = np.where(rib > .5, .60, 1.); s2 = lambda q: q.reshape(n // 2, 2, n // 2, 2).mean((1, 3)); mr = np.stack([np.ones((n // 2, n // 2)), s2(ro), np.zeros((n // 2, n // 2))], -1); save_png(TEX + 'acc_hat_mr.png', mr)

if __name__ == '__main__':
    t0 = time.time(); hdir = A.head if os.path.isabs(A.head) else S + '/hero/' + A.head; H = Head(hdir); H.measure()
    for k, f in (('glasses', glasses), ('cap', cap), ('hat', hat)):
        if k in ONLY: t1 = time.time(); f(H); print('  %s %.1f s' % (k, time.time() - t1))
    keep = OUT + '/accessories.blend'; names = [b[0] for b in BUILD]; clear(); bpy.ops.wm.read_factory_settings(use_empty=True)
    if len(ONLY) < 3 and os.path.exists(keep):       # the other pieces stay as they are
        with bpy.data.libraries.load(keep) as (a, b): b.objects = [o for o in a.objects if o not in names]
        for o in b.objects: bpy.context.scene.collection.objects.link(o)
    for nm, (V, F, U, N), tx in BUILD: mesh_object(nm, V, F, U, N, material(nm, **tx))
    p = OUT + '/mats.json'; d = json.load(open(p)) if os.path.exists(p) else {}; d.update(MATS); json.dump(d, open(p, 'w'), indent=1); bpy.ops.wm.save_as_mainfile(filepath=OUT + '/accessories_new.blend', compress=True); os.replace(OUT + '/accessories_new.blend', keep); print('saved', keep, round(time.time() - t0, 1), 's')
