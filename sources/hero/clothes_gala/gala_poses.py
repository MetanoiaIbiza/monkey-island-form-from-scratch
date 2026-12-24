# Caches skinning matrices of the clips (armature space, pose * inverse rest) for quick numpy posing. python gala_poses.py
import sys; sys.path.insert(0, '/tmp/vedra/hero')
from herolib import *
G = S + '/hero/clothes_gala'
h, rig = make_player(face=False); retarget(rig)
if os.path.exists(S + '/hero/poses/poses.py'):
    sys.path.insert(0, S + '/hero/poses')
    try:
        import poses; poses.add_clips(rig)
    except Exception as e: print('poses.py failed', repr(e))
bones = [b.name for b in rig.data.bones]; inv = [rig.data.bones[b].matrix_local.inverted() for b in bones]; out = {}
sc = bpy.context.scene
for a in bpy.data.actions:
    if a.name.split('.')[0] not in ('idle', 'walk', 'run', 'crouch', 'pet', 'throw', 'crouch_in', 'pet_in'): continue
    rig.animation_data.action = a
    if a.slots: rig.animation_data.action_slot = a.slots[0]
    f0, f1 = [int(round(x)) for x in a.frame_range]; fr = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f); bpy.context.view_layer.update(); fr.append([np.array(rig.pose.bones[b].matrix @ m) for b, m in zip(bones, inv)])
    out[a.name] = np.array(fr, 'f4'); print(a.name, out[a.name].shape)
np.savez_compressed(G + '/tmp/poses.npz', bones=np.array(bones), **out)
