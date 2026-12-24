# Clips of the person for the MakeHuman game rig. add_clips(rig) is called by hero/assemble.py after retargeting (idle, walk, run exist already).
# Body space: soles of the feet at z = 0 (Blender: faces -y, own left = +x). SOLE = how far the boots reach below that, i.e. how much the game lifts the figure (measured from the real boots by work/sole.py, kept in sole.json; 0 for boots built with the sole at z = 0).
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE] + ([os.path.dirname(HERE)] if os.path.basename(HERE) == 'work' else [])
from posekit import *

FPS = 30
FING = ('index', 'middle', 'ring', 'pinky')
SPINE = ['spine_01', 'spine_02', 'spine_03']

# ---------- building blocks ----------
def palm(sk, s):
    """rest frame of the hand: finger direction, palm normal (out of the palm), direction across the knuckles towards the index finger"""
    w, m, i, l = (sk.P0[n + '_' + s] for n in ('hand', 'middle_01', 'index_01', 'pinky_01')); f = unit(m - w); a = unit(i - l); n = unit(np.cross(f, a)) * (1 if s == 'l' else -1); return f, n, a
def foot(p, s, ball, yaw, heel=0., toe=0., roll=0.):
    """ball joint at (x, y, height above its rest height), heel raised by `heel` degrees, toes stay flat (toe = extra lift of the toes). returns target of the ankle, turn of foot and toes"""
    sk = p.s; R = rot(Z, yaw) @ rot(Y, roll); b = sk.P0['ball_' + s]; t = np.array([ball[0], ball[1], b[2] + ball[2]]); Rf = R @ rot(X, heel); return t + Rf @ (sk.P0['foot_' + s] - b), Rf, R @ rot(X, -toe)
def leg(p, s, ball, yaw, heel=0., toe=0., knee=0., roll=0.):
    """leg by inverse kinematics; knee = direction of the knee in degrees outwards from straight ahead"""
    o = 1 if s == 'l' else -1; a, Rf, Rt = foot(p, s, ball, yaw, heel, toe, roll); ok = p.ik('thigh_' + s, 'calf_' + s, p.s.P0['foot_' + s], a, rot(Z, o * knee) @ np.array([0, -1, .3])); p.set('foot_' + s, Rf); p.set('ball_' + s, Rt); return ok[1]
def hand_R(sk, s, fingers, palm_n):
    f, n, _ = palm(sk, s); return align(f, n, fingers, palm_n)
def set_hand(p, s, R, share=.55):
    """hand in world space; part of the roll goes into the forearm bone (no twist bones in this rig)"""
    c = unit(p.s.P0['hand_' + s] - p.s.P0['lowerarm_' + s]); Df = p.D('lowerarm_' + s); tw = twist(Df.T @ R, c); p.set('lowerarm_' + s, Df @ rot(c, tw * share)); p.set('hand_' + s, R); return tw, angle(rot(c, -tw) @ Df.T @ R)
FAN0, FANR = (21.1, 5.8, -4.7, -12.2), (7., 2.5, .5, 2.0)          # direction of the fingers in the palm (degrees): wide rest pose, relaxed hand (slightly converging)
def fingers(p, s, curl, spread=0., thumb=(0, 0, 0), fan=1.):
    """curl = {finger: (knuckle, middle, tip)} in degrees added to the rest pose; spread fans the fingers; thumb = (across the palm, bend, bend tip); fan = share of the wide rest spread that is kept (relaxed hand about .4)"""
    sk = p.s; f, n, a = palm(sk, s); o = 1 if s == 'l' else -1
    for k, g in enumerate(FING):
        q = curl[g] if isinstance(curl, dict) else curl
        for j in (1, 2, 3):
            b = '%s_%02d_%s' % (g, j, s); d = unit(sk.T0[b] - sk.P0[b]); R = rot(np.cross(d, n), q[j - 1])
            if j == 1: R = rot(n, o * (spread * (1.2, .3, -.6, -1.6)[k] + min(1., (1 - fan) / .62) * (FANR[k] - FAN0[k]))) @ R
            p.add(b, R)
    thumb_turn(p, s, thumb)
def thumb_turn(p, s, thumb):
    """thumb = (across the palm, bend, bend of the tip, lift out of the palm towards the back of the hand)"""
    sk = p.s; f, n, a = palm(sk, s)
    t = unit(sk.P0['thumb_03_' + s] - sk.P0['thumb_01_' + s]); ax = unit(np.cross(t, f)); inward = unit(np.cross(t, unit(n * .8 + f * .3 - a * .5)))
    up = unit(np.cross(t, n)); up = up if np.cross(up, t) @ n < 0 else -up      # turns the thumb out of the palm plane towards the back of the hand
    p.add('thumb_01_' + s, rot(up, thumb[3] if len(thumb) > 3 else 0) @ rot(inward, thumb[0])); p.add('thumb_02_' + s, rot(inward, thumb[1])); p.add('thumb_03_' + s, rot(inward, thumb[2]))
RELAX = dict(index=(8, 14, 8), middle=(14, 18, 10), ring=(18, 21, 12), pinky=(20, 22, 12))
def scaled(c, k, add=0.): return {g: tuple(x * k + add for x in v) for g, v in c.items()}
def torso(p, pel, pr, sp, head, clav=(0, 0, 0, 0), neck=.5):
    """pel = shift of the pelvis, pr / sp / head = (yaw, pitch, roll) of pelvis (world), whole spine (relative), head (world); clav = (raise L, raise R, forward L, forward R)"""
    p.move('pelvis', pel); p.set('pelvis', ypr(*pr)); bend(p, SPINE, ypr(*sp), (.3, .35, .35)); H = ypr(*head); p.set('neck_01', slerp(p.D('spine_03'), H, neck)); p.set('head', H)
    p.add('clavicle_l', rot(Y, -clav[0]) @ rot(Z, -clav[2])); p.add('clavicle_r', rot(Y, clav[1]) @ rot(Z, clav[3]))
def arm_down(p, s, abd, fwd, elbow, turn, ref=None):
    """hanging arm: abd = away from the body, fwd = forward swing, elbow = bend, turn = how far the forearm points inwards (degrees); directions relative to ref (default: world, only slightly following the chest)"""
    o = 1 if s == 'l' else -1; sk = p.s; C = slerp(I3, p.D('spine_03'), .35) if ref is None else ref; u = C @ rot(Y, -o * abd) @ rot(X, -fwd) @ -Z; n = C @ rot(Z, -o * turn) @ -X; n = unit(n - u * (n @ u)); f = rot(n, elbow) @ u
    u0 = unit(sk.P0['lowerarm_' + s] - sk.P0['upperarm_' + s]); f0 = unit(sk.P0['hand_' + s] - sk.P0['lowerarm_' + s]); n0 = unit(np.cross(u0, f0)); p.set('upperarm_' + s, align(u0, n0, u, n)); p.set('lowerarm_' + s, align(f0, n0, f, n)); return f, n
def hang_hand(p, s, f, palm_in, drop=.35, flex=6.):
    """relaxed hand at the end of a hanging arm: fingers follow the forearm and sag a little, palm towards palm_in"""
    d = unit(unit(f) * (1 - drop) + -Z * drop); return set_hand(p, s, hand_R(p.s, s, d, palm_in))

# ---------- pose <-> parameters: arms as joint turns (natural arcs), legs by the place of the ball of the foot (planted feet stay planted) ----------
ARMS = ['%s_%s' % (b, s) for s in 'lr' for b in ('clavicle', 'upperarm', 'lowerarm', 'hand')] + ['%s_%02d_%s' % (g, j, s) for g in FING + ('thumb',) for j in (1, 2, 3) for s in 'lr']
def extract(p):
    sk = p.s; e = {'pel': p.pos('pelvis') - sk.P0['pelvis'], 'R:pelvis': p.D('pelvis'), 'R:head': p.D('head')}
    for b in SPINE + ['neck_01'] + ARMS: e['L:' + b] = p.Dp(b).T @ p.D(b)
    for s in 'lr':
        e['ball_' + s] = p.pos('ball_' + s); e['R:foot_' + s] = p.D('foot_' + s); e['R:ball_' + s] = p.D('ball_' + s); A, B, E = p.pos('thigh_' + s), p.pos('calf_' + s), p.pos('foot_' + s); w = unit(E - A); v = B - A; e['kp_' + s] = unit(v - w * (v @ w))
    return e
def compose(sk, e):
    p = sk.pose(); p.move('pelvis', e['pel']); p.set('pelvis', e['R:pelvis'])
    for b in SPINE + ['neck_01'] + ARMS: p.add(b, e['L:' + b])
    p.set('head', e['R:head'])
    for s in 'lr': Rf = e['R:foot_' + s]; a = e['ball_' + s] + Rf @ (sk.P0['foot_' + s] - sk.P0['ball_' + s]); p.ik('thigh_' + s, 'calf_' + s, sk.P0['foot_' + s], a, e['kp_' + s]); p.set('foot_' + s, Rf); p.set('ball_' + s, e['R:ball_' + s])
    return p
def mix(a, b, t, tw=None):
    """a -> b; t = share of b, tw = {key prefix: own share} for parts that run ahead or lag behind"""
    r = {}
    for k in a:
        x = t
        for pre, v in (tw or {}).items():
            if k.startswith(pre) or k.split(':')[-1].startswith(pre): x = v
        r[k] = slerp(a[k], b[k], x) if ':' in k else (unit(lerp(a[k], b[k], x)) if k[:3] in ('kp_', 'ep_') else lerp(a[k], b[k], x))
    return r

# ---------- idle: weight on the left leg, right knee loose, arms hanging, breathing, head alive ----------
IDLE_FEET = dict(l=((.106, -.128, 0), 9), r=((-.128, -.168, 0), -17))
def idle_pose(sk, u):
    p = sk.pose(); br = wave(u, 1, -.25)                       # breath: -1 out ... 1 in (u = 0 is out)
    sway = wave(u, 1, .10); sw2 = wave(u, 1, .37)
    pel = (.024 + .0045 * sway, .004 + .003 * sw2, -.0030 + .0012 * br); torso(p, pel, (-4 + .7 * sw2, 1.0, -2.6 + .5 * sway), (4.5 - 1.0 * sw2, -.5 - 1.3 * br, 4.2 - 1.0 * sway), (2.2 * wave(u, 1, .55) + .7 * wave(u, 2, .1), .6 + .9 * wave(u, 1, .8) + .35 * wave(u, 2, .3), 1.2 + .7 * wave(u, 1, .2)), (-2.6 + 1.0 * br, -2.6 + 1.0 * br, -1, -1))
    for s in 'lr': b, y = IDLE_FEET[s]; leg(p, s, b, y, knee=8 if s == 'l' else 15)
    for s, abd, fwd, el, tn in (('l', 7.0, -4.0, 15, 30), ('r', 8.0, -2.0, 18, 32)):
        o = 1 if s == 'l' else -1; f, n = arm_down(p, s, abd + .35 * br, fwd + .8 * wave(u, 1, .3 if s == 'l' else .42), el + .8 * br, tn); hang_hand(p, s, f, unit(np.array([-o * 1., .42, .0])), .30); fingers(p, s, scaled(RELAX, 1.0, 1.2 * wave(u, 1, .6)), 0, (12, 8, 8), .38)
    return p

# ---------- crouch: low squat beside the sitting dog ----------
CR = dict(pel=(.045, .080, -.605), pr=(-10, 22, 0), sp=(-5, 19, 8.0), clav=(2, 2, 6, 6), ball_l=(.128, -.030, 0), yaw_l=20, heel_l=30, knee_l=21, ball_r=(-.168, -.166, 0), yaw_r=-14, knee_r=33)
def crouch_pose(sk, u):
    p = sk.pose(); br = wave(u, 1, -.25); s1, s2 = wave(u, 1, .1), wave(u, 1, .4); c = CR
    torso(p, np.array(c['pel']) + (.004 * s1, .003 * s2, .0015 * br), (c['pr'][0] + .6 * s2, c['pr'][1], c['pr'][2] + .4 * s1), (c['sp'][0] - .8 * s2, c['sp'][1] - 1.5 * br, c['sp'][2] - .5 * s1), (2.0 * wave(u, 1, .5) + .8 * wave(u, 2, .15), 1.0 + 1.0 * wave(u, 1, .75) + .5 * wave(u, 2, .4), 1.0 + 1.0 * wave(u, 1, .2)), (c['clav'][0] + .8 * br, c['clav'][1] + .8 * br, c['clav'][2], c['clav'][3]))
    leg(p, 'l', c['ball_l'], c['yaw_l'], c['heel_l'], 0, c['knee_l']); leg(p, 'r', c['ball_r'], c['yaw_r'], 0, 0, c['knee_r'])
    W = dict(r=((-.209, -.462, .517), (-.75, .25, -.6)), l=((.060, -.372, .305), (.7, .3, -.6)))
    for s in 'rl':
        w, pole = W[s]; o = 1 if s == 'l' else -1; p.ik('upperarm_' + s, 'lowerarm_' + s, sk.P0['hand_' + s], w, pole); f = p.dir('lowerarm_' + s, 'hand_' + s)
        d = unit(f * .35 - Z * .9 + np.array([-o * .06, 0, 0])); set_hand(p, s, hand_R(sk, s, d, unit(np.array([-o * .25, 1., .25])))); fingers(p, s, scaled(RELAX, .85, 1.5 * wave(u, 1, .3)), 0, (10, 8, 8), .38)
    return p

# ---------- pet: right knee on the ground, left foot flat, the right hand strokes the dog from the skull over the nape to the shoulders ----------
STAGE = json.load(open(HERE + '/stage.json')) if os.path.exists(HERE + '/stage.json') else {'pet': {'dog': {'x': -.55, 'z': .15, 'yaw': 6}}}; SOLE = json.load(open(HERE + '/sole.json'))['sole'] if os.path.exists(HERE + '/sole.json') else 0.
STROKE = json.load(open(HERE + '/stroke.json'))                 # surface of the dog under the hand, dog space, one row per frame: [point, normal] for the stations of the stroke line
PALM = json.load(open(HERE + '/palm.json'))['contact']          # point of the right palm that lies on the coat (rest pose)
def dog_to_man(v, vec=False):
    d = STAGE['pet']['dog']; R = rot(Z, d['yaw']); v = R @ np.asarray(v, float); return v if vec else v + np.array([d['x'], -d['z'], -SOLE])
def station(f, q):
    """surface point and normal of the dog (person space) at frame f and place q (0 = skull ... 1 = behind the shoulders)"""
    row = STROKE['frames'][int(f) % 72]; P = np.array([r[0] for r in row]); N = np.array([r[1] for r in row]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); L /= L[-1]
    w = np.exp(-((L - q) / .13) ** 2); w /= w.sum(); pt = np.array([np.interp(q, L, P[:, i]) for i in range(3)]); return dog_to_man(pt), unit(dog_to_man((N * w[:, None]).sum(0), True))
ST_Q = Curve([(0, .075), (.09, .10), (.20, .24), (.34, .48), (.48, .72), (.60, .88), (.68, .93), (.80, .56), (.92, .16)], 1.)      # place of the hand along the line
ST_H = Curve([(0, .012), (.06, 0.), (.30, 0.), (.58, 0.), (.70, .045), (.81, .085), (.92, .055)], 1.)                      # height of the palm above the coat
PT = dict(pel=(.000, -.030, -.640), pr=(-18, 12, -3), sp=(-14, 14, -7), ball_l=(.150, -.385, 0), yaw_l=12, knee_l=10, ball_r=(-.075, .088, 0), yaw_r=-18, heel_r=58, kneez=.0400 - SOLE, knee_r=(-.255, -.300))     # kneez: knee joint above the zero of the body (the knee of the real trousers then just touches the ground)
TH = (-10, -8, -4, 20)            # thumb of the stroking hand: opened so that it lies beside the neck
PET_FAN = (-2.0, -.5, 1.5, 3.5)   # fingers of the stroking hand a little closer together than in the rest pose
def knee_on_ground(p, s, ankle, z):
    """pole for a kneeling leg so that the knee joint lies at height z: of the two places on the circle of the knee the outer one is taken (the lowest place if z is out of reach)"""
    sk = p.s; H = p.pos('thigh_' + s); L1, L2 = sk.len('thigh_' + s, 'calf_' + s), sk.len('calf_' + s, 'foot_' + s); v = np.asarray(ankle) - H; d = np.linalg.norm(v); w = v / d; x = (L1 * L1 - L2 * L2 + d * d) / (2 * d); h = math.sqrt(max(L1 * L1 - x * x, 1e-9)); C = H + w * x
    lo = unit(-Z + w * w[2]); sd = np.cross(w, lo); a = math.acos(max(-1., min(1., (z - C[2]) / (h * lo[2])))); r = [lo * math.cos(q) + sd * math.sin(q) for q in (a, -a)]; o = 1 if s == 'l' else -1; return max(r, key=lambda e: o * e[0])
def pet_pose(sk, u, plain=False):
    """plain = without the fitted fingers (used by work/fit_hand.py, which computes them)"""
    p = sk.pose(); c = PT; f = u * 72; q = ST_Q(u); h = max(0., ST_H(u)); br = wave(u, 1, -.2); k = (q - .5); lift = h / .085
    a, Rf, Rt = foot(p, 'r', c['ball_r'], c['yaw_r'], c['heel_r']); L1, L2 = sk.len('thigh_r', 'calf_r'), sk.len('calf_r', 'foot_r')
    def trunk(dz):
        p = sk.pose(); torso(p, np.array(c['pel']) + (-.004 * k, .008 * k, dz), (c['pr'][0] - 3 * k, c['pr'][1], c['pr'][2]), (c['sp'][0] - 9 * k, c['sp'][1] - 1.2 * br - 3 * k, c['sp'][2] - 3 * k), (-46 - 5 * k, 18 + 7 * k, -9 - 2 * wave(u, 1, .1)), (0 + .5 * br, 3 - 2 * k, 3, 14 - 10 * k), neck=.5); return p
    p = trunk(0); H = p.pos('thigh_r'); e = unit(np.array([c['knee_r'][0] - a[0], c['knee_r'][1] - a[1], 0])); K = np.array([a[0], a[1], c['kneez']]) + e * math.sqrt(L2 * L2 - (a[2] - c['kneez']) ** 2); r = H - K; p = trunk(math.sqrt(max(L1 * L1 - r[0] ** 2 - r[1] ** 2, 1e-6)) - r[2])      # the knee stays planted, the hips swing around it
    leg(p, 'l', c['ball_l'], c['yaw_l'], 0, 0, c['knee_l']); H = p.pos('thigh_r'); w = unit(a - H); p.ik('thigh_r', 'calf_r', sk.P0['foot_r'], a, unit(K - H - w * ((K - H) @ w))); p.set('foot_r', Rf); p.set('ball_r', Rt)
    # right hand on the coat: the fingers roughly go on in the direction of the forearm and drape over the far side
    P, N = station(f, q); side = dog_to_man(unit([-1., lerp(-.55, .05, ease(q)), lerp(-.05, -.30, ease(q * 1.3))]), True); fa = side
    for it in range(6):
        g = unit(fa - N * (fa @ N)); g2 = unit(side - N * (side @ N)); fd = unit(unit(g * .55 + g2 * .45) + N * (.05 + .25 * lift)); R = hand_R(sk, 'r', fd, -unit(N + fd * (-(N @ fd)))); w = P + N * h - R @ (np.array(PALM) - sk.P0['hand_r'])
        ok = p.ik('upperarm_r', 'lowerarm_r', sk.P0['hand_r'], w, (-.62, .55, -.75)); fa = p.dir('lowerarm_r', 'hand_r')
    p.reach = ok[1]; p.wrist_err = set_hand(p, 'r', R); p.touch = (P, N, h)
    if 'fingers' in STROKE and not plain:                    # bent frame by frame until the pads touch the coat
        i = int(math.floor(f)) % 72; t = f - math.floor(f); q = lerp(np.array(STROKE['fingers'][i]), np.array(STROKE['fingers'][(i + 1) % 72]), t); _, n, _ = palm(sk, 'r')
        for g, qq, fan in zip(FING, q, PET_FAN):
            for j in (1, 2, 3): b = '%s_%02d_r' % (g, j); T = rot(np.cross(unit(sk.T0[b] - sk.P0[b]), n), float(qq[j - 1])); p.add(b, rot(n, -fan) @ T if j == 1 else T)
        thumb_turn(p, 'r', TH[:3] + (float(lerp(STROKE['thumb'][i], STROKE['thumb'][(i + 1) % 72], t)),))
    elif not plain: fingers(p, 'r', dict(index=(10 + 6 * lift, 14, 8), middle=(13 + 6 * lift, 16, 9), ring=(14 + 6 * lift, 17, 9), pinky=(14 + 6 * lift, 17, 9)), -1.5, (TH[0] * (1 - .5 * lift), TH[1], TH[2], TH[3] * (1 - .6 * lift)))
    # left forearm on the left knee
    s = 'l'; p.ik('upperarm_l', 'lowerarm_l', sk.P0['hand_l'], np.array([.075, -.580, .515]) + (0, 0, .002 * br), (.8, .35, -.3)); f = p.dir('lowerarm_l', 'hand_l'); set_hand(p, s, hand_R(sk, s, unit(f * .35 - Z * .9 + np.array([-.05, 0, 0])), unit([-.35, 1., .2]))); fingers(p, s, scaled(RELAX, .85, 1.0 * wave(u, 1, .3)), 0, (10, 8, 8), .38)
    return p

# ---------- key pose animation: parameters of whole poses run through smooth curves, the legs are solved again on every frame ----------
def keyed(sk, keys, dur, over=None, fps=FPS):
    """keys = [(time, pose)]; over(e, t) may change the parameters of a frame before the pose is built"""
    n = int(round(dur * fps)); C = {}; T = [t for t, _ in keys]; K = [extract(p) for _, p in keys]
    for k in K[0]:
        V = [e[k] for e in K]
        if ':' in k:
            Q = []
            for v in V: q = np.array(to_q(v)); Q.append(-q if Q and q @ Q[-1] < 0 else q)
            V = Q
        C[k] = Curve(list(zip(T, V)))
    out = []
    for f in range(n + 1):
        t = f / n * dur; e = {}
        for k, c in C.items():
            v = c(t)
            if ':' in k: q = Quaternion(np.asarray(v).tolist()); q.normalize(); v = np.array(q.to_matrix())
            elif k[:3] == 'kp_': v = unit(v)
            e[k] = v
        if over: over(e, t)
        out.append(compose(sk, e))
    return out
def arm(p, s, up, fore, flex=0., pron=0., share=.55):
    """arm by directions in the axes of the chest (x own left, y back, z up); flex = wrist towards the palm, pron = turn of the palm downwards / inwards (0 = palm in the plane of the hinge)"""
    sk = p.s; C = p.D('spine_03'); u, f = C @ unit(up), C @ unit(fore); n = unit(np.cross(u, f)); o = 1 if s == 'l' else -1; u0 = unit(sk.P0['lowerarm_' + s] - sk.P0['upperarm_' + s]); f0 = unit(sk.P0['hand_' + s] - sk.P0['lowerarm_' + s]); n0 = unit(np.cross(u0, f0))
    p.set('upperarm_' + s, align(u0, n0, u, n)); p.set('lowerarm_' + s, align(f0, n0, f, n)); pn = rot(f, o * pron) @ (-n * (1 if s == 'r' else -1)); d = rot(np.cross(f, pn), flex) @ f; set_hand(p, s, hand_R(sk, s, d, pn), share); return p
def body(sk, pel, pr, sp, head, clav, L, R):
    """L / R = dict for leg(): ball, yaw, heel, toe, knee"""
    p = sk.pose(); torso(p, pel, pr, sp, head, clav); leg(p, 'l', **L); leg(p, 'r', **R); return p
GRIP = dict(index=(28, 4, 6), middle=(23, 5, 16), ring=(27, 4, 7), pinky=(31, 3, 3)); GRIP_T = (5, 0, 0); GRIP_S = 4      # around the ball of the game, radius 5.8 cm (work/grip_fit.py)
OPEN = dict(index=(-4, 8, 4), middle=(-2, 10, 5), ring=(2, 12, 6), pinky=(4, 14, 7))

# ---------- throw: wind up, step, throw a ball far forward with the right hand, back to the idle pose (1.1 s) ----------
RELEASE = .50                                                      # seconds after the start of the clip: the hand moves straight forward and slightly up, the ball leaves it
def throw_keys(sk):
    i = idle_pose(sk, 0.); fl, fr = IDLE_FEET['l'], IDLE_FEET['r']; Rf = lambda heel=0., yaw=0., knee=15: dict(ball=fr[0], yaw=fr[1] + yaw, heel=heel, knee=knee); Lf = lambda dy=0., dz=0., heel=0., toe=0., yaw=0., knee=8, dx=0.: dict(ball=(fl[0][0] + dx, fl[0][1] + dy, dz), yaw=fl[1] + yaw, heel=heel, toe=toe, knee=knee); K = [(0., i)]
    def key(t, b, ru, rf, rh, lu, lf, lh=(0, 10), rg=1., curl=None):
        p = body(sk, *b); arm(p, 'r', ru, rf, *rh); arm(p, 'l', lu, lf, *lh); g = curl or GRIP; fingers(p, 'r', g, GRIP_S if g is GRIP else 1, GRIP_T if g is GRIP else (4, 4, 4)); fingers(p, 'l', scaled(RELAX, 1.0), 0, (12, 8, 8), .45); K.append((t, p))
    st = -.335          # length of the step
    #       pelvis shift            pelvis turn      spine            head            shoulders (raise, forward)
    key(.13, ((-.022, .022, -.020), (-14, 0, 2), (-14, 2, -1), (-1, -1, 0), (0, 2, 2, -3), Lf(-.02, .012, 14), Rf()), (-.34, .30, -.89), (-.22, .02, -.97), (4, 20), (.26, -.52, -.80), (-.12, -.92, -.20))
    key(.31, ((-.040, .036, -.028), (-31, -4, 5), (-33, -7, -7), (-1, -5, 1), (4, 9, 8, -10), Lf(st * .80, .085, 4, 10), Rf(0, 0, 18)), (-.84, .50, .10), (-.30, .42, .86), (-26, 10), (.40, -.90, .16), (-.10, -.95, .30), (0, 30))
    key(.415, ((-.004, -.080, -.046), (-6, 0, 2), (-24, -5, -5), (0, -5, 0), (2, 11, 4, -2), Lf(st, 0, 0, 0, -6), Rf(22, 6, 10)), (-.90, -.10, .34), (-.22, .74, .62), (-34, 10), (.66, -.66, -.10), (-.20, -.90, .10), (0, 40))
    key(.50, ((.016, -.160, -.040), (13, 6, 0), (7, 7, 5), (0, -4, 0), (0, 10, -4, 9), Lf(st, 0, 0, 0, -6), Rf(42, 12, 6)), (-.62, -.62, .54), (-.12, -.56, .82), (4, 24), (.62, .20, -.70), (-.10, -.86, -.12), (0, 40), curl=OPEN)
    key(.60, ((.030, -.208, -.052), (23, 14, -2), (19, 18, 5), (1, -2, 0), (-1, 2, -5, 12), Lf(st, 0, 0, 0, -6), Rf(56, 18, 4)), (-.24, -.94, -.04), (.16, -.86, -.42), (26, 40), (.52, .52, -.68), (.18, -.72, -.44), (0, 30), curl=OPEN)
    key(.73, ((.030, -.196, -.052), (21, 14, -2), (19, 19, 4), (2, 1, 0), (-2, -1, -4, 9), Lf(st, 0, 0, 0, -6), Rf(56, 18, 4)), (.14, -.66, -.74), (.52, -.40, -.74), (16, 40), (.42, .46, -.78), (.12, -.46, -.76), (4, 24), curl=OPEN)
    key(.90, ((-.006, -.074, -.026), (5, 5, -1), (8, 7, 2), (1, 0, 1), (-2, -2, -1, 2), Lf(st * .42, .055, 12, 6), Rf(18, 6, 12)), (-.10, -.24, -.96), (.12, -.52, -.85), (8, 26), (.18, .12, -.97), (.02, -.28, -.95), (4, 14), curl=RELAX)
    K.append((1.10, i)); w = lambda t: t * RELEASE / .44 if t <= .44 else RELEASE + (t - .44) * (1.10 - RELEASE) / .66        # the times above are those of the draft, in which the ball leaves the hand at .44
    return [(w(t), p) for t, p in K]

# ---------- standing <-> squatting, standing <-> kneeling beside the dog ----------
def step_lift(k, t0, t1, h):
    """keeps the ball of a foot in place outside t0..t1 and lifts it in between"""
    def f(e, t, a, b): w = smooth((t - t0) / (t1 - t0)); e['ball_' + k] = lerp(a, b, w) + np.array([0, 0, h * math.sin(math.pi * w)])
    return f
def between(sk, a, b, dur, feet, lean, via=None):
    """a -> b in dur seconds. feet = {'l': (t0, t1, lift), ...}: when each foot moves (shares of the clip); lean = extra forward bend in the middle (degrees); via = (share of the clip, right arm, left arm): the arms pass this pose, (upper arm, forearm) in the axes of the chest"""
    n = int(round(dur * FPS)); A, B = extract(a), extract(b); out = []; F = {k: step_lift(k, v[0], v[1], v[2]) for k, v in feet.items()}; AR = {}
    if via:
        m = compose(sk, mix(A, B, .5)); arm(m, 'r', *via[1], 6, 10); arm(m, 'l', *via[2], 6, 10); V = extract(m)
        for k in ('L:' + q for q in ARMS if q.startswith(('upperarm', 'lowerarm', 'hand'))):
            Q = [np.array(to_q(e[k])) for e in (A, V, B)]; Q[1] = Q[1] if Q[1] @ Q[0] >= 0 else -Q[1]; Q[2] = Q[2] if Q[2] @ Q[1] >= 0 else -Q[2]; AR[k] = Curve([(0, Q[0]), (via[0], Q[1]), (1, Q[2])])
    for f in range(n + 1):
        t = f / n; w = smooth(t); own = {}
        for k in 'lr': x = smooth((t - feet[k][0]) / (feet[k][1] - feet[k][0])); own['R:foot_' + k] = own['R:ball_' + k] = x
        e = mix(A, B, w, own)
        for k, c in AR.items(): q = Quaternion(np.asarray(c(t)).tolist()); q.normalize(); e[k] = np.array(q.to_matrix())
        for k in 'lr': F[k](e, t, A['ball_' + k], B['ball_' + k])
        h = math.sin(math.pi * w); e['R:pelvis'] = rot(X, h * lean * .6) @ e['R:pelvis']; e['L:spine_01'] = e['L:spine_01'] @ rot(X, h * lean * .4); e['pel'] = e['pel'] + np.array([0, .005 * h * lean, 0]); out.append(compose(sk, e))
    return out
IN_OUT = dict(crouch_in=23 / FPS, crouch_out=26 / FPS, pet_in=27 / FPS, pet_out=29 / FPS)

# ---------- walk and run: legs of the captured gait made even on both sides, feet locked to the ground, own upright body and arm swing ----------
MX = np.diag([-1., 1., 1.])
def other(n): return n[:-2] + ('_r' if n.endswith('_l') else '_l') if n.endswith(('_l', '_r')) else n
SPEED = dict(walk=1.49, run=3.56)            # metres per second at which the feet do not slide
GAIT = dict(walk=dict(knee=6., kneeoff=36., bend=[(.15, 44), (.32, 54), (.50, 48), (.68, 28), (.84, 11)], toebend=38., kick=.02, pitch=4.5, chest=5.5, cyaw=5.5, croll=1.5, head=1.0, width=.054, swing=(-3., 20.), elbow=(21., 9.), abd=8.0, turn=30., turnsw=4., lag=.045, curl=1.15, clav=-2.6, bounce=(.018, .026, 0.), clear=.014, start=.9, dur=19.4, harm=6, roll=[(0, -19), (.12, -5), (.20, 0), (.44, 0), (.68, 14), (.86, 38), (1., 63)]),
            run=dict(knee=14., kneeoff=24., bend=[(.12, 36), (.25, 58), (.40, 74), (.56, 58), (.72, 38), (.87, 21)], toebend=38., kick=.10, pitch=8., chest=13., cyaw=10., croll=2., head=2.5, width=.045, swing=(-14., 34.), elbow=(94., 11.), abd=15., turn=20., turnsw=13., lag=.02, curl=2.3, clav=-1.8, bounce=(.024, .036, .25), clear=.03, start=1.4, dur=6.8, harm=7, roll=[(0, -7), (.18, 0), (.40, 0), (.72, 24), (1., 62)]))
def fourier(a, k):
    """keeps the first k harmonics of one cycle and returns a function of the frame (any real number)"""
    a = np.asarray(a, float); N = len(a); c = np.fft.rfft(a) / N; k = min(k, len(c) - 1); return lambda t: float(c[0].real + 2 * sum((c[j] * np.exp(2j * np.pi * j * t / N)).real for j in range(1, k + 1)))
def gait(sk, name):
    g = GAIT[name]; act = bpy.data.actions[name]; N = int(round(act.frame_range[1])); v = SPEED[name] / FPS; src = {}
    def at(f):
        f = f % N; k = round(f * 2)
        if k not in src: src[k] = read(sk, name, f)
        return src[k]
    def even(n, f): return slerp(at(f).D(n), MX @ at(f + N / 2).D(other(n)) @ MX, .5)       # mean of the pose and the mirrored pose half a cycle later
    shift = lambda f: at(f).pos('pelvis') - sk.P0['pelvis']; P = []
    for f in range(N):
        p = sk.pose(); m = (shift(f) + MX @ shift(f + N / 2)) / 2; p.move('pelvis', m); R = even('pelvis', f); p.set('pelvis', ypr(twist(R, Z), g['pitch'], twist(R, Y) * .8))
        for n in ('thigh', 'calf', 'foot'): p.set(n + '_l', even(n + '_l', f))
        P.append(p)
    K = g['harm']; F0, B0, T0 = sk.P0['foot_l'], sk.P0['ball_l'], sk.T0['ball_l']; heel, sole, toe = np.array([F0[0], F0[1] + .076, 0]), np.array([B0[0], B0[1], 0]), np.array([T0[0], T0[1] - .02, 0])
    px, py, pyaw, proll = (fourier(a, 3) for a in zip(*[(p.t['pelvis'][0], p.t['pelvis'][1], twist(p.D('pelvis'), Z), twist(p.D('pelvis'), Y)) for p in P]))
    raw = [np.array(a) for a in zip(*[(p.pos('ball_l')[0], p.pos('ball_l')[1], p.pos('ball_l')[2], twist(rot(Z, -twist(p.D('foot_l'), Z)) @ p.D('foot_l'), X)) for p in P])]; by = raw[1]; Mx, My, Mz, Mp = (fourier(a, K) for a in raw)
    # stance of the left foot: from just after its foremost place, dur frames long; there it moves back with exactly the walking speed
    i = int(by.argmin()); e = [by[(i + k) % N] for k in (-1, 0, 1)]; front = i + .5 * (e[0] - e[2]) / (e[0] - 2 * e[1] + e[2]); dur = g['dur']; t0 = front + g['start']; mid = t0 + dur / 2; Ts = N - dur; ks = np.arange(t0 + .25 * dur, t0 + .7 * dur, .5); y0 = float(np.median([My(t) - v * (t - mid) for t in ks])); pf = float(np.median([Mp(t) for t in ks])); roll = Curve(g['roll']); yaw = 7.
    TB = g['toebend']; toes = lambda pit, fl: pit - fl * TB * math.tanh(max(0., pit) / TB)                 # pitch of the toes: flat on the ground until the bend limit, then the foot rolls over the toe tip
    def lowest(pit, fl): return min([(rot(X, pit) @ (x - B0))[2] for x in (heel, sole)] + [(rot(X, toes(pit, fl)) @ (toe - B0))[2]])
    def stance(d): q = d / dur + .5; pit = roll(q); fl = ease((q - .42) / .12); return np.array([g['width'], y0 + v * d - abs(toe[1] - B0[1]) * (1 - math.cos(math.radians(max(0, toes(pit, fl) if fl > .99 else 0)))), -lowest(pit, fl), pit]), fl
    mocap = lambda t: np.array([lerp(Mx(t), g['width'] + .010, .7), My(t), Mz(t), Mp(t) - pf]); h = .25; dm = lambda t: (mocap(t + h) - mocap(t - h)) / (2 * h)
    A1 = stance(dur / 2)[0]; E1 = A1 - mocap(mid + dur / 2); V1 = (A1 - stance(dur / 2 - h)[0]) / h - dm(mid + dur / 2); A0 = stance(-dur / 2)[0]; E0 = A0 - mocap(mid - dur / 2); V0 = (stance(-dur / 2 + h)[0] - A0) / h - dm(mid - dur / 2)
    if g.get('debug'): print(name, 'lift-off error', E1.round(3), 'speed', V1.round(3), '| landing error', E0.round(3), 'speed', V0.round(3), 'swing frames', Ts)
    def foot_goal(t):
        """left foot at time t (frames, any real number): place of the ball, pitch (heel up +), yaw, 1 = on the ground, share of flat toes. In the swing the capture is bent so that it leaves and meets the ground smoothly"""
        d = (t - mid + N / 2) % N - N / 2
        if abs(d) <= dur / 2: w, fl = stance(d); return w[:3], w[3], yaw, -1., fl                      # 4th value: -1 = planted, else progress of the swing 0..1
        tau = d - dur / 2 if d > 0 else d + N - dur / 2; u = tau / Ts; u2, u3 = u * u, u * u * u; w = mocap(t) + (2 * u3 - 3 * u2 + 1) * E1 + (u3 - 2 * u2 + u) * Ts * V1 + (3 * u2 - 2 * u3) * E0 + (u3 - u2) * Ts * V0; w[2] += g['kick'] * 9.48 * u * u * (1 - u) ** 3 * 3.05; fl = 1 - ease(tau / 4.5); lo = w[2] + lowest(w[3], fl); c = g['clear'] * min(1, tau / 3, (Ts - tau) / 3); lift = c - lo
        w[2] += lift if lift > .01 else (0 if lift < -.01 else (lift + .01) ** 2 / .04); return w[:3], w[3], yaw, u, fl
    # height of the hips: clean wave with two beats per cycle, as high as the planted leg allows (a foot in the air is drawn in instead)
    LEG = sk.len('thigh_l', 'calf_l') + sk.len('calf_l', 'foot_l'); straight = lambda t: LEG * math.cos(math.radians(g['knee'] + (g['kneeoff'] - g['knee']) * ease((((t - mid + N / 2) % N - N / 2) / dur + .5 - .70) / .30)) / 2); goal = {}; cap = np.full(2 * N, 9.)
    def base(f): p = sk.pose(); p.move('pelvis', (px(f), py(f), 0)); p.set('pelvis', ypr(pyaw(f), g['pitch'], proll(f))); return p
    for i in range(2 * N):
        f = i / 2; p = base(f)
        for k in 'lr':
            b, pit, yw, c, fl = foot_goal(f if k == 'l' else f + N / 2); o = 1 if k == 'l' else -1; b = b * (o, 1, 1); Rf = rot(Z, o * yw) @ rot(X, pit); a = b + Rf @ (sk.P0['foot_' + k] - sk.P0['ball_' + k]); H = p.pos('thigh_' + k)
            if i % 2 == 0: goal[i // 2, k] = (a, Rf, rot(Z, o * yw) @ rot(X, toes(pit, fl)), c)
            if c < 0: cap[i] = min(cap[i], a[2] + math.sqrt(max(1e-6, straight(f if k == 'l' else f + N / 2) ** 2 - (a[0] - H[0]) ** 2 - (a[1] - H[1]) ** 2)) - H[2])
    wave = lambda f, A, ph: A * math.cos(4 * math.pi * ((f - mid) / N - ph)); lo, hi, ph0 = g['bounce']; A, ph, room = max(((A, ph0 + q, min(cap[i] - wave(i / 2, A, ph0 + q) for i in range(2 * N))) for A in np.linspace(lo, hi, 9) for q in np.linspace(-.05, .05, 11)), key=lambda x: x[2] + x[0] * .5 - abs(x[1] - ph0) * .1); hips = lambda f: room + wave(f, A, ph)
    least = Curve([(0, g['kneeoff'])] + g['bend'] + [(1, g['knee'])])
    def draw_in(H, a, u):                                                              # the knee of a flying leg bends steadily after lift-off and stretches steadily before landing: the foot is pulled towards the hip where the capture lets it lag
        if u < 0: return a
        d = a - H; n = float(np.linalg.norm(d)); m = LEG * math.cos(math.radians(least(u) / 2)); s0 = .985 * m; return a if n <= s0 else H + d / n * (s0 + (m - s0) * math.tanh((n - s0) / (m - s0)))
    out = []; bad = 0
    for f in range(N + 1):
        f0 = f % N; p = base(f0); p.t['pelvis'] = p.t['pelvis'] + np.array([0, 0, hips(f0)]); th = (f - front) / N; co = lambda k=1, lag=0.: math.cos(2 * math.pi * (k * th - lag))
        C = ypr(g['cyaw'] * co(1, .02), g['chest'] + 1.0 * co(2, .1), g['croll'] * math.sin(2 * math.pi * th)); bend(p, SPINE, p.D('pelvis').T @ C, (.3, .35, .35)); H = ypr(1.2 * co(1, .05), g['head'] + .8 * co(2, .2), 0); p.set('neck_01', slerp(p.D('spine_03'), H, .5)); p.set('head', H)
        for k in 'lr':
            a, Rf, Rt, c = goal[f0, k]; o = 1 if k == 'l' else -1; a = draw_in(p.pos('thigh_' + k), a, c); ok = p.ik('thigh_' + k, 'calf_' + k, sk.P0['foot_' + k], a, rot(Z, twist(p.D('pelvis'), Z) * .5) @ np.array([o * .07, -1., .12]))[1]; bad += not ok; p.set('foot_' + k, Rf); p.set('ball_' + k, Rt)
            sg = -o; sw = sg * co(1, g['lag']); el = g['elbow'][0] + g['elbow'][1] * sg * co(1, g['lag'] + .05); fw = g['swing'][0] + g['swing'][1] * sw
            p.add('clavicle_' + k, rot(Y, -o * g['clav']) @ rot(Z, -o * 4 * sw)); fdir, _ = arm_down(p, k, g['abd'], fw, el, g['turn'] + g['turnsw'] * sw, ref=slerp(I3, p.D('spine_03'), .6)); palm_in = unit(np.array([-o * 1., .25, 0])) if name == 'walk' else unit(np.array([-o * 1., 0, -.25]))
            hang_hand(p, k, fdir, palm_in, .22 if name == 'walk' else .04); fingers(p, k, scaled(RELAX, g['curl'], 2 * sw), 0, (12, 8, 8) if name == 'walk' else (20, 14, 12), .40 if name == 'walk' else .30)
        out.append(p)
    print(name, 'contact %.2f of the cycle, mid stance %.3f in front of the hips, pitch error of the capture %.1f, hips %.3f +- %.3f phase %.3f, frames out of reach %d' % (dur / N, -y0, pf, sk.P0['pelvis'][2] + room, A, ph, bad)); return out

def add_clips(rig, only=None):
    sk = Skel(rig); out = {}
    def clip(name, dur, fn):
        if only and name not in only: return
        n = int(round(dur * FPS)); write(sk, name, fn(dur) if name in KEYED else [fn(sk, f / n) for f in range(n + 1)], FPS); out[name] = dur
    KEYED = ('walk', 'run', 'throw', 'crouch_in', 'crouch_out', 'pet_in', 'pet_out'); i0, c0, p0 = idle_pose(sk, 0.), crouch_pose(sk, 0.), pet_pose(sk, 0.)
    for g in ('walk', 'run'):
        if g in bpy.data.actions and (not only or g in only): new = gait(sk, g); clip(g, (len(new) - 1) / FPS, lambda d: new)
    clip('idle', 3.0, idle_pose); clip('crouch', 4.0, crouch_pose); clip('pet', 2.4, pet_pose); clip('throw', 1.1, lambda d: keyed(sk, throw_keys(sk), d))
    AV = (((-.30, -.62, -.72), (.10, -.86, .02)), ((.30, -.62, -.72), (-.16, -.86, -.06)))            # arms in front of the body on the way down and up
    PV = (((-.42, -.52, -.74), (-.22, -.90, .10)), ((.30, -.50, -.80), (-.10, -.90, -.10)))
    clip('crouch_in', IN_OUT['crouch_in'], lambda d: between(sk, i0, c0, d, dict(l=(.10, .62, .030), r=(.30, .75, .014)), 16, (.50, *AV))); clip('crouch_out', IN_OUT['crouch_out'], lambda d: between(sk, c0, i0, d, dict(l=(.38, .92, .030), r=(.25, .70, .014)), 16, (.42, *AV)))
    clip('pet_in', IN_OUT['pet_in'], lambda d: between(sk, i0, p0, d, dict(l=(.04, .46, .060), r=(.42, .88, .045)), 10, (.52, *PV))); clip('pet_out', IN_OUT['pet_out'], lambda d: between(sk, p0, i0, d, dict(l=(.52, .96, .060), r=(.10, .56, .045)), 14, (.42, *PV)))
    print('person clips', out); return out
