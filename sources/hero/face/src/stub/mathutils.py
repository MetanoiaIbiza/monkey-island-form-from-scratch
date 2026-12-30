# stand-in for Blender's mathutils: just the few functions the pose tools use, so that the clips can be made with plain python + numpy
import math, numpy as np
class Quaternion:
    def __init__(s, q=(1., 0., 0., 0.)): s.w, s.x, s.y, s.z = (float(v) for v in q)
    def t(s): return (s.w, s.x, s.y, s.z)
    def __iter__(s): return iter(s.t())
    def dot(s, o): return sum(a * b for a, b in zip(s.t(), o.t()))
    def negate(s): s.w, s.x, s.y, s.z = -s.w, -s.x, -s.y, -s.z
    def normalized(s): n = math.sqrt(s.dot(s)) or 1.; return Quaternion([v / n for v in s.t()])
    def to_matrix(s): w, x, y, z = s.normalized().t(); return [[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]]
    def slerp(s, o, t):
        a, b = np.array(s.normalized().t()), np.array(o.normalized().t()); d = float(a @ b)
        if d < 0: b, d = -b, -d
        if d > .99999: r = a + (b - a) * t
        else: th = math.acos(min(1., d)); r = (a * math.sin((1 - t) * th) + b * math.sin(t * th)) / math.sin(th)
        return Quaternion(r / np.linalg.norm(r))
class Matrix:
    def __init__(s, m): s.m = np.array(m, float)
    def to_quaternion(s):
        m = s.m; tr = m[0, 0] + m[1, 1] + m[2, 2]
        if tr > 0: k = math.sqrt(tr + 1) * 2; q = (k / 4, (m[2, 1] - m[1, 2]) / k, (m[0, 2] - m[2, 0]) / k, (m[1, 0] - m[0, 1]) / k)
        elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]: k = math.sqrt(1 + m[0, 0] - m[1, 1] - m[2, 2]) * 2; q = ((m[2, 1] - m[1, 2]) / k, k / 4, (m[0, 1] + m[1, 0]) / k, (m[0, 2] + m[2, 0]) / k)
        elif m[1, 1] > m[2, 2]: k = math.sqrt(1 + m[1, 1] - m[0, 0] - m[2, 2]) * 2; q = ((m[0, 2] - m[2, 0]) / k, (m[0, 1] + m[1, 0]) / k, k / 4, (m[1, 2] + m[2, 1]) / k)
        else: k = math.sqrt(1 + m[2, 2] - m[0, 0] - m[1, 1]) * 2; q = ((m[1, 0] - m[0, 1]) / k, (m[0, 2] + m[2, 0]) / k, (m[1, 2] + m[2, 1]) / k, k / 4)
        return Quaternion(q).normalized()
