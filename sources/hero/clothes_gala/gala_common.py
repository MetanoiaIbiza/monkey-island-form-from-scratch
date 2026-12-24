# Trousers and boots of the other outfit folder (read only) without the island shirt -> tmp/common (for tests), trousers as collision body -> tmp/trousers.npz
import bpy, json, os
S = '/tmp/vedra'; I = S + '/hero/clothes_island'; O = S + '/hero/clothes_gala/tmp/common'; os.makedirs(O, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=I + '/clothes.blend')
for o in list(bpy.data.objects):
    if not o.name.startswith(('hero_trousers', 'hero_boots', 'hero_belt')): bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.outliner.orphans_purge(do_recursive=True); print([o.name for o in bpy.data.objects]); bpy.ops.wm.save_as_mainfile(filepath=O + '/clothes.blend', copy=True, compress=True)
h = json.load(open(I + '/hide.json')); json.dump({'common': h.get('common', [])}, open(O + '/hide.json', 'w')); m = json.load(open(I + '/mats.json')); json.dump({k: v for k, v in m.items() if k.startswith(('hero_trousers', 'hero_boots', 'hero_belt'))}, open(O + '/mats.json', 'w'))

import numpy as np
bones = [str(b) for b in np.load(S + '/hero/clothes_gala/tmp/base_fit.npz', allow_pickle=True)['bones']]; BI = {b: i for i, b in enumerate(bones)}; VV, FF, WW, n = [], [], [], 0
for o in bpy.data.objects:
    if o.type != 'MESH' or not o.name.startswith(('hero_trousers', 'hero_belt')): continue
    me = o.data; mw = np.array(o.matrix_world); V = np.array([v.co for v in me.vertices]) @ mw[:3, :3].T + mw[:3, 3]; W = np.zeros((len(V), len(bones))); gn = {g.index: g.name for g in o.vertex_groups}
    for v in me.vertices:
        for g in v.groups:
            if gn[g.group] in BI: W[v.index, BI[gn[g.group]]] = g.weight
    f = [tuple(p.vertices) for p in me.polygons]; VV.append(V); WW.append(W / np.maximum(W.sum(1, keepdims=True), 1e-9)); FF.append(np.array([[q[0], q[i], q[i + 1]] for q in f for i in range(1, len(q) - 1)]) + n); n += len(V)
np.savez_compressed(S + '/hero/clothes_gala/tmp/trousers.npz', V=np.concatenate(VV), F=np.concatenate(FF), W=np.concatenate(WW)); print('collision body', n)
