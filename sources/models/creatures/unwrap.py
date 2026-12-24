"""run with Blender's python: unwrap.py <dir> [angle] [margin]   reads U.npz (P, T, seam pairs or empty) -> writes UV.npy (per corner)"""
import bpy, sys, numpy as np, math
d = sys.argv[1]; ang = float(sys.argv[2]) if len(sys.argv) > 2 else 66; mar = float(sys.argv[3]) if len(sys.argv) > 3 else .006; z = np.load(d + '/U.npz'); P, T = z['P'], z['T']
bpy.ops.wm.read_factory_settings(use_empty=True); me = bpy.data.meshes.new('m'); me.from_pydata(P.tolist(), [], T.tolist()); ob = bpy.data.objects.new('m', me); bpy.context.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True); me.uv_layers.new(name='uv')
if len(z['seams']):
    s = {tuple(sorted(e)) for e in z['seams'].tolist()}
    for e in me.edges: e.use_seam = tuple(sorted(e.vertices)) in s
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
if len(z['seams']): bpy.ops.uv.unwrap(method='MINIMUM_STRETCH', fill_holes=True, iterations=30, no_flip=True)
else: bpy.ops.uv.smart_project(angle_limit=math.radians(ang), island_margin=mar, area_weight=.4, correct_aspect=False, scale_to_bounds=False)
bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method='FRACTION', margin=mar, shape_method='CONCAVE')
bpy.ops.object.mode_set(mode='OBJECT'); uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); np.save(d + '/UV.npy', uv.reshape(-1, 2)); print('islands ok', len(T))
