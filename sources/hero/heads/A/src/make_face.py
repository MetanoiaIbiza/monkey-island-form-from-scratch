# make_face.py : head_shape.npz -> face.blend, the head of the player cut off at the neck, for looking at it and for changing it in Blender
#   mesh hero_face with the UV map of skin.png, the weights of all bones and the attribute base_id (vertex number in make_base). save_face.py writes a changed shape back. No other vertices may be added or deleted.
import sys; from paths import S, A; sys.path.insert(0, S + '/hero')
from herolib import *
import bmesh
h, rig = make_player(head=A); n = len(h.data.vertices); idx = bake_body(h); base = np.flatnonzero(idx >= 0); me = h.data
gn = {g.index: g.name for g in h.vertex_groups}; bones = {b.name for b in rig.data.bones}
def bone(v): return max(((g.weight, gn[g.group]) for g in v.groups if gn[g.group] in bones), default=(0, ''))[1]
keep = np.array([bone(v) in ('head', 'neck_01') for v in me.vertices]); a = me.attributes.new('base_id', 'INT', 'POINT'); a.data.foreach_set('value', base.astype('i4'))
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not keep[v.index]], context='VERTS'); bm.to_mesh(me); bm.free()
for m in list(h.modifiers): h.modifiers.remove(m)
h.parent = None; bpy.data.objects.remove(rig, do_unlink=True)
for g in list(h.vertex_groups):
    if g.name not in bones: h.vertex_groups.remove(g)
for k in list(h.keys()): del h[k]
h.name = me.name = 'hero_face'; me.materials.clear(); me.materials.append(image_material('hero_skin', A + '/skin.png', .66, normal=A + '/skin_normal.png'))
for p in me.polygons: p.use_smooth = True
bpy.ops.outliner.orphans_purge(do_recursive=True); out = sys.argv[1] if len(sys.argv) > 1 else A + '/face.blend'
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True, relative_remap=True); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True)
if os.path.exists(out + '1'): os.remove(out + '1')
print('face', len(me.vertices), 'vertices', len(me.polygons), 'faces', [i.filepath for i in bpy.data.images])
