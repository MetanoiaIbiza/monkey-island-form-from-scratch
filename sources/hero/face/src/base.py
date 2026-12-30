# base.py: the body mesh of the player with the point numbers of the body library, for face.py. Needs Blender as a Python module and MPFB (sources/hero/fetch.sh). Writes wip/base.npz
#   co (all points, helpers included, metres, game axes: x own left, y up, z forward), face4 (faces, -1 = no 4th corner), groups (helper parts), ids kept in the game body, uv
# Only numbers are written, no picture and no file of the plain body.
import os, sys; A = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); H = os.environ.get('HERO', '/tmp/vedra/hero'); HEAD = os.environ.get('HEAD_SHAPE', '/tmp/vedra/hero/heads/A/head_shape.npz')
sys.path.insert(0, H); from herolib import *
h, rig = make_base(); base = eval_co(h); z = np.load(HEAD); co = base.copy(); co[z['ids']] += z['off']; me = h.data
G = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1)      # Blender -> game
f = np.full((len(me.polygons), 4), -1); [f.__setitem__((p.index, slice(0, len(p.vertices))), list(p.vertices)) for p in me.polygons]
names = [g.name for g in h.vertex_groups]; grp = {n: [] for n in names if n.startswith(('helper', 'joint', 'body', 'Mouth', 'mouth', 'lips', 'Lips', 'teeth', 'tongue', 'eye', 'Eye', 'head', 'neck')) or 'lash' in n or 'nail' in n}
w = {}
for v in me.vertices:
    for g in v.groups:
        n = names[g.group]
        if n in grp: grp[n].append(v.index)
        w.setdefault(n, []).append((v.index, g.weight))
uv = me.uv_layers[0].data; lo = np.array([[uv[i].uv[0], uv[i].uv[1], me.loops[i].vertex_index] for i in range(len(uv))])
bones = [b.name for b in rig.data.bones]; W = np.zeros((len(co), len(bones)), 'f4')
for k, n in enumerate(bones):
    for i, x in w.get(n, []): W[i, k] = x
np.savez_compressed(A + '/wip/base.npz', co=G(co), plain=G(base), face4=f, loop_uv=lo, bones=bones, W=W, off_ids=z['ids'], **{'g:' + k: np.array(v) for k, v in grp.items()})
print('points', len(co), 'faces', len(f), 'groups', {k: len(v) for k, v in grp.items()})
