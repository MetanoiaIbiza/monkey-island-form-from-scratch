# does the stroking hand touch the dog? evaluates the real hand mesh against the real dog mesh on every frame of the pet scene.
# env DT = seconds by which the clip of the dog runs ahead
# usage: touch.py [poses module] [dog clips file] [dog mesh: old | gltf | blend] [stage.json]
import os, sys, json, importlib.util; DT = float(os.environ.get('DT', 0)); S = '/tmp/vedra'; W = S + '/hero/poses/work'; sys.path[:0] = [S + '/hero/dog', S + '/hero/poses']
A = sys.argv[1:] + [None] * 4; mod = A[0] or S + '/hero/poses/poses.py'; dclips = A[1] or S + '/hero/dog/clips.py'; src = A[2] or S + '/hero/out/dog_raw/dog.gltf'; stage = json.load(open(A[3] or S + '/hero/poses/stage.json'))['pet']['dog']
import doglib; from doglib import *
from posekit import *
from mathutils.bvhtree import BVHTree
from mathutils import Vector
drig, _, old = load_rig(src == 'old')
if src != 'old':
    if src.endswith('.blend'):
        with bpy.data.libraries.load(src, link=False) as (a, b): b.objects = [n for n in a.objects]
        old = [o for o in b.objects if o is not None and o.type == 'MESH']
        for o in old:
            bpy.context.scene.collection.objects.link(o)
            for m in list(o.modifiers):
                if m.type == 'ARMATURE': o.modifiers.remove(m)
            o.parent = drig; m = o.modifiers.new('Armature', 'ARMATURE'); m.object = drig
    else:
        before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=src); new = [o for o in bpy.data.objects if o not in before]; old = [o for o in new if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
        for o in old:
            for m in o.modifiers:
                if m.type == 'ARMATURE': m.object = drig
def imp(n, f): sp = importlib.util.spec_from_file_location(n, f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
imp('dc', dclips).add_clips(drig, ['pet']); dog_pet = bpy.data.actions['pet']; dog_pet.name = 'dog_pet'
with bpy.data.libraries.load(W + '/rig.blend', link=False) as (a, b): b.objects = ['hero_rig']
prig = b.objects[0]; bpy.context.scene.collection.objects.link(prig)
with bpy.data.libraries.load(W + '/hands.blend', link=False) as (a, b): b.objects = list(a.objects)
hh = [o for o in b.objects if o.type == 'MESH']
for o in hh: bpy.context.scene.collection.objects.link(o); o.parent = prig; m = o.modifiers.new('Armature', 'ARMATURE'); m.object = prig
pm = imp('pm', mod); pm.add_clips(prig, ['pet']); man_pet = next(a for a in bpy.data.actions if a.name.startswith('pet')); 
def act(r, a):
    r.animation_data.action = a
    if a.slots: r.animation_data.action_slot = a.slots[0]
act(drig, dog_pet); act(prig, man_pet); skip = ('icosphere', 'harness', 'collar', 'ring', 'bow', 'eye', 'nose', 'mouth'); coat = [o for o in old if not any(k in ' '.join([o.name] + [s.material.name for s in o.material_slots if s.material]).lower() for k in skip)]
gn = {}; H = max(hh, key=lambda o: len(o.data.vertices)); gn = {g.index: g.name for g in H.vertex_groups}; sel = {}
for v in H.data.vertices:
    g = max(v.groups, key=lambda g: g.weight, default=None)
    if g and gn[g.group].endswith('_r') and gn[g.group].startswith(('hand', 'index', 'middle', 'ring', 'pinky', 'thumb')): sel.setdefault(gn[g.group], []).append(v.index)
R = np.array(rot(Z, stage['yaw'])); off = np.array([stage['x'], -stage['z'], -pm.SOLE]); tot = {}
print('coat', [(o.name, len(o.data.vertices)) for o in coat], 'stage', stage); rows = []
for f in range(0, 72, 3):
    fd = (f + DT * 30) % 72; bpy.context.scene.frame_set(int(fd), subframe=fd - int(fd)); dg = bpy.context.evaluated_depsgraph_get(); V = []; F = []
    for o in coat: e = o.evaluated_get(dg); me = e.to_mesh(); n = len(V); V += [o.matrix_world @ v.co for v in me.vertices]; F += [[n + i for i in q.vertices] for q in me.polygons]; e.to_mesh_clear()
    t = BVHTree.FromPolygons(V, F); bpy.context.scene.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); e = H.evaluated_get(dg); me = e.to_mesh(); co = np.array([H.matrix_world @ v.co for v in me.vertices]); e.to_mesh_clear(); co = (co - off) @ R; line = []
    for g in sorted(sel):
        d = []
        for i in sel[g]:
            c, nn, _, dist = t.find_nearest(Vector(co[i].tolist())); d.append(dist if (Vector(co[i].tolist()) - c).dot(nn) >= 0 else -dist)
        line.append((g, min(d)))
    rows.append((f, dict(line))); 
names = ['hand_r'] + ['%s_%02d_r' % (g, j) for g in ('index', 'middle', 'ring', 'pinky', 'thumb') for j in (1, 2, 3)]
print('mm to the coat (negative = inside)'); print('frame ' + ' '.join(n.replace('_r', '').replace('_0', '')[:7].rjust(7) for n in names))
for f, d in rows: print('%5d ' % f + ' '.join('%7.0f' % (1000 * d[n]) for n in names))
