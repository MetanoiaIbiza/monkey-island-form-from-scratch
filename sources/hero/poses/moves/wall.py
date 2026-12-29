# Wall clips of the person: hang, shimmy, shimmy_r, climb, side, side_r, cling, up, hop. wall_clips(sk) gives {name: (seconds, [poses, evenly spread over the length, the last one included])} for bake.py; pack.mjs puts them into the game.
# Numbers here are in the axes of the GAME: x = own left, y up, z = forward, root (0, 0, 0) between the feet. The wall is the plane z = WALL, a ledge its top edge. The clips stay in place, the game moves the root (PATH).
import os, sys, json, math
MOVES = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(MOVES)]
from poses import *

WALL, LEDGE, BOX = .34, 2.08, 1.0
G = lambda v: np.array([v[0], -v[2], v[1]], float)             # game -> Blender
BOOT = json.load(open(MOVES + '/boot.json'))                    # outermost points of the left boot in the rest pose: front part (ball), rest (foot)
TIP = min(BOOT['ball'], key=lambda v: v[1])                    # tip of the boot
G2 = lambda v: np.array([v[0], v[2], -v[1]], float)            # Blender -> game
s01 = lambda a: ease(a)                                        # the smooth() of the game: a*a*(3-2a), clamped
PATH = dict(up=lambda u: np.array([0, LEDGE * s01(u / .68), .80 * s01((u - .42) / .58)]), hop=lambda u: np.array([0, BOX * s01(u / .7), .70 * u]))      # how the game moves the root in the clips that change the place

# ---------- hands and feet on stone ----------
def palm_pt(s): c = np.array(PALM); return c * (-1, 1, 1) if s == 'l' else c
FLAT = dict(index=(-19, 5, 3), middle=(-15, 5, 3), ring=(-12, 5, 3), pinky=(-16, 5, 3)); HOOK = dict(index=(26, 16, 12), middle=(27, 16, 12), ring=(27, 16, 12), pinky=(20, 16, 12)); FLAT_T, HOOK_T = (0, 0, 0, 52), (-24, 0, 0, 8)      # fingers of a hand that lies flat / that hangs on an edge with the palm raised by SLOPE degrees
SLOPE = 42.
def grip(slope):
    k = slope / SLOPE; return {g: tuple(lerp(a, b, k) for a, b in zip(FLAT[g], HOOK[g])) for g in FING}, tuple(lerp(a, b, k) for a, b in zip(FLAT_T, HOOK_T))
def on_top(sk, s, slope, inward=0.):
    """hand on an upper edge: palm raised by slope degrees (0 = lies flat), fingers forward and turned inwards"""
    o = 1 if s == 'l' else -1; a = math.radians(slope); Q = rot(Z, -o * inward); return hand_R(sk, s, Q @ np.array([0, -math.cos(a), math.sin(a)]), Q @ np.array([0, -math.sin(a), -math.cos(a)]))
def on_wall(sk, s, out=12.):
    """hand flat on the wall, fingers up and turned outwards"""
    o = 1 if s == 'l' else -1; a = math.radians(out); return hand_R(sk, s, np.array([o * math.sin(a), 0, math.cos(a)]), -Y)
def hold(p, s, at, R, pole, curl, thumb, spread=2., fan=.55):
    """arm by inverse kinematics: the palm (its contact point) lies at `at`, elbow towards pole (game axes)"""
    sk = p.s; w = G(at) - R @ (palm_pt(s) - sk.P0['hand_' + s]); ok = p.ik('upperarm_' + s, 'lowerarm_' + s, sk.P0['hand_' + s], w, G(pole))[1]; set_hand(p, s, R); fingers(p, s, curl, spread, thumb, fan); p.ok = getattr(p, 'ok', True) and ok; return ok
def boot(p, s, part='both'):
    """outermost points of the boot in the pose, game axes"""
    m = np.array([1 if s == 'l' else -1, 1, 1]); r = [p.at(b + '_' + s, np.array(v) * m) for b in ('ball', 'foot') if part in ('both', b) for v in BOOT[b]]; return np.array([[v[0], v[2], -v[1]] for v in r])
def step(p, s, at, pitch, toe, yaw, knee, roll=0., up=.3, via=None):
    """leg with the ball joint at `at` (game axes). pitch = nose of the foot up, toe = toes up (both against the horizontal), yaw = outwards, knee = direction of the knee outwards, up = how much it points upwards, via = (place, share): the knee turns towards this place instead"""
    sk = p.s; o = 1 if s == 'l' else -1; b = sk.P0['ball_' + s]; q = G(at); a, Rf, Rt = foot(p, s, (q[0], q[1], q[2] - b[2]), o * yaw, -pitch, toe, o * roll); pole = unit(rot(Z, o * knee) @ np.array([0, -1, up])); pole = pole if via is None else lerp(pole, unit(G(via[0]) - p.pos('thigh_' + s)), via[1]); ok = p.ik('thigh_' + s, 'calf_' + s, sk.P0['foot_' + s], a, pole)[1]; p.set('foot_' + s, Rf); p.set('ball_' + s, Rt); p.ok = getattr(p, 'ok', True) and ok; return ok
def brace(p, s, x, y, gap, pitch=22., toe=48., yaw=20., knee=45., roll=0.):
    """toes against the wall: the foremost point of the boot is `gap` metres in front of it. The tip of the boot keeps its place while the foot turns"""
    q, m = np.array([x, y, .2]), np.array([1 if s == 'l' else -1, 1, 1])
    for _ in range(3): step(p, s, q, pitch, toe, yaw, knee, roll); t = G2(p.at('ball_' + s, np.array(TIP) * m)); q = q + (x + m[0] * .025 - t[0], y + .07 - t[1], WALL - .001 - gap - boot(p, s)[:, 2].max())
    step(p, s, q, pitch, toe, yaw, knee, roll)
def trunk(sk, pel, pr, sp, head, clav, neck=.5):
    """pel = place of the pelvis joint (game axes)"""
    p = sk.pose(); torso(p, G(pel) - sk.P0['pelvis'], pr, sp, head, clav, neck); return p

# ---------- hang: palms over the edge, long arms, toes against the wall ----------
def hang_pose(sk, u, hx=None, fx=None, body=None):
    """hx / fx = {side: (shift along the wall, lift)} of hands and feet, body = (shift x, roll, yaw, dip) for shimmy"""
    hx = hx or dict(l=(0, 0), r=(0, 0)); fx = fx or dict(l=(0, 0), r=(0, 0)); bx, br_, by, dip = body or (0, 0, 0, 0); br = wave(u, 1, -.25); sw = wave(u, 1, .05)
    if body: br = sw = 0
    p = trunk(sk, (.006 + bx + .006 * sw, 1.062 + .006 * br - dip, .022 + .004 * br), (3 + by + .8 * sw, 6 - .5 * br, 1.5 - br_ * .6), (-3 - by * .6 - .8 * sw, -8 - 1.6 * br, -2 + br_ - .6 * sw), (5 + by * .6 + 2.0 * wave(u, 1, .4) * (not body), -13 - 1.0 * br, -.5 + br_ * .3), (17 - .8 * br, 19 - .8 * br, 6, 6))
    for s in 'lr':
        o = 1 if s == 'l' else -1; dx, up = hx[s]; sl = SLOPE - 14 * min(1, up / .05); hold(p, s, (o * .24 + dx, LEDGE + up, WALL + .008 + .25 * up), on_top(sk, s, sl, 4), (o * .75, -.45, -.35), scaled(grip(sl)[0], 1, -260 * up), HOOK_T)
    for s, x, y, k in (('l', .150, .345, 52), ('r', -.165, .255, 46)): dx, up = fx[s]; brace(p, s, x + dx, y + .4 * up, up, knee=k)
    return p

# ---------- steps: one hand or foot of a loop. Standing on the wall it runs back with the speed of the body, in between it goes ahead by the length of a loop ----------
def stride(u, mid, wide, way):
    """place against the body at u (0..1) and lift 0..1; mid / wide = middle and length of the free part, way = metres per loop"""
    d = (u - mid + .5) % 1 - .5; a = min(1., max(0., d / wide + .5)); return way * (ease(a) - .5) - way * d, math.sin(math.pi * a) ** 1.5 if 0 < a < 1 else 0.

def shimmy_pose(sk, u, side=1):
    A, B = ('l', 'r') if side > 0 else ('r', 'l'); W = .5 * side; h, f = {}, {}
    for s, m, mf in ((A, .23, .36), (B, .73, .86)):
        o = 1 if s == 'l' else -1; x, l = stride(u, m, .42, W); h[s] = (x + .005 * o, .032 * l); x, l = stride(u, mf, .40, W); f[s] = (x + .055 * o, .055 * l)
    c = wave(u, 1, -.02); return hang_pose(sk, 0, h, f, (.45 * (h['l'][0] + h['r'][0]), 5.0 * side * wave(u, 1, .50), -4 * side * c, -.022 - .005 * wave(u, 2, -.10)))

# ---------- climb, side, cling: the bare wall ----------
HAND_W, FOOT_W = .46, .49
def wall_pose(sk, h, f, b):
    """h = {side: (x, y, gap, turn outwards)}, f = {side: (x, y, gap, knee)}, b = dict(pel, pr, sp, head, clav)"""
    p = trunk(sk, b['pel'], b['pr'], b['sp'], b['head'], b['clav'])
    for s in 'lr':
        o = 1 if s == 'l' else -1; x, y, gap, t = h[s]; hi = ease((y - 1.45) / .5); hold(p, s, (x, y, WALL - .005 - gap), on_wall(sk, s, t), (o * lerp(.65, .85, hi), -.75, lerp(-.5, -.25, hi)), scaled(FLAT, 1, 130 * gap), FLAT_T)
        x, y, gap, k = f[s]; hi = ease((y - .1) / .6); brace(p, s, x, y, gap, pitch=lerp(26, 12, hi), toe=lerp(50, 40, hi), yaw=lerp(22, 42, hi), knee=k)
    return p
def climb_pose(sk, u, rest=None):
    """rest = 0..1 through the loop of cling (u stays 0)"""
    V = 1.1; h, f, on = {}, {}, {}
    for s, mh, mf in (('l', .24, .255), ('r', .74, .755)):
        o = 1 if s == 'l' else -1; y, l = stride(u, mh, HAND_W, V); h[s] = (o * (.27 + .02 * l), 1.63 + y, .07 * l, 10 + 4 * l); q = 'r' if s == 'l' else 'l'; y, l = stride(u, mf, FOOT_W, V); f[q] = (-o * (.20 + .06 * ease((y + .3) / .6)), (.40 + y), .06 * l, lerp(58, 78, ease((y + .31) / .62)))
    a = wave(u, 1, .015); c = wave(u, 2, -.10); br = wave(rest) if rest is not None else 0; sw = .5 - .5 * wave(rest, 1, .25) if rest is not None else 0       # a = +1 while the left hand and the right foot are on their way
    return wall_pose(sk, h, f, dict(pel=(.030 * a + .005 * sw, .950 + .010 * c + .004 * br, .034 + .010 * c), pr=(-7 * a, 7, 7 * a), sp=(1.5 * a, -13 - 1.8 * br, -15 * a - .8 * sw), head=(-9 * a + 5 * sw, -22 + 3 * c + 1.5 * br, -4 * a), clav=(6 + 9 * a, 6 - 9 * a, 3 + 3 * a, 3 - 3 * a)))
def side_pose(sk, u, side=1):
    A, B = ('l', 'r') if side > 0 else ('r', 'l'); W = .5 * side; h, f = {}, {}
    for s, m, mf in ((A, .20, .32), (B, .70, .82)):
        o = 1 if s == 'l' else -1; x, l = stride(u, m, .36, W); h[s] = (o * .33 + x, (1.80 if s == 'l' else 1.66) + .05 * l, .06 * l, 14); x, l = stride(u, mf, .40, W); f[s] = (o * .270 + x, (.36 if s == 'l' else .27) + .07 * l, .055 * l, 68)
    a = wave(u, 1, .05); c = wave(u, 2, -.10)
    return wall_pose(sk, h, f, dict(pel=(-.045 * side * wave(u, 1, .12), .965 - .012 * c, .034 + .006 * c), pr=(5 * side * a, 6, -3 * side * a), sp=(3 * side * a, -11, 7 * side * a), head=(20 * side + 7 * side * a, -12, 3 * side * a), clav=(7 + 4 * side * a, 7 - 4 * side * a, 3, 3)))
def cling_pose(sk, u): return climb_pose(sk, 0., u)

# ---------- up, hop: onto the ledge, onto a block. Written in the world, afterwards the way of the root is taken off ----------
def travel(sk, name, dur, K, first, last, wl, wr, wb):
    """K = {what: [(u, value)]} for pel, pr, sp, head, clav, feet (ball: place, turn: pitch, toe, yaw, knee), hands (place, slope, inward, pole); first / last = whole poses at the ends (place in the world), w. (u) = (share of first, share of last) for left arm, right arm, everything else"""
    C = {k: Curve(v) for k, v in K.items()}; N = math.ceil(dur * FPS - .01); A, B = extract(first), extract(last); end = G(PATH[name](1)); out = []
    for b in ('pel', 'ball_l', 'ball_r'): B[b] = B[b] + end
    for f in range(N + 1):
        u = f / N; c = {k: v(u) for k, v in C.items()}; p = trunk(sk, c['pel'], c['pr'], c['sp'], c['head'], c['clav'])
        for s in 'lr':
            pi, toe, yaw, knee = c['turn_' + s]; step(p, s, c['ball_' + s], pi, toe, yaw, knee, 0, c.get('knee_' + s, .3), (c['via_' + s], ease((u - .26) / .10) * ease((.76 - u) / .12)) if 'via_' + s in c else None); sl = c['slope_' + s]; q, th = grip(sl); hold(p, s, c['hand_' + s], on_top(sk, s, sl, c['in_' + s]), c['pole_' + s], q, th)
        e = extract(p); r = {}
        for k in e:
            n = k.split(':')[-1]; w = wb if not (n in ARMS) else wl if n.endswith('_l') else wr; a, b = w(u); v = e[k]
            for o, x in ((A, a), (B, b)):
                if x > 0: v = slerp(v, o[k], x) if ':' in k else unit(lerp(v, o[k], x)) if k[:3] == 'kp_' else lerp(v, o[k], x)
            r[k] = v
        off = G(PATH[name](u))
        for b in ('pel', 'ball_l', 'ball_r'): r[b] = r[b] - off
        out.append(compose(sk, r))
    return out
def ball_at(p, s): b = p.pos('ball_' + s); return G2(b)
def up_poses(sk, dur=.95):
    a, z = hang_pose(sk, 0.), idle_pose(sk, 0.); H = extract(a); T = LEDGE; PEL = G2(a.pos('pelvis')); bl, br = ball_at(a, 'l'), ball_at(a, 'r'); il, ir = (ball_at(z, s) + PATH['up'](1) for s in 'lr'); K = {}
    top = T + sk.P0['ball_l'][2]
    K['pel'] = [(0, PEL), (.10, PEL + (0, .012, -.012)), (.26, (-.004, 1.36, -.050)), (.42, (.020, 1.86, -.006)), (.56, (.000, 2.35, .150)), (.70, (-.050, 2.64, .430)), (.84, (-.010, 2.90, .690)), (1, G2(z.pos('pelvis')) + PATH['up'](1))]
    K['pr'] = [(0, (3.25, 6.5, 1.5)), (.24, (-3, 2, 4)), (.42, (-4, 22, 2)), (.56, (-8, 46, -6)), (.70, (-6, 40, -5)), (.86, (0, 14, 1)), (1, (-4, 1, -2.6))]
    K['sp'] = [(0, (-3.25, -6.4, -2.2)), (.12, (-3, -12, -2)), (.26, (2, 2, -3)), (.42, (3, 26, -2)), (.56, (6, 18, 3)), (.70, (5, 16, 4)), (.86, (1, 7, 2)), (1, (4, 1, 4))]
    K['head'] = [(0, (6.2, -12, -.5)), (.16, (2, -26, 0)), (.42, (0, 4, 0)), (.58, (-2, 24, -2)), (.72, (0, 18, -2)), (1, (1, 0, 1))]
    K['clav'] = [(0, (17.8, 19.8, 6, 6)), (.24, (10, 11, 2, 2)), (.42, (6, 7, -6, -6)), (.56, (7, 7, 4, 4)), (.70, (1, 3, 8, 8)), (1, (-3, -3, -1, -1))]
    K['ball_l'] = [(0, bl), (.18, bl), (.25, (.155, .62, .15)), (.32, (.155, .86, bl[2])), (.38, (.150, .93, bl[2])), (.45, (.152, 1.12, .10)), (.53, (.155, 1.46, .01)), (.61, (.170, 1.95, -.04)), (.69, (.195, 2.31, .20)), (.77, (.150, 2.28, .62)), (.86, il + (0, .004, 0)), (.90, il), (1, il)]
    K['ball_r'] = [(0, br), (.05, br), (.13, (-.170, .47, .14)), (.20, (-.170, .70, br[2])), (.30, (-.170, .78, br[2])), (.38, (-.190, 1.22, .04)), (.46, (-.195, 1.70, .02)), (.52, (-.185, 2.03, .10)), (.565, (-.180, 2.19, .32)), (.60, (-.180, 2.17, .51)), (.635, (-.180, top, .60)), (.79, (-.180, top, .60)), (.88, (-.145, top + .055, .82)), (.97, ir), (1, ir)]
    tl, tr = (22, 48, 20, 52), (22, 48, 20, 46)
    K['turn_l'] = [(0, tl), (.42, (18, 44, 26, 58)), (.52, (-45, -30, 16, 62)), (.62, (-50, -30, 14, 82)), (.71, (-20, -8, 12, 80)), (.80, (6, 8, 9, 26)), (.87, (0, 0, 9, 8)), (1, (0, 0, 9, 8))]
    K['turn_r'] = [(0, tr), (.30, (18, 44, 26, 60)), (.38, (-20, -4, 30, 84)), (.52, (-22, -4, 24, 84)), (.575, (6, 10, 18, 60)), (.635, (0, 0, 16, 40)), (.72, (0, 0, 14, 18)), (.80, (-26, 0, 15, 14)), (.89, (-12, -4, 17, 15)), (.97, (0, 0, 17, 15)), (1, (0, 0, 17, 15))]
    K['via_r'] = [(.26, (-.42, 1.18, .16)), (.36, (-.62, 1.60, .12)), (.44, (-.80, 2.10, .18)), (.52, (-.80, 2.62, .40)), (.60, (-.48, 2.85, .75)), (.76, (-.25, 2.80, .95))]      # the right knee goes out to the side and over the edge
    K['knee_l'] = [(0, .3), (.60, .3), (.72, .6), (.84, .3), (1, .3)]
    for s, o in (('l', 1), ('r', -1)):
        K['hand_' + s] = [(0, (o * .24, T, WALL + .008)), (.30, (o * .24, T, WALL + .008)), (.44, (o * .24, T + .005, WALL + .030)), (1, (o * .24, T + .005, WALL + .030))]; K['slope_' + s] = [(0, SLOPE), (.20, SLOPE), (.42, 0.), (1, 0.)]; K['in_' + s] = [(0, 4.), (.24, 4.), (.46, 34.), (1, 34.)]
        K['pole_' + s] = [(0, (o * .75, -.45, -.35)), (.14, (o * .80, -.40, -.42)), (.34, (o * .85, -.05, -.60)), (.52, (o * .66, .22, -.72)), (1, (o * .70, .0, -.70))]
    arm_w = lambda t0, t1: (lambda u: (float(u == 0), smooth((u - t0) / (t1 - t0)))); return travel(sk, 'up', dur, K, a, z, arm_w(.68, .98), arm_w(.62, .95), arm_w(.82, 1.))
def hop_poses(sk, dur=.70):
    a = z = idle_pose(sk, 0.); T = BOX; P0, P1 = G2(a.pos('pelvis')), G2(z.pos('pelvis')) + PATH['hop'](1); bl, br = ball_at(a, 'l'), ball_at(a, 'r'); il, ir = bl + PATH['hop'](1), br + PATH['hop'](1); K = {}
    K['pel'] = [(0, P0), (.13, (.012, .880, .035)), (.28, (.010, 1.110, .030)), (.36, (.005, 1.300, .030)), (.44, (.000, 1.410, .120)), (.54, (.000, 1.480, .310)), (.68, (.005, 1.560, .610)), (.84, (.012, 1.780, .700)), (1, P1)]
    K['pr'] = [(0, (-4, 1, -2.6)), (.13, (-2, 20, -1)), (.28, (-2, 26, 0)), (.36, (-3, 50, 2)), (.44, (-4, 66, 3)), (.54, (-3, 68, 2)), (.70, (-2, 38, 0)), (.86, (-3, 12, -2)), (1, (-4, 1, -2.6))]
    K['sp'] = [(0, (4, 1, 4)), (.13, (3, 16, 2)), (.28, (3, 6, 1)), (.44, (4, 14, -2)), (.58, (3, 20, -1)), (.72, (2, 18, 1)), (1, (4, 1, 4))]
    K['head'] = [(0, (1, 0, 1)), (.13, (0, 8, 0)), (.30, (0, 14, 0)), (.46, (0, -14, 0)), (.60, (0, -4, 0)), (.72, (0, 12, 0)), (1, (1, 0, 1))]
    K['clav'] = [(0, (-3, -3, -1, -1)), (.12, (0, 0, -6, -6)), (.28, (5, 5, 8, 8)), (.42, (6, 6, 2, 2)), (.56, (0, 0, 4, 4)), (1, (-3, -3, -1, -1))]
    K['ball_l'] = [(0, bl), (.20, bl), (.30, (.125, .36, -.06)), (.40, (.150, .86, -.05)), (.48, (.150, 1.17, .14)), (.56, (.130, 1.13, .56)), (.64, il + (0, .004, 0)), (.68, il), (1, il)]
    K['ball_r'] = [(0, br), (.26, br), (.36, (-.150, .34, -.03)), (.45, (-.175, .86, -.04)), (.53, (-.175, 1.17, .16)), (.62, (-.150, 1.13, .60)), (.70, ir + (0, .004, 0)), (.74, ir), (1, ir)]
    K['turn_l'] = [(0, (0, 0, 9, 8)), (.10, (0, 0, 9, 14)), (.20, (-38, 0, 9, 14)), (.30, (-60, -40, 14, 40)), (.40, (-40, -20, 18, 72)), (.53, (6, 8, 14, 72)), (.60, (4, 4, 10, 40)), (.64, (0, 0, 9, 16)), (1, (0, 0, 9, 8))]
    K['turn_r'] = [(0, (0, 0, 17, 15)), (.12, (0, 0, 17, 18)), (.26, (-42, 0, 17, 18)), (.36, (-62, -40, 20, 44)), (.45, (-40, -20, 22, 72)), (.59, (6, 8, 20, 72)), (.66, (4, 4, 18, 40)), (.70, (0, 0, 17, 20)), (1, (0, 0, 17, 15))]
    for s, o in (('l', 1), ('r', -1)):
        K['knee_' + s] = [(0, .3), (.30, .3), (.46, .7), (.70, .6), (.90, .3), (1, .3)]
        K['hand_' + s] = [(0, (o * .26, 1.02, .10)), (.12, (o * .29, 1.18, .12)), (.21, (o * .27, 1.17, .30)), (.29, (o * .24, T + .005, .41)), (1, (o * .24, T + .005, .41))]; K['slope_' + s] = [(0, 20.), (.20, 14.), (.29, 0.), (1, 0.)]; K['in_' + s] = [(0, 10.), (.29, 24.), (1, 24.)]; K['pole_' + s] = [(0, (o * .5, -.5, -.7)), (.30, (o * .6, -.1, -.8)), (.45, (o * .7, .1, -.7)), (1, (o * .7, 0, -.7))]
    w = lambda t0, t1, t2, t3: (lambda u: (1 - smooth((u - t0) / (t1 - t0)), smooth((u - t2) / (t3 - t2))))
    P = travel(sk, 'hop', dur, K, a, z, w(-1, -.5, .53, .96), w(-1, -.5, .55, .98), w(-.001, .10, .84, 1.)); return swing(sk, P, a, 6)
def swing(sk, P, first, n):
    """arms of the first n pictures: out of the stance they swing back, then forward and up, and picture n holds the stone. Fixed poses in between, so that every joint takes the short way"""
    from air import soften
    for s, o, late in (('l', 1, 0.), ('r', -1, .25)):
        B = [b for b in ARMS if b.endswith('_' + s)]; L = lambda p: {b: p.Dp(b).T @ p.D(b) for b in B}; keys = [(0, L(first))]
        for t, up, fo, ha in ((2.4 + late, (o * .30, .42, -.86), (o * .12, -.30, -.94), (4, 24)), (3.9 + late / 2, (o * .45, .34, -.83), (o * .10, -.60, .80), (-6, 110)), (5., (o * .45, -.16, -.87), (o * .02, -.84, .54), (-34, 110))):
            p = sk.pose(); arm(p, s, up, fo, *ha); fingers(p, s, scaled(FLAT, .5), 2, FLAT_T, .55); keys.append((t, L(p)))
        keys.append((n, L(P[n])))
        for i in range(n):
            k = max(j for j in range(len(keys) - 1) if keys[j][0] <= i); (t0, a), (t1, b) = keys[k:k + 2]
            for j in B: P[i].add(j, slerp(a[j], b[j], (i - t0) / (t1 - t0)))
        soften(sk, P, [b + '_' + s for b in ('upperarm', 'lowerarm', 'hand')], range(1, n), 1)
    return P

LOOPS = dict(hang=(2.0, hang_pose), shimmy=(.9, shimmy_pose), shimmy_r=(.9, lambda k, u: shimmy_pose(k, u, -1)), climb=(1.0, climb_pose), side=(.9, side_pose), side_r=(.9, lambda k, u: side_pose(k, u, -1)), cling=(2.0, cling_pose)); ONCE = dict(up=(.95, up_poses), hop=(.70, hop_poses))
def wall_clips(sk, only=None):
    out = {}
    for n, (d, fn) in LOOPS.items():
        if only and n not in only: continue
        N = int(round(d * FPS)); P = [fn(sk, f / N) for f in range(N)]; out[n] = (d, P + [P[0].copy()])
    for n, (d, fn) in ONCE.items():
        if not only or n in only: out[n] = (d, fn(sk, d))
    return out
