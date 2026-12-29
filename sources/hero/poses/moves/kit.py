# kit: the bones of the player taken from the file of the game (game/assets/hero.gltf.json), so that the clips of this folder need neither MPFB nor fetch.sh. Used by air.py, wall.py and bake.py.
#   rig = load_rig()   an armature 'hero_rig' in rest pose, good for posekit.Skel(rig) and poses.py      sk = load_sk()   Skel with the exact numbers of the file
#   run_pose(sk)       first picture of the clip run (from run0.json, written by pack.mjs)
#   nodes(sk, pose)    local turn of every bone and place of the pelvis as the file wants them
# Blender axes as in posekit: x own left, -y forward, z up. G(x, y, z) turns a point of the game (x own left, y up, z forward) into them.
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
from posekit import *
import poses
GAME = os.path.abspath(os.path.join(HERE, '../../../../game/assets/hero.gltf.json')); FPS = 30
UP = np.array([[1., 0, 0], [0, 0, -1], [0, 1, 0]])                 # y up -> z up
LEAF = dict(ball=.054, head=.18, index_03=.022, middle_03=.024, ring_03=.022, pinky_03=.018, thumb_03=.027)     # length of the bones without a follower
def G(x, y, z): return np.array([x, -z, y], float)
def qmat(q): x, y, z, w = q; return np.array(Quaternion((w, x, y, z)).normalized().to_matrix(), float)
def rest():
    """[(name, parent, head, turn)] parents first"""
    g = json.load(open(GAME)); N = g['nodes']; out = []; joints = set(g['skins'][0]['joints'])
    def go(i, par, P, R):
        n = N[i]; p = P + R @ np.array(n.get('translation', (0, 0, 0)), float); r = R @ qmat(n.get('rotation', (0, 0, 0, 1))); out.append((n['name'], par, p, r))
        for k in n.get('children', []): go(k, n['name'], p, r)
    kids = {k for i in joints for k in N[i].get('children', [])}; root = [i for i in joints if i not in kids]; assert len(root) == 1; go(root[0], None, np.zeros(3), UP); return out
def load_rig():
    old = bpy.data.objects.get('hero_rig')
    if old: return old
    arm = bpy.data.armatures.new('hero_rig'); rig = bpy.data.objects.new('hero_rig', arm); bpy.context.scene.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT'); L = rest(); at = {n: p for n, _, p, _ in L}
    for n, par, p, r in L:
        b = arm.edit_bones.new(n); follow = [at[m] for m, q, _, _ in L if q == n and abs(unit(at[m] - p) @ r[:, 1]) > .999]; ln = np.linalg.norm(follow[0] - p) if follow else LEAF.get(n[:-2] if n[-2:] in ('_l', '_r') else n, .1)
        b.head = p.tolist(); b.tail = (p + r[:, 1] * ln).tolist(); m = Matrix(r.tolist()).to_4x4(); m.translation = p.tolist(); b.matrix = m; b.parent = arm.edit_bones[par] if par else None
    bpy.ops.object.mode_set(mode='OBJECT'); return rig
def exact(sk):
    for n, par, p, r in rest(): sk.T0[n] = p + r[:, 1] * np.linalg.norm(sk.T0[n] - sk.P0[n]); sk.P0[n] = p; sk.R0[n] = r
    return sk
def load_sk(): return exact(Skel(load_rig()))
def nodes(sk, p):
    """({bone: (x, y, z, w)}, place of the pelvis)"""
    W, Q = {}, {}
    for n in sk.names:
        par = sk.par[n]; D = W[n] = p.d.get(n, W[par] if par else I3)
        if par: q = to_q((W[par] @ sk.R0[par]).T @ D @ sk.R0[n]); Q[n] = (q.x, q.y, q.z, q.w)
    r = sk.par['pelvis']; return Q, (W[r] @ sk.R0[r]).T @ (p.pos('pelvis') - p.pos(r))
def from_nodes(sk, Q, T):
    """the other way round: pose out of the numbers of the file"""
    p = sk.pose(); W = {}
    for n in sk.names:
        par = sk.par[n]; R = qmat(Q[n]) if n in Q else (sk.R0[par].T @ sk.R0[n] if par else sk.R0[n]); W[n] = W[par] @ R if par else R; p.d[n] = W[n] @ sk.R0[n].T
    r = sk.par['pelvis']; p.move('pelvis', p.pos(r) + W[r] @ np.array(T, float) - p.pos('pelvis')); return p
def run_pose(sk): j = json.load(open(HERE + '/run0.json')); return from_nodes(sk, j['turn'], j['pelvis'])
