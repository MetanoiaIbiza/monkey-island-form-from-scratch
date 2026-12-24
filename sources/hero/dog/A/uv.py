"""step 3 (Blender): unwraps the coat along the seams of step 2 and packs the islands with more texels on head, ears and paws -> cache/uv.npz"""
import sys; sys.path.insert(0, '/tmp/vedra/hero/dog'); import bpy, numpy as np
A = '/tmp/vedra/hero/dog/A'; z = np.load(A + '/cache/mesh.npz'); V, T, L, E, seam = z['V'], z['T'], z['L'], z['E'], z['seam']
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
me = bpy.data.meshes.new('c'); me.from_pydata(V.tolist(), [], T.tolist()); me.update(); o = bpy.data.objects.new('c', me); bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
key = {(int(a), int(b)) for a, b in E[seam]}
for e in me.edges: a, b = e.vertices; e.use_seam = (min(a, b), max(a, b)) in key
me.uv_layers.new(name='UVMap'); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.unwrap(method='ANGLE_BASED', fill_holes=True, margin=.002)
try: bpy.ops.uv.minimize_stretch(fill_holes=True, blend=.0, iterations=60)
except Exception as e: print('minimize_stretch', e)
bpy.ops.object.mode_set(mode='OBJECT'); uv = np.empty(len(T) * 6, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 3, 2).astype(float); assert all(tuple(p.vertices) == tuple(t) for p, t in zip(me.polygons, T))
ar3 = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1) / 2; d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]; aru = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]) / 2
DENS = {0: 1.0, 1: 2.05, 2: 1.45, 3: .95, 4: 1.45, 5: .95, 6: 1.05, 7: 1.05, 8: .95, 9: .95, 10: .85, 11: .55, 12: .55, 13: .55, 14: .55}
for l, d in DENS.items():
    m = L == l
    if m.any(): k = d * np.sqrt(ar3[m].sum() / aru[m].sum()); uv[m] = (uv[m] - uv[m].reshape(-1, 2).mean(0)) * k
me.uv_layers[0].data.foreach_set('uv', uv.astype(np.float32).ravel()); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=True, rotate_method='ANY', scale=True, margin_method='FRACTION', margin=.0035, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
u2 = np.empty(len(T) * 6, np.float32); me.uv_layers[0].data.foreach_get('uv', u2); uv = u2.reshape(-1, 3, 2).astype(float); d1, d2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]; sg = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]; aru = np.abs(sg) / 2
print('uv range', uv.min().round(4), uv.max().round(4), 'fill', aru.sum().round(3), 'flipped faces', int((np.sign(sg) != np.sign(np.median(sg))).sum()))
for l in np.unique(L): m = L == l; r = np.sqrt(aru[m] / ar3[m]) * 2048 / 1000; print(l, 'px per mm', np.percentile(r, [2, 50, 98]).round(2))
np.savez(A + '/cache/uv.npz', uv=uv)
from PIL import Image, ImageDraw
W = 1100; im = Image.new('RGB', (W, W), (30, 30, 34)); dr = ImageDraw.Draw(im); pal = [(170, 160, 150), (140, 190, 180), (200, 150, 110), (110, 140, 200), (200, 170, 110), (110, 170, 200), (170, 210, 140), (210, 170, 210), (140, 170, 210), (210, 210, 140), (140, 210, 210)] + [(120, 120, 120)] * 4
for t, l in zip(uv, L): dr.polygon([(p[0] * W, (1 - p[1]) * W) for p in t], fill=pal[l], outline=(60, 60, 66))
im.save(A + '/cache/uv.jpg', quality=90)      # only to look at
