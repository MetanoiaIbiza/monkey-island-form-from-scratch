"""step 7 (Blender): meshes + weights + materials + lid bones -> dog.blend, dog.gltf.json with webp textures"""
import sys; sys.path.insert(0, '/tmp/vedra/hero/dog'); from doglib import *
A = S + '/hero/dog/A'; OUT = os.environ.get('OUT', S + '/hero/out/dog'); os.makedirs(os.path.dirname(OUT), exist_ok=True); C_ = A + ('/cache/' if os.path.exists(A + '/cache/parts.npz') else '/final/')      # arrays of the last build in cache/, otherwise the finished ones kept in final/
rig, clips, _ = load_rig(); z = np.load(C_ + 'mesh.npz'); uv = np.load(C_ + 'uv.npz')['uv']; W = np.load(C_ + 'weights.npz'); PZ = np.load(C_ + 'parts.npz'); lidc = np.load(C_ + 'lids.npz')
[bpy.data.materials.remove(m) for m in list(bpy.data.materials)]; [bpy.data.images.remove(i) for i in list(bpy.data.images)]                                # the names must stay free of .001
# two more bones: eyelids, children of the head
bpy.context.view_layer.objects.active = rig; rig.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); mi = rig.matrix_world.inverted()
for k in 'LR': e = rig.data.edit_bones.new('lid.' + k); e.head = mi @ Vector(lidc[k]); e.tail = mi @ Vector(lidc[k] + np.array([0, -.02, 0])); e.parent = rig.data.edit_bones['head']; e.use_connect = False; e.use_deform = True
bpy.ops.object.mode_set(mode='OBJECT'); [setattr(pb, 'rotation_mode', 'QUATERNION') for pb in rig.pose.bones]

def material(name, c=None, n=None, orm=None, rough=.5, metal=0., col=(1, 1, 1), ns=1.):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = [x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'][0]; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Base Color'].default_value = (*col, 1)
    def img(f, data): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{A}/tex/{f}.png'); t.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return t
    if c: nt.links.new(img(c, 0).outputs['Color'], b.inputs['Base Color'])
    if n: q = nt.nodes.new('ShaderNodeNormalMap'); q.inputs['Strength'].default_value = ns; nt.links.new(img(n, 1).outputs['Color'], q.inputs['Color']); nt.links.new(q.outputs['Normal'], b.inputs['Normal'])
    if orm:
        t = img(orm, 1); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(t.outputs['Color'], sp.inputs['Color']); nt.links.new(sp.outputs['Green'], b.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], b.inputs['Metallic']); g = bpy.data.node_groups.get('glTF Material Output')
        if g is None: g = bpy.data.node_groups.new('glTF Material Output', 'ShaderNodeTree'); g.interface.new_socket('Occlusion', in_out='INPUT', socket_type='NodeSocketFloat')
        gn = nt.nodes.new('ShaderNodeGroup'); gn.node_tree = g; nt.links.new(sp.outputs['Red'], gn.inputs['Occlusion'])
    return m
def obj(name, mat, V, T, UVc, N, Wm, bones):
    """UVc per face corner"""
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], T.tolist()); me.update(); l = me.uv_layers.new(name='UVMap'); l.data.foreach_set('uv', UVc.astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', np.ones(len(T), bool)); me.normals_split_custom_set_from_vertices(N.tolist()); me.materials.append(mat); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    for j, b in enumerate(bones):
        i = np.flatnonzero(Wm[:, j] > 0)
        if len(i):
            g = o.vertex_groups.new(name=b); w = Wm[i, j]; one = w > .9999
            if one.any(): g.add(i[one].tolist(), 1., 'REPLACE')
            for a, q in zip(i[~one].tolist(), w[~one].tolist()): g.add([a], q, 'REPLACE')
    bind(o, rig); return o
def part(n):
    k = [x for x in PZ.files if x.startswith(n + '|')][0].rsplit('|', 1)[0]; return k.split('|')[1], *(PZ[f'{k}|{q}'] for q in ('V', 'T', 'UV', 'N', 'W'))
PB = [str(b) for b in PZ['bones']]; WB = [str(b) for b in W['names']]
# coat = body + claws + eyelids in one mesh
CV, CT, CB = z['CV'], z['CT'], z['CB']; r = np.load(C_ + 'claw_uv.npz')['r']; nc = 16; cu = np.array([(r[0] + r[2] * .44 * ((i % 5) / 4 if i < 15 else .5), r[1] + r[3] * min(i // 5, 3) / 3) for i in range(nc)]); cuv = np.tile(cu, (len(CV) // nc, 1)); cn = np.zeros_like(CV); fn = np.cross(CV[CT[:, 1]] - CV[CT[:, 0]], CV[CT[:, 2]] - CV[CT[:, 0]]); [np.add.at(cn, CT[:, j], fn) for j in range(3)]; cn /= np.linalg.norm(cn, axis=1, keepdims=True) + 1e-12
_, LV, LT, LU, LN, LW = part('lids'); w0 = np.zeros((len(z['V']), len(PB))); w0[:, [PB.index(b) for b in WB]] = W['W']; w1 = np.zeros((len(CV), len(PB))); w1[np.arange(len(CV)), [PB.index(str(b)) for b in CB]] = 1
a, b = len(z['V']), len(z['V']) + len(CV); VV = np.concatenate([z['V'], CV, LV]); TT = np.concatenate([z['T'], CT + a, LT + b]); UU = np.concatenate([uv, cuv[CT], LU[LT]]); objs = [obj('dog_coat', material('dog_coat', 'coat_c', 'coat_n', 'coat_orm'), VV, TT, UU, np.concatenate([z['N'], cn, LN]), np.concatenate([w0, w1, LW]), PB)]
wn = np.zeros((len(z['NV']), len(PB))); wn[:, PB.index('head')] = 1; objs.append(obj('dog_nose', material('dog_nose', 'nose_c', 'nose_n', 'nose_orm'), z['NV'], z['NT'], np.load(C_ + 'nose_uv.npz')['uv'], z['NN'], wn, PB))
MATS = dict(dog_eye=dict(c='eyes', rough=.10), dog_collar=dict(c='collar_c', n='collar_n', rough=.46), dog_ring=dict(rough=.26, metal=.88, col=(.80, .80, .81)), dog_bow=dict(c='bow_c', n='bow_n', rough=.40, metal=.30))
for n in ('eyes', 'collar', 'ring', 'bow'): mt, PV, PT, PU, PN, PW = part(n); objs.append(obj(mt, material(mt, **MATS[mt]), PV, PT, PU[PT], PN, PW, PB))
tris = {o.name: len(o.data.polygons) for o in objs}; print('triangles', tris, sum(tris.values()))
mats = dict(dog_coat=dict(maxTex=2048, maxNormal=1024, q=88), dog_eye=dict(maxTex=1024, q=90), dog_nose=dict(maxTex=512, maxNormal=512))
import importlib.util; sp_ = importlib.util.spec_from_file_location('dogclips', S + '/hero/dog/clips.py'); mc = importlib.util.module_from_spec(sp_); sp_.loader.exec_module(mc); sys.path.insert(0, A); import sitfix; sitfix.add(mc, rig)      # the shared clips with small corrections (see sitfix.py)
export_dog(objs, rig, OUT, mats)
for a_ in bpy.data.actions: a_.use_fake_user = True
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=OUT + '.blend', compress=True); print('saved', os.path.getsize(OUT + '.blend') // 1024, 'KB')
