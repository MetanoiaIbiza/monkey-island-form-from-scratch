# save_face.py [face.blend] [out.npz] : takes the shape of a changed face.blend over into head_shape.npz. Vertices outside of face.blend (joints, eye sockets, shoulders) keep their old values.
#   Eyes, lashes, brows, beard and hair are separate meshes in head.blend: move them there as well if the skin below them has moved.
import sys; from paths import S, A; sys.path.insert(0, S + '/hero')
from herolib import *
src = sys.argv[1] if len(sys.argv) > 1 else A + '/face.blend'; out = sys.argv[2] if len(sys.argv) > 2 else A + '/head_shape.npz'
h, rig = make_base(); co = eval_co(h).astype('f8'); gi = h.vertex_groups['head'].index; hw = np.zeros(len(co))
for v in h.data.vertices:
    for g in v.groups:
        if g.group == gi: hw[v.index] = g.weight
z = np.load(A + '/head_shape.npz'); off = np.zeros((len(co), 3)); off[z['ids']] = z['off']; neck = np.zeros(len(co)); neck[z['ids']] = z['neck']; old = off.copy()
with bpy.data.libraries.load(src, link=False) as (a, b): b.objects = [x for x in a.objects if x.startswith('hero_face')]
f = b.objects[0]; me = f.data; n = len(me.vertices); ids = np.empty(n, 'i4'); me.attributes['base_id'].data.foreach_get('value', ids); p = np.empty(n * 3, 'f4'); me.vertices.foreach_get('co', p); p = p.reshape(-1, 3)
if len(set(ids.tolist())) != n or ids.max() >= len(co): raise SystemExit('face.blend has other vertices than the base mesh')
off[ids] = p - co[ids]; neck[ids] = 1 - hw[ids]; m = np.linalg.norm(off, axis=1) > 1e-6; k = np.flatnonzero(m)
np.savez_compressed(out, ids=k.astype('i4'), off=off[k].astype('f4'), neck=neck[k].astype('f4')); print('head shape', len(k), 'vertices, largest change against the old one', round(float(np.linalg.norm(off - old, axis=1).max()) * 1000, 4), 'mm')
