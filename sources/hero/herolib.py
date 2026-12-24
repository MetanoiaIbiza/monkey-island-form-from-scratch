# Shared helpers of all figure scripts (Blender 5.3 as a Python module). Run with: PYTHONDONTWRITEBYTECODE=1 /tmp/vedra/bl/venv/bin/python yourscript.py
import sys, os, json, subprocess, time, math
S = '/tmp/vedra'
sys.path.insert(0, S + '/hero')
import mpfb_boot, bpy, numpy as np
from mathutils import Vector, Matrix, Quaternion
HS, TS, HOP = mpfb_boot.boot()
HEAD = S + '/hero/heads/A'      # the finished head of the player

def clear():
    bpy.ops.wm.read_homefile(use_empty=True) if False else None
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.armatures, bpy.data.materials, bpy.data.images, bpy.data.actions):
        for x in list(coll): coll.remove(x)

BODY = dict(gender=1.0, age=0.585, muscle=0.62, weight=0.50, height=0.56, proportions=0.70, race=dict(asian=0.0, caucasian=1.0, african=0.0))

def _human():
    clear(); md = TS.get_default_macro_info_dict(); md.update({k: v for k, v in BODY.items()})
    return HS.create_human(mask_helpers=True, detailed_helpers=True, extra_vertex_groups=True, feet_on_ground=True, scale=0.1, macro_detail_dict=md)

def _rig(h):
    h.name = 'hero_body'; rig = HS.add_builtin_rig(h, 'game_engine', import_weights=True); rig.name = 'hero_rig'
    return h, rig

def make_base(targets=None):
    """MPFB human with the body of BODY. targets: {MPFB target name: value} on top. Returns (body, rig). Blender space: z up, faces -y, feet on z=0, metres."""
    h = _human()
    for k, v in (targets or {}).items():
        p = TS.target_full_path(k)
        if not p: raise SystemExit('unknown target ' + k)
        TS.load_target(h, p, weight=v, name=k)
    return _rig(h)

def make_player(face=True, head=HEAD):
    """The player: the body of make_base() plus the finished shape of head and neck from <head>/head_shape.npz (ids = vertex numbers of make_base, off = metres). Returns (body, rig).
    face=False keeps the plain MPFB face and takes only the neck and the joints of the player: for scripts that save the body in a work file."""
    h = _human(); z = np.load(head + '/head_shape.npz'); co = np.empty(len(h.data.vertices) * 3, 'f4'); h.data.shape_keys.reference_key.data.foreach_get('co', co); co = co.reshape(-1, 3)
    co[z['ids']] += z['off'] if face else z['off'] * z['neck'][:, None]
    k = h.shape_key_add(name='player_head', from_mix=False); k.data.foreach_set('co', co.ravel()); k.value = 1
    return _rig(h)

def eval_co(o):
    """vertex positions of the basemesh with shape keys mixed (object space), including helpers"""
    dg = bpy.context.evaluated_depsgraph_get(); ms = [m for m in o.modifiers]; st = [m.show_viewport for m in ms]
    for m in ms: m.show_viewport = False
    dg.update(); me = o.evaluated_get(dg).to_mesh(); a = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', a)
    for m, s in zip(ms, st): m.show_viewport = s
    return a.reshape(-1, 3)

# ---------- movement clips (taken over from hero/src_bruno, same skeleton) ----------
def retarget(rig, src=S + '/hero/src_bruno/bruno.gltf', clips=('idle', 'walk', 'run'), fps=30):
    """copies armature-space bone orientation frame by frame; pelvis motion scaled by leg length. Creates actions idle/walk/run on rig."""
    sc = bpy.context.scene; sc.render.fps = fps; before = set(bpy.data.objects); acts0 = set(bpy.data.actions)
    bpy.ops.import_scene.gltf(filepath=src, bone_heuristic='BLENDER'); new = [o for o in bpy.data.objects if o not in before]
    srig = [o for o in new if o.type == 'ARMATURE'][0]; sacts = {a.name.split('.')[0].split('_')[0]: a for a in bpy.data.actions if a not in acts0}
    leg = lambda r: sum((r.data.bones[b].tail_local - r.data.bones[b].head_local).length for b in ('thigh_l', 'calf_l')) + r.data.bones['foot_l'].head_local.z
    k = leg(rig) / leg(srig); order = [b.name for b in rig.data.bones]   # parents come first
    for pb in rig.pose.bones: pb.rotation_mode = 'QUATERNION'
    rig.animation_data_create(); srig.animation_data_create(); out = {}
    rest_p = rig.data.bones['pelvis'].head_local.copy(); srest_p = srig.data.bones['pelvis'].head_local.copy()
    for c in clips:
        a = sacts[c]; srig.animation_data.action = a
        if hasattr(srig.animation_data, 'action_slot') and a.slots: srig.animation_data.action_slot = a.slots[0]
        f0, f1 = [int(round(x)) for x in a.frame_range]; na = bpy.data.actions.new(c); na.use_fake_user = True; rig.animation_data.action = na; last = {}
        for f in range(f0, f1 + 1):
            sc.frame_set(f); bpy.context.view_layer.update(); M = {n: srig.matrix_world @ srig.pose.bones[n].matrix for n in order}; world = {}
            for n in order:
                b = rig.data.bones[n]; R = M[n].to_quaternion().to_matrix()
                if b.parent: rl = b.parent.matrix_local.inverted() @ b.matrix_local; pw = world[b.parent.name]; base = pw @ rl
                else: base = b.matrix_local.copy()
                pos = base.to_translation()
                if n == 'pelvis': pos = rest_p + (M[n].to_translation() - srest_p) * k
                if n.startswith('clavicle'): R = base.to_quaternion().slerp(M[n].to_quaternion(), .2 if c != 'idle' else .6).to_matrix()   # source clips hunch the shoulders
                if n == 'Root': W = b.matrix_local.copy()
                else: W = Matrix.Translation(pos) @ R.to_4x4()
                world[n] = W; loc = base.inverted() @ W; pb = rig.pose.bones[n]; q = loc.to_quaternion()
                if n in last and last[n].dot(q) < 0: q.negate()
                last[n] = q; pb.rotation_quaternion = q; pb.keyframe_insert('rotation_quaternion', frame=f - f0, group=n)
                if n == 'pelvis': pb.location = loc.to_translation(); pb.keyframe_insert('location', frame=f - f0, group=n)
        out[c] = (f1 - f0) / fps
    for o in new: bpy.data.objects.remove(o, do_unlink=True)
    for a in sacts.values(): bpy.data.actions.remove(a)
    for c in clips:
        for a in list(bpy.data.actions):
            if a.name.split('.')[0] == c: a.name = c
    rig.animation_data.action = None
    for pb in rig.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    sc.frame_set(0); print('retargeted', out, 'leg scale', round(k, 3)); return out

# ---------- assembly ----------
def bake_body(h):
    """mix all targets into the mesh and drop helper geometry; returns old->new vertex index map (-1 = removed)"""
    for m in list(h.modifiers):
        if m.type == 'MASK': h.modifiers.remove(m)
    TS.bake_targets(h); vg = h.vertex_groups['body'].index; n = len(h.data.vertices); keep = np.zeros(n, bool)
    for v in h.data.vertices: keep[v.index] = any(g.group == vg for g in v.groups)
    import bmesh; bm = bmesh.new(); bm.from_mesh(h.data); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep[v.index]], context='VERTS'); bm.to_mesh(h.data); bm.free()
    idx = np.full(n, -1); idx[keep] = np.arange(keep.sum()); return idx

def image_material(name, path, rough=.6, metal=0., normal=None, nstrength=1.):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = [x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'][0]; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if path:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True); nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    if normal:
        t2 = nt.nodes.new('ShaderNodeTexImage'); t2.image = bpy.data.images.load(normal, check_existing=True); t2.image.colorspace_settings.name = 'Non-Color'; nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = nstrength; nt.links.new(t2.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    return m

def append_parts(blend, rig):
    """append every mesh object of a parts file and bind it to rig (armature modifier + parent); drops the rig that came along"""
    with bpy.data.libraries.load(blend, link=False) as (src, dst): dst.objects = list(src.objects)
    out = []
    for o in dst.objects:
        if o is None: continue
        if o.type != 'MESH' or o.name.split('.')[0] in ('hero_body',): bpy.data.objects.remove(o, do_unlink=True); continue
        bpy.context.scene.collection.objects.link(o)
        for m in list(o.modifiers):
            if m.type == 'ARMATURE': o.modifiers.remove(m)
        mw = o.matrix_world.copy(); o.parent = rig; o.matrix_parent_inverse = rig.matrix_world.inverted(); o.matrix_world = mw
        am = o.modifiers.new('Armature', 'ARMATURE'); am.object = rig; out.append(o)
    return out

def limit_weights(o, rig, k=4):
    bones = {b.name for b in rig.data.bones}; names = [g.name for g in o.vertex_groups]
    for g in list(o.vertex_groups):
        if g.name not in bones: o.vertex_groups.remove(g)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=k); bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL', lock_active=False)

def export(path, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.hide_set(False); o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLTF_SEPARATE', use_selection=True, export_yup=True, export_apply=False, export_skins=True, export_morph=False, export_animations=True, export_animation_mode='ACTIONS', export_force_sampling=True, export_optimize_animation_size=True, export_tangents=False, export_image_format='AUTO', export_all_influences=False, export_influence_nb=4, export_def_bones=False)
