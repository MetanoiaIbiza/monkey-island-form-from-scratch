# Shared helpers for the dog build. Run with: /tmp/vedra/bl/venv/bin/python <script that imports this file>
import sys, os, json, subprocess, math
S = '/tmp/vedra'
import bpy, numpy as np
from mathutils import Vector, Matrix, Quaternion

RIG = S + '/hero/src_happy/happy.gltf'      # skeleton, first clips and simple mesh of the earlier dog of the game; decoded from game/assets/happy.gltf.json when it is missing
def load_rig(keep_old_mesh=False, src=RIG):
    """imports the rig: returns (rig, {clip: action}, old mesh objects). Blender space: z up, dog looks along -y, metres. Bones: hips spine chest neck head ear.L/R scap/humer/fore/pastern/fpaw .L/.R thigh/shin/meta/hpaw .L/.R tail1-3"""
    if src == RIG and not os.path.exists(src): subprocess.run(['node', S + '/npmtools/plain.mjs', S + '/game/assets/happy.gltf.json', os.path.dirname(src), 'happy'], check=True)
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.armatures, bpy.data.materials, bpy.data.images, bpy.data.actions):
        for x in list(coll): coll.remove(x)
    bpy.context.scene.render.fps = 30; bpy.ops.import_scene.gltf(filepath=src, bone_heuristic='BLENDER')
    rig = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]; rig.name = 'dog_rig'; old = [o for o in bpy.data.objects if o.type == 'MESH']; clips = {}
    for a in list(bpy.data.actions): n = a.name.split('.')[0].split('_')[0]; a.name = n; a.use_fake_user = True; clips[n] = a
    if rig.animation_data: rig.animation_data.action = None; [rig.animation_data.nla_tracks.remove(t) for t in list(rig.animation_data.nla_tracks)]
    for pb in rig.pose.bones: pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
    for o in list(bpy.data.objects):
        if o.type == 'EMPTY' or (o.type == 'MESH' and not keep_old_mesh): bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update(); return rig, clips, (old if keep_old_mesh else [])

def joints(rig): return {b.name: (np.array(rig.matrix_world @ b.head_local), np.array(rig.matrix_world @ b.tail_local)) for b in rig.data.bones}

def set_clip(rig, name, frame=0):
    a = bpy.data.actions[name]; rig.animation_data_create(); rig.animation_data.action = a
    if a.slots: rig.animation_data.action_slot = a.slots[0]
    bpy.context.scene.frame_set(int(frame)); bpy.context.view_layer.update()

def bind(o, rig):
    """skinned mesh: vertex groups must carry bone names. For rigid parts give one vertex group with weight 1."""
    mw = o.matrix_world.copy(); o.parent = rig; o.matrix_parent_inverse = rig.matrix_world.inverted(); o.matrix_world = mw
    m = o.modifiers.new('Armature', 'ARMATURE'); m.object = rig

def limit(o, rig, k=4):
    bones = {b.name for b in rig.data.bones}
    for g in list(o.vertex_groups):
        if g.name not in bones: o.vertex_groups.remove(g)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=k); bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)

def export_dog(objs, rig, out, mats=None, ratio='1', err='0.004'):
    """out like /tmp/vedra/hero/out/dog : writes out.gltf.json + out_N.webp (look at it with hero/view.html). Clips from hero/dog/clips.py are added when present."""
    p = S + '/hero/dog/clips.py'
    if os.path.exists(p) and 'pet' not in bpy.data.actions:
        import importlib.util; sp = importlib.util.spec_from_file_location('dogclips', p); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); m.add_clips(rig)
    if rig.animation_data: rig.animation_data.action = None
    for pb in rig.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
    bpy.ops.object.select_all(action='DESELECT'); rig.select_set(True)
    for o in objs: o.hide_set(False); o.select_set(True)
    raw = out + '_raw'; os.makedirs(raw, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=raw + '/dog.gltf', export_format='GLTF_SEPARATE', use_selection=True, export_yup=True, export_apply=False, export_skins=True, export_morph=False, export_animations=True, export_animation_mode='ACTIONS', export_force_sampling=True, export_optimize_animation_size=True, export_all_influences=False, export_influence_nb=4, export_def_bones=False, export_image_format='AUTO')
    json.dump(mats or {}, open(raw + '/mats.json', 'w')); subprocess.run(['node', S + '/npmtools/pack.mjs', raw + '/dog.gltf', os.path.dirname(out), os.path.basename(out), ratio, err, raw + '/mats.json'], check=True)
