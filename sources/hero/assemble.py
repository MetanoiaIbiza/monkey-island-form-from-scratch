# python assemble.py --out out/hero_A [--head heads/A] [--clothes clothes_island clothes_gala] [--parts more.blend] [--noanim] [--ratio 1] [--nopack]
#   <head>/head_shape.npz (shape of head and neck)   <head>/head.blend (eyes, lashes, brows, beard, hair)   <head>/skin.png, skin_normal.png (skin in MakeHuman UVs)   <head>/mats.json (material settings for pack.mjs)
#   <clothes>/clothes.blend   <clothes>/mats.json   <clothes>/hide.json {"island":[ids], "gala":[ids], "common":[ids]} = base mesh vertex ids (numbering of make_base, helpers included) whose skin is covered by that outfit / by both
import argparse
ap = argparse.ArgumentParser(); ap.add_argument('--out', required=True); ap.add_argument('--head'); ap.add_argument('--clothes', nargs='*', default=[]); ap.add_argument('--parts', nargs='*', default=[]); ap.add_argument('--noanim', action='store_true'); ap.add_argument('--ratio', default='1'); ap.add_argument('--err', default='0.005'); ap.add_argument('--nopack', action='store_true')
a = ap.parse_args()
from herolib import *
t0 = time.time(); J = lambda p: json.load(open(p)) if p and os.path.exists(p) else {}
h, rig = make_player(head=a.head) if a.head else make_base()
if not a.noanim:
    retarget(rig)
    if os.path.exists(S + '/hero/poses/poses.py'):
        sys.path.insert(0, S + '/hero/poses'); import poses; poses.add_clips(rig)      # extra clips: crouch, pet, ...
idx = bake_body(h); skin = a.head + '/skin.png' if a.head and os.path.exists(a.head + '/skin.png') else None
h.data.materials.clear(); nrm = a.head + '/skin_normal.png' if a.head and os.path.exists(a.head + '/skin_normal.png') else None; h.data.materials.append(image_material('hero_skin', skin, .5, normal=nrm)); limit_weights(h, rig)
for p in h.data.polygons: p.use_smooth = True
hide = {}
for d in a.clothes:
    for k, v in J(d + '/hide.json').items():
        for kk in (('island', 'gala') if k == 'common' else (k,)): hide.setdefault(kk, set()).update(int(idx[i]) for i in v if idx[i] >= 0)
objs = [rig]
# split the skin: seen in both outfits / only with the island shirt / only with the white jacket
import bmesh
def part(name, keep):
    o = h.copy(); o.data = h.data.copy(); o.name = name; o.data.name = name; bpy.context.scene.collection.objects.link(o); bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep(f)], context='FACES'); n = len(bm.faces); bm.to_mesh(o.data); bm.free()
    if n:
        if name != 'skin': m = h.data.materials[0].copy(); m.name = 'hero_' + name; o.data.materials.clear(); o.data.materials.append(m)
        objs.append(o)
    else: bpy.data.objects.remove(o, do_unlink=True)
    print('  ', name, 'faces', n)
if not hide:      # no clothes yet: keep only head, neck and hands, never an undressed body
    gn = {g.index: g.name for g in h.vertex_groups}; dom = {v.index: gn[max(v.groups, key=lambda g: g.weight).group] if v.groups else '' for v in h.data.vertices}
    ok = {i for i, n in dom.items() if n in ('head', 'neck_01') or n.startswith(('hand_', 'index_', 'middle_', 'ring_', 'pinky_', 'thumb_'))}
    hide = {'island': set(dom) - ok, 'gala': set(dom) - ok}
cov = lambda f, k: k in hide and all(v.index in hide[k] for v in f.verts)
part('skin', lambda f: not cov(f, 'island') and not cov(f, 'gala')); part('skin_island', lambda f: not cov(f, 'island') and cov(f, 'gala')); part('skin_gala', lambda f: cov(f, 'island') and not cov(f, 'gala')); bpy.data.objects.remove(h, do_unlink=True)
files = [x for x in [a.head and a.head + '/head.blend', *[d + '/clothes.blend' for d in a.clothes], *a.parts] if x and os.path.exists(x)]
for f in files:
    for o in append_parts(f, rig): limit_weights(o, rig); objs.append(o)
mats = {}
for d in (a.head, *a.clothes): mats.update(J(d and d + '/mats.json'))
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True); tmp = os.path.abspath(a.out) + '_raw'; os.makedirs(tmp, exist_ok=True); export(tmp + '/hero.gltf', objs); json.dump(mats, open(tmp + '/mats.json', 'w'))
print('objects', [(o.name, len(o.data.polygons)) for o in objs[1:]], 'export', round(time.time() - t0, 1), 's')
if not a.nopack: subprocess.run(['node', S + '/npmtools/pack.mjs', tmp + '/hero.gltf', os.path.dirname(os.path.abspath(a.out)), os.path.basename(a.out), a.ratio, a.err, tmp + '/mats.json'], check=True)
