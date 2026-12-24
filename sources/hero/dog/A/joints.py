"""step 0 (Blender): the rest pose of the game's dog rig -> cache/joints.npz, and the bone matrices of many moments of all clips -> cache/bones.npz (the skin weights are fitted to them)"""
import sys; sys.path.insert(0, '/tmp/vedra/hero/dog'); from doglib import *; import importlib.util
A = S + '/hero/dog/A'; os.makedirs(A + '/cache', exist_ok=True)
rig, clips, old = load_rig(); j = joints(rig); n = list(j); np.savez(A + '/cache/joints.npz', names=np.array(n), head=np.array([j[k][0] for k in n]), tail=np.array([j[k][1] for k in n]), parent=np.array([rig.data.bones[k].parent.name if rig.data.bones[k].parent else '' for k in n]))
for k in n: print(k, j[k][0].round(4), j[k][1].round(4), rig.data.bones[k].parent.name if rig.data.bones[k].parent else '')
sp = importlib.util.spec_from_file_location('dogclips', S + '/hero/dog/clips.py'); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); sys.path.insert(0, A); import sitfix; sitfix.add(m, rig)      # the same clips as in the export
sc = bpy.context.scene; mw = np.array(rig.matrix_world); mi = np.linalg.inv(mw); out = dict(names=np.array(n))
for name, ts in dict(sit=(0, 1.), idle=(0, 1.5), pet=(.4, 1.2, 1.9), sniff=(0, .15, .3, .45, .6, .75, .9, 1.05), walk=tuple(i / 16 for i in range(8)), run=tuple(i / 30 for i in range(13))).items():
    act = [a for a in bpy.data.actions if a.name.split('.')[0] == name][-1]; rig.animation_data_create(); rig.animation_data.action = act
    if len(act.slots): rig.animation_data.action_slot = act.slots[0]
    for i, t in enumerate(ts):
        f = t * sc.render.fps; sc.frame_set(int(f), subframe=f - int(f)); bpy.context.view_layer.update(); out[f'{name}_{i}'] = np.stack([mw @ np.array(rig.pose.bones[k].matrix @ rig.pose.bones[k].bone.matrix_local.inverted()) @ mi for k in n])
np.savez(A + '/cache/bones.npz', **out); print('poses', len(out) - 1)
