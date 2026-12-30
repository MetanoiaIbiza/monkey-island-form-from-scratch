# still.py: the new `idle` and three short rests for the player who only stands there: rest_sea, rest_roll, rest_hips (once, begin and end in the first picture of idle). Same tools as clips.py, which calls still().
from clips import *; import clips as C
BR = 1.75; T_IDLE = 9.
def side(s):
    """relaxed standing; s = 1 weight on the left leg ... -1 on the right one. The hip of the standing leg is high, the shoulder above it low, the other knee soft"""
    w = (1 + s) / 2; m = lambda a, b: b + (a - b) * w; v = lambda a, b: m(V(*a), V(*b)); low = -.0150 - .002 * (1 - abs(s))
    return dict(px=m(.042, -.063), py=m(.000, .004), pz=low, pr=v((-5.0, 1.0, -6.4), (4.6, 1.0, 6.4)), sp=v((5.5, 1.2, 11.2), (-4.6, 1.2, -11.2)), hd=v((.5, 2.0, 1.6), (.5, 2.0, -1.6)), cl=v((-3.4, -1.6, -.8, .2), (-1.6, -3.4, .2, -.8)),
        l=arm0(abd=m(7.0, 8.0), fwd=m(11.5, 7.0), el=m(24, 30), turn=m(17, 21), wb=-3, fol=.45), r=arm0(abd=m(8.0, 7.0), fwd=m(6.5, 11.0), el=m(31, 25), turn=m(21, 17), wb=-3, fol=.45))
def breath(c, t, T, k=BR): breathe(c, t, T, k)
def idle(sk, dur=T_IDLE):
    """left leg, after half the time slowly over to the right one and back; two slow breaths; one look to the left, one to the right"""
    S = Curve([(0., 1.), (2.9, 1.), (4.6, -1.), (7.2, -1.), (8.75, 1.)], dur); LK = Curve([(0., 0.), (.95, 0.), (1.75, 15.), (2.75, 14.), (3.6, 0.), (5.2, 0.), (6.0, -16.), (6.95, -15.), (7.9, 0.)], dur); L2 = Curve([(0., 0.), (1.1, 0.), (2.0, 2.4), (2.8, 2.2), (3.8, 0.), (5.35, 0.), (6.2, -2.6), (7.0, -2.4), (8.1, 0.)], dur)
    def pose_at(c, t):
        s = S(t); c.update(side(s)); q = side(S(t - .10)); q2 = side(S(t - .17)); c['sp'], c['cl'] = side(S(t - .06))['sp'], q['cl']      # the hip goes first, chest and arms follow
        for a in 'lr': c[a] = dict(q[a], hw={'relax': 1.}); c[a]['fwd'] = q2[a]['fwd'] + (S(t - .30) - S(t - .05)) * 2.2; c[a]['el'] = q2[a]['el']
        c['hd'][0] += LK(t); c['hd'][1] += 1.1 * math.sin(2 * math.pi * t / dur) - .9 * abs(LK(t)) / 15; c['sp'][0] += L2(t); breath(c, t, dur / 2)
        for a, ph in (('l', .1), ('r', .6)): c[a]['hw'] = {'relax': 1 - .22 * (.5 - .5 * math.cos(2 * math.pi * (t / dur + ph))), 'soft': .22 * (.5 - .5 * math.cos(2 * math.pi * (t / dur + ph)))}
    T = Track(side(1), [], dur, True); idle.at = pose_at; return C.shot(sk, T, dur, pose_at)
def first():
    c = side(1); idle_c = {k: (dict(x) if isinstance(x, dict) else x) for k, x in c.items()}; idle.at(idle_c, 0.); breath(idle_c, 0., 3., -BR); return idle_c      # first picture of idle without the breath, which every clip adds itself
def rest(sk, K, dur, over=None, breaths=1):
    b = first(); hw = {a: b[a].pop('hw') for a in 'lr'}
    def o(c, t):
        for a in 'lr':
            if c[a]['hw'] == {'relax': 1.}: c[a]['hw'] = hw[a]
        breath(c, t, dur / breaths); over and over(c, t)
    return C.shot(sk, Track(b, sorted(K, key=lambda k: k[0]), dur), dur, o)
FD, PN = (.94, -.33, -.05), (-.02, .12, -1.); SHADE = V(-.030, -.205, 1.698)      # middle of the index finger: just above the brows and the glasses, under the peak of cap and hat (rest pose, Blender axes)
def sea(sk, dur=3.6):
    """the right hand shades the eyes; looks far out, a little to the left"""
    b = first(); r = b['r']
    def goal(c):
        def fn(p):
            H = p.D('head'); fd = unit(V(*FD)); pn = V(*PN); pn = unit(pn - fd * (pn @ fd)); Rh = hand_R(sk, 'r', H @ fd, H @ pn); tip = (sk.P0['index_02_r'] + sk.P0['index_03_r']) / 2; at = p.pos('head') + H @ (SHADE - sk.P0['head']); return at - Rh @ (tip - sk.P0['hand_r']), Rh, V(-.8, -.35, -.75)
        return fn
    up = dict(abd=34, fwd=42, el=112, turn=10, px=.2, py=.3, pz=-1, hand='shade', fol=.8, hang=0, wb=0)
    K = [(.12, {**R(abd=r['abd'] - .5, fwd=r['fwd'] - 3, el=r['el'] + 4), 'sp': b['sp'] + V(-1, .6, 0)}), (.44, R(abd=22, fwd=24, el=92, turn=16)), (.80, {**R(**up), 'cl': b['cl'] + V(0, 8.0, 0, 5.0), 'sp': b['sp'] + V(3.5, -1.8, -1.2), 'hd': V(5.0, -1.0, .2)}), (1.35, {'hd': V(10.5, -2.4, -.6), 'sp': b['sp'] + V(5.0, -2.2, -1.4)}), (2.35, {**R(**up), 'cl': b['cl'] + V(0, 7.0, 0, 4.6), 'sp': b['sp'] + V(4.6, -1.6, -1.0), 'hd': V(8.5, -1.6, -.2)}), (2.95, R(abd=20, fwd=18, el=72, turn=18)), (3.30, {**R(abd=r['abd'] + 1.2, fwd=r['fwd'] + 3, el=r['el'] + 6, turn=r['turn'], px=1, py=.42, pz=0, hand='relax', fol=.45, hang=.27, wb=-6), 'hd': b['hd'] + V(.6, 1.6, 0)})]
    def over(c, t): k = smooth((t - .30) / .56) * (1 - smooth((t - 2.34) / .62)); c['r']['ik'] = (goal(c), k)
    return rest(sk, K, dur, over)
def roll(sk, dur=2.8):
    """shoulders up, back and down, the left one a little later; the neck stretches to the right side; breathes out"""
    b = first(); c0 = b['cl']; l, r = b['l'], b['r']
    K = [(.42, {'cl': c0 + V(11.5, 15.0, 4.0, 4.0), 'sp': b['sp'] + V(0, 1.6, 0)}), (.52, {'cl': c0 + V(15.0, 13.5, 1.0, -3.0)}), (.82, {'cl': c0 + V(8.0, 4.0, -12.0, -14.0), 'sp': b['sp'] + V(-.5, -5.0, -.6), 'hd': b['hd'] + V(0, -3.5, 1.5)}), (1.12, {'cl': c0 + V(-2.5, -3.5, -11.0, -10.0), 'sp': b['sp'] + V(-.4, -4.2, -1.0)}), (1.55, {'cl': c0 + V(-3.5, -4.0, -3.0, -3.0), 'hd': b['hd'] + V(-3.0, 1.5, -17.0), 'sp': b['sp'] + V(0, -1.0, -1.6)}), (1.95, {'cl': c0 + V(-3.0, -3.4, 0, 0), 'hd': b['hd'] + V(-3.5, 2.6, -18.0), 'sp': b['sp'] + V(0, 1.8, -1.0)}), (2.45, {'hd': b['hd'] + V(0, 1.2, 1.0)}),
        (.82, {**L(abd=l['abd'] + 3.2, fwd=l['fwd'] - 7, el=l['el'] + 5), **R(abd=r['abd'] + 3.2, fwd=r['fwd'] - 7, el=r['el'] + 5)}), (1.5, {**L(abd=l['abd'] + .6, fwd=l['fwd'] + 1, el=l['el'] - 2), **R(abd=r['abd'] + .6, fwd=r['fwd'] + 1, el=r['el'] - 2)})]
    return rest(sk, K, dur)
FI = -.08; HIP = dict(l=V(.195, -.030, 1.045), r=V(-.195, -.030, 1.045))      # middle of the palm on the hip (rest pose); the way out of the cloth is searched
def hips(sk, dur=4.5):
    """both hands to the hips, more weight on the left leg, looks left and right"""
    b = first(); l, r = b['l'], b['r']; OUT = dict(l=0., r=0.)
    def goal(s, more):
        o = 1 if s == 'l' else -1
        def fn(p):
            H = p.D('pelvis'); fd = unit(V(o * FI, -.82, -.50)); pn = V(-o * 1., -.06, .02); pn = unit(pn - fd * (pn @ fd)); Rh = hand_R(sk, s, H @ fd, H @ pn); mid = sk.P0['middle_01_' + s]; at = p.pos('pelvis') + H @ (HIP[s] + V(o * more, 0, 0) - sk.P0['pelvis']); return at - Rh @ (mid - sk.P0['hand_' + s]), Rh, V(o * 1., .75, -.15)
        return fn
    when = dict(r=(.22, .62, 3.36), l=(.36, .62, 3.50)); share = lambda s, t: smooth((t - when[s][0]) / when[s][1]) * (1 - smooth((t - when[s][2]) / .62))
    def up(s, q): return dict(abd=34, fwd=-10, el=82, turn=30, px=1., py=.1, pz=.1, hand='hip', fol=.7, hang=.05, wb=0)
    tw = lambda f, s, q: f(**up(s, q)); K = [(.14, {'sp': b['sp'] + V(0, .8, 0)}), (.80, {**tw(R, 'r', r), 'px': b['px'] + .010, 'pr': b['pr'] + V(1.5, 0, -1.4), 'sp': b['sp'] + V(-1.5, -1.6, 2.2), 'cl': b['cl'] + V(1.5, 1.5, -2, -2), 'hd': b['hd'] + V(0, 1.0, 0)}), (.94, tw(L, 'l', l)), (1.55, {'hd': V(21, -.6, 1.2), 'sp': b['sp'] + V(2.0, -2.0, 2.0)}), (2.05, {'hd': V(20, -.2, 1.0)}), (2.75, {'hd': V(-19, .2, -.6), 'sp': b['sp'] + V(-4.0, -1.8, 2.0)}), (3.20, {'hd': V(-18, .4, -.4)}), (3.36, {**R(**{**up('r', r)}), 'px': b['px'] + .009, 'pr': b['pr'] + V(1.2, 0, -1.2), 'cl': b['cl'] + V(1.2, 1.2, -1.6, -1.6)}), (3.50, L(**up('l', l))), (3.76, R(abd=25, fwd=-9, el=44, turn=12, px=1, py=.2, pz=0, hand='soft', fol=.55, hang=.15)), (3.90, L(abd=25, fwd=-9, el=42, turn=12, px=1, py=.2, pz=0, hand='soft', fol=.55, hang=.15)), (4.12, {**R(abd=r['abd'] + 2, fwd=r['fwd'] + 2, el=r['el'] + 5, turn=r['turn'], px=1, py=.42, pz=0, hand='relax', fol=.45, hang=.28, wb=-4), 'hd': b['hd'] + V(-.5, 1.6, 0)}), (4.22, L(abd=l['abd'] + 2, fwd=l['fwd'] + 1, el=l['el'] + 4, turn=l['turn'], px=1, py=.42, pz=0, hand='relax', fol=.45, hang=.28, wb=-4))]
    def over(c, t):
        for s in 'lr': c[s]['ik'] = (goal(s, OUT[s]), share(s, t))
    if C.CL:      # how far the palm must stay outside so that it lies on the cloth of both outfits
        T = Track({**b}, sorted(K, key=lambda k: k[0]), dur)
        for s in 'lr':
            for t in (1.2, 2.2, 3.1):
                def make(o, t=t):
                    c = T.at(t); breath(c, t, dur); 
                    for a in 'lr': c[a]['ik'] = (goal(a, o if a == s else OUT[a]), 1.)
                    return build(sk, c)
                OUT[s] = max(OUT[s], C.CL[0].extra(make, s, top=.09, soft=.004))
        print('hands on the hips, moved outwards', OUT, flush=True)
    return rest(sk, K, dur, over)
STILL = dict(idle=(idle, True, T_IDLE), rest_sea=(sea, False, 3.6), rest_roll=(roll, False, 2.8), rest_hips=(hips, False, 4.5))
def still(sk, only=None):
    """all start from idle: its hands have their own way out of the cloth"""
    old = dict(C.E0); C.E0.clear(); I = idle(sk); o = {n: (d, lp, FPS, I if n == 'idle' else f(sk)) for n, (f, lp, d) in STILL.items() if not only or n in only}; C.E0.clear(); C.E0.update(old); return o
