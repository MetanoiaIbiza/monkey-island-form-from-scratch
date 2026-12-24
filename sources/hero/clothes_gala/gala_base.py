# Caches the bare numbers of the base body (positions, faces, weights, joints) so that the garment code can work in numpy only.
# python gala_base.py [--out tmp/base_fit.npz]
import sys, argparse
sys.path.insert(0, '/tmp/vedra/hero')
ap = argparse.ArgumentParser(); ap.add_argument('--out', default='/tmp/vedra/hero/clothes_gala/tmp/base_fit.npz'); a = ap.parse_args()
from herolib import *
t0 = time.time(); h, rig = make_player(face=False); co = eval_co(h).astype('f8'); n = len(co); print('base', time.time() - t0)
bones = [b.name for b in rig.data.bones]; bi = {b: i for i, b in enumerate(bones)}; W = np.zeros((n, len(bones)), 'f4'); grp = {g.index: g.name for g in h.vertex_groups}; others = {}
for v in h.data.vertices:
    for g in v.groups:
        nm = grp[g.group]
        if nm in bi: W[v.index, bi[nm]] = g.weight
        else: others.setdefault(nm, []).append(v.index)
F4 = [tuple(p.vertices) for p in h.data.polygons]; L = np.array([len(f) for f in F4]); print('faces', len(F4), np.bincount(L))
F = np.array([f if len(f) == 4 else (*f, f[2]) for f in F4], 'i4')
heads = np.array([rig.data.bones[b].head_local for b in bones]); tails = np.array([rig.data.bones[b].tail_local for b in bones]); mats = np.array([np.array(rig.data.bones[b].matrix_local) for b in bones]); par = np.array([bi[rig.data.bones[b].parent.name] if rig.data.bones[b].parent else -1 for b in bones])
uv = np.zeros((n, 2)); ul = h.data.uv_layers.active
for p in h.data.polygons:
    for li, vi in zip(p.loop_indices, p.vertices): uv[vi] = ul.data[li].uv
np.savez_compressed(a.out, co=co, F=F, L=L, W=W, bones=np.array(bones), heads=heads, tails=tails, mats=mats, par=par, uv=uv, gnames=np.array(list(others)), **{'g_' + k: np.array(v, 'i4') for k, v in others.items()})
print('groups', {k: len(v) for k, v in others.items()}); print('bones', bones)
for b in bones: print(b, np.round(rig.data.bones[b].head_local, 3), np.round(rig.data.bones[b].tail_local, 3))
print(round(time.time() - t0, 1), 's')
