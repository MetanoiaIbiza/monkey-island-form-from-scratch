# numbers for the clips of air.py: loops close (place and speed), no jumps between pictures, bend of knees and elbows, ends that have to fit idle and run, height of hips, shoulders and head, hand of the vault on its edge
import sys; from kit import *; import air
sk = load_sk(); BAD = []; ang = lambda p, a, b, c: 180 - math.degrees(math.acos(max(-1, min(1, unit(p.pos(a) - p.pos(b)) @ unit(p.pos(c) - p.pos(b))))))
MAIN = [n for n in sk.names if not n[:-2].endswith(('_01', '_02', '_03')) or n.startswith('spine')]; gap = lambda a, b: max(np.linalg.norm(a.pos(n) - b.pos(n)) for n in sk.names)
for n, (dur, loop, fn) in air.CLIPS.items():
    P = fn(sk); N = len(P) - 1; V = [max((angle((P[i].Dp(b).T @ P[i].D(b)).T @ (P[i + 1].Dp(b).T @ P[i + 1].D(b))), b) for b in MAIN if b != 'pelvis') for i in range(N)]
    J = [max((float(np.linalg.norm(P[i + 1].pos(b) - 2 * P[i].pos(b) + P[i - 1].pos(b))), b) for b in ('hand_l', 'hand_r', 'foot_l', 'foot_r', 'head', 'pelvis')) for i in range(1, N)]
    print('== %-6s %d pictures | fastest joint %.0f deg/picture %s at %d | roughest %.3f m %s at %d' % (n, N + 1, *max(V), V.index(max(V)), *max(J), J.index(max(J)) + 1))
    if loop:
        k = max(float(np.linalg.norm(P[1].pos(b) - 2 * P[0].pos(b) + P[N - 1].pos(b))) for b in MAIN); print('   loop: gap %.5f, change of speed at the seam %.4f' % (gap(P[0], P[N]), k)); BAD += [n + ' loop'] if gap(P[0], P[N]) > 1e-4 or k > max(J)[0] + .002 else []
    for s in 'lr': K = [ang(p, 'thigh_' + s, 'calf_' + s, 'foot_' + s) for p in P]; E = [ang(p, 'upperarm_' + s, 'lowerarm_' + s, 'hand_' + s) for p in P]; print('   %s knee %3.0f..%3.0f elbow %3.0f..%3.0f' % (s, min(K), max(K), min(E), max(E)), end='')
    print('\n   hips %.2f..%.2f  shoulders %.2f..%.2f  chin %.2f..%.2f' % tuple(f(q) for q in ([p.pos('pelvis')[2] for p in P], [(p.pos('upperarm_l')[2] + p.pos('upperarm_r')[2]) / 2 for p in P], [p.at('head', sk.P0['head'] + np.array([0, -.10, -.03]))[2] for p in P]) for f in (min, max)))
    if n in ('land', 'roll', 'vault'):
        g = gap(P[N], air.idle_pose(sk, 0.) if n == 'land' else run_pose(sk)); lo = min(air.lowest(p) + (air.LIFT(i / N) if n == 'vault' else 0) for i, p in enumerate(P)); print('   end fits by %.4f, lowest point %.3f' % (g, lo)); BAD += [n + ' end'] if g > .002 else []; BAD += [n + ' in the ground'] if lo < -.004 else []
    if n == 'vault':
        c = np.array(json.load(open(os.path.dirname(HERE) + '/palm.json'))['contact'])
        for i in range(5, 13): h = P[i].at('hand_r', c); print('   picture %d: palm %.3f above the edge, along %.3f' % (i, h[2] + air.LIFT(i / N) - air.EDGE, -h[1] + air.RUN * (i / 30 - .285)))
print('GATE FAILED ' + ', '.join(BAD) if BAD else 'GATE OK'); sys.exit(1 if BAD else 0)
