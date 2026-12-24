# writes clothes.blend, mats.json and hide.json from the finished parts in tmp/
from fin import *
t0 = time.time(); C = Ctx(); B = C.B; H.clear(); PARTS = ('tee', 'shirt', 'straps', 'chain', 'trousers', 'boots'); MAT = dict(tee=dict(rough=.97), shirt=dict(rough=.80), straps=dict(orm=1), chain=dict(orm=1), trousers=dict(orm=1), boots=dict(orm=1)); objs, tris = [], {}; J = lambda n: HERE + '/tex/' + n
for nm in PARTS:
    d = np.load(f'tmp/fin_{nm}.npz'); V, T, TU, NC, W = d['V'], d['T'], d['TU'], d['NC'], d['W']; f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); ok = np.linalg.norm(f, axis=1) > 1e-11; T, TU, NC = T[ok], TU[ok], NC[ok]; us = np.unique(T); re = np.full(len(V), -1); re[us] = np.arange(len(us)); V, W, T = V[us], W[us], re[T]
    me = bpy.data.meshes.new('hero_' + nm); me.from_pydata(V.tolist(), [], T.tolist()); assert len(me.polygons) == len(T); o = bpy.data.objects.new('hero_' + nm, me); bpy.context.scene.collection.objects.link(o); uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', TU.astype('f4').ravel()); me.polygons.foreach_set('use_smooth', np.ones(len(T), bool)); n = nrm(NC).reshape(-1, 3); bad = ~np.isfinite(n).all(1) | (np.linalg.norm(n, axis=1) < .5); n[bad] = np.repeat(nrm(f[ok]), 3, 0)[bad]; me.normals_split_custom_set(n.tolist())
    for k, b in enumerate(B.bones):
        i = np.where(W[:, k] > 0)[0]
        if len(i):
            g = o.vertex_groups.new(name=b)
            for j in i: g.add([int(j)], float(W[j, k]), 'REPLACE')
    p = MAT[nm]; m = H.image_material('hero_' + nm, J(nm + '_c.png'), p.get('rough', 1.), 0., J(nm + '_n.png')); nt = m.node_tree; bs = [x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'][0]
    if 'orm' in p: bs.inputs['Metallic'].default_value = 1.; t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(J(nm + '_orm.png'), check_existing=True); t.image.colorspace_settings.name = 'Non-Color'; se = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(t.outputs['Color'], se.inputs['Color']); nt.links.new(se.outputs['Green'], bs.inputs['Roughness']); nt.links.new(se.outputs['Blue'], bs.inputs['Metallic'])
    me.materials.append(m); objs.append(o); tris[nm] = len(T)
for im in bpy.data.images:
    if im.source == 'FILE': im.pack()
bpy.data.libraries.write(HERE + '/clothes.blend', set(objs), fake_user=True); print('tris', tris, 'sum', sum(tris.values()), round(time.time() - t0, 1))
json.dump({'hero_shirt': dict(doubleSided=True, maxTex=2048, maxNormal=1024, q=86), 'hero_tee': dict(doubleSided=True, maxTex=1024, maxNormal=512), 'hero_straps': dict(maxTex=512, maxNormal=512), 'hero_chain': dict(maxTex=512, maxNormal=512), 'hero_trousers': dict(maxTex=1024, maxNormal=1024), 'hero_boots': dict(maxTex=1024, maxNormal=1024)}, open('mats.json', 'w'), indent=1)
# ---------------------------------------------------------------- covered skin
P = C.posed; vn = vert_normals(P, B.tri); load_ = lambda nm: (lambda q: (q['V'], q['T']))(np.load(f'tmp/pose_{nm}.npz')); tr = np.load('tmp/fin_trousers.npz'); bo = np.load('tmp/fin_boots.npz'); up_, lo_ = [load_('shirt'), load_('tee')], [(tr['V'], tr['T']), (bo['V'], bo['T'])]
ids = np.where(B.isbody)[0]; E = np.concatenate([B.tri[:, [0, 1]], B.tri[:, [1, 2]], B.tri[:, [2, 0]]]); E = np.unique(np.sort(E, 1), axis=0); L_ = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1); G = sparse.csr_matrix((np.r_[L_, L_], (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(len(P), len(P))); D = np.concatenate([[[0, 0, 1.]], [[.55 * np.cos(a), .55 * np.sin(a), .835] for a in np.arange(8) * np.pi / 4]])
def covered(parts, far, sel):
    V = np.concatenate([p[0] for p in parts]); off = np.cumsum([0] + [len(p[0]) for p in parts]); T = np.concatenate([p[1] + k for p, k in zip(parts, off)]); bv = bvh_of(V, T); out = np.zeros(len(P), bool)
    for i in np.where(sel)[0]:
        n = vn[i]; a = np.array([0, 1., 0]) if abs(n[0]) > .8 else np.array([1., 0, 0]); X = nrm(np.cross(n, a)); Y = np.cross(n, X); o = P[i] - n * .004; out[i] = all(bv.ray_cast(tuple(o), tuple(q[0] * X + q[1] * Y + q[2] * n), far)[0] is not None for q in D)
    return out
from scipy.sparse.csgraph import dijkstra
def erode(c, dist):
    """keep a margin of skin inside every opening (distance along the skin)"""
    src = np.where(B.isbody & ~c)[0]; d = dijkstra(G, indices=src, min_only=True); return c & (d > dist)
hand = B.W[:, [i for b, i in B.bi.items() if b.split('_')[0] in ('lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb')]].sum(1); along, alim = arm_along(C.M, B, P); D = np.concatenate([[[0, 0, 1.]], [[.2 * np.cos(a), .2 * np.sin(a), .98] for a in np.arange(4) * np.pi / 2]])
up_sel = B.isbody & (hand < .5) & (P[:, 2] > .98) & ~((C.wa > .5) & (along > alim)); isl = covered(up_, .10, up_sel & (C.wh < .85)); isl = isl | (up_sel & (C.wh < .02)) | (up_sel & (C.wa > .4))          # inside of the armpit and sides: always covered
te_ = np.load('tmp/pose_tee.npz'); rg_, in_ = te_['ring'], te_['inn']; near = up_sel & (P[:, 2] > 1.38) & (C.wa < .6); d_, k_ = cKDTree(rg_).query(P); side_ = ((P - rg_[k_]) * in_[k_]).sum(1); dep = np.where(side_ < 0, d_, -d_); isl = np.where(near & (d_ < .06), dep > .007, isl); bt = B.tri[(near & (d_ < .06))[B.tri].all(1)]; far_ = np.zeros(len(P)); np.maximum.at(far_, bt.ravel(), np.repeat(dep[bt].max(1), 3)); isl |= near & (d_ < .06) & (dep > .0025) & (far_ > .0185)       # neck: skin is kept for a few mm below the upper edge of the ribbed band, whole triangles only
D = np.concatenate([[[0, 0, 1.]], [[.55 * np.cos(a), .55 * np.sin(a), .835] for a in np.arange(8) * np.pi / 4]])
com = covered(lo_, .16, B.isbody & (C.wa < .3) & (P[:, 2] < 1.03)); com |= B.isbody & (C.wa < .3) & (P[:, 2] < .95); com = erode(com, .016)
out = dict(island=[int(i) for i in np.where(isl)[0]], common=[int(i) for i in np.where(com)[0]]); json.dump(out, open('hide.json', 'w')); rest = B.isbody & ~isl & ~com; print('hidden: island', len(out['island']), 'common', len(out['common']), 'visible', int(rest.sum()), 'torso skin left', int((rest & (C.wa < .3) & (C.wh < .3)).sum()), round(time.time() - t0, 1))
