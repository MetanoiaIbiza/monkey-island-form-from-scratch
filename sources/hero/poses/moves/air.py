# Clips of the player away from walls: jump, fall, land, roll, vault, dive, swim, tread. Baked and put into the game by pack.mjs; add_clips(rig) works like the one in poses.py.
# Everything is in place: the game moves the root (the point between the feet). Speeds the clips are made for: roll and vault RUN m/s forward, swim SWIM metres per loop.
# A clip is a set of numbers over time (dict of posekit.Curve), build() turns the numbers of one moment into a pose. Axes as in posekit: x own left, -y forward, z up; arms in the axes of the chest.
from kit import *
from poses import align, arm, bend, compose, extract, fingers, foot, hand_R, idle_pose, mix, set_hand, scaled, IDLE_FEET, RELAX, SPINE
RUN = 3.4; SWIM = 1.7; WATER = 1.30
OPENH = dict(index=(2, 8, 5), middle=(4, 10, 6), ring=(7, 12, 7), pinky=(9, 13, 8))          # open, ready hand
FLAT = dict(index=(-3, 2, 2), middle=(-2, 3, 2), ring=(-1, 3, 2), pinky=(0, 4, 2))           # hand flat on something or in the water

# ---------- one moment ----------
BASE = dict(pel=(0, 0, 0), flat=0., rot=(0, 0, 0), twist=0., sp=(0, 0, 0), head=(0, 0, 0), clav=(0, 0, 0, 0), curl=1., fan=.45,
            legl=(0, 3, 0, 5, 0), legr=(0, 3, 0, 5, 0), footl=(.106, -.128, 0, 9, 0), footr=(-.128, -.168, 0, -17, 0), onl=0., onr=0., kneel=8., kneer=15.,
            upl=(.25, 0, -1), upr=(-.25, 0, -1), fol=(.1, -.3, -1), forr=(-.1, -.3, -1), hal=(6, 20), har=(6, 20), handl=(.3, -.3, .5), handr=(-.3, -.3, .5), holdl=0., holdr=0., dirl=(0, -1, 0), dirr=(0, -1, 0), pall=(0, 0, -1), palr=(0, 0, -1), poll=(1, .5, 0), polr=(-1, .5, 0))
def swing_leg(p, s, hip, abd, turn, knee, point):
    """leg by joints, seen from the pelvis: hip = thigh forward, abd = outwards, turn = the foot goes outwards about the thigh, knee = bend, point = toes away from the shin (degrees). returns ankle, foot, thigh direction"""
    sk = p.s; o = 1 if s == 'l' else -1; C = p.D('pelvis') @ rot(X, -hip) @ rot(Y, -o * abd); u = C @ -Z; n = rot(u, o * turn) @ C @ X; f = rot(n, max(2., knee)) @ u; L1, L2 = sk.len('thigh_' + s, 'calf_' + s), sk.len('calf_' + s, 'foot_' + s)
    return p.pos('thigh_' + s) + u * L1 + f * L2, align(-Z, X, f, n) @ rot(X, point), u + f * -.0 - f * .35
def build(sk, c, open_hand=RELAX):
    """c = numbers of BASE that differ. leg?: (hip, abd, turn, knee, point); on? = 1 puts the ball of the foot at foot? = (x, y, height, yaw, heel) in the world instead; hold? = 1 puts the wrist at hand? with fingers along dir? and the palm towards pal?"""
    c = {**BASE, **c}; p = sk.pose(); p.move('pelvis', c['pel']); p.set('pelvis', ypr(*c['rot']) @ rot(Z, c['twist'])); bend(p, SPINE, ypr(*c['sp']), (.3, .35, .35)); bend(p, ['neck_01', 'head'], ypr(*c['head']), (.45, .55)); k = c['clav']
    p.add('clavicle_l', rot(Y, -k[0]) @ rot(Z, -k[2])); p.add('clavicle_r', rot(Y, k[1]) @ rot(Z, k[3])); p.bad = []
    for s in 'lr':
        o = 1 if s == 'l' else -1; a, Rf, pole = swing_leg(p, s, *c['leg' + s]); Rt = Rf; w = c['on' + s]
        if w > 0:
            q = c['foot' + s]; a1, R1, T1 = foot(p, s, q[:3], q[3], q[4]); a = lerp(a, a1, w); Rf = slerp(Rf, R1, w); Rt = slerp(Rt, T1, w); pole = lerp(unit(pole), rot(Z, o * c['knee' + s]) @ np.array([0, -1, .3]), w)
        if not p.ik('thigh_' + s, 'calf_' + s, sk.P0['foot_' + s], a, pole)[1] and w > .5: p.bad.append('leg_' + s)
        p.set('foot_' + s, Rf); p.set('ball_' + s, Rt)
        arm(p, s, c['up' + s], c['fo' + s if s == 'l' else 'forr'], *c['ha' + s]); w = c['hold' + s]
        if w > 0:
            E = p.pos('lowerarm_' + s); H = p.pos('hand_' + s); R0 = p.D('hand_' + s); A = p.pos('upperarm_' + s); d = unit(H - A); pl = E - A; pl = unit(pl - d * (pl @ d)); R1 = hand_R(sk, s, unit(c['dir' + s]), unit(c['pal' + s]))
            if not p.ik('upperarm_' + s, 'lowerarm_' + s, sk.P0['hand_' + s], lerp(H, np.array(c['hand' + s], float), w), lerp(pl, unit(c['pol' + s]), w))[1] and w > .5: p.bad.append('arm_' + s)
            set_hand(p, s, slerp(R0, R1, w))
        fingers(p, s, scaled(open_hand, c['curl']), 0, tuple(lerp(a, b, c['flat'] * w) for a, b in zip((10, 8, 8, 0), (0, 0, 0, 52))), c['fan'])          # a hand that lies flat puts the thumb beside the palm
    return p
def numbers(keys, period=None):
    """[(time, {name: value})] -> {name: Curve}; a name has keys only where it is written"""
    T = {}
    for t, d in keys:
        for k, v in d.items(): T.setdefault(k, []).append((t, v))
    for k, v in T.items():
        if len(v) == 1: v.append((v[0][0] + (period or 1) / 2, v[0][1]))
    return {k: Curve(v, period) for k, v in T.items()}
def frames(sk, C, dur, hand=RELAX, over=None):
    n = int(round(dur * FPS)); out = []
    for f in range(n + 1):
        c = {k: v(f / FPS) for k, v in C.items()}
        if over: over(c, f / FPS)
        out.append(build(sk, c, hand))
    return out

# ---------- blending whole poses ----------
def blend(sk, a, b, w):
    """joint by joint from a to b"""
    if w <= 0: return a
    if w >= 1: return b
    p = sk.pose(); p.move('pelvis', lerp(a.pos('pelvis'), b.pos('pelvis'), w) - p.pos('pelvis')); p.set('pelvis', slerp(a.D('pelvis'), b.D('pelvis'), w))
    for n in sk.names:
        if sk.par[n] and n != 'pelvis': p.add(n, slerp(a.Dp(n).T @ a.D(n), b.Dp(n).T @ b.D(n), w))
    return p
def settle(sk, P, goal, n):
    """the last n pictures run into the pose goal"""
    L = len(P) - 1; return [blend(sk, p, goal, smooth((i - L + n) / n)) for i, p in enumerate(P)]

def soften(sk, P, bones, pictures, times=3):
    """evens out the turns of some bones between their neighbours in time, for the way of a free arm to and from a hold"""
    for _ in range(times):
        L = {(i, b): P[i].Dp(b).T @ P[i].D(b) for i in range(len(P)) for b in bones}
        for i in pictures:
            below = [n for n in sk.names if sk.par[n] in bones and n not in bones]; keep = {n: P[i].Dp(n).T @ P[i].D(n) for b in below for n in sk.names if n == b or n[:-4] == b[:-4] and n[-2:] == b[-2:]}
            for b in bones: P[i].add(b, slerp(L[i, b], slerp(L[i - 1, b], L[i + 1, b], .5), .5))
            for n, R in keep.items(): P[i].add(n, R)
    return P
ARM_R = ['upperarm_r', 'lowerarm_r', 'hand_r']

# ---------- how low does the figure reach? points of the dressed body: [bone, share of its length, radius] ----------
SHELL = [('pelvis', 0, .125), ('spine_01', 0, .12), ('spine_02', .5, .12), ('spine_03', .5, .125), ('neck_01', 0, .075), ('head', .5, .10), ('head', 0, .08), ('upperarm_l', 0, .075), ('upperarm_r', 0, .075), ('lowerarm_l', 0, .05), ('lowerarm_r', 0, .05), ('hand_l', .3, .03), ('hand_r', .3, .03), ('middle_03_l', 1, .01), ('middle_03_r', 1, .01), ('calf_l', 0, .07), ('calf_r', 0, .07)]
BOOT = json.load(open(HERE + '/boot.json'))                       # outermost points of the left boot in the rest pose
def lowest(p):
    sk = p.s; r = [p.at(b, lerp(sk.P0[b], sk.T0[b], w))[2] - R for b, w, R in SHELL]
    for s in 'lr': m = np.array([1 if s == 'l' else -1, 1, 1]); r += [p.at(b + '_' + s, np.array(v) * m)[2] for b in ('ball', 'foot') for v in BOOT[b]]
    return min(r)

# ---------- jump: push off the right leg, left knee up, arms swing up; ends in the leap ----------
LEAP = dict(pel=(0, -.01, .02), rot=(-9, 9, 0), sp=(16, 3, 0), head=(-7, -8, 0), clav=(5, 7, 4, 10), legl=(80, 5, 0, 62, 18), legr=(-30, 4, 0, 30, 48),
            upl=(.80, .50, -.10), fol=(.72, -.10, .22), hal=(4, 40), upr=(-.42, -.88, .22), forr=(-.12, -.72, .66), har=(4, 40), curl=.8)
def jump(sk):
    K = [(0, dict(pel=(0, .02, -.115), rot=(7, 16, 0), sp=(-10, 12, 0), head=(3, -20, 0), clav=(-2, -2, -4, -4), legl=(24, 4, 0, 62, 10), legr=(30, 3, 0, 58, -14), upl=(.24, -.35, -.90), fol=(.04, -.92, -.36), hal=(4, 20), upr=(-.36, .22, -.90), forr=(-.24, -.10, -.96), har=(4, 20), curl=1.6)),
         (.11, dict(pel=(0, -.03, .015), rot=(-6, 11, 0), sp=(9, -2, 0), head=(-3, -8, 0), clav=(6, 7, 2, 6), legl=(66, 5, 0, 88, 20), legr=(-14, 3, 0, 5, 44), upl=(.62, .40, -.55), fol=(.60, .02, -.42), upr=(-.36, -.80, -.40), forr=(-.12, -.90, .30), curl=1.1)),
         (.19, dict(pel=(0, -.02, .03), rot=(-10, 8, 0), sp=(17, 0, 0), head=(-7, -7, 0), clav=(7, 9, 3, 10), legl=(85, 5, 0, 82, 20), legr=(-29, 4, 0, 15, 50), upl=(.78, .52, -.06), fol=(.72, .0, .24), upr=(-.42, -.80, .42), forr=(-.12, -.62, .76), curl=.8)), (.30, LEAP)]
    P = frames(sk, numbers(K), .30, OPENH)
    for i, p in enumerate(P[:3]): p.move('pelvis', (0, 0, max(0., -.10 * i - lowest(p))))          # the foot pushes on the ground while the root already rises
    return P

# ---------- fall: upright, arms keep the balance, legs look for the ground ----------
def fall_pose(sk, u):
    w = lambda k=1, ph=0.: wave(u, k, ph); c = dict(pel=(.006 * w(1, .1), .01 * w(1, .3), .03 + .008 * w(1, .6)), rot=(3 * w(1, .2), 5 + 2 * w(1, .45), 2.5 * w(1, .0)), sp=(-4 * w(1, .12), 7 + 2 * w(1, .7), -4 * w(1, -.06)), head=(1.5 * w(1, .4), 5 + 2 * w(1, .8), 1.5 * w(1, .4)), clav=(6 + 2 * w(1, .2), 5 + 2 * w(1, .6), 2, 2),
        legl=(43 + 6 * w(1, .0), 9 + 2 * w(1, .3), 0, 62 + 9 * w(1, -.12), 26 + 6 * w(1, .75)), legr=(6 - 7 * w(1, .05), 8 + 2 * w(1, .7), 0, 42 - 8 * w(1, -.08), 32 + 6 * w(1, .2)), curl=.9 + .15 * w(1, .3), fan=.8,
        upl=(.86, .06 + .15 * w(1, .05), .06 + .17 * w(1, .30)), fol=(.52, -.62 + .18 * w(1, -.05), .48 + .20 * w(1, .20)), hal=(-6 + 6 * w(1, .1), 50), upr=(-.86, .10 + .15 * w(1, .55), -.32 + .17 * w(1, .82)), forr=(-.58, -.66 + .18 * w(1, .45), .10 + .20 * w(1, .72)), har=(-6 + 6 * w(1, .6), 50))
    return build(sk, c, OPENH)

# ---------- land: feet meet the ground, deep bend, right hand catches the rest, up to idle ----------
def land(sk):
    K = [(.09, dict(holdr=0.)), (0, dict(pel=(.0, -.03, -.085), rot=(0, 4, 0), sp=(0, 8, 0), head=(0, 6, 0), clav=(5, 5, 2, 2), footl=(.106, -.128, 0, 9, 13), footr=(-.128, -.168, 0, -17, 10), upl=(.86, .0, .0), fol=(.55, -.70, .34), upr=(-.86, .0, -.22), forr=(-.58, -.72, .10), hal=(0, 50), har=(0, 50), kneel=16, kneer=22, curl=.8)),
         (.075, dict(pel=(.005, .02, -.33), rot=(-3, 24, 1), sp=(6, 22, -1), head=(-2, -14, 0), clav=(2, 2, 6, 8), footl=(.106, -.128, 0, 9, 12), footr=(-.128, -.168, 0, -17, 4), upl=(.72, -.48, -.34), fol=(.44, -.86, .02), upr=(-.60, -.60, -.50), forr=(-.28, -.85, -.42), kneel=24, kneer=30)),
         (.15, dict(pel=(.008, .075, -.54), rot=(-6, 36, 2), sp=(11, 32, -3), head=(-4, -44, 2), clav=(0, -3, 6, 14), footl=(.106, -.128, 0, 9, 30), footr=(-.128, -.168, 0, -17, 15), upl=(.72, -.10, -.62), fol=(.62, -.72, -.20), upr=(-.30, -.78, -.55), forr=(-.05, -.66, -.75), kneel=28, kneer=34, holdr=1., handr=(-.085, -.475, .115), curl=.5)),
         (.20, dict(pel=(.008, .078, -.53), rot=(-6, 37, 2), sp=(11, 33, -3), head=(-4, -46, 2), footl=(.106, -.128, 0, 9, 29), footr=(-.128, -.168, 0, -17, 13), upl=(.70, .02, -.66), fol=(.60, -.60, -.42), holdr=1., handr=(-.085, -.480, .115), curl=.5)),
         (.285, dict(holdr=0.)),
         (.29, dict(pel=(.018, .030, -.20), rot=(-5, 20, -1), sp=(7, 14, 2), head=(-2, -18, 0), clav=(-1, -2, 1, 3), footl=(.106, -.128, 0, 9, 5), footr=(-.128, -.168, 0, -17, 0), upl=(.38, -.10, -.92), fol=(.20, -.46, -.86), upr=(-.26, -.40, -.88), forr=(-.06, -.64, -.76), hal=(4, 24), har=(4, 24), kneel=14, kneer=20, curl=.9)),
         (.40, dict(pel=(.024, .004, -.004), rot=(-4, 1, -2.6), sp=(4, 0, 4), head=(0, 0, -1), clav=(-3, -3, -1, -1), footl=(.106, -.128, 0, 9, 0), footr=(-.128, -.168, 0, -17, 0), upl=(.14, .06, -.99), fol=(.05, -.2, -.97), upr=(-.14, .03, -.99), forr=(-.05, -.25, -.97), kneel=8, kneer=15, curl=1.))]
    C = numbers(K); C['onl'] = C['onr'] = lambda t: 1.; fix = dict(dirr=(.25, -1, -.12), palr=(0, .12, -1), polr=(-1, .3, .25)); P = frames(sk, C, .40, OPENH, lambda c, t: c.update(fix)); g = extract(idle_pose(sk, 0.)); L = len(P) - 1
    soften(sk, P, ARM_R, [1, 2, 3, 7, 8, 9]); return [p if i < L - 5 else compose(sk, mix(extract(p), g, smooth((i - L + 5) / 5))) for i, p in enumerate(P)]

# ---------- roll: over the right shoulder, out of it onto the left foot and into the run ----------
def roll(sk):
    #          turn forward      twist to the leading shoulder
    K = [(0, dict(phi=26, twist=8, y=.02, sp=(6, 30, 0), head=(0, 4, 0), clav=(2, 0, 6, 12), legl=(84, 7, 0, 92, -14), legr=(62, 7, 0, 84, 0), upl=(.42, -.70, -.35), fol=(-.02, -.90, .10), upr=(-.40, -.86, .05), forr=(.10, -.90, -.10), curl=.8)),
         (.10, dict(phi=70, twist=24, y=.0, sp=(10, 44, -4), head=(12, 34, 8), clav=(2, 0, 8, 18), legl=(66, 7, 0, 40, 22), legr=(44, 6, 0, 30, 34), upl=(.36, -.86, .24), fol=(-.10, -.80, .42), upr=(-.22, -.95, .18), forr=(.45, -.86, .15))),
         (.20, dict(phi=124, twist=40, y=.0, sp=(12, 52, -6), head=(18, 40, 12), clav=(2, -2, 10, 22), legl=(82, 8, 0, 60, 30), legr=(56, 5, 0, 46, 34), upl=(.34, -.90, .10), fol=(-.30, -.80, .20), upr=(-.02, -.92, -.30), forr=(.66, -.60, -.35))),
         (.31, dict(phi=196, twist=36, y=.0, sp=(8, 54, -4), head=(12, 42, 8), legl=(114, 9, 0, 124, 20), legr=(90, 5, 0, 88, 24), upl=(.34, -.85, -.30), fol=(-.32, -.85, -.06), upr=(-.10, -.80, -.56), forr=(.50, -.80, -.10))),
         (.42, dict(phi=270, twist=20, y=.02, sp=(2, 54, 0), head=(4, 34, 2), clav=(0, 0, 8, 12), legl=(120, 9, 0, 142, -4), legr=(106, 6, 0, 112, 8), upl=(.36, -.80, -.40), fol=(-.05, -.95, .02), upr=(-.30, -.80, -.50), forr=(.05, -.95, .02), curl=.9)),
         (.51, dict(phi=334, twist=6, y=.03, sp=(-6, 52, 0), head=(3, 2, 0), clav=(0, 0, 4, 6), legl=(118, 7, 0, 144, -18), legr=(110, 5, 0, 126, -8), upl=(.34, -.80, -.42), fol=(.02, -.96, .16), upr=(-.36, -.62, -.60), forr=(-.12, -.95, .02), curl=1.2)),
         (.59, dict(phi=371, twist=0, y=.01, sp=(-10, 32, 0), head=(5, -22, 0), legl=(88, 5, 0, 112, -20), legr=(106, 4, 0, 122, 4), upl=(.28, -.55, -.78), fol=(.0, -.90, .36), upr=(-.34, .10, -.90), forr=(-.16, -.75, -.50), curl=1.6)),
         (.67, dict(phi=379, twist=0, y=-.02, sp=(-7, 14, 0), head=(3, -20, 0), legl=(36, 4, 0, 48, 6), legr=(82, 4, 0, 98, 2), upl=(.24, -.35, -.88), fol=(-.05, -.78, .58), upr=(-.30, .50, -.82), forr=(-.16, -.40, -.88), curl=2.0)),
         (.74, dict(phi=375, twist=0, y=-.02, sp=(0, 7, 0), head=(0, -14, 0), legl=(-8, 4, 0, 22, 34), legr=(48, 3, 0, 50, -4), curl=2.2)), (.80, dict(phi=371, twist=0, y=-.02, sp=(4, 5, 0), head=(-3, -9, 0), legl=(-22, 4, 0, 62, 30), legr=(26, 3, 0, 20, -4), curl=2.3))]
    C = numbers(K); phi, y = C.pop('phi'), C.pop('y'); up = Curve([(0, 0), (.70, 0), (.77, .02), (.80, .03)]); P = []
    for f in range(25):
        t = f / FPS; c = {k: v(t) for k, v in C.items()}; c['rot'] = (0, phi(t), 0); c['pel'] = (0, y(t), 0); p = build(sk, c, OPENH); p.move('pelvis', (0, 0, -lowest(p) + up(t))); P.append(p)
    P = settle(sk, P, run_pose(sk), 5)
    for p in P: p.move('pelvis', (0, 0, max(0., .001 - lowest(p))))           # nothing goes into the ground
    return P

# ---------- vault: right hand on an edge .9 m high, legs pass on the left; the game lifts the root by 3 u (1 - u) ----------
LIFT = lambda u: 4 * .75 * u * (1 - u); EDGE = .90
def vault(sk):
    D = .60; K = [(0, dict(pel=(0, -.02, -.075), rot=(8, 15, 0), sp=(-8, 10, 0), head=(2, -16, 0), clav=(0, 2, 0, 6), legl=(14, 4, 0, 40, 6), legr=(46, 4, 0, 78, 6), upl=(.34, .40, -.85), fol=(.20, -.30, -.92), upr=(-.34, -.62, -.70), forr=(-.10, -.95, -.10), curl=1.2)),
         (.09, dict(pel=(.03, -.05, -.10), rot=(4, 28, -16), sp=(-2, 14, -8), head=(-2, -28, 10), clav=(4, 0, 4, 12), legl=(-6, 10, 0, 20, 40), legr=(103, 4, -26, 122, -2), upl=(.66, -.30, -.60), fol=(.40, -.85, .05), upr=(-.42, -.62, -.66), forr=(-.12, -.95, -.26), har=(-20, 60), curl=.7)),
         (.18, dict(pel=(.10, -.03, -.255), rot=(-4, 36, -46), sp=(2, 10, -12), head=(-4, -32, 32), clav=(6, -6, 4, 10), legl=(36, 30, 0, 52, 34), legr=(100, 4, -58, 96, 24), upl=(.80, -.46, -.18), fol=(.52, -.76, .28), curl=.4)),
         (.29, dict(pel=(.13, -.01, -.37), rot=(-8, 20, -54), sp=(6, 8, -10), head=(-2, -18, 36), legl=(74, 26, 0, 34, 30), legr=(92, -6, -30, 46, 26), upl=(.88, -.24, .02), fol=(.72, -.56, .28), curl=.4)),
         (.41, dict(pel=(.09, -.04, -.28), rot=(-3, 8, -34), sp=(2, 12, -4), head=(0, -10, 22), clav=(4, -2, 2, -2), legl=(78, 16, 0, 50, 16), legr=(84, 0, 0, 52, 10), upl=(.80, .10, -.30), fol=(.66, -.60, .10), upr=(-.40, .45, -.80), forr=(-.30, .10, -.95), har=(-38, 50), curl=.8)),
         (.51, dict(pel=(.02, -.03, -.08), rot=(4, 8, -8), sp=(-6, 12, 0), head=(2, -10, 6), clav=(0, 0, 2, -2), legl=(20, 6, 0, 56, 16), legr=(48, 4, 0, 40, 4), upl=(.36, -.20, -.90), fol=(.10, -.85, .10), upr=(-.36, .50, -.80), forr=(-.22, .05, -.95), har=(0, 24), curl=1.6)),
         (.60, dict(pel=(0, -.02, -.02), rot=(6, 9, 0), sp=(5, 5, 0), head=(0, -9, 0), legl=(-20, 4, 0, 60, 30), legr=(28, 3, 0, 22, -4), curl=2.2))]
    H = Curve([(0, 0), (.10, 0), (.185, 1), (.335, 1), (.47, 0), (.60, 0)])
    def over(c, t):
        u = t / D; w = H(t); k = ease((t - .27) / .12); c.update(polr=(-.45, 1, .1), holdr=w, flat=1., dirr=(-.55, -.85, -.75 * k), palr=(-.35 * k, .75 * k, -1))          # fingers half outwards; at the end the heel of the hand lifts first
        c['handr'] = (-.255 + .02 * k, RUN * (t - .285), EDGE + .030 + .10 * k + .045 * (1 - w) - LIFT(u))
    P = settle(sk, soften(sk, frames(sk, numbers(K), D, FLAT, over), ARM_R, [2, 3, 4, 10, 11, 12, 13, 14, 15]), run_pose(sk), 5)
    for i, p in enumerate(P): p.move('pelvis', (0, 0, max(0., -LIFT(i / 18) - lowest(p)) if i < 5 else 0))          # the push does not go into the ground
    return P

# ---------- dive: flat through the air, 35 degrees below level, arms wide, head up ----------
def dive_pose(sk, u):
    w = lambda k=1, ph=0.: wave(u, k, ph); c = dict(pel=(0, .0, -.040 + .006 * w(1, .2)), rot=(0, 121 + 1.2 * w(1, .1), 1.6 * w(1, .3)), sp=(0, -15 + 1.5 * w(1, .3), -1.5 * w(1, .2)), head=(1.0 * w(1, .7), -38 + 1.5 * w(1, .5), 0), clav=(4, 4, -9 + 1.5 * w(1, .0), -9 + 1.5 * w(1, .06)),
        legl=(-7 + 2 * w(1, .0), .5, 0, 9 + 4 * w(1, .1), 52), legr=(-10 - 2 * w(1, .05), 0, 0, 14 - 4 * w(1, .1), 54), curl=.7, fan=.75,
        upl=(.93, .10 + .06 * w(1, .15), .26 + .03 * w(1, .4)), fol=(.95, -.08 + .09 * w(1, .02), .18 + .03 * w(1, .3)), hal=(-7 + 5 * w(1, -.12), -62), upr=(-.93, .10 + .06 * w(1, .21), .24 + .03 * w(1, .5)), forr=(-.95, -.08 + .09 * w(1, .08), .16 + .03 * w(1, .4)), har=(-7 + 5 * w(1, -.06), -62))
    return build(sk, c, FLAT)

# ---------- swim: breast stroke. 0 glide - .28 arms part - .50 pull - .66 hands under the chin, heels up - .84 arms shoot forward, kick - 1.05 legs close - 1.40 glide ----------
def swim(sk):
    D = 1.4; m = lambda v: (-v[0], v[1], v[2]); both = lambda up, fo, ha: dict(upl=up, fol=fo, hal=ha, upr=m(up), forr=m(fo), har=ha); legs = lambda *a: dict(legl=a, legr=a)
    K = [(0, dict(pel=(0, 0, .062), rot=(0, 77, 0), sp=(0, -15, 0), head=(0, -58, 0), clav=(9, 9, 6, 6), curl=.7, **both((.22, -.27, .93), (-.06, -.33, .94), (2, 6)), **legs(-6, 3, 0, 6, 56))),
         (.26, dict(pel=(0, 0, .064), rot=(0, 76, 0), sp=(0, -17, 0), head=(0, -56, 0), clav=(8, 8, 5, 5), curl=.7, **both((.52, -.33, .79), (.36, -.46, .82), (4, 8)), **legs(-6, 3, 0, 8, 56))),
         (.45, dict(pel=(0, .01, .068), rot=(0, 72, 0), sp=(0, -21, 0), head=(0, -48, 0), clav=(2, 2, 4, 4), curl=.8, **both((.86, -.42, .28), (.36, -.92, .28), (6, 4)), **legs(4, 4, 0, 34, 50))),
         (.60, dict(pel=(0, .02, .062), rot=(0, 66, 0), sp=(0, -21, 0), head=(0, -38, 0), clav=(1, 1, 8, 8), curl=1.0, **both((.62, -.66, -.36), (-.32, -.78, .44), (4, 10)), **legs(24, 11, 4, 84, 24))),
         (.74, dict(pel=(0, .02, .048), rot=(0, 69, 0), sp=(0, -17, 0), head=(0, -44, 0), clav=(4, 4, 9, 9), curl=.9, **both((.42, -.84, .14), (-.34, -.55, .76), (2, 20)), **legs(42, 24, 16, 114, -14))),
         (.88, dict(pel=(0, .0, .048), rot=(0, 74, 0), sp=(0, -13, 0), head=(0, -54, 0), clav=(9, 9, 7, 7), curl=.7, **both((.27, -.54, .79), (-.14, -.42, .90), (2, 14)), **legs(26, 32, 18, 66, -8))),
         (1.02, dict(pel=(0, -.01, .055), rot=(0, 77, 0), sp=(0, -13, 0), head=(0, -59, 0), clav=(10, 10, 6, 6), **both((.22, -.33, .91), (-.09, -.34, .93), (2, 8)), **legs(2, 20, 6, 16, 30))),
         (1.18, dict(pel=(0, -.005, .060), rot=(0, 78, 0), sp=(0, -14, 0), head=(0, -59, 0), clav=(10, 10, 6, 6), **both((.21, -.29, .92), (-.08, -.33, .94), (2, 6)), **legs(-6, 5, 0, 5, 54)))]
    C = numbers(K, D)
    def over(c, t):           # the two sides are never quite the same
        u = t / D; c['rot'] = (c['rot'][0] + 1.2 * wave(u, 1, .1), c['rot'][1], c['rot'][2] + 2.0 * wave(u, 1, .3)); c['sp'] = (c['sp'][0] - 1.5 * wave(u, 1, .05), c['sp'][1], c['sp'][2] - 1.5 * wave(u, 1, .2)); l = c['legr']; c['legr'] = (l[0] + 2.5 * wave(u, 1, .2), l[1] * .94, l[2], l[3] * .96 + 1, l[4])
    return frames(sk, C, D, FLAT, over)

# ---------- tread: upright in the water, hands scull, legs circle one after the other ----------
def tread_pose(sk, u):
    w = lambda k=1, ph=0.: wave(u, k, ph)
    def leg(ph): return (52 + 17 * w(1, ph), 19 + 9 * w(1, ph + .25), 10 + 20 * w(1, ph + .12), 72 + 32 * w(1, ph - .22), 16 + 22 * w(1, ph + .4))
    def scull(o, ph): a = w(1, ph); b = w(1, ph + .25); return (o * (.70 + .10 * a), -.40 - .05 * b, -.58 + .06 * b), (o * (.32 + .46 * a), -.86, .02 + .12 * b)
    L, R = scull(1, .0), scull(-1, .08)
    c = dict(pel=(.008 * w(1, .1), .03, -.150 + .012 * w(2, .1)), rot=(5 * w(1, .0), 6 + 1.5 * w(2, .3), 2 * w(1, .25)), sp=(-6 * w(1, -.05), 8 + 1.5 * w(2, .5), -2.5 * w(1, .2)), head=(2 * w(1, .3), -9 + 1.5 * w(2, .8), .5 * w(1, .6)), clav=(5, 5, 3, 3), legl=leg(0.), legr=leg(.5), curl=.8, fan=.6,
        upl=L[0], fol=L[1], hal=(-4 + 6 * w(1, -.1), 78 - 24 * w(1, .27)), upr=R[0], forr=R[1], har=(-4 + 6 * w(1, -.02), 78 - 24 * w(1, .35)))
    return build(sk, c, FLAT)

# ---------- list for bake.py: name -> (seconds, loop, pictures) ----------
def loop(sk, fn, dur): n = int(round(dur * FPS)); P = [fn(sk, f / n) for f in range(n)]; return P + [P[0]]
CLIPS = dict(jump=(.30, False, jump), fall=(.9, True, lambda sk: loop(sk, fall_pose, .9)), land=(.40, False, land), roll=(.80, False, roll), vault=(.60, False, vault), dive=(.8, True, lambda sk: loop(sk, dive_pose, .8)), swim=(1.4, True, swim), tread=(1.8, True, lambda sk: loop(sk, tread_pose, 1.8)))
def add_clips(rig, only=None):
    sk = exact(Skel(rig)); out = {}
    for n, (dur, _, fn) in CLIPS.items():
        if not only or n in only: write(sk, n, fn(sk), FPS); out[n] = dur
    print('clips away from walls', out); return out
