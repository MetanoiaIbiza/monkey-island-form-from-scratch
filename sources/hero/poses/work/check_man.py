# numbers for the person's clips. usage: check_man.py [module] [clip ...]   soles: height of heel / ball / toe points above the ground of the bare body (z = 0), sliding, reach, joint angles
import sys, importlib.util; S = '/tmp/vedra'; W = S + '/hero/poses/work'; sys.path[:0] = [S + '/hero/poses']
import bpy; bpy.ops.wm.open_mainfile(filepath=W + '/rig.blend'); rig = bpy.data.objects['hero_rig']; mod = sys.argv[1] if len(sys.argv) > 1 else S + '/hero/poses/poses.py'
sp = importlib.util.spec_from_file_location('poses_test', mod); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); m.add_clips(rig); from posekit import *
sk = Skel(rig); SP = getattr(m, 'SPEED', dict(walk=1.49, run=3.56))
def ang(p, a, b, c): u, v = p.pos(a) - p.pos(b), p.pos(c) - p.pos(b); return 180 - math.degrees(math.acos(unit(u) @ unit(v)))
BAD = []; LOOPS = ('idle', 'walk', 'run', 'crouch', 'pet'); STILL = ('idle', 'crouch', 'pet')
for a in sorted(bpy.data.actions, key=lambda a: a.name):
    if len(sys.argv) > 2 and a.name not in sys.argv[2:]: continue
    n = int(round(a.frame_range[1])); P = [read(sk, a.name, f) for f in range(n + 1)]; print('==', a.name, n, 'frames'); v = SP.get(a.name, 0) / 30
    for s in 'lr':
        A, B, T = sk.P0['foot_' + s], sk.P0['ball_' + s], sk.T0['ball_' + s]; pts = [('foot_' + s, np.array([A[0], A[1] + .076, 0])), ('ball_' + s, np.array([B[0], B[1], 0])), ('ball_' + s, np.array([T[0], T[1] - .02, 0]))]; H = np.array([[p.at(b, x) for b, x in pts] for p in P]); z = H[:, :, 2]; sl = 0.
        for k in range(3):
            for i in range(n):
                if z[i, k] < .006 and z[i + 1, k] < .006: d = H[i + 1, k] - H[i, k]; sl = max(sl, math.hypot(d[0], d[1] - v))
        kn = np.array([p.pos('calf_' + s)[2] for p in P]); lo = z.min(1); kk = np.array([p.pos('calf_' + s) for p in P])
        for bad, t in ((lo.min() < -.002, 'foot %s %.3f in the ground' % (s, lo.min())), (a.name in STILL and lo.max() > .002, 'foot %s floats %.3f' % (s, lo.max())), (sl > (.001 if a.name in STILL else .012), 'foot %s slides %.4f per frame' % (s, sl)), (kn.min() < .03, 'knee %s in the ground %.3f' % (s, kn.min())), (a.name == 'pet' and s == 'r' and np.ptp(kk, axis=0).max() > .002, 'kneeling knee travels')):
            if bad: BAD.append(a.name + ': ' + t)
        print(' ', s, 'lowest point per frame %.3f .. %.3f' % (lo.min(), lo.max()), '| heel %.3f..%.3f ball %.3f..%.3f toe %.3f..%.3f' % tuple(x for k in range(3) for x in (z[:, k].min(), z[:, k].max())), '| slide/frame %.4f' % sl, '| knee joint z %.3f' % kn.min(), 'bend %.0f..%.0f' % (min(ang(p, 'thigh_' + s, 'calf_' + s, 'foot_' + s) for p in P), max(ang(p, 'thigh_' + s, 'calf_' + s, 'foot_' + s) for p in P)), '| elbow %.0f..%.0f' % (min(ang(p, 'upperarm_' + s, 'lowerarm_' + s, 'hand_' + s) for p in P), max(ang(p, 'upperarm_' + s, 'lowerarm_' + s, 'hand_' + s) for p in P)), '| wrist turn max %.0f' % max(angle(p.D('lowerarm_' + s).T @ p.D('hand_' + s)) for p in P))
    p = P[0]; print('   shoulder heights l %.3f r %.3f  neck %.3f  chest-shoulder drop %.3f' % (p.pos('upperarm_l')[2], p.pos('upperarm_r')[2], p.pos('neck_01')[2], p.pos('neck_01')[2] - (p.pos('upperarm_l')[2] + p.pos('upperarm_r')[2]) / 2), '| loop gap %.4f' % max(np.linalg.norm(P[0].pos(b) - P[-1].pos(b)) for b in sk.names))
    gap = max(np.linalg.norm(P[0].pos(b) - P[-1].pos(b)) for b in sk.names); lowhip = min(q.pos('pelvis')[2] for q in P)
    if a.name in LOOPS and gap > .001: BAD.append('%s: loop gap %.4f' % (a.name, gap))
    if lowhip < .15: BAD.append('%s: hips at %.3f' % (a.name, lowhip))
    if a.name in ('pet', 'crouch'):
        for s in 'lr':
            r = [segdist(q.pos('lowerarm_' + s), q.pos('hand_' + s), q.pos('thigh_' + s), q.pos('calf_' + s))[0] for q in P]; print('   forearm-thigh axis distance', s, '%.3f..%.3f' % (min(r), max(r)))
    if a.name == 'pet':
        R = [m.pet_pose(sk, f / 72) for f in range(73)]; BAD += [] if all(q.reach for q in R) else ['pet: hand out of reach']; print('   reach ok', all(q.reach for q in R), 'wrist roll %.0f..%.0f bend %.0f..%.0f' % (min(q.wrist_err[0] for q in R), max(q.wrist_err[0] for q in R), min(q.wrist_err[1] for q in R), max(q.wrist_err[1] for q in R)))
print('GATE FAILED ' + ' | '.join(BAD) if BAD else 'GATE OK'); sys.exit(1 if BAD else 0)
