# posekit: small pose toolbox shared by hero/poses/poses.py (person) and hero/dog/clips.py (dog). numpy + bpy only.
# A pose is described by world-space rotation deltas against the rest pose: D[bone] turns the rest orientation of the bone into the posed one.
# Axes for both rigs (Blender space): x = left side of the figure, -y = forward, z = up. Angles in degrees:
#   pitch > 0 = bend forward / nose down, yaw > 0 = turn to the own left, roll > 0 = lean to the own left.
import math, numpy as np, bpy
from mathutils import Matrix, Quaternion

I3 = np.eye(3); X, Y, Z = I3; FWD = -Y
def unit(v): v = np.asarray(v, float); n = np.linalg.norm(v); return v / n if n > 1e-12 else v
def rot(axis, deg):
    a = unit(axis); t = math.radians(deg); c, s = math.cos(t), math.sin(t); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return I3 * c + s * K + (1 - c) * np.outer(a, a)
def ypr(yaw=0., pitch=0., roll=0.): return rot(Z, yaw) @ rot(X, pitch) @ rot(Y, roll)
def frame(d, n):
    """right-handed frame with first axis d and second axis n (made perpendicular to d)"""
    d = unit(d); n = np.asarray(n, float); n = unit(n - d * (n @ d)); return np.stack([d, n, np.cross(d, n)], 1)
def align(d0, n0, d1, n1): return frame(d1, n1) @ frame(d0, n0).T
def to_q(R): return Matrix(R.tolist()).to_quaternion()
def slerp(A, B, t): return np.array(to_q(A).slerp(to_q(B), t).to_matrix())
def angle(R): return math.degrees(math.acos(max(-1., min(1., (np.trace(R) - 1) / 2))))
def twist(R, axis):
    """angle (degrees) of the part of R that turns about axis"""
    q = to_q(R); a = unit(axis); p = a[0] * q.x + a[1] * q.y + a[2] * q.z; return (math.degrees(2 * math.atan2(p, q.w)) + 180) % 360 - 180
def lerp(a, b, t): return a + (b - a) * t
def ease(t): t = min(1., max(0., t)); return t * t * (3 - 2 * t)
def smooth(t): t = min(1., max(0., t)); return t * t * t * (t * (t * 6 - 15) + 10)
def wave(u, k=1, ph=0.): return math.sin(2 * math.pi * (k * u + ph))      # u = 0..1 over the loop, k whole turns

class Curve:
    """smooth curve through (time, value) keys; monotone cubic (no overshoot), value may be a tuple. loop=True wraps with the given period."""
    def __init__(s, keys, period=None):
        k = sorted(((float(t), np.atleast_1d(np.asarray(v, float))) for t, v in keys), key=lambda a: a[0]); s.per = period
        if period: k = [(t - period, v) for t, v in k[-3:]] + k + [(t + period, v) for t, v in k[:3]]
        s.t = np.array([a for a, _ in k]); s.v = np.stack([b for _, b in k]); h = np.diff(s.t)[:, None]; d = np.diff(s.v, axis=0) / h; m = np.zeros_like(s.v)
        for i in range(1, len(k) - 1):
            a, b = d[i - 1], d[i]; w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; ok = a * b > 0
            with np.errstate(divide='ignore', invalid='ignore'): m[i] = np.where(ok, (w1 + w2) / (w1 / np.where(ok, a, 1) + w2 / np.where(ok, b, 1)), 0)
        s.m = m
    def __call__(s, t):
        if s.per: t = (t - s.t[3]) % s.per + s.t[3] if len(s.t) > 6 else t % s.per
        if t <= s.t[0]: r = s.v[0]
        elif t >= s.t[-1]: r = s.v[-1]
        else:
            i = int(np.searchsorted(s.t, t, side='right') - 1); h = s.t[i + 1] - s.t[i]; u = (t - s.t[i]) / h; u2, u3 = u * u, u * u * u
            r = (2 * u3 - 3 * u2 + 1) * s.v[i] + (u3 - 2 * u2 + u) * h * s.m[i] + (3 * u2 - 2 * u3) * s.v[i + 1] + (u3 - u2) * h * s.m[i + 1]
        return float(r[0]) if len(r) == 1 else r

class Skel:
    def __init__(s, rig):
        s.rig = rig; s.names = [b.name for b in rig.data.bones]; s.par = {b.name: b.parent.name if b.parent else None for b in rig.data.bones}     # parents come first
        s.P0 = {b.name: np.array(b.head_local, float) for b in rig.data.bones}; s.T0 = {b.name: np.array(b.tail_local, float) for b in rig.data.bones}; s.R0 = {b.name: np.array(b.matrix_local.to_3x3(), float) for b in rig.data.bones}
    def pose(s): return Pose(s)
    def len(s, a, b): return float(np.linalg.norm(s.P0[a] - s.P0[b]))

class Pose:
    def __init__(p, sk): p.s = sk; p.d = {}; p.t = {}
    def copy(p): q = Pose(p.s); q.d = dict(p.d); q.t = dict(p.t); return q
    def D(p, n):
        while n is not None:
            if n in p.d: return p.d[n]
            n = p.s.par[n]
        return I3
    def Dp(p, n): return p.D(p.s.par[n]) if p.s.par[n] else I3
    def pos(p, n):
        a = p.s.par[n]; r = p.s.P0[n].copy() if a is None else p.pos(a) + p.D(a) @ (p.s.P0[n] - p.s.P0[a]); return r + p.t[n] if n in p.t else r
    def at(p, n, x0): return p.pos(n) + p.D(n) @ (np.asarray(x0, float) - p.s.P0[n])
    def set(p, n, R): p.d[n] = R; return p
    def add(p, n, R): p.d[n] = p.Dp(n) @ R; return p             # turn relative to the parent, axes of the rest pose
    def move(p, n, v): p.t[n] = p.t.get(n, 0) + np.asarray(v, float); return p     # shift in world axes
    def dir(p, a, b): return unit(p.pos(b) - p.pos(a))
    def aim(p, n, to0, d, side0=X, side=X):
        """turn bone n so that its rest direction head->to0 points along d and side0 along side"""
        p.d[n] = align(np.asarray(to0) - p.s.P0[n], side0, d, side); return p
    def ik(p, a, b, end0, target, pole, n0=None):
        """two bone chain a-b whose end is the rest point end0 (moves with b): reaches target, middle joint bends towards the direction pole. returns (middle joint, reached?)"""
        s = p.s; A = p.pos(a); end0 = np.asarray(end0, float); L1 = np.linalg.norm(s.P0[b] - s.P0[a]); L2 = np.linalg.norm(end0 - s.P0[b]); v = np.asarray(target, float) - A; d = np.linalg.norm(v); far = d > (L1 + L2) * .9995; w = v / d; d = min(max(d, abs(L1 - L2) * 1.001), (L1 + L2) * .9995)
        x = (L1 * L1 - L2 * L2 + d * d) / (2 * d); h = math.sqrt(max(L1 * L1 - x * x, 1e-12)); pl = np.asarray(pole, float); pl = unit(pl - w * (pl @ w)); M = A + w * x + pl * h; T = A + w * d
        u0, f0 = unit(s.P0[b] - s.P0[a]), unit(end0 - s.P0[b]); n0 = unit(np.cross(u0, f0)) if n0 is None else unit(n0); u, f = unit(M - A), unit(T - M); n = unit(np.cross(u, f)); p.d[a] = align(u0, n0, u, n); p.d[b] = align(f0, n0, f, n); return M, not far

def bend(p, chain, R, share=None):
    """spread a relative turn over a chain of bones (spine, neck, tail)"""
    share = share or [1 / len(chain)] * len(chain); q = to_q(R)
    for n, w in zip(chain, share): p.add(n, np.array(Quaternion().slerp(q, w).to_matrix()))

def segdist(a0, a1, b0, b1):
    """shortest distance between two segments and the points on them"""
    a0, a1, b0, b1 = (np.asarray(v, float) for v in (a0, a1, b0, b1)); u, v, w = a1 - a0, b1 - b0, a0 - b0; a, b, c, d, e = u @ u, u @ v, v @ v, u @ w, v @ w; D = a * c - b * b
    s = 0. if D < 1e-12 else min(1., max(0., (b * e - c * d) / D)); t = (b * s + e) / c if c > 1e-12 else 0.
    if t < 0: t = 0.; s = min(1., max(0., -d / a))
    elif t > 1: t = 1.; s = min(1., max(0., (b - d) / a))
    P, Q = a0 + u * s, b0 + v * t; return float(np.linalg.norm(P - Q)), P, Q

def write(sk, name, poses, fps=30):
    """one pose per frame -> action `name` on the rig (an old action of that name is replaced)"""
    rig = sk.rig; sc = bpy.context.scene; sc.render.fps = fps; old = bpy.data.actions.get(name)
    if old: bpy.data.actions.remove(old)
    if rig.animation_data is None: rig.animation_data_create()
    a = bpy.data.actions.new(name); a.use_fake_user = True; rig.animation_data.action = a; last = {}; pb = rig.pose.bones; moved = {n for p in poses for n in p.t}
    for b in pb: b.rotation_mode = 'QUATERNION'
    for f, p in enumerate(poses):
        W = {}
        for n in sk.names:
            par = sk.par[n]; Dp = W[par] if par else I3; D = p.d.get(n, Dp); W[n] = D; base = Dp @ sk.R0[n]; q = to_q(base.T @ D @ sk.R0[n])
            if n in last and last[n].dot(q) < 0: q.negate()
            last[n] = q; pb[n].rotation_quaternion = q; pb[n].keyframe_insert('rotation_quaternion', frame=f, group=n)
            if n in moved: pb[n].location = (base.T @ np.asarray(p.t.get(n, np.zeros(3)), float)).tolist(); pb[n].keyframe_insert('location', frame=f, group=n)
    rig.animation_data.action = None
    for b in pb: b.rotation_quaternion = (1, 0, 0, 0); b.location = (0, 0, 0)
    return a

def read(sk, name, frame):
    """pose of an existing action at a frame (for editing or measuring)"""
    rig = sk.rig; a = bpy.data.actions[name]
    if rig.animation_data is None: rig.animation_data_create()
    rig.animation_data.action = a
    if a.slots: rig.animation_data.action_slot = a.slots[0]
    f = int(math.floor(frame)); bpy.context.scene.frame_set(f, subframe=frame - f); bpy.context.view_layer.update(); p = Pose(sk)
    for n in sk.names:
        m = rig.pose.bones[n].matrix; p.d[n] = np.array(m.to_3x3().normalized(), float) @ sk.R0[n].T
        off = np.array(m.to_translation(), float) - (p.s.P0[n] if sk.par[n] is None else p.pos(sk.par[n]) + p.d[sk.par[n]] @ (sk.P0[n] - sk.P0[sk.par[n]]))
        if np.linalg.norm(off) > 1e-6: p.t[n] = off
    rig.animation_data.action = None; return p
