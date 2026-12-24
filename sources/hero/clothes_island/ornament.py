# vector ornaments for the shirt print (own design), drawn with skia in metres, y up
import sys, os; sys.path.append('/tmp/vedra/hero/pylib')
import numpy as np, math, skia
C = dict(gold='#C39F45', light='#EBD893', shade='#87672A', deep='#54401A', out='#262116', teal='#92C6BF', teald='#4C8C90', tealp='#C9E5DE', navy='#1A2138', black='#15181F', blue='#8D9BCB', blued='#56659F', cream='#F1E8D0', rust='#9A4F36', white='#FBF7EA', slate='#6E9AA0')
def col(c, a=1.): c = C.get(c, c).lstrip('#'); return skia.Color(int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), int(255 * a))
class A:
    """drawing helper around a skia canvas"""
    def __init__(s, cv): s.cv = cv
    def fill(s, p, c, a=1.): s.cv.drawPath(p, skia.Paint(Color=col(c, a), AntiAlias=True))
    def line(s, p, c, w, a=1., cap=True): s.cv.drawPath(p, skia.Paint(Color=col(c, a), AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=w, StrokeCap=skia.Paint.kRound_Cap if cap else skia.Paint.kButt_Cap, StrokeJoin=skia.Paint.kRound_Join))
    def rect(s, x0, y0, x1, y1, c): s.fill(rect(x0, y0, x1, y1), c)
    def dot(s, x, y, r, c, a=1.): s.cv.drawCircle(x, y, r, skia.Paint(Color=col(c, a), AntiAlias=True))
    def emboss(s, p, c='gold', hi='light', lo='shade', o='out', w=.0011, d=.0007):
        """ornament with outline, highlight at the upper left and shade at the lower right"""
        s.line(p, o, w * 2); s.fill(p, c); s.cv.save(); s.cv.clipPath(p, True)
        q = skia.Path(p); q.offset(-d, d); s.line(q, lo, d * 1.7); q = skia.Path(p); q.offset(d, -d); s.line(q, hi, d * 1.7); s.cv.restore()
    def push(s, x=0, y=0, rot=0, sx=1, sy=None): s.cv.save(); s.cv.translate(x, y); s.cv.rotate(rot); s.cv.scale(sx, sx if sy is None else sy)
    def pop(s): s.cv.restore()
def rect(x0, y0, x1, y1): return skia.Path().addRect(skia.Rect.MakeLTRB(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))
def polyg(pts, close=True):
    p = skia.Path(); p.moveTo(*map(float, pts[0])); [p.lineTo(*map(float, q)) for q in pts[1:]]; close and p.close(); return p
def smooth(pts, close=True):
    """closed or open Catmull-Rom path"""
    P = np.asarray(pts, float); n = len(P); p = skia.Path(); p.moveTo(*P[0].tolist())
    for i in range(n if close else n - 1):
        a, b, c, d = (P[(i - 1) % n], P[i], P[(i + 1) % n], P[(i + 2) % n]) if close else (P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, n - 1)]); u, v = b + (c - a) / 6, c - (d - b) / 6; p.cubicTo(*u.tolist(), *v.tolist(), *c.tolist())
    close and p.close(); return p
def ribbon(P, W):
    """tapered stroke along points P with half widths W"""
    P = np.asarray(P, float); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12; N = np.stack([-T[:, 1], T[:, 0]], 1); W = np.asarray(W)[:, None]; return smooth(np.concatenate([P + N * W, (P - N * W)[::-1]]))
def leaf(b, ang, L, w, curl=0., lobes=3):
    """acanthus leaf: lobed outline around a curved mid rib. returns outline, rib"""
    t = np.linspace(0, 1, 30); a = np.radians(ang) + np.radians(curl) * t; d = np.stack([np.cos(a), np.sin(a)], 1); R = np.asarray(b, float) + np.concatenate([[[0, 0]], np.cumsum((d[1:] + d[:-1]) / 2, 0)]) * L / 29
    def rib(u): return np.array([np.interp(u, t, R[:, 0]), np.interp(u, t, R[:, 1])])
    def nor(u): k = np.interp(u, t, a); return np.array([-math.sin(k), math.cos(k)]), np.array([math.cos(k), math.sin(k)])
    env = lambda u: w * math.sin(math.pi * min(1, u) ** .72) ** .8 * (1 - .15 * u) + w * .10; side = []
    for sg in (1, -1):
        S = [];
        for i in range(lobes):
            u0, u1 = i / lobes * .86, (i + 1) / lobes * .86; n, f = nor(u0 + .02); S.append(rib(u0) + n * sg * env(u0) * (.55 if i else .45)); um = (u0 + u1) / 2; n, f = nor(um); S.append(rib(um) + n * sg * env(um) * 1.0); n, f = nor(u1); S.append(rib(u1) + n * sg * env(u1) * 1.12 + f * L * .055)
        side.append(S)
    return smooth(side[0] + [rib(1.)] + side[1][::-1]), smooth(R[2:-4:4], False)
def spiral(cx, cy, R, a0, turns, sgn=1, end=.16, n=70):
    t = np.linspace(0, 1, n); th = np.radians(a0) + sgn * 2 * np.pi * turns * t; r = R * (1 - (1 - end) * t ** .82); return np.stack([cx + r * np.cos(th), cy + r * np.sin(th)], 1), th, r
def acanth(g, b, ang, L, w, curl, c='gold', hi='light', lo='shade', o='out', lobes=4):
    """one acanthus leaf with ribs"""
    p, rb = leaf(b, ang, L, w, curl, lobes); g.emboss(p, c, hi, lo, o, w=L * .018, d=L * .016); g.line(rb, lo, L * .030); g.line(rb, hi, L * .010); g.cv.save(); g.cv.clipPath(p, True); t = np.linspace(.12, .78, lobes + 1)
    for u in t:
        a = math.radians(ang + curl * u * .5); x, y = b[0] + math.cos(a) * L * u * .97, b[1] + math.sin(a) * L * u * .97; a2 = math.radians(ang + curl * u)
        for sg in (1, -1): q = a2 + sg * .75; g.line(polyg([(x, y), (x + math.cos(q) * w * 1.1, y + math.sin(q) * w * 1.1)], False), lo, L * .016)
    g.cv.restore()
def scroll(g, cx, cy, R, a0=0, turns=1.45, sgn=1, w=None, leaves=6, eye='rust', c='gold', lead=None, hi='light', lo='shade', o='out'):
    """volute with overlapping acanthus leaves on its outside and a flower in the eye. lead: start point of the stem"""
    w = R * .115 if w is None else w; P, th, r = spiral(cx, cy, R, a0, turns, sgn, .20)
    if lead is not None: s = np.asarray(lead, float); k = np.linspace(0, 1, 14)[:, None]; T = P[1] - P[0]; T /= np.linalg.norm(T); D = np.linalg.norm(P[0] - s); L = (1 - k) ** 2 * s + 2 * (1 - k) * k * (P[0] - T * D * .55) + k * k * P[0]; P = np.concatenate([L[:-1], P])
    W = np.interp(np.linspace(0, 1, len(P)), [0, .12, .5, 1], [w * .5, w * 1.05, w * .85, w * .42]); k0 = len(P) - 70; tan = lambda q: math.degrees(math.atan2(*(P[min(q + 1, len(P) - 1)] - P[max(q - 1, 0)])[::-1]))
    for i in reversed(range(leaves)): q = k0 + int(1 + i * 44 / max(leaves, 1)); L = R * (.82 - .085 * i); acanth(g, P[q], tan(q) - sgn * 58, L, L * .27, sgn * 78, c, hi, lo, o)
    for i in reversed(range(4)): q = k0 + int(10 + i * 13); L = R * (.40 - .055 * i); acanth(g, P[q], tan(q) + sgn * 46, L, L * .27, sgn * 40, c, hi, lo, o, 3)
    if lead is not None: L = R * .62; acanth(g, P[4], tan(4) + sgn * 52, L, L * .25, -sgn * 70, c, hi, lo, o, 3); acanth(g, P[6], tan(6) - sgn * 40, L * .9, L * .24, sgn * 60, c, hi, lo, o, 3)
    g.emboss(ribbon(P[::3], W[::3]), c, hi, lo, o, w=R * .022, d=R * .018); e = P[-1]; rosette(g, e[0], e[1], R * .24, eye, c, 7)
def rosette(g, x, y, r, eye='rust', c='gold', n=6, petal=None):
    for i in range(n): a = 2 * math.pi * i / n; p = skia.Path().addCircle(x + math.cos(a) * r * .62, y + math.sin(a) * r * .62, r * .42); g.line(p, 'out', r * .16)
    for i in range(n): a = 2 * math.pi * i / n; g.dot(x + math.cos(a) * r * .62, y + math.sin(a) * r * .62, r * .42, petal or 'light')
    g.dot(x, y, r * .50, 'out'); g.dot(x, y, r * .40, eye); g.dot(x - r * .12, y + r * .12, r * .12, 'white')
def drop(g, x, y, L, ang=-90, c='light', o='out'):
    g.push(x, y, ang); p = skia.Path(); p.moveTo(0, 0); p.cubicTo(L * .3, L * .08, L * .6, L * .34, L * .85, L * .24); p.cubicTo(L * 1.08, L * .12, L * 1.08, -L * .12, L * .85, -L * .24); p.cubicTo(L * .6, -L * .34, L * .3, -L * .08, 0, 0); g.line(p, o, L * .12); g.fill(p, c); g.pop()
# ---------------------------------------------------------------- bands: drawn along x from 0 to L, y from 0 to h (outside = 0)
def fit(L, p): n = max(1, round(L / p)); return n, L / n
def b_plain(g, L, h, c='gold', **k): g.rect(-h * 2, 0, L + h * 2, h, c)
def b_rope(g, L, h, bg='out', c='gold', c2='light', c3='shade', **k):
    g.rect(-h * 2, 0, L + h * 2, h, bg); n, p = fit(L, h * .78)
    for i in range(-2, n + 2):
        x = i * p; q = skia.Path(); q.moveTo(x, h * .10); q.cubicTo(x + p * .1, h * .55, x + p * .9, h * .45, x + p * 1.45, h * .92); q.cubicTo(x + p * 1.75, h * .55, x + p * .95, h * .42, x + p * .78, h * .08); q.close(); g.fill(q, c); r = skia.Path(); r.moveTo(x + p * .22, h * .24); r.cubicTo(x + p * .4, h * .55, x + p * .9, h * .50, x + p * 1.25, h * .78); g.line(r, c2, h * .13); r = skia.Path(); r.moveTo(x + p * .70, h * .14); r.cubicTo(x + p * .9, h * .42, x + p * 1.4, h * .5, x + p * 1.50, h * .80); g.line(r, c3, h * .10)
def b_meander(g, L, h, bg='navy', c='gold', edge='light', **k):
    g.rect(-h * 2, 0, L + h * 2, h, bg); n, p = fit(L, h * 1.02); w = h * .115; y0, y1 = h * .17, h * .83
    for i in range(-1, n + 1):
        x = i * p; u = p / 6.; v = (y1 - y0) / 5.; K = [(x, y0), (x, y1), (x + 5 * u, y1), (x + 5 * u, y0 + v), (x + 2 * u, y0 + v), (x + 2 * u, y0 + 3 * v), (x + 3.4 * u, y0 + 3 * v)]; pt = polyg(K, False); g.line(pt, c, w, cap=False); g.line(polyg([(x, y0), (x - u, y0)], False), c, w, cap=False); g.line(polyg([(x - u, y0 - w / 2), (x - u, y0 + 1.0 * v)], False), c, w * .0 + 1e-6, cap=False)
        g.line(polyg([(x + 5 * u, y0 + v), (x + 5 * u, y0), (x + 6 * u, y0)], False), c, w, cap=False)
    for y in (h * .03, h * .97): g.line(polyg([(-h, y), (L + h, y)], False), edge, h * .055, cap=False)
def b_wave(g, L, h, bg='teald', c='light', o='out', **k):
    """running dog"""
    g.rect(-h * 2, 0, L + h * 2, h, bg); n, p = fit(L, h * 1.25)
    for i in range(-1, n + 1):
        x = i * p; q = skia.Path(); q.moveTo(x, 0); q.cubicTo(x + p * .15, h * .55, x + p * .30, h * .92, x + p * .62, h * .90); q.cubicTo(x + p * .98, h * .86, x + p * .98, h * .34, x + p * .68, h * .36); q.cubicTo(x + p * .52, h * .38, x + p * .52, h * .60, x + p * .68, h * .62); q.cubicTo(x + p * .50, h * .74, x + p * .34, h * .40, x + p * .52, h * .20); q.cubicTo(x + p * .66, h * .06, x + p * .9, h * .02, x + p, 0); q.close(); g.fill(q, c)
def b_laurel(g, L, h, bg='black', c='gold', c2='light', **k):
    g.rect(-h * 2, 0, L + h * 2, h, bg); n, p = fit(L, h * .62)
    for i in range(-1, n + 1):
        for sg in (1, -1):
            q, rb = leaf((i * p, h * .5), 34 * sg, h * .74, h * .15, -26 * sg, 1); g.fill(q, c); g.line(rb, c2, h * .045)
        g.dot(i * p + p * .75, h * .5, h * .07, 'cream')
def b_eggs(g, L, h, bg='gold', c='cream', o='shade', d='black', **k):
    """egg and dart"""
    g.rect(-h * 2, 0, L + h * 2, h, bg); n, p = fit(L, h * .92)
    for i in range(-1, n + 1):
        x = (i + .5) * p; q = skia.Path().addOval(skia.Rect.MakeLTRB(x - p * .34, -h * .20, x + p * .34, h * .90)); g.fill(q, d); q = skia.Path().addOval(skia.Rect.MakeLTRB(x - p * .24, -h * .10, x + p * .24, h * .76)); g.fill(q, c); g.line(q, o, h * .04); drop(g, x + p * .5, h * .98, h * .72, -90, 'light', 'shade')
    g.rect(-h * 2, 0, L + h * 2, h * .10, 'light')
def b_pearl(g, L, h, bg='blued', c='cream', **k):
    g.rect(-h * 2, 0, L + h * 2, h, bg); n, p = fit(L, h * 1.05)
    for i in range(-1, n + 1): g.dot((i + .5) * p, h * .5, h * .33, c); g.dot((i + .5) * p - h * .08, h * .58, h * .10, 'white')
def b_scallop(g, L, h, bg='black', c='tealp', c2='gold', **k):
    g.rect(-h * 2, 0, L + h * 2, h, bg); n, p = fit(L, h * .95)
    for i in range(-1, n + 1):
        x = (i + .5) * p
        for r, cc in ((.50, c2), (.42, bg), (.34, c), (.22, 'blued'), (.10, 'cream')): g.dot(x, h * .06, p * r * 1.05, cc)
        drop(g, x + p * .5, h * .95, h * .55, -90, 'gold')
BANDS = dict(plain=b_plain, rope=b_rope, meander=b_meander, wave=b_wave, laurel=b_laurel, eggs=b_eggs, pearl=b_pearl, scallop=b_scallop)
def band(g, x0, y0, x1, y1, h, kind, **k):
    """band of height h to the left of the line p0 -> p1"""
    L = math.hypot(x1 - x0, y1 - y0); g.push(x0, y0, math.degrees(math.atan2(y1 - y0, x1 - x0))); g.cv.save(); g.cv.clipRect(skia.Rect.MakeLTRB(0, 0, L, h), True); BANDS[kind](g, L, h, **k); g.cv.restore(); g.pop()
def frame(g, w, h, bands, field):
    """rectangle centred at the origin with mitred border bands (outside to inside) and a field function(g, w, h)"""
    W, H = w / 2, h / 2; g.cv.save(); g.cv.clipRect(skia.Rect.MakeLTRB(-W, -H, W, H), True); t = sum(b[0] for b in bands); g.cv.save(); g.cv.clipRect(skia.Rect.MakeLTRB(-W + t, -H + t, W - t, H - t), True); field(g, w - 2 * t, h - 2 * t); g.cv.restore(); o = 0
    for hb, kind, kw in bands:
        a, b = W - o, H - o; cs = [(-a, -b), (a, -b), (a, b), (-a, b)]; i_ = [(-a + hb, -b + hb), (a - hb, -b + hb), (a - hb, b - hb), (-a + hb, b - hb)]
        for k in range(4): p, q = cs[k], cs[(k + 1) % 4]; g.cv.save(); g.cv.clipPath(polyg([p, q, i_[(k + 1) % 4], i_[k]]), True); band(g, *p, *q, hb * 1.02, kind, **kw); g.cv.restore()
        for k in range(4): g.line(polyg([cs[k], i_[k]], False), 'out', .0008)
        g.line(rect(-a, -b, a, b), 'out', .0012); o += hb
    g.line(rect(-W + o, -H + o, W - o, H - o), 'out', .0014); g.cv.restore()
def ring(g, R, h, kind, n0=None, **k):
    """circular band with inner radius R and height h (outside = y 0): drawn as short straight pieces"""
    N = max(18, int(2 * math.pi * R / (h * .5))); Rm = R + h; L = 2 * math.pi * (R + h / 2); per = {'rope': .78, 'wave': 1.25, 'laurel': .62, 'eggs': .92, 'pearl': 1.05, 'scallop': .95, 'meander': 1.02, 'plain': 1.}[kind] * h; n = max(6, round(L / per)); p = L / n
    for i in range(n):
        a0, a1 = 360 * i / n, 360 * (i + 1) / n; g.cv.save(); c0, c1 = math.radians(a0), math.radians(a1); F = 3; g.cv.clipPath(polyg([(0, 0), (F * math.cos(c0 - .002), F * math.sin(c0 - .002)), (F * math.cos(c1 + .002), F * math.sin(c1 + .002))]), False); g.push(0, 0, (a0 + a1) / 2 + 90); g.cv.translate(-p / 2, -Rm); BANDS[kind](g, p, h, **k); g.pop(); g.cv.restore()
