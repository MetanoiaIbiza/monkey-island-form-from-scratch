# clips.py: ten clips for talking (the calm standing `idle` and the three rests are in still.py)
# for talking with somebody who stands 1.5 m in front: listen, talk (loops), greet, point, shrug, think, laugh, offer, take, no (begin and end in the first picture of listen).
# A pose is a row of numbers (P0 = listening). A gesture gives keys for some of them; the numbers run on smooth curves, and what hangs further out on the arm comes a little later (LAG), so nothing starts or stops at once.
#   clips(sk) -> {name: (seconds, loop, pictures per second, [poses])}          clips.py writes wip/clips.json + .bin for pack.mjs
from rig import *
def V(*a): return np.array(a, float)
IDLE_FEET = poses.IDLE_FEET
# hand shapes: bend of knuckle, middle, tip per finger (added to the rest pose) and thumb
HANDS = dict(relax=(dict(index=(8, 14, 8), middle=(14, 18, 10), ring=(18, 21, 12), pinky=(20, 22, 12)), (12, 8, 8), .38), open=(dict(index=(-2, 6, 3), middle=(1, 7, 4), ring=(3, 8, 5), pinky=(3, 10, 6)), (-4, 2, 0), .75), soft=(dict(index=(2, 12, 7), middle=(8, 15, 9), ring=(13, 18, 10), pinky=(15, 20, 11)), (2, 6, 5), .55),
    point=(dict(index=(-3, 3, 2), middle=(58, 78, 42), ring=(66, 80, 44), pinky=(66, 78, 44)), (-4, 14, 24), .30), cup=(dict(index=(6, 16, 10), middle=(9, 18, 12), ring=(11, 20, 12), pinky=(10, 20, 12)), (-6, 6, 8), .60), grip=(dict(index=(34, 46, 26), middle=(40, 50, 28), ring=(43, 52, 28), pinky=(44, 50, 28)), (22, 20, 14), .25),
    chin=(dict(index=(22, 46, 26), middle=(44, 62, 36), ring=(54, 66, 40), pinky=(56, 66, 40)), (6, 14, 16), .22), flat=(dict(index=(0, 5, 3), middle=(2, 6, 3), ring=(3, 7, 4), pinky=(4, 9, 5)), (6, 4, 4), .35),
    hip=(dict(index=(-4, 4, 2), middle=(-2, 5, 3), ring=(0, 6, 3), pinky=(2, 8, 4)), (-16, -2, 0), .55), shade=(dict(index=(20, 5, 3), middle=(21, 6, 3), ring=(23, 7, 4), pinky=(25, 8, 5)), (12, 6, 4), .30))
HN = list(HANDS)
# body: place of the pelvis (left, back, up in m), turns (yaw, pitch, roll in degrees) of pelvis, spine, head; shoulders up L R, forward L R. arm: away from the body, forward, elbow, forearm inwards, direction of the palm (own left, back, up; for the right arm mirrored: inwards), wrist back, wrist sideways, how far the arm follows the chest
def arm0(**k): return dict(dict(abd=8., fwd=-2., el=17., turn=31., px=1., py=.42, pz=0., wb=0., ws=0., fol=.35, hand='relax', hang=.30), **k)
P0 = dict(px=.021, py=.001, pz=-.0042, pr=V(-3.0, 1.6, -2.4), sp=V(3.6, 1.7, 3.7), hd=V(.4, 2.2, 1.6), cl=V(-2.4, -2.4, -.6, .4), l=arm0(abd=7.6, fwd=8.0, el=22, turn=15), r=arm0(abd=9.4, fwd=4.5, el=27, turn=16))
LAG = dict(abd=0., fwd=0., turn=.03, el=.035, px_=.06, wb=.085, ws=.085, hand=.09, cl=-.03, sp=-.02, hd=.02)
def hand_mix(w):
    """w = {shape: share} -> bends"""
    c = {g: sum(np.array(HANDS[h][0][g], float) * s for h, s in w.items()) for g in FING}; return {g: tuple(v) for g, v in c.items()}, tuple(sum(np.array(HANDS[h][1], float) * s for h, s in w.items())), sum(HANDS[h][2] * s for h, s in w.items())
def build(sk, c):
    """numbers -> pose"""
    p = sk.pose(); torso(p, (c['px'], c['py'], c['pz']), c['pr'], c['sp'], c['hd'], c['cl'])
    for s in 'lr': b, y = IDLE_FEET[s]; leg(p, s, b, y, knee=8 if s == 'l' else 15)
    for s in 'lr':
        a = c[s]; o = 1 if s == 'l' else -1; ref = slerp(I3, p.D('spine_03'), a['fol']); f, n = arm_down(p, s, a['abd'], a['fwd'], a['el'], a['turn'], ref); pn = ref @ V(-o * a['px'], a['py'], a['pz']); d = unit(unit(f) * (1 - a['hang']) + -Z * a['hang']) if a['hang'] > 1e-3 else f
        n0 = unit(pn - d * (pn @ d)); w = np.radians(a['wb']); fd = d * np.cos(w) - n0 * np.sin(w); nn = n0 * np.cos(w) + d * np.sin(w); R = rot(nn, o * a['ws']); set_hand(p, s, hand_R(sk, s, R @ fd, nn)); q, th, fan = hand_mix(a['hw']); fingers(p, s, q, 0, th, fan)
        if a.get('ik') is not None and a['ik'][1] > 0: reach(p, s, *a['ik'])
    return p
def reach(p, s, fn, k):
    """pulls the wrist to a place (fn(p) -> wrist, turn of the hand, pole of the elbow), share k"""
    sk = p.s; w, R, pole = fn(p); R0 = p.D('hand_' + s); w0 = p.pos('hand_' + s); t = lerp(w0, w, k); p.ik('upperarm_' + s, 'lowerarm_' + s, sk.P0['hand_' + s], t, pole); set_hand(p, s, slerp(R0, R, k))
class Track:
    """keys [(seconds, {name: value})]: only what is named moves; at the first and last key everything is as in base"""
    def __init__(T, base, keys, dur, loop=False):
        T.base, T.dur, T.loop = base, dur, loop; T.c = {}; names = {n for _, k in keys for n in k}
        for n in names:
            b = T.get(base, n); K = [(t, k[n]) for t, k in keys if n in k]
            if n.endswith('.hand'): vals = [(t, V(*[1. if h == v else 0. for h in HN])) for t, v in K]; b = V(*[1. if h == b else 0. for h in HN])
            else: vals = [(t, np.asarray(v, float)) for t, v in K]
            if loop: T.c[n] = Curve(vals, dur)
            else:
                if vals[0][0] > 1e-6: vals = [(0., b)] + vals
                if vals[-1][0] < dur - 1e-6: vals = vals + [(dur, b)]
                T.c[n] = Curve(vals)
    @staticmethod
    def get(c, n): a = n.split('.'); return c[a[0]][a[1]] if len(a) > 1 else c[a[0]]
    def at(T, t, over=None):
        c = {k: (dict(v) if isinstance(v, dict) else (v.copy() if isinstance(v, np.ndarray) else v)) for k, v in T.base.items()}; hw = {}
        for n, f in T.c.items():
            k = n.split('.')[-1]; g = 'px_' if len(n.split('.')) > 1 and k in ('px', 'py', 'pz') else k; q = t - LAG.get(g, 0.); q = q % T.dur if T.loop else min(max(q, 0.), T.dur); v = f(q); v = np.asarray(v) if np.ndim(v) else float(v); a = n.split('.')
            if k == 'hand': hw[a[0]] = {h: float(x) for h, x in zip(HN, v) if x > 1e-3}
            elif len(a) > 1: c[a[0]][a[1]] = v
            else: c[a[0]] = v
        for s in 'lr': c[s]['hw'] = hw.get(s) or {c[s]['hand']: 1.}
        if over: over(c, t)
        return c
def breathe(c, t, T=3., k=1.):
    br = wave(t / T, 1, -.25); c['pz'] += .0011 * br * k; c['sp'][1] -= 1.25 * br * k; c['cl'][0] += .95 * br * k; c['cl'][1] += .95 * br * k; c['hd'][1] += .45 * br * k
    for s in 'lr': c[s]['abd'] += .35 * br * k; c[s]['el'] += .7 * br * k
CL = []; E0 = {}
def shot(sk, T, dur, over=None, fps=FPS):
    """numbers -> poses; before that every hanging hand is moved out of the cloth (clear.py), the extra angle runs smoothly"""
    n = int(round(dur * fps)); C = [T.at(i / fps, over) for i in range(n + 1)]
    if CL:
        ks = list(range(0, n + 1, 3)); ks += [n] if ks[-1] != n else []; tt = np.arange(n + 1) / fps
        for s in 'lr':
            raw = []
            for i in ks:
                c = C[i]
                if c[s]['el'] > 62 or c[s]['abd'] > 40: raw.append(0.); continue
                def make(a): d = dict(c); d[s] = dict(c[s]); d[s]['abd'] = c[s]['abd'] + a; return build(sk, d)
                raw.append(CL[0].extra(make, s))
            raw = np.array(raw); m = len(raw); pad = (lambda v, k: np.concatenate([v[-1 - k:-1], v, v[1:1 + k]])) if T.loop else (lambda v, k: np.concatenate([[E0.get(s, v[0])] * k, v, [E0.get(s, v[-1])] * k])); big = pad(raw, 4); big = np.array([big[max(0, i - 2):i + 3].max() for i in range(len(big))]); g = np.exp(-.5 * (np.arange(-2, 3) / 1.1) ** 2); g /= g.sum(); sm = np.convolve(big, g, 'same')[4:-4]
            if T.loop and s not in E0: E0[s] = float(sm[0])
            e = np.interp(tt, np.array(ks) / fps, sm); k = np.minimum(tt, dur - tt) / .16; k = np.clip(k, 0, 1); k = k * k * (3 - 2 * k); e = e * k + E0.get(s, 0.) * (1 - k); T.extra = getattr(T, 'extra', {}); T.extra[s] = (float(raw.max()), float(e.max()))
            for i in range(n + 1): C[i][s] = dict(C[i][s]); C[i][s]['abd'] += float(e[i])
        print('extra angle', T.extra, flush=True) if os.environ.get('SAY') else None
    return [build(sk, c) for c in C]
# ---------------------------------------------------------------- the clips
def listen(sk, dur=6.):
    """weight goes slowly from the left leg to the middle and back, two breaths, a small nod now and then"""
    def over(c, t):
        u = t / dur; s = .5 - .5 * math.cos(2 * math.pi * u); s = s * s * (3 - 2 * s); breathe(c, t); c['px'] -= .026 * s; c['py'] += .004 * wave(u, 1, .2) - .004 * wave(0, 1, .2); c['pr'][2] += 3.1 * s; c['sp'][2] -= 4.2 * s; c['pr'][0] += 2.0 * s; c['sp'][0] -= 2.4 * s; c['hd'][2] -= 2.6 * s; c['hd'][0] += .8 * wave(u, 2, 0)
        for t0, a in ((1.55, 2.6), (1.98, 1.5), (4.45, 2.0)): c['hd'][1] += a * math.exp(-((t - t0) / .13) ** 2)      # nods
        c['r']['el'] += 3.5 * s; c['r']['fwd'] += 1.2 * wave(u, 1, -.05) - 1.2 * wave(0, 1, -.05); c['l']['fwd'] += 1.0 * wave(u, 1, .05) - 1.0 * wave(0, 1, .05); c['l']['el'] += 1.5 * s
    return shot(sk, Track(P0, [], dur, True), dur, over)
def L(**k): return {'l.' + a: b for a, b in k.items()}
def R(**k): return {'r.' + a: b for a, b in k.items()}
def talk(sk, dur=6.):
    """a friendly question: the open right hand comes up, two small beats, opens to the side, waits; then the left one helps a little"""
    b = P0['r']; up = dict(fol=.7, hang=.05); K = [(0, {**R(abd=b['abd'], fwd=b['fwd'], el=b['el'], turn=b['turn'], px=b['px'], py=b['py'], pz=b['pz'], wb=0, ws=0, hand='relax', fol=.35, hang=.3), 'sp': P0['sp'], 'hd': P0['hd'], 'px': P0['px'], 'pr': P0['pr'], 'cl': P0['cl']}),
        (.42, {**R(abd=11, fwd=13, el=80, turn=20, px=.75, py=.1, pz=.75, wb=4, hand='soft', **up), 'hd': V(.4, .6, 1.0), 'cl': V(-2.2, -.6, -.4, 2.0)}), (.66, {**R(el=86, fwd=14, wb=14), 'hd': V(.6, 4.2, 1.8)}), (.86, {**R(el=79, fwd=12, wb=2, turn=16), 'hd': V(.6, 1.6, 1.4)}), (1.12, {**R(el=88, wb=16, turn=13), 'hd': V(.2, 4.6, 2.4)}),
        (1.62, {**R(abd=14, fwd=14, el=78, turn=-6, px=.35, py=-.1, pz=1.05, wb=10, ws=-6, hand='open', fol=.7, hang=0), 'hd': V(-1.6, .4, 5.6), 'sp': V(2.0, .8, 2.4), 'pr': V(-3.6, 1.6, -1.6), 'px': .015, 'cl': V(-1.6, 1.6, -.2, 2.6)}), (2.10, {**R(el=74, turn=-9, wb=14), 'hd': V(-1.8, 1.8, 6.0)}), (2.45, {**R(abd=14, el=77, turn=-5), 'hd': V(-1.2, 1.2, 4.6)}),
        (3.05, {**R(abd=11, fwd=10, el=74, turn=24, px=.85, py=.1, pz=.55, wb=2, ws=0, hand='soft', fol=.7, hang=.06), 'sp': V(4.2, 2.4, 3.2), 'hd': V(1.6, 2.4, .6), 'px': .008, 'pr': V(-1.8, 1.8, -.8), 'cl': V(-1.4, -1.0, 1.2, 1.2)}), (3.32, {**R(el=80, wb=12), 'hd': V(1.8, 5.0, .4)}), (3.70, {**R(el=72, wb=3), 'hd': V(1.6, 2.4, .2)}), (4.10, {**R(el=77, wb=10, turn=30), 'hd': V(1.2, 4.0, .8)}),
        (5.05, R(abd=b['abd'] + .6, fwd=b['fwd'] + 1, el=b['el'] + 6, turn=b['turn'], px=1., py=.42, pz=0, wb=0, ws=0, hand='relax', fol=.35, hang=.28))]
    a = P0['l']; K += [(0, L(abd=a['abd'], fwd=a['fwd'], el=a['el'], turn=a['turn'], px=1., py=.42, pz=0., wb=0, hand='relax', fol=.35, hang=.3)), (2.3, L(abd=a['abd'] + .8, el=a['el'] + 3, fwd=a['fwd'])), (3.15, L(abd=11, fwd=4, el=52, turn=26, px=1, py=.1, pz=.45, wb=6, hand='soft', fol=.6, hang=.14)), (3.75, L(el=48, turn=20, wb=10)), (4.15, L(el=54, turn=17, wb=3)), (5.15, L(abd=a['abd'], fwd=a['fwd'], el=a['el'] + 3, turn=a['turn'], px=1., py=.42, pz=0., wb=0, hand='relax', fol=.35, hang=.3))]
    return shot(sk, Track(P0, sorted(K, key=lambda k: k[0]), dur, True), dur, lambda c, t: breathe(c, t, 3., .8))
def once(sk, K, dur, over=None):
    def o(c, t): breathe(c, t, 3., .6 * (1 - ease(t / .3) * ease((dur - t) / .3)) + .4); over and over(c, t)
    return shot(sk, Track(P0, sorted(K, key=lambda k: k[0]), dur), dur, o)
def greet(sk, dur=2.1):
    up = dict(fol=.8, hang=0, px=.10, py=-1, pz=.12, hand='open'); K = [(.10, {**R(abd=8.4, fwd=0, el=30), 'cl': V(-2.6, -3.4, -.6, .2), 'sp': V(3.4, 2.4, 3.4)}), (.27, R(abd=15, fwd=13, el=82, turn=9)), (.50, {**R(abd=38, fwd=24, el=131, turn=-14, wb=10, ws=4, **up), 'cl': V(-3.0, 5.0, -.8, 2.4), 'sp': V(2.4, -.6, 5.6), 'hd': V(-1.6, -1.6, -2.6), 'px': .025, 'pr': V(-3.4, 1.0, -3.2)}),
        (.74, {**R(turn=-24, ws=-15, el=127), 'hd': V(-1.6, 4.5, -3.4)}), (.98, {**R(turn=-7, ws=15, el=131), 'hd': V(-1.2, 1.0, -3.0)}), (1.21, {**R(turn=-21, ws=-12, el=128)}), (1.40, {**R(abd=36, fwd=23, turn=-10, ws=8, el=128, wb=8, **up), 'cl': V(-2.8, 3.6, -.8, 2.0), 'sp': V(2.8, .4, 5.0), 'hd': V(-.6, 1.6, -1.6)}), (1.86, {**R(abd=9.6, fwd=6, el=36, turn=17, wb=-6, ws=0, px=1, py=.30, pz=0, hand='relax', fol=.35, hang=.22)})]
    return once(sk, K, dur)
def point(sk, dur=2.3):
    """left arm, 38 degrees to the own left, a little up"""
    out = dict(fol=.75, hang=0, px=.55, py=.15, pz=-1., hand='point'); K = [(.12, {**L(abd=9, fwd=3, el=26), 'sp': V(1.6, 2.2, 3.2), 'hd': V(1.0, 1.2, 1.2)}), (.52, {**L(abd=80, fwd=46, el=8, turn=18, wb=12, ws=0, **out), 'cl': V(5.5, -3.0, 6.0, -1.5), 'sp': V(12, -1.0, 1.0), 'pr': V(1.5, 1.4, -3.0), 'px': .029, 'hd': V(17, -3.0, -1.4)}),
        (.74, {**L(abd=77, fwd=45, el=15, wb=15), 'cl': V(4.6, -3.0, 5.0, -1.5)}), (.98, {**L(abd=79, fwd=47, el=9, wb=11), 'hd': V(16, -2.4, -1.0)}), (1.36, {**L(abd=76, fwd=44, el=15, turn=18, wb=13, **out), 'cl': V(4.0, -2.8, 4.6, -1.0), 'sp': V(10, .2, 1.6), 'pr': V(1.0, 1.5, -2.8), 'px': .027, 'hd': V(4.0, 1.0, .4)}), (1.98, {**L(abd=8.2, fwd=9, el=28, turn=15, px=1, py=.35, pz=0, wb=-5, hand='relax', fol=.35, hang=.24), 'hd': V(.4, 3.2, 1.4)})]
    K += [(.55, R(abd=10.5, fwd=0, el=25)), (1.3, R(abd=10, fwd=1.5, el=26))]; return once(sk, K, dur)
def shrug(sk, dur=1.8):
    r = dict(abd=15, fwd=9, el=77, turn=-17, px=.20, py=-.18, pz=1, wb=18, ws=-6, hand='open', fol=.7, hang=0); l = dict(abd=13, fwd=3, el=63, turn=-13, px=.32, py=-.10, pz=1, wb=12, ws=-4, hand='soft', fol=.7, hang=0)
    K = [(.10, {**R(abd=8.4, el=31), 'cl': V(-3.4, -3.6, -.6, .4)}), (.46, {**R(**r), 'cl': V(11, 14.5, 1.0, 2.0), 'sp': V(3.0, -2.0, 5.2), 'hd': V(-2.2, 3.0, 10.0), 'pr': V(-3.2, 2.0, -2.0), 'pz': -.0070}), (.52, L(**l)), (.62, {'cl': V(13.5, 16.0, 1.0, 2.0)}), (.98, {**R(**{**r, 'el': 74, 'turn': -19, 'wb': 21}), 'cl': V(11, 13.4, .8, 2.0), 'sp': V(2.8, -1.4, 5.4), 'hd': V(-2.6, 4.0, 10.8), 'pz': -.0068}), (1.02, L(**{**l, 'el': 60, 'wb': 15})),
        (1.28, {'cl': V(-1.4, -1.0, -.6, .4)}), (1.52, {**R(abd=9.6, fwd=5, el=33, turn=17, px=1, py=.34, pz=0, wb=-5, ws=0, hand='relax', fol=.35, hang=.24), 'hd': V(.2, 3.0, 2.4)}), (1.56, L(abd=7.9, fwd=8.5, el=24, turn=15, px=1, py=.36, pz=0, wb=-4, ws=0, hand='relax', fol=.35, hang=.26))]
    return once(sk, K, dur)
def laugh(sk, dur=2.4):
    """a breath in, the head goes back, the shoulders shake, it bends him forward a little"""
    r = dict(abd=15, fwd=16, el=88, turn=38, px=.80, py=.75, pz=.25, wb=6, hand='soft', fol=.9, hang=.05); K = [(.22, {'sp': V(3.2, -5.5, 3.4), 'cl': V(2.0, 2.4, -.8, .2), 'hd': V(-1.0, -8.5, 2.6), 'pr': V(-3.0, .4, -2.2), 'pz': -.0036}), (.62, {'sp': V(2.4, -1.0, 2.8), 'hd': V(-2.4, -9.5, 4.0), 'cl': V(3.0, 3.4, 1.0, 2.0), 'pr': V(-3.4, 2.2, -1.8), 'py': .010}), (1.20, {'sp': V(1.0, 11.5, 1.6), 'hd': V(-3.0, 7.0, 5.0), 'cl': V(2.0, 2.6, 2.4, 3.4), 'pr': V(-3.6, 5.6, -1.2), 'py': .026, 'pz': -.0085}), (1.62, {'sp': V(2.0, 7.0, 2.4), 'hd': V(-1.6, 2.5, 3.6), 'cl': V(-.6, 0, .8, 1.6), 'pr': V(-3.4, 3.6, -1.8), 'py': .014, 'pz': -.0062})]
    K += [(.10, R(el=31)), (.56, R(**r)), (1.16, R(**{**r, 'el': 84, 'abd': 16, 'fwd': 13})), (1.52, R(**{**r, 'el': 82, 'fwd': 13})), (2.10, R(abd=9.6, fwd=6, el=33, turn=18, px=1, py=.40, pz=0, wb=-3, hand='relax', fol=.35, hang=.26)), (.60, L(abd=11, fwd=3, el=30, turn=14, wb=4)), (1.22, L(abd=11, fwd=16, el=32, turn=14)), (2.0, L(abd=7.9, fwd=9, el=24, turn=15, wb=0))]
    def shake(c, t):
        e = ease((t - .30) / .14) * (1 - ease((t - 1.35) / .55)); w = math.sin(2 * math.pi * 4.6 * (t - .30)); w2 = math.sin(2 * math.pi * 4.6 * (t - .30) - 1.1); c['cl'][0] += 2.6 * w * e; c['cl'][1] += 3.0 * w * e; c['sp'][1] += 1.5 * w2 * e; c['pz'] += .0022 * w * e; c['hd'][1] += 1.3 * w2 * e; c['r']['el'] += 1.8 * w2 * e; c['l']['el'] += 1.2 * w2 * e
    return once(sk, K, dur, shake)
def offer(sk, dur=2.4):
    r = dict(abd=6, fwd=36, el=60, turn=14, px=.12, py=-.12, pz=1, wb=8, ws=-2, hand='cup', fol=.8, hang=0); K = [(.12, {**R(abd=9.8, fwd=7, el=38, turn=15, wb=-3), 'sp': V(1.6, 1.0, 3.6)}), (.42, R(abd=10, fwd=20, el=80, turn=18, px=.5, pz=.8, py=0, hang=.05, fol=.7, hand='cup')), (.72, {**R(**r), 'cl': V(-2.8, -.4, -1.5, 7.0), 'sp': V(8.0, 5.0, 1.8), 'pr': V(-.6, 3.2, -2.0), 'hd': V(2.2, 4.0, .6), 'py': -.014, 'px': .012}), (.92, {**R(**{**r, 'el': 57, 'wb': 4}), 'hd': V(2.0, 1.0, 2.6)}), (1.20, R(**{**r, 'el': 59, 'fwd': 37, 'wb': 7})), (1.56, {**R(**{**r, 'el': 58, 'wb': 9}), 'cl': V(-2.6, -.8, -1.2, 6.0), 'sp': V(7.4, 4.6, 2.0), 'pr': V(-.9, 3.0, -2.0), 'hd': V(1.8, 1.6, 3.2), 'py': -.012, 'px': .013}),
        (2.08, R(abd=9.6, fwd=7, el=36, turn=18, px=1, py=.36, pz=0, wb=-4, ws=0, hand='relax', fol=.35, hang=.24)), (.72, L(abd=8.6, fwd=4, el=23)), (1.56, L(abd=8.4, fwd=5, el=23))]
    return once(sk, K, dur)
def take(sk, dur=2.3):
    r = dict(abd=7, fwd=46, el=40, turn=12, px=.75, py=-.05, pz=.85, wb=4, ws=0, hand='open', fol=.8, hang=0); g = dict(abd=11, fwd=9, el=98, turn=33, px=.60, py=.25, pz=.85, wb=-2, ws=0, hand='grip', fol=.8, hang=0)
    K = [(.10, {**R(abd=9, fwd=0, el=33), 'sp': V(2.6, 1.2, 3.6)}), (.60, {**R(**r), 'cl': V(-2.8, -.6, -1.8, 8.5), 'sp': V(9.4, 6.0, 1.4), 'pr': V(-.2, 3.6, -1.8), 'hd': V(1.6, 6.0, .4), 'py': -.018, 'px': .010}), (.78, {**R(**{**r, 'fwd': 47, 'el': 38, 'hand': 'cup'}), 'hd': V(1.6, 7.0, .2)}), (.94, R(**{**r, 'fwd': 44, 'el': 44, 'hand': 'grip', 'wb': -2})), (1.34, {**R(**g), 'cl': V(-2.4, -1.6, -.6, 1.6), 'sp': V(4.2, 2.8, 3.0), 'pr': V(-2.4, 2.0, -2.2), 'hd': V(-1.4, 8.0, 1.2), 'py': 0, 'px': .019}), (1.52, {**R(**{**g, 'el': 95})}), (1.60, {'hd': V(-.4, 5.5, 2.4)}), (1.76, {'hd': V(.6, .8, 2.6)}), (2.10, R(abd=9.6, fwd=6, el=34, turn=18, px=1, py=.40, pz=0, wb=-2, hand='relax', fol=.35, hang=.26)), (.62, L(abd=9, fwd=3, el=23)), (1.30, L(abd=7.8, fwd=8, el=22))]
    return once(sk, K, dur)
def no(sk, dur=1.8):
    """shakes the head, the hand wipes it away once"""
    r = dict(abd=14, fwd=14, el=78, turn=26, px=.10, py=-.55, pz=-.85, wb=22, ws=0, hand='flat', fol=.7, hang=0); K = [(.10, {'hd': V(-3, 1.4, 1.4)}), (.27, {'hd': V(-12, 3.2, .6)}), (.50, {'hd': V(12.5, 3.6, .8)}), (.74, {'hd': V(-10.5, 3.6, 1.0)}), (.97, {'hd': V(8.0, 3.2, 1.6)}), (1.20, {'hd': V(-3.6, 2.8, 1.8)}), (1.42, {'hd': V(1.4, 2.4, 1.6)}), (.30, {'sp': V(4.4, -.4, 3.4), 'cl': V(-2.6, .4, -.8, 1.4)}), (.95, {'sp': V(1.6, -.8, 4.6), 'pr': V(-3.8, 1.2, -2.8), 'cl': V(-2.6, 1.0, -.8, 2.0)}),
        (.36, R(**r)), (.72, R(**{**r, 'turn': -7, 'ws': -16, 'abd': 15})), (.96, R(**{**r, 'turn': 2, 'ws': 6, 'abd': 14.5, 'el': 75})), (1.48, R(abd=9.6, fwd=6, el=34, turn=17, px=1, py=.36, pz=0, wb=-5, ws=0, hand='relax', fol=.35, hang=.24)), (.45, L(abd=8, el=24)), (1.0, L(abd=8.4, el=26))]
    return once(sk, K, dur)
CHIN = V(0, -.1720, 1.5790)      # just under the tip of the chin (rest pose, Blender axes)
def think(sk, dur=2.6):
    """thumb and bent index finger at the chin, strokes the beard twice, looks up to the side"""
    def goal(st):
        def fn(p):
            H = p.D('head'); f, n, a = palm(sk, 'r'); at = p.pos('head') + H @ (CHIN - sk.P0['head']) + V(-.024, -.011 - .003 * st, .006 - .014 * st); fd = unit(V(.62, .28, .70)); pn = unit(V(.30, .92, -.30)); Rh = hand_R(sk, 'r', fd, unit(pn - fd * (pn @ fd))); tip = (sk.P0['index_02_r'] + sk.P0['thumb_03_r']) / 2; return at - Rh @ (tip - sk.P0['hand_r']), Rh, V(-.55, -.15, -1.)
        return fn
    K = [(.10, {**R(el=31), 'sp': V(3.4, 1.0, 3.6)}), (.58, {**R(abd=14, fwd=26, el=118, turn=34, px=.6, py=.8, pz=0, hand='chin', fol=.8, hang=0), 'cl': V(-2.6, 1.4, -.4, 4.5), 'sp': V(1.4, 2.4, 5.0), 'hd': V(-3.4, -.5, -3.2), 'px': .026, 'pr': V(-3.8, 1.6, -3.2)}), (1.30, {'hd': V(-4.6, -2.2, -4.0)}), (1.86, {**R(abd=14, fwd=26, el=118, turn=34, px=.6, py=.8, pz=0, hand='chin', fol=.8, hang=0), 'cl': V(-2.6, 1.2, -.4, 4.0), 'sp': V(1.8, 2.2, 4.8), 'hd': V(-2.6, .5, -2.4), 'px': .025, 'pr': V(-3.6, 1.6, -3.0)}), (2.36, R(abd=9.6, fwd=6, el=36, turn=17, px=1, py=.38, pz=0, hand='relax', fol=.35, hang=.24)), (.7, L(abd=8, fwd=10, el=27)), (1.8, L(abd=8, fwd=10, el=27))]
    def over(c, t): k = smooth((t - .16) / .46) * (1 - smooth((t - 1.84) / .46)); st = .5 - .5 * math.cos(2 * math.pi * clampf((t - .74) / .52, 0, 2)); c['r']['ik'] = (goal(st), k)
    return once(sk, K, dur, over)
def clampf(v, a, b): return min(b, max(a, v))
CLIPS = dict(listen=(listen, True, 6.), talk=(talk, True, 6.), greet=(greet, False, 2.1), point=(point, False, 2.3), shrug=(shrug, False, 1.8), think=(think, False, 2.6), laugh=(laugh, False, 2.4), offer=(offer, False, 2.4), take=(take, False, 2.3), no=(no, False, 1.8))
def clips(sk, only=None, M=None):
    if M is not None and not CL: from clear import Clear; CL.append(Clear(M, sk)); listen(sk)      # listen first: its beginning is the rest of all others
    from still import still, STILL; rest = [n for n in STILL if not only or n in only]; o = {n: (d, loop, FPS, f(sk)) for n, (f, loop, d) in CLIPS.items() if not only or n in only}; o.update(still(sk, rest) if rest else {}); return o
# ---- writing ----
def tol(b):
    """allowed error in degrees when pictures are left out"""
    return .22 if any(k in b for k in ('index', 'middle', 'ring', 'pinky', 'thumb')) else .035 if any(k in b for k in ('pelvis', 'thigh', 'calf', 'foot', 'ball')) else .07
def slerps(a, b, f):
    d = (a * b).sum(-1, keepdims=True); b = np.where(d < 0, -b, b); d = np.abs(d).clip(-1, 1); w = np.arccos(d); s = np.sin(w); f = f[:, None]; k = s < 1e-6; s = np.where(k, 1, s); q = np.where(k, a + (b - a) * f, a * np.sin((1 - f) * w) / s + b * np.sin(f * w) / s); return q / np.linalg.norm(q, axis=-1, keepdims=True)
def thin(q, limit, quat=True):
    """largest regular step with which the straight way between the kept pictures stays within the limit -> list of pictures"""
    n = len(q) - 1
    if (np.degrees(2 * np.arccos(np.abs((q * q[0]).sum(1)).clip(0, 1))).max() if quat else np.abs(q - q[0]).max()) < limit * .5: return [0]
    for st in (15, 10, 6, 5, 4, 3, 2, 1):
        k = list(range(0, n, st)) + [n]
        if len(k) > 2 and n - k[-2] < st * .5: k.pop(-2)
        j = np.clip(np.searchsorted(k, np.arange(n + 1), 'right') - 1, 0, len(k) - 2); a, b = np.array(k)[j], np.array(k)[j + 1]; f = (np.arange(n + 1) - a) / (b - a); e = np.degrees(2 * np.arccos(np.abs((slerps(q[a], q[b], f) * q).sum(1)).clip(0, 1))).max() if quat else np.abs(q[a] + (q[b] - q[a]) * f[:, None] - q).max()
        if e < limit or st == 1: return k
WIDE = ('idle', 'rest_sea', 'rest_roll', 'rest_hips')      # seen from further away: a little coarser, saves a third
def bake(sk, got, path, loose=1.):
    from store import Store
    st = Store(path); out = []
    for n, (dur, loop, fps, P) in got.items():
        N = [kit.nodes(sk, p) for p in P]; ch = []; bones = [b for b in sk.names if b in N[0][0]]
        for b in bones:
            q = np.array([x[0][b] for x in N])
            for i in range(1, len(q)): q[i] *= -1 if q[i] @ q[i - 1] < 0 else 1
            if loop: q[-1] = q[0] * (1 if q[-1] @ q[0] > 0 else -1)
            k = thin(q, tol(b) * loose * (2. if n in WIDE else 1.)); ch.append(dict(bone=b, path='rotation', t=st.put(f'{n}/{b}/t', (np.array(k) / fps).astype('f4')), v=st.put(f'{n}/{b}/q', np.round(q[k] * 32767).astype('i2'))))
        t = np.array([x[1] for x in N]); t[-1] = t[0] if loop else t[-1]; k = thin(t, .00025 * loose, False); ch.append(dict(bone='pelvis', path='translation', t=st.put(f'{n}/pelvis/tt', (np.array(k) / fps).astype('f4')), v=st.put(f'{n}/pelvis/p', t[k].astype('f4')))); out.append(dict(name=n, ch=ch))
        if loose == 1: print(n, dur, 's pictures', len(P), 'rows of numbers', sum(st.a[c['v']]['shape'][0] for c in ch), 'of', len(P) * len(ch), flush=True)
    st.meta = dict(clips=out); st.save()
if __name__ == '__main__':
    import pickle, time; from gl import Model
    t0 = time.time(); sk = load_sk(); only = sys.argv[1].split(',') if len(sys.argv) > 1 else None; import clips as K; from still import STILL; got = K.clips(sk, only, Model(A + '/wip/new')); pk = A + '/wip/poses.pkl'; old = pickle.load(open(pk, 'rb')) if only and os.path.exists(pk) else {}
    old.update({n: (d, l, f, [(p.d, p.t) for p in P]) for n, (d, l, f, P) in got.items()}); pickle.dump(old, open(pk, 'wb'))
    def pose(d, t): p = sk.pose(); p.d, p.t = d, t; return p
    allc = {n: (old[n][0], old[n][1], old[n][2], [pose(*x) for x in old[n][3]]) for n in [*CLIPS, *STILL] if n in old}; bake(sk, allc, A + '/wip/clips'); bake(sk, allc, A + '/wip/clips_m', 2.2); print('time', round(time.time() - t0, 1))
