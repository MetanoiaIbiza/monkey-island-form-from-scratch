# makes work/rig.blend (person rig with idle/walk/run, no body), work/rig.json (rest data, limb thickness measured on the body mesh) and work/hands.blend (skin of the two hands)
import sys, json; sys.path.insert(0, '/tmp/vedra/hero')
from herolib import *
P = S + '/hero/poses/work'
h, rig = make_player(face=False)
co = eval_co(h); vg = h.vertex_groups['body'].index
bones = {b.name: dict(head=list(b.head_local), tail=list(b.tail_local), parent=b.parent.name if b.parent else None, m=[list(r) for r in b.matrix_local]) for b in rig.data.bones}
gn = {g.index: g.name for g in h.vertex_groups}; dom = {}
for v in h.data.vertices:
    gs = [(g.weight, gn[g.group]) for g in v.groups]
    if not any(gn[g.group] == 'body' for g in v.groups): continue
    b = [(w, n) for w, n in gs if n in bones]
    if b: dom.setdefault(max(b)[1], []).append(v.index)
thick = {}
kids = {n: [m for m in bones if bones[m]['parent'] == n] for n in bones}
for n, ids in dom.items():
    a = np.array(bones[n]['head']); e = np.array(bones[n]['tail']); d = e - a; L = np.linalg.norm(d); d = d / L; q = co[ids] - a; t = q @ d; r = np.linalg.norm(q - np.outer(t, d), axis=1); rows = []
    for k in range(8):
        s = (t > L * k / 8) & (t <= L * (k + 1) / 8)
        if s.sum() > 3: rows.append([round((k + .5) / 8, 3), round(float(np.median(r[s])), 4), round(float(r[s].max()), 4)])
    thick[n] = dict(len=float(L), rows=rows, lo=co[ids].min(0).tolist(), hi=co[ids].max(0).tolist())
retarget(rig)
body = co[[i for ids in dom.values() for i in ids]]
json.dump(dict(bones=bones, thick=thick, zmin=float(body[:, 2].min()), zmax=float(body[:, 2].max())), open(P + '/rig.json', 'w'), indent=0)
# ---------- only the hands: mesh for fit_hand.py and touch.py
import bmesh; bake_body(h); h.data.materials.clear(); limit_weights(h, rig); gn = {g.index: g.name for g in h.vertex_groups}; ok = {v.index for v in h.data.vertices if v.groups and gn[max(v.groups, key=lambda g: g.weight).group].startswith(('hand_', 'index_', 'middle_', 'ring_', 'pinky_', 'thumb_'))}
bm = bmesh.new(); bm.from_mesh(h.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in ok], context='VERTS'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bm.to_mesh(h.data); bm.free(); h.name = h.data.name = 'hands'; h.parent = None
for m in list(h.modifiers): h.modifiers.remove(m)
bpy.data.libraries.write(P + '/hands.blend', {h}); print('hands', len(h.data.vertices), 'vertices')
bpy.data.objects.remove(h, do_unlink=True)
for o in list(bpy.data.objects):
    if o is not rig: bpy.data.objects.remove(o, do_unlink=True)
for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
bpy.ops.wm.save_as_mainfile(filepath=P + '/rig.blend')
for n, b in bones.items(): print(n.ljust(14), 'p', str(b['parent']).ljust(12), 'head', np.round(b['head'], 3), 'tail', np.round(b['tail'], 3))
print('body z', body[:, 2].min(), body[:, 2].max())
