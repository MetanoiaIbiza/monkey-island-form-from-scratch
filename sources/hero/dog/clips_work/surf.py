# surface of the dog along the line a hand strokes (skull -> nape -> withers) for every frame of the clip 'pet'.
# usage: surf.py <clips.py> <mesh source: old | path of a gltf/blend with a skinned dog on the 28 bone rig> <out.json>      dog space (Blender): looks along -y
import sys, json, importlib.util; sys.path[:0] = ['/tmp/vedra/hero/dog', '/tmp/vedra/hero/poses']
import doglib; from doglib import *
from posekit import *
from mathutils.bvhtree import BVHTree
from mathutils import Vector
W = S + '/hero/dog/clips_work'; mod, src, out = sys.argv[1:4]
rig, clips, old = load_rig(True) if src == 'old' else load_rig(False)
if src != 'old':
    if src.endswith('.blend'):
        with bpy.data.libraries.load(src, link=False) as (a, b): b.objects = [n for n in a.objects]
        old = [o for o in b.objects if o is not None and o.type == 'MESH']
        for o in old:
            if o.name not in bpy.context.scene.collection.objects: bpy.context.scene.collection.objects.link(o)
            for m in list(o.modifiers):
                if m.type == 'ARMATURE': o.modifiers.remove(m)
            o.parent = rig; m = o.modifiers.new('Armature', 'ARMATURE'); m.object = rig
    else:
        before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=src); new = [o for o in bpy.data.objects if o not in before]; r2 = next(o for o in new if o.type == 'ARMATURE'); old = [o for o in new if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
        for o in old:
            for m in o.modifiers:
                if m.type == 'ARMATURE': m.object = rig
sp = importlib.util.spec_from_file_location('clips_test', mod); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); m.add_clips(rig, ['pet', 'sit']); sk = Skel(rig)
skip = ('icosphere', 'harness', 'collar', 'ring', 'bow', 'eye', 'nose', 'mouth'); body_ = [o for o in old if not any(k in ' '.join([o.name] + [s.material.name for s in o.material_slots if s.material]).lower() for k in skip)]
print('meshes', [(o.name, [s.material.name for s in o.material_slots if s.material], len(o.data.vertices)) for o in body_])
def tree(clip, f):
    rig.animation_data.action = bpy.data.actions[clip]
    if bpy.data.actions[clip].slots: rig.animation_data.action_slot = bpy.data.actions[clip].slots[0]
    bpy.context.scene.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); V = []; F = []
    for o in body_:
        e = o.evaluated_get(dg); me = e.to_mesh(); n = len(V); M = o.matrix_world; V += [M @ v.co for v in me.vertices]; F += [[n + i for i in p.vertices] for p in me.polygons]; e.to_mesh_clear()
    return BVHTree.FromPolygons(V, F)
# the line: points in bone space with the direction the ray comes from (rest pose axes)
LINE = [('head', (0, -.055, .02), (0, -.25, 1)), ('head', (0, -.015, .02), (0, 0, 1)), ('head', (0, .025, .02), (0, .25, 1)), ('neck', (0, -.085, .02), (0, .30, 1)), ('neck', (0, -.03, .0), (0, .25, 1)), ('chest', (0, -.10, .02), (0, .10, 1)), ('chest', (0, -.04, .02), (0, 0, 1)), ('chest', (0, .03, .02), (0, 0, 1))]
res = {'clip': 'pet', 'frames': [], 'line': [l[0] for l in LINE]}
for clip, fr in (('pet', range(0, 73, 1)),):
    for f in fr:
        t = tree(clip, f); p = read(sk, clip, f); rig.animation_data.action = bpy.data.actions[clip]; row = []
        for b, o, d in LINE:
            D = p.D(b); O = p.pos(b) + D @ np.array(o); dr = unit(D @ np.array(d, float)); h = t.ray_cast(Vector((O + dr * .5).tolist()), Vector((-dr).tolist()), .6); row.append([list(h[0]), list(h[1])] if h[0] else None)
        res['frames'].append(row)
        if f % 18 == 0: print(clip, f, 'head', p.pos('head').round(3), 'neck', p.pos('neck').round(3), 'chest', p.pos('chest').round(3)); print('   ', [None if r is None else (np.round(r[0], 3).tolist(), np.round(r[1], 2).tolist()) for r in row])
json.dump(res, open(out, 'w'))
