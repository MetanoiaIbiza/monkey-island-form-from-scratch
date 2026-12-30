# plate_ferrer_boat.py: "I always sailed alone. My only mistake." A small boat, a very large rock, an empty bench
from goods import *
def scene():
    cam = Cam((-.16, 1.50, 3.9), (-.16, 1.50, 0), 42.4, shift=(0, -84)); sc = Scene('ferrer_boat', cam, sun=(-.78, .50, .22), expo=1.5); hz = 616.; g = np.random.RandomState(4); B_ = lambda x, y, z: cam.back(x, y, z)
    # ------ the boat. We sit in its stern, where nobody ever sat; before us the empty bench, then his back, then the bow
    boat_styles(sc, g='boat', d=5.6); Bt = Put(sc, rot('y', 180 - 11), (0, 0, 0), 1.); boat(Bt, sail=False, stuff=False, oars=False, lamp=False, benches=(-.42, .80), shrouds=(), nt=60, rudder=False, mast=False, posts=(1,))
    for e in (-1, 1): oar(Bt, (e * .70, .60, -1.75), (e * .50, .70, 2.35), (0, 1, 0), .8, 'wood', wide=.075)
    near_ = lambda P: (cam.p[2] - np.asarray(P)[..., 2]) < 1.30      # the stern that lies behind us is left out
    sc.obj = [(M(m.p[k], m.n[k], None if m.g is None else m.g[k], None, [c for c in m.cl if not near_(c).any()]), q) if not (k := ~near_(m.p.mean(1))).all() else (m, q) for m, q in sc.obj]; sc.obj = [(m, q) for m, q in sc.obj if len(m.p)]; sc.lines = [l for l in sc.lines if not near_(l['P']).any()]
    # ------ the old man
    people_styles(sc, d=5.); cloth_styles(sc, d=5.4); head_styles(sc, d=4.6); sc.style('hair', 'beard', alb=1.15, amb=.6); Fp = Put(sc, rot('y', 4), (.04, .283, .78), 1., Bt)
    hands = {}
    def arms(m):
        w = m.at('pelvis')
        for e, s in ((1, 'l'), (-1, 'r')): t = w + [e * .50, .30, .42]; m.reach('upperarm_' + s, 'lowerarm_' + s, 'hand_' + s, t, w + [e * .9, .0, .2]); hands[s] = t
    fm = ferrer(Fp, sc, seat=.30, look=(0, 1.9, 4), hem=.10, arms=arms, lean=7, bent=8, legs=dict(l=(.17, .07, .50), r=(-.15, .07, .54)), w1=.34, d1=.26); w = fm.at('pelvis'); print('hat', cam.at(Fp.on(fm.at('head', (0, .2, 0)))).round(0), 'seat', cam.at(Fp.on(w)).round(0), 'bow', cam.at(Bt.on((0, 1.78, 3.2))).round(0), 'bench', cam.at(Bt.on((0, .58, -.42))).round(0))
    # the chart on his knees: it stands up before him, we see its two wings
    sc.style('paper', g='man', dir=('grain',), alb=1.15, amb=.5, d=5.6, sm=3, c=1.2, ci=1., edge=0, x=62, l2=.55, l3=.85); cw, ch = 1.18, .70; dn = nrm(np.array([0, -.80, -.42])); nn = np.array([0, .42, -.80]) / math.hypot(.42, .80)
    def S(u, v): u, v = np.asarray(u, float), np.asarray(v, float); x = (u - .5) * cw; return w + np.array([0, .60, .58]) + np.stack([x, 0 * x, 0 * x], -1) + dn * (v * ch + .05 * np.cos(u * 2 * np.pi) + .03 * np.sin(u * 9))[..., None] + nn * (.30 * (np.abs(u - .5) * 2) ** 2 * .5 + .02 * np.sin(v * 5 + u * 7))[..., None]
    sheet(Fp, S, chart_art(14, (.50, .50, .25), (.90, .25, .085), 2), 'paper', thin=1.05)
    # ------ the rock
    p, f, uv = vedra(os.path.join(GAME, 'gx_vedra.json')); c = (p.max(0) + p.min(0)) / 2; p = (p - [c[0], p[:, 1].min() + 1.5, c[2]]) @ rot('y', 8).T; z = 120.; W0 = 920.; k = W0 * z / cam.f * U / (p[:, 0].max() - p[:, 0].min()); o = B_(760, hz + 6, z); LR = nrm(np.array([-.90, .34, .30])); sc.style('rock', g='rock', dir=('along', (.18, -1, .1)), alb=.80, d=6.4, sm=2, c=1.05, ci=.7, jump=9, x=54, l2=.54, l3=.88, edge=0, cast=False, halo=.8, tone=lambda D, P, N, x, y: np.clip((.84 * (1 - np.clip(N @ LR, 0, 1)) ** 1.25 - .06 + .10 * noise2(x / 60, y / 90, 9)) * (1 - .45 * sstep(hz - 110, hz, y)), 0, .84)); sc.add(mesh(p * [k, k * .90, k] + o, f, 62), 'rock'); a = cam.at(p * [k, k * .90, k] + o); print('rock', a.min(0).round(0), a.max(0).round(0)); xs = np.arange(0, 1400); top = np.full(1400, hz); np.minimum.at(top, np.clip(a[:, 0].astype(int), 0, 1399), a[:, 1]); top = ND.gaussian_filter1d(ND.minimum_filter1d(top, 9), 4)
    # ------ the sea, with the rock standing on its head in it
    mir = lambda x, y: sstep(0, 26, (hz + 6 + (hz - np.interp(x, xs, top)) * .80) - y + 26 * noise2(x / 90, y / 7, 5) - 8)
    dl = lambda y: np.interp(y, [hz, hz + 50, 1400], [5.2, 5.6, 8.2]); wv, _ = sea(cam, 0., bot=1500, waves=[(2.6, .045, 82, 0), (1.4, .026, 101, 1), (.75, .012, 74, 2)]); wv = dry(wv, Bt); sc.style('sea', g='sea', dir=('ring', (0, 0, 1)), alb=.8, d=lambda P, x, y: dl(y), sm=2, c=.6, ci=.6, x=-20, l2=.56, l3=.9, jump=3, self_halo=False, phi=level_lines(cam, dl), tone=sea_tone(.17, .75, extra=lambda P, x, y: .25 * mir(x, y) + .20 * sstep(1080, 1400, y) - .10 * np.exp(-((x - 250) / 170) ** 2))); sc.add(wv, 'sea')
    # ------ sky: calm lines, a bank of cloud, three gulls that keep their distance
    ruled(sc, lambda x, y: np.clip(.36 - .30 * sstep(120, hz - 40, y) + .11 * fbm2(x / 420, y / 60, 3, 5), 0, .6), d=6.8); cloud_bank(sc, 190, 470, 420, 120, 26, seed=5); cloud_bank(sc, 1240, 380, 380, 130, 26, seed=11); cloud_bank(sc, 330, 160, 520, 110, 30, seed=21); [gull_mark(sc, x, y, s, q) for x, y, s, q in ((352, 368, 15, 6), (402, 340, 12, -8), (318, 408, 10, 3))]
    sc.order = 'man boat rock sea far clouds sky'; return sc
if __name__ == '__main__': run(scene())
