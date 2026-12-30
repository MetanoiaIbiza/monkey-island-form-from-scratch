# plate_gullthief.py: a gull, a carved fish that does not belong to it, and the opinion of the owner
from birds import *
from places import headland
def scene():
    cam = Cam((0, 2.2, 7), (0, 2.2, 0), 26, shift=(0, 316)); sc = Scene('gullthief', cam, sun=(-.62, .40, .68), expo=1.5); hz = 1016.; g = np.random.RandomState(4); B_ = lambda x, y, z: cam.back(x, y, z)
    sc.style('rope', dir=('across',), g='charm', alb=.9, d=4, sm=1, c=1.2)
    # ------ the thief, like a bird on a coat of arms
    G = Put(sc, rot('x', 10) @ rot('y', -34) @ rot('x', -48) @ rot('z', 7), B_(742, 590, 7), 1.06); H = gull(G, (26, 40), (8, 18), head=(38, -30, 4), seed=1); T = H.on((0, -.018, .165)); fp = Put(sc, rot('x', 10) @ rot('y', 196) @ rot('z', 8), T + [-.075, -.105, .012], .43); wooden_fish(fp); print('head', cam.at(H.on((0, 0, 0))).round(0), 'beak', cam.at(H.on((0, 0, .2))).round(0), 'fish', cam.at(fp.on((.5, 0, 0))).round(0), cam.at(fp.on((-.6, 0, 0))).round(0))
    # ------ what it leaves behind
    for i, (x, y, l, a, w, b) in enumerate(((1010, 780, .30, 64, .070, .22), (920, 900, .24, 160, .060, -.24), (1108, 880, .26, 118, .062, .20), (770, 960, .17, 24, .050, .26), (1040, 1000, .20, 30, .052, -.20), (1176, 716, .20, 80, .052, .22), (1168, 1010, .16, 140, .044, .2))):
        q = Put(sc, rot('x', 8) @ rot('z', a) @ rot('x', 24 * math.sin(i * 2.1)), B_(x, y, 6.6), 1.); sc.style('loose', 'plume', g='loose') if i == 0 else None; feather(q, (-l / 2, 0, 0), (l / 2, 0, 0), (0, .25, 1), w, 'loose', bow=b, seed=i + 4, slits=((1, .42), (-1, .66)) if i % 2 == 0 else ((-1, .5),), n=34, quill=.16, shaft=1.5)
    # ------ the owner: an arm out of the lower edge
    zz = 3.2; k = 168 / .087 * zz / cam.f * U; AR = Put(sc, rot('x', 6) @ rot('z', -13) @ rot('y', 12) @ rot('x', 4), (0, 0, 0), k); AR.t = B_(446, 968, zz) - AR.R @ (np.array([0, .055, .02]) * k); fist(AR); print('fist', cam.at(AR.on((0, .10, .02))).round(0), 'wrist', cam.at(AR.on((0, -.02, 0))).round(0))
    # ------ coast, sea and air
    dl = lambda y: np.interp(y, [hz, hz + 60, 1400], [5.2, 6., 7.8]); wv, _ = sea(cam, 0., bot=1500, waves=[(2.6, .05, 82, 0), (1.4, .032, 104, 1), (.75, .016, 70, 2)]); sc.style('sea', g='sea', dir=('ring', (0, 0, 1)), alb=.8, d=lambda P, x, y: dl(y), sm=2, c=.6, ci=.6, x=-20, l2=.56, l3=.9, jump=3, self_halo=False, phi=level_lines(cam, dl), tone=sea_tone(.24, .95, extra=lambda P, x, y: .16 * sstep(1120, 1400, y))); sc.add(wv, 'sea')
    ruled(sc, lambda x, y: np.clip(.46 - .40 * sstep(120, hz - 60, y) + .13 * fbm2(x / 420, y / 70, 3, 5) + .07 * np.exp(-((x - 640) / 420) ** 2 - ((y - 520) / 260) ** 2), 0, .6) * sstep(hz + 2, hz - 8, y), d=6.6)
    headland(sc, [(960, hz), (1000, hz - 10), (1050, hz - 26), (1096, hz - 30), (1130, hz - 58), (1190, hz - 72), (1250, hz - 70), (1290, hz - 112), (1350, hz - 128), (1410, hz - 122)], hz, 150., seed=3); headland(sc, [(806, hz), (850, hz - 12), (900, hz - 18), (960, hz - 34), (1040, hz - 40), (1130, hz - 40)], hz, 260., part='coast2', seed=8, d=5.); far_rock(sc, 236, hz + 1, 150, 300.)
    cloud_bank(sc, 230, 232, 440, 118, 26, seed=9); cloud_bank(sc, 1200, 178, 380, 104, 24, seed=15)
    sc.order = 'gull charm arm loose shore far sea clouds sky'; return sc
if __name__ == '__main__': run(scene())
