# Clips of the dog for the 28 bone armature of hero/dog/doglib.py. add_clips(rig) is called by export_dog. Blender space: looks along -y, own left = +x, paws on z = 0.
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (HERE + '/../poses', HERE + '/../../poses') if os.path.exists(p + '/posekit.py')]
from posekit import *

FPS = 30
def aimdir(az, el): a, e = math.radians(az), math.radians(el); return np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])     # az = 0 straight back, + = to the own left; el = up

# underside of the finished paws seen from the side: (y, z) from the paw joint, the points that can touch the ground when the paw tilts over pads and claws (measured on the mesh of dog/A)
PAW = dict(fpaw=np.array([(-.080, -.0294), (-.061, -.0352), (-.058, -.0357), (-.010, -.0359), (.000, -.0348), (.010, -.0300), (.0175, -.0150)]), hpaw=np.array([(-.091, -.0334), (-.073, -.0385), (-.067, -.0397), (-.012, -.0398), (.000, -.0362), (.0102, -.0251), (.0140, -.0139)]))
_ROLL = {}
def roll(sk, n, toe):
    """shift of the paw joint when the paw is tilted by `toe` degrees (+ = over the claws): it rolls over its underside without sliding and without going into the ground"""
    k = (n[:4], round(float(toe), 2))
    if k not in _ROLL:
        O = PAW[n[:4]]; R2 = lambda d: np.array([[math.cos(math.radians(d)), -math.sin(math.radians(d))], [math.sin(math.radians(d)), math.cos(math.radians(d))]]); g = O[:, 1].min(); x = np.zeros(2); m = max(1, int(abs(toe) / 1.5)); h = toe / m
        for i in range(m): q = x + O @ R2(i * h).T; c = q[q[:, 1].argmin()]; x = c + R2(h) @ (x - c)
        x[1] += g - (x + O @ R2(toe).T)[:, 1].min(); _ROLL[k] = x
    x = _ROLL[k]; return np.array([0, x[0], x[1]])
def soft(D, L, a=.965, b=.996):
    """distance D, bent softly so that it never passes b * L"""
    return D if D <= a * L else a * L + (b - a) * L * math.tanh((D - a * L) / ((b - a) * L))
def fore_leg(p, s, paw, yaw=0., past=0., scap=None, toe=0., out=0., air=False):
    """front leg: paw = (x, y, lift) of the paw joint; past = extra tilt of the pastern, toe = bend of the paw while lifted, out = elbow outwards. scap = turn of the shoulder blade (pitch, world);
    scap='auto': the blade follows the leg by half and lines up with it the further the leg stretches (smooth, never jumps). air = paw in the air: a goal out of reach is pulled in"""
    sk = p.s; o = 1 if s == 'L' else -1; R = rot(Z, yaw); F = np.array([paw[0], paw[1], sk.P0['fpaw.' + s][2] + paw[2]]) + R @ roll(sk, 'fpaw.' + s, toe); Rp = R @ rot(X, past); C = F - Rp @ (sk.P0['fpaw.' + s] - sk.P0['pastern.' + s])
    if scap == 'auto':
        A, S0, A0, C0 = p.pos('scap.' + s), sk.P0['humer.' + s], sk.P0['scap.' + s], sk.P0['pastern.' + s]; L1 = float(np.linalg.norm((S0 - A0)[1:])); L2 = (sk.len('humer.' + s, 'fore.' + s) + float(np.linalg.norm(C0 - sk.P0['fore.' + s]))) * .999; tilt = lambda v: math.degrees(math.atan2(-v[1], -v[2]))
        v = C - A; D = float(np.linalg.norm(v)); D2 = soft(D, L1 + L2) if air else D; C = A + v * (D2 / D); side = abs(v[0]) / max(D, 1e-6); d = tilt(v); want = tilt(S0 - A0) + .5 * (d - tilt(C0 - A0)) - d; c = (L1 * L1 + D2 * D2 - L2 * L2) / (2 * L1 * D2); top = math.degrees(math.acos(min(1., max(-1., c)))) * (1 - .1 * side) * .97; be = top * math.tanh(want / top) if top > .2 else 0.; p.set('scap.' + s, rot(X, -(d + be - tilt(S0 - A0))))
    elif scap is not None: p.set('scap.' + s, rot(Z, yaw * .3) @ rot(X, scap))
    pole = rot(Z, yaw) @ unit([o * out, 1., .15]); go = lambda: p.ik('humer.' + s, 'fore.' + s, sk.P0['pastern.' + s], C, pole)[1]; ok = go()
    p.reach = float(np.linalg.norm(C - p.pos('humer.' + s))) / (sk.len('humer.' + s, 'fore.' + s) + float(np.linalg.norm(sk.P0['pastern.' + s] - sk.P0['fore.' + s])))
    p.set('pastern.' + s, Rp); p.set('fpaw.' + s, R @ rot(X, toe)); return ok
def hind_leg(p, s, paw, yaw=0., meta=0., out=0., toe=0., air=False):
    """hind leg: paw = (x, y, lift) of the paw joint, meta = turn of the metatarsus (+ = hock moves back and down), out = knee outwards (degrees), air = goal out of reach is pulled in"""
    sk = p.s; o = 1 if s == 'L' else -1; R = rot(Z, yaw); H = np.array([paw[0], paw[1], sk.P0['hpaw.' + s][2] + paw[2]]) + R @ roll(sk, 'hpaw.' + s, toe); Rm = R @ rot(X, -meta); K = H - Rm @ (sk.P0['hpaw.' + s] - sk.P0['meta.' + s])
    A = p.pos('thigh.' + s); L = sk.len('thigh.' + s, 'shin.' + s) + float(np.linalg.norm(sk.P0['meta.' + s] - sk.P0['shin.' + s])); D = float(np.linalg.norm(K - A)); K = A + (K - A) * (soft(D, L) / D) if air else K; p.reach = D / L
    ok = p.ik('thigh.' + s, 'shin.' + s, sk.P0['meta.' + s], K, rot(Z, o * out) @ np.array([0, -1., .1]))[1]; p.set('meta.' + s, Rm); p.set('hpaw.' + s, R @ rot(X, toe)); return ok
def tail(p, a):
    """a = three (azimuth, elevation) pairs"""
    sk = p.s
    for n, to0, (az, el) in zip(('tail1', 'tail2', 'tail3'), (sk.P0['tail2'], sk.P0['tail3'], sk.T0['tail3']), a): d = aimdir(az, el); p.aim(n, to0, d, X, unit(np.cross(d, Z)))
def body(p, T, hips, spine, chest, neck, head, ears=(0, 0, 0, 0)):
    """T = shift of the hips; the rest are world angles (yaw, pitch, roll), pitch > 0 = nose down. ears = (up L, up R, back L, back R) in degrees"""
    p.move('hips', T); p.set('hips', ypr(*hips)); p.set('spine', ypr(*spine)); p.set('chest', ypr(*chest)); p.set('neck', ypr(*neck)); p.set('head', ypr(*head)); ear(p, *ears)
def ear(p, ul, ur, bl=0, br=0):
    p.add('ear.L', rot(Z, bl) @ rot(Y, -ul)); p.add('ear.R', rot(Z, -br) @ rot(Y, ur))
def lids(p, close):
    """eyelids if the model has them: close = 0 open ... 1 shut (bones lid.L / lid.R turn about the x axis)"""
    for n in ('lid.L', 'lid.R'):
        if n in p.s.P0: p.add(n, rot(X, LID * close))
LID = 62.
def pulse(u, at, w):
    """soft single bump around u = at (loop position), width w"""
    d = (u - at + .5) % 1 - .5; return math.exp(-(d / w) ** 2)

# ---------- idle: standing, 3 s ----------
def idle_pose(sk, u):
    p = sk.pose(); br = wave(u, 2, -.25); sw = wave(u, 1, .1); hd = wave(u, 1, .62); wag = wave(u, 4); wl = wave(u, 4, -.12); wt = wave(u, 4, -.24); amp = 1 + .25 * wave(u, 1, .3)
    look = 7 * wave(u, 1, .55) + 2.0 * wave(u, 2, .1); nod = 1.6 * wave(u, 1, .2) + 1.0 * wave(u, 2, .4)
    body(p, (.004 * sw, .002 * wave(u, 1, .4), -.004 + .0012 * br), (1.2 * wag * .5 + .5 * sw, .6, .9 * sw), (.4 * sw, -.4 + .35 * br, .6 * sw), (-.4 * sw, .5 - .5 * br, .3 * sw), (look * .45, -6 - 1.0 * br + nod * .5, 0), (look, 2.0 + nod, 1.2 * wave(u, 1, .3)), (3 + 9 * pulse(u, .34, .035) + 1.5 * hd, 3 + 9 * pulse(u, .40, .035) + 1.5 * hd, 0, 0))
    for s, o in (('L', 1), ('R', -1)):
        fore_leg(p, s, (o * .072, -.226 + (.010 if s == 'L' else -.008), 0), o * 4, scap=0); hind_leg(p, s, (o * .080, .268 + (-.012 if s == 'L' else .010), 0), o * 5, 0, 6)
    tail(p, ((12 * wag * amp, 6), (20 * wl * amp, 0), (28 * wt * amp, 8))); lids(p, max(pulse(u, .70, .018), 0)); return p

# ---------- sit: upright, proud, 2 s ----------
SIT = dict(T=(0, -.100, -.369), hips=-65, spine=-61, chest=-55, neck=-5, head=-2, front=(.078, -.092), hind=(.128, -.006), hyaw=24)
def sit_base(p, T, dh=(0, 0, 0), ds=(0, 0, 0), dc=(0, 0, 0), neck=(0, 0, 0), head=(0, 0, 0), ears=(0, 0, 0, 0), scap=(8, 8), front=None, fyaw=6):
    c = SIT; body(p, np.array(c['T']) + T, (dh[0], c['hips'] + dh[1], dh[2]), (ds[0], c['spine'] + ds[1], ds[2]), (dc[0], c['chest'] + dc[1], dc[2]), (neck[0], c['neck'] + neck[1], neck[2]), (head[0], c['head'] + head[1], head[2]), ears)
    for s, o, sc in (('L', 1, scap[0]), ('R', -1, scap[1])):
        f = front or ((c['front'][0], c['front'][1] - .012), (c['front'][0], c['front'][1] + .012)); x, y = f[0 if s == 'L' else 1]
        fore_leg(p, s, (o * x, y, 0), o * fyaw, 0, scap=-sc); hind_leg(p, s, (o * c['hind'][0], c['hind'][1] + (.008 if s == 'L' else -.008), 0), o * c['hyaw'], 76, 30)
def sit_pose(sk, u):
    p = sk.pose(); br = wave(u, 1, -.25); sw = wave(u, 1, .1); wag = wave(u, 2); w2 = wave(u, 2, -.13); w3 = wave(u, 2, -.26); look = 13 + 2.5 * wave(u, 1, .5)                         # the body sits slightly turned away, the head looks to its own left
    sit_base(p, (.002 * sw, 0, 0), (0, 0, .4 * sw), (0, -.6 * br, .3 * sw), (0, -1.2 * br, 0), (look * .5, -1.0 * br, 0), (look, .8 * wave(u, 1, .3), 1.0 * wave(u, 1, .8)), (4 + 2 * br, 4 + 2 * br, 0, 0))
    tail(p, ((9 * wag, -20), (16 * w2, -4), (24 * w3, 9))); lids(p, pulse(u, .8, .03)); return p

# ---------- pet: sitting, enjoying the hand that strokes head -> neck -> shoulders, 2.4 s (hand comes from his left side) ----------
def pet_pose(sk, u):
    p = sk.pose(); br = wave(u, 1, .1); k = PET_UP(u); wag = wave(u, 4); w2 = wave(u, 4, -.11); w3 = wave(u, 4, -.22); a = 1 + .2 * wave(u, 1, .2)
    sit_base(p, (.012 + .003 * wave(u, 1, .3), 0, 0), (0, -2, 2.5), (0, 1 - 1.5 * k, 4.0 + 1.0 * k), (3, 4.0 - 3.0 * k - .6 * br, 5.0 + 1.5 * k), (7, -7 - 10 * k, 5 + 2 * k), (9 + 2 * wave(u, 1, .3), -9 - 13 * k, 11 + 4.0 * k), (-6 - 22 * PET_EAR(u), -6 - 22 * PET_EAR(u), 12 * PET_EAR(u), 12 * PET_EAR(u)), scap=(8, 10))
    tail(p, ((5 + 22 * wag * a, -20), (6 + 38 * w2 * a, -4), (8 + 50 * w3 * a, 4))); lids(p, PET_LID(u)); return p
PET_UP = Curve([(0, 0.05), (.14, .12), (.42, .95), (.58, 1.0), (.82, .30)], 1.); PET_EAR = Curve([(0, .85), (.10, 1.), (.40, .90), (.62, .25), (.82, .20)], 1.); PET_LID = Curve([(0, .30), (.16, .50), (.60, .54), (.78, .25), (.90, .20)], 1.)

# ---------- walking gaits ----------
def paw_path(ph, duty, mid, V, T, k=4.5, over=1.):
    """one paw over the cycle: ph = 0 touches down, on the ground until `duty`. returns (y, travel 0 front ... 1 back, swing 0..1 or None). On the ground it moves back with exactly the speed V; in the air it leaves and meets the ground with that speed too"""
    ph %= 1.; run = V * T * duty
    if ph < duty: return mid + run * (ph / duty - .5), ph / duty, None
    s = (ph - duty) / (1 - duty); return mid + run * (.5 - smooth(s)) + over * V * T * (1 - duty) * (s * (1 - s) ** k - (1 - s) * s ** k), 1 - ease(s), s
SNIFF_V = .50                                                     # metres per second at which the paws do not slide
NOSE = np.array([0., -.626, .617]); MUZZLE = NOSE[None]           # tip of the nose and the points of the muzzle that can touch the ground, read from the finished head by muzzle()
SN = dict(low=-.010, hips=4, spine=9, chest=30., neck=(-.056, -.034), stretch=.982, down=53, sweep=.050, mid=-.172, wide=.070, clear=.010, lift=.022, toe=78, wrist=58)
def muzzle(rig):
    """reads the head of the mesh that is bound to the rig (rest pose), so that the sniffing nose follows the ground whatever the dog looks like"""
    global NOSE, MUZZLE; P = []; inv = rig.matrix_world.inverted()
    for o in bpy.data.objects:
        if o.type != 'MESH' or not any(m.type == 'ARMATURE' and m.object == rig for m in o.modifiers): continue
        g = {v.index: v.name for v in o.vertex_groups}; M = inv @ o.matrix_world
        for v in o.data.vertices:
            w = max(v.groups, key=lambda e: e.weight, default=None)
            if w is not None and g.get(w.group) in ('head', 'jaw'): P.append(M @ v.co)
    if len(P) < 30: return
    P = np.array(P); ids = set()
    for pit in range(10, 116, 5):
        for rol in (-16, -8, 0, 8, 16): ids.add(int((P @ (rot(Y, rol) @ rot(X, pit)).T)[:, 2].argmin()))
    MUZZLE = P[sorted(ids)]; NOSE = P[P[:, 1].argmin()] * np.array([0., 1., 1.]); print('nose of this dog', NOSE.round(3), 'points of the muzzle', len(MUZZLE))
def sniff_fit(sk):
    """how far the chest goes down depends on the length of the head: neck and head shall point to the ground at the angle SN['down']"""
    G = SN; need = .02 + G['stretch'] * (sk.len('neck', 'head') + float(np.linalg.norm(NOSE - sk.P0['head']))) * math.sin(math.radians(G['down']))
    for c in np.arange(20, 50, .5):
        G['chest'] = float(c); p = sk.pose(); body(p, (0, .006, G['low']), (0, G['hips'], 0), (0, G['spine'], 0), (0, c, 0), (0, 0, 0), (0, 0, 0)); p.move('neck', (0, *G['neck']))
        if p.pos('neck')[2] <= need: break
    print('sniff: chest lowered by', G['chest'], 'degrees')
def sniff_pose(sk, u):
    p = sk.pose(); T = 1.2; duty = .60; ph = dict(LH=0., LF=.24, RH=.5, RF=.74); G = SN      # lateral sequence walk
    s1, s2 = wave(u, 1), wave(u, 2); away = math.cos(2 * math.pi * (u - .20)); sweep = -G['sweep'] * away             # the head swings away from the front paw that steps forward
    body(p, (.010 * wave(u, 1, .05), .006, G['low'] + .005 * wave(u, 2, .20)), (3.0 * wave(u, 1, .28), G['hips'], 2.0 * wave(u, 1, .05)), (-1.5 * wave(u, 1, .28), G['spine'], 1.0 * s1), (-3.0 * wave(u, 1, .30), G['chest'] + .8 * wave(u, 2, .4), -1.2 * wave(u, 1, .3)), (0, 0, 0), (0, 0, 0))
    # neck and head stretch towards a point on the ground in front; the lowest point of the muzzle hovers just above it, with quick sniffs
    p.move('neck', (.25 * sweep, *G['neck'])); nk = p.pos('neck'); far = G['stretch'] * (sk.len('neck', 'head') + float(np.linalg.norm(NOSE - sk.P0['head']))); z = .03; want = G['clear'] + .003 * (1 + wave(u, 6)) + .005 * (1 + wave(u, 1, .7))
    for _ in range(6):
        r = (far - .010 * (1 + wave(u, 1, .4))) ** 2 - (nk[2] - z) ** 2 - sweep ** 2; p.ik('neck', 'head', NOSE, np.array([nk[0] + sweep, nk[1] - math.sqrt(max(r, .01)), z]), np.array([0, -1., .55]), n0=X); p.add('head', rot(Y, -5 * away)); z += want - min(p.at('head', q)[2] for q in MUZZLE)
    ear(p, 2 + 3 * s2, 2 + 3 * wave(u, 2, .5), 0, 0)
    for leg, s, o in (('LF', 'L', 1), ('RF', 'R', -1)):
        y, tr, sw = paw_path(u - ph[leg], duty, G['mid'], SNIFF_V, T); lift = toe = 0.; past = 10 - 26 * tr
        if sw is not None: b = math.sin(math.pi * sw); b2 = math.sin(math.pi * min(1, sw * 1.25)); lift = G['lift'] * b ** 1.2; toe = G['toe'] * b2 ** 1.3; past = lerp(-16, 10, ease(sw)) - G['wrist'] * b2
        fore_leg(p, s, (o * G['wide'], y, lift), o * 2, -past, scap='auto', toe=toe, air=sw is not None)
    for leg, s, o in (('LH', 'L', 1), ('RH', 'R', -1)):
        y, tr, sw = paw_path(u - ph[leg], duty, .235, SNIFF_V, T); lift = toe = 0.; meta = -6 + 22 * (tr - .5) * -1
        if sw is not None: b = math.sin(math.pi * sw); lift = .040 * b ** 1.2; toe = 48 * math.sin(math.pi * min(1, sw * 1.2)) ** 1.3; meta = lerp(-17, 5, ease(sw)) + 20 * b
        hind_leg(p, s, (o * .066, y, lift), o * 3, meta, 4, toe, sw is not None)
    tail(p, ((10 * wave(u, 2, .1), 52), (16 * wave(u, 2, 0), 62), (22 * wave(u, 2, -.1), 40))); return p

TROT_V = 1.35                                                     # metres per second at which the paws do not slide
def trot_pose(sk, u):
    """light trot beside a walking person, 0.5 s: diagonal pairs, short moment in the air between them"""
    p = sk.pose(); T = .5; duty = .46; run = TROT_V * T * duty; ph = dict(LF=0., RH=.015, RF=.5, LH=.515); air = lambda lag=0.: math.cos(4 * math.pi * (u - duty / 2 - .25 - lag)); s1 = lambda lag=0.: math.sin(2 * math.pi * (u - lag)); c1 = lambda lag=0.: math.cos(2 * math.pi * (u - lag))
    body(p, (.006 * c1(.23), -.004 * air(.1), -.012 + .011 * air()), (2.6 * c1(.02), -.8 * air(.12), 1.6 * c1(.23)), (-.4 * c1(.02), .3, .4 * c1(.23)), (-2.6 * c1(.04), .8 + 1.0 * air(.10), -1.3 * c1(.23)), (-1.2 * c1(.06), -6.5 + 1.8 * air(.16), 0), (.8 * c1(.1), 1.5 - 1.3 * air(.22), .6 * c1(.3)), (4 - 8 * air(.16), 4 - 8 * air(.18), 3, 3))
    for leg, s, o in (('LF', 'L', 1), ('RF', 'R', -1)):
        y, tr, sw = paw_path(u - ph[leg], duty, -.232, TROT_V, T); lift = toe = 0.; past = 14 - 38 * tr
        if sw is not None: b = math.sin(math.pi * sw); b2 = math.sin(math.pi * min(1, sw * 1.22)); lift = .074 * b ** 1.15; toe = 66 * b2 ** 1.2; past = lerp(-24, 14, ease(sw)) - 46 * b2 ** 1.2
        fore_leg(p, s, (o * .058, y, lift), o * 2, -past, scap='auto', toe=toe, air=sw is not None)
    for leg, s, o in (('LH', 'L', 1), ('RH', 'R', -1)):
        y, tr, sw = paw_path(u - ph[leg], duty, .262, TROT_V, T); lift = toe = 0.; meta = -7 - 26 * (tr - .5)
        if sw is not None: b = math.sin(math.pi * sw); lift = .064 * b ** 1.15; toe = 52 * math.sin(math.pi * min(1, sw * 1.2)) ** 1.3; meta = lerp(-20, 6, ease(sw)) + 26 * b
        hind_leg(p, s, (o * .062, y, lift), o * 3, meta, 4, toe, sw is not None)
    tail(p, ((13 * s1(.05), 16 + 3 * air(.1)), (22 * s1(.13), 27 + 5 * air(.2)), (30 * s1(.21), 36 + 7 * air(.3)))); return p

RUN_V = 4.5; RUN_T = 13 / 30
GALLOP = dict(ph=dict(RH=0., LH=.10, LF=.46, RF=.565), duty=dict(F=.215, H=.26), mid=dict(F=-.158, H=.302), low=-.036)
G_F = dict(lift=Curve([(0, 0), (.12, .030), (.40, .125), (.62, .100), (.82, .045), (1., 0)]), past=Curve([(-.30, -22), (0, 34), (.30, 92), (.55, 62), (.82, -14), (1., -22)]), toe=Curve([(0, 34), (.30, 100), (.55, 72), (.84, -6), (1., 0)]))
G_H = dict(lift=Curve([(0, 0), (.14, .035), (.38, .090), (.62, .078), (.84, .032), (1., 0)]), meta=Curve([(0, -46), (.22, -78), (.55, -20), (.84, 22), (1., 20)]), toe=Curve([(0, 44), (.22, 88), (.50, 62), (.84, -4), (1., 0)]))
RAISE = {}
def raised(leg, u):
    """extra height of a paw in the gallop, see settle()"""
    r = RAISE.get(leg); return 0. if r is None else float(np.interp((u % 1.) * (len(r) - 1), range(len(r)), r))
def settle(sk, name, n, make, rounds=3):
    """the game blends straight from keyframe to keyframe, so a fast leg cuts the corner and dips into the ground halfway. Measure that and share it: keys a little above, halfway a little below"""
    RAISE.clear(); PS = make(); legs = dict(LF='fpaw.L', RF='fpaw.R', LH='hpaw.L', RH='hpaw.R')
    for _ in range(rounds):
        write(sk, name, PS, FPS); half = [read(sk, name, i + .5) for i in range(n)]
        for l, b in legs.items():
            d = [max(0., -min(q.at(b, sk.P0[b] + np.array([0, y, z]))[2] for y, z in PAW[b[:4]])) for q in half]; r = RAISE.setdefault(l, np.zeros(n + 1)); add = np.array([max(0., max(d[(i - 1) % n], d[i % n]) - r[i]) * .5 for i in range(n + 1)]); r += add
        PS = make()
    print('gallop: paws raised on the keys by up to %.1f mm' % (1000 * max(r.max() for r in RAISE.values()))); return PS
def gallop_pose(sk, u):
    """gallop: hind paws, stretched flight, front paws, gathered flight. back bends and stretches, head stays calm, ears and tail follow"""
    p = sk.pose(); G = GALLOP; T = RUN_T; cs = lambda at, k=1: math.cos(2 * math.pi * k * (u - at)); th = 4.5 * cs(.84); fl = 10.0 * cs(.91)
    body(p, (0, 0, 0), (1.6 * cs(.15), th - fl, 1.6 * cs(.1)), (.4 * cs(.2), th * .9 + 1.0, .6 * cs(.15)), (-1.6 * cs(.2), th + fl + 1.0, -1.2 * cs(.55)), (-.8 * cs(.25), 3 + 5.5 * cs(.93), 0), (.4 * cs(.3), 3.0 - 2.5 * cs(.90), .8 * cs(.6)), (7 + 15 * cs(.60) + 5 * cs(.2, 2), 7 + 15 * cs(.64) + 5 * cs(.24, 2), 9, 9))
    c0 = np.array([0, -.02, .50]); p.move('hips', c0 + np.array([.004 * cs(.1), -.010 * cs(.62), G['low'] + .010 * cs(.895) + .006 * cs(.90, 2)]) - p.at('spine', c0))        # centre of the trunk on a calm path
    miss = 0
    for leg in ('LF', 'RF', 'LH', 'RH'):
        s, o, k = leg[0], (1 if leg[0] == 'L' else -1), leg[1]; du = G['duty'][k]; y, tr, sw = paw_path(u - G['ph'][leg], du, G['mid'][k], RUN_V, T, 4.5, .75)
        if k == 'F':
            if sw is None: lift, past, toe = 0., lerp(-22, 34, tr), 34 * ease((tr - .62) / .38)
            else: lift, past, toe = G_F['lift'](sw), G_F['past'](sw), G_F['toe'](sw)
            ok = fore_leg(p, s, (o * .052, y, lift + raised(leg, u)), o * 1, past, scap='auto', toe=toe, air=sw is not None)
        else:
            if sw is None: lift, meta, toe = 0., lerp(20, -46, tr ** 1.15), 44 * ease((tr - .50) / .50)
            else: lift, meta, toe = G_H['lift'](sw), G_H['meta'](sw), G_H['toe'](sw)
            ok = hind_leg(p, s, (o * .058, y, lift + raised(leg, u)), o * 2, meta, 5, toe, sw is not None)
        miss += not ok
        if os.environ.get('GAITLOG'): print('  f%4.1f %s %s reach %.3f' % (u * 13, leg, 'ground %.2f' % tr if sw is None else 'air    %.2f' % sw, p.reach))
    tail(p, ((5 * cs(.3), 8 + 13 * cs(.12)), (9 * cs(.42), 12 + 17 * cs(.22)), (13 * cs(.54), 16 + 20 * cs(.32))))
    if miss: print('gallop out of reach', round(u * 13, 2), miss)
    return p

def add_clips(rig, only=None):
    sk = Skel(rig); out = {}; muzzle(rig); sniff_fit(sk)
    def clip(name, dur, fn):
        if only and name not in only: return
        n = int(round(dur * FPS)); make = lambda: [fn(sk, f / n) for f in range(n + 1)]; write(sk, name, settle(sk, name, n, make) if fn is gallop_pose else make(), FPS); out[name] = dur
    clip('idle', 3.0, idle_pose); clip('sit', 2.0, sit_pose); clip('pet', 2.4, pet_pose); clip('sniff', 1.2, sniff_pose); clip('walk', .5, trot_pose); clip('run', RUN_T, gallop_pose)
    print('dog clips', out); return out
