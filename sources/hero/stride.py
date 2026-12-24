# prints how fast the feet move over the ground in the clips walk and run (m/s); duo.js needs these numbers so that the feet do not slide
from herolib import *
h, rig = make_base(); retarget(rig); sc = bpy.context.scene
for c in ('walk', 'run'):
    a = bpy.data.actions[c]; rig.animation_data.action = a
    if a.slots: rig.animation_data.action_slot = a.slots[0]
    n = int(a.frame_range[1]); P = {k: [] for k in ('ball_l', 'ball_r', 'foot_l', 'foot_r')}
    for f in range(n + 1):
        sc.frame_set(f); bpy.context.view_layer.update()
        for k in P: P[k].append(np.array(rig.pose.bones[k].head))
    v = []
    for k in ('ball_l', 'ball_r'):
        q = np.array(P[k]); z = q[:, 2]; low = z < z.min() + .02; d = np.diff(q[:, 1]) * 30; v += [d[i] for i in range(n) if low[i] and low[i + 1]]
    allz = np.min([np.array(P[k])[:, 2] for k in P], axis=0)
    print(c, 'frames', n, 'stance foot speed m/s median', round(float(np.median(np.abs(v))), 2), 'n', len(v), 'lowest joint z per frame', np.round(allz, 3)[::4])
