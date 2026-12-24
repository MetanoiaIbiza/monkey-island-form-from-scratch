# skin matrices (rest -> pose) of all movement clips at several moments: tmp/clips.npz. used to keep the layers apart in motion
from fin import *
t0 = time.time(); h, rig = H.make_player(face=False); H.retarget(rig)
if os.path.exists(S + '/hero/poses/poses.py'): sys.path.insert(0, S + '/hero/poses'); import poses; poses.add_clips(rig)
sc = bpy.context.scene; bones = [b.name for b in rig.data.bones]; inv = [np.linalg.inv(np.array(b.matrix_local)) for b in rig.data.bones]; M, nm, tm = [], [], []; want = dict(idle=5, walk=12, run=12, crouch=4, crouch_in=6, crouch_out=6, pet=8, pet_in=5, pet_out=5, throw=9)
for a in list(bpy.data.actions):
    c = a.name.split('.')[0]; f0, f1 = a.frame_range; rig.animation_data.action = a
    if a.slots: rig.animation_data.action_slot = a.slots[0]
    for f in np.unique(np.round(np.linspace(f0, f1, want.get(c, 6) + 1)[:-1 if c in ('idle', 'walk', 'run') else None])):
        sc.frame_set(int(f)); bpy.context.view_layer.update(); M.append([np.array(rig.pose.bones[b].matrix) @ i for b, i in zip(bones, inv)]); nm.append(c); tm.append((f - f0) / sc.render.fps)
np.savez_compressed('tmp/clips.npz', M=np.array(M), clip=np.array(nm), t=np.array(tm), bones=np.array(bones)); print('clips', {c: nm.count(c) for c in dict.fromkeys(nm)}, round(time.time() - t0, 1))
