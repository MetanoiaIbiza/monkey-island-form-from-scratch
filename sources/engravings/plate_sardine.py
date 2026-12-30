# plate_sardine.py: Tomeu breaks his oar on a rock, chasing a very rude sardine
from things import *
def scene():
    cam = Cam((5.6, 1.22, -3.35), (1.06, 1.13, .43), 26.5, shift=(26, 0)); sc = Scene('sardine', cam, sun=(-.62, .62, .48), expo=1.6); boat_styles(sc, d=6.2); people_styles(sc, d=5.6); head_styles(sc, d=4.7); hit = lambda x, y, h=.18: (lambda r: cam.p + r * (h - cam.p[1]) / r[1])(cam.ray(x, y)); sc.st['sail']['amb'] = .56; sc.st['mast']['cast'] = False;      # its shadow on the sail would look like a tail behind the man
    sc.st['trousers'].update(alb=.90, amb=.40); sc.st['shoes'].update(alb=1.05, amb=.46)
    B = Put(sc, rot('x', -4) @ rot('z', -15), (0, .04, 0), .76); boat(B, side=-1, belly=.75, shrouds=())
    # Tomeu: a lunge like a fencer, one foot on the rail, the oar for a lance
    m = tomeu(); F = Put(sc, rot('y', 58), (.30, .28, .12), .98); I = lambda x, y, z: F.inv(B.on((x, y, z)))
    m.move('pelvis', (0, -.12, .16)); m.set('pelvis', rot('x', 34)); [m.set(b, rot('x', 9)) for b in ('spine_01', 'spine_02', 'spine_03')]; fishp = cam.back(394, 426, 4.4); face_to(m, F.inv(fishp), .72)
    print('legs', m.reach('thigh_l', 'calf_l', 'foot_l', I(.97, .86, .42), I(1.7, 1.7, .6)), m.reach('thigh_r', 'calf_r', 'foot_r', I(-.30, .40, -.30), I(-.3, .9, 1.6))); m.set('foot_r', rot('x', 4))
    hold = m.at('spine_03') + [-.09, -.27, .37]; rail = B.on(HULL(.5 + 2.02 / 6.2, 1., 1) + [0, .085, 0]); ax = nrm(F.inv(rail) - hold); w0, d_ = F.on(hold), F.dirn(ax); rock_ = w0 + d_ * ((.50 - w0[1]) / d_[1]); tip = F.inv(rock_); c = m.at('spine_03'); print('grips', grip(m, 'l', hold + ax * .27, ax, c + [.9, -.5, .1]), grip(m, 'r', hold - ax * .13, ax, c + [-.9, -.3, -.2]), 'rock', cam.at(rock_).round(1))
    person(F, m, skip=('coil', 'tomeu_beard', 'tomeu_brows', 'tomeu_hair')); h = Head(F, m); h.beard(flow=(-.05, -1, .15)).moustache().brows(up=.012).eyes(look=F.inv(fishp) - m.at('head'), open_=1.25).mouth(.017, .017).furrows().back()
    Ln = np.linalg.norm(tip - hold); at = lambda b: cam.at(F.on(m.at(b))).round(0).tolist(); print('hands to rock', round(Ln, 2), 'head', at('head'), 'hand', at('hand_l'), 'foot', at('foot_r'))
    # the oar in two pieces
    a, b = hold - ax * .40, hold + ax * (Ln + .5); k = (Ln + .40) / (Ln + .90); oar(F, a, b, cut=(0, k)); splinters(sc, F.on(a + (b - a) * k), F.dirn(ax), 5, .15, 2)
    c0 = cam.back(214, 790, 6.6); d0 = nrm(-cam.R[0] * .62 + cam.R[1] * .74 - cam.R[2] * .15); oar(Put(sc), c0 - d0 * .42, c0 + d0 * .50, blade=.54, up=nrm(cam.R[0] * .8 + cam.R[1] * .6 - cam.R[2] * .5), cut=(.20, 1), wide=.066); splinters(sc, c0 - d0 * .235, -d0, 5, .15, 4)
    # rocks and foam
    sc.style('stone', g='rock', dir=('along', (.35, -1, .2)), alb=.66, amb=.24, d=6, sm=2, c=1.2, ci=1., edge=.9, x=62, hand=2.6); rk = [(d_ * .22 + [0, -.30, 0], (.52, .46, .46), 5), (cam.R[0] * -.52 + [0, -.36, .0], (.34, .34, .30), 9)]; [sc.add(stone(rock_ + np.asarray(p), s, q), 'stone') for p, s, q in rk]
    t = np.linspace(0, 2 * np.pi, 46); foam(sc, np.concatenate([np.stack([rock_[0] + p[0] + np.cos(t) * s[0] * 1.02, np.full(46, .20), rock_[2] + p[2] + np.sin(t) * s[2] * 1.02], 1) for p, s, _ in rk]), .055, seed=2)
    sardine(Put(sc, cam.R.T @ np.diag([1, 1, -1]) @ rot('z', -27) @ np.diag([-1, 1, 1]), fishp, .56), .42)
    w, hz = sea(cam, .18, bot=1600, waves=[(2.6, .13, 74, 0), (1.35, .085, 112, 1), (.8, .045, 60, 2), (.42, .018, 97, 3)]); sc.style('sea', g='sea', dir=('ring', (0, 0, 1)), alb=.8, d=lambda P, x, y: np.interp(y, [hz, hz + 60, 1400], [5.2, 5.8, 7.2]), sm=2, c=.6, ci=.6, x=-22, l2=.60, l3=.9, jump=3, self_halo=False, tone=sea_tone(.335, 1.2)); sc.add(dry(w, B), 'sea'); print('horizon', hz)
    ruled(sc, lambda x, y: np.clip(.40 - .26 * (y / 480), 0, 1) * sstep(hz - 6, hz - 90, y) * (.55 + .75 * sstep(-.2, .5, fbm2(x / 420, y / 60, 3, 5))) + .16 * sstep(hz - 34, hz - 8, y), d=6.2); far_rock(sc, 232, hz + 1, 250, 60.); cloud_bank(sc, 470, 236, 460, 150, 30, seed=3); cloud_bank(sc, 60, 330, 380, 120, 22, seed=8, top=.2)
    for x, y, a in ((176, 176, -8), (222, 194, 6)): gull_mark(sc, x, y, 13, a)
    # spray where the oar hit, chips in the air, drops behind the fish
    g = np.random.RandomState(4); ix, iy = cam.at(rock_)[:2] + [-14, 0]
    for i in range(15): t = math.radians(lerp(20, 166, (i + g.rand()) / 15)); l = 92 + 92 * g.rand(); u = np.linspace(.62, 1, 12); sc.ink(np.stack([ix + np.cos(t) * l * u, iy - np.sin(t) * l * u + 40 * u * u], 1), [1.5 * (1 - .7 * v) for v in u], 'spray', taper=(.3, .2), over=1.4)
    for i in range(24): t = math.radians(24 + 140 * g.rand()); l = 96 + 110 * g.rand(); drop(sc, ix + math.cos(t) * l, iy - math.sin(t) * l + 30, 1.6 + 1.9 * g.rand(), math.degrees(t), long=1.9)
    for i, (an, l, tw) in enumerate(((158, 176, 30), (139, 128, -24), (122, 196, 12), (100, 150, -36), (74, 178, 28), (50, 132, -18))): t, u = math.radians(an), math.radians(an + tw); c = cam.back(ix + math.cos(t) * l, iy - math.sin(t) * l * .94, 6.7); d = nrm(cam.R[0] * math.cos(u) + cam.R[1] * math.sin(u)); sc.add(board(c - d * (.035 + .02 * (i % 3)), c + d * (.05 + .022 * (i * 5 % 4)), .020, .012, -cam.R[2], to=.3), 'wood')
    for i in range(11): u = g.rand(); drop(sc, 528 - 62 * u + 26 * (g.rand() - .5), 636 + 84 * u, 1.7 + 2. * g.rand() * (1 - .4 * u), 66 + 20 * g.rand(), long=1.9)
    sc.order = 'man fish oar boat rock spray sail far clouds sea sky'; return sc
if __name__ == '__main__': run(scene())
