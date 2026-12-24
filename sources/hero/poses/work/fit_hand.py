# bends the fingers of the stroking hand frame by frame until their pads touch the coat; result goes into stroke.json ("fingers", "thumb") which poses.py reads.
# usage: fit_hand.py <poses module> <dog clips> <dog mesh: old | gltf | blend> <stage.json> <stroke.json (in/out)>
import sys, json, importlib.util; S = '/tmp/vedra'; W = S + '/hero/poses/work'; sys.path[:0] = [S + '/hero/dog', S + '/hero/poses']; mod, dclips, src, stagef, strokef = sys.argv[1:6]; stage = json.load(open(stagef))['pet']['dog']
from doglib import *
from posekit import *
from mathutils.bvhtree import BVHTree
from mathutils import Vector
def imp(n, f): sp = importlib.util.spec_from_file_location(n, f); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
drig, _, old = load_rig(src == 'old')
if src != 'old':
    if src.endswith('.blend'):
        with bpy.data.libraries.load(src, link=False) as (a, b): b.objects = [n for n in a.objects]
        old = [o for o in b.objects if o is not None and o.type == 'MESH']
    else: before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=src); old = [o for o in bpy.data.objects if o not in before and o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]
    for o in old:
        if o.name not in bpy.context.scene.collection.objects: bpy.context.scene.collection.objects.link(o)
        for m in list(o.modifiers):
            if m.type == 'ARMATURE': o.modifiers.remove(m)
        o.parent = drig; m = o.modifiers.new('Armature', 'ARMATURE'); m.object = drig
imp('dc', dclips).add_clips(drig, ['pet']); drig.animation_data.action = bpy.data.actions['pet']; drig.animation_data.action_slot = bpy.data.actions['pet'].slots[0]
skip = ('icosphere', 'harness', 'collar', 'ring', 'bow', 'eye', 'nose', 'mouth'); coat = [o for o in old if not any(k in ' '.join([o.name] + [s.material.name for s in o.material_slots if s.material]).lower() for k in skip)]
with bpy.data.libraries.load(W + '/rig.blend', link=False) as (a, b): b.objects = ['hero_rig']
prig = b.objects[0]; bpy.context.scene.collection.objects.link(prig)
with bpy.data.libraries.load(W + '/hands.blend', link=False) as (a, b): b.objects = list(a.objects)
H = max((o for o in b.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices)); pm = imp('pm', mod); sk = Skel(prig); f0, n0, a0 = pm.palm(sk, 'r'); FING = pm.FING
# thickness of the finger pads: how far the skin lies outside the bone line on the palm side
gn = {g.index: g.name for g in H.vertex_groups}; own = {}
for v in H.data.vertices:
    g = max(v.groups, key=lambda g: g.weight, default=None)
    if g: own.setdefault(gn[g.group], []).append(np.array(H.matrix_world @ v.co))
def seg(b): return sk.P0[b], sk.T0[b]
def padnormal(b, n): d = unit(sk.T0[b] - sk.P0[b]); return unit(n - d * (n @ d))
tn = unit(n0 * .8 + f0 * .3 - a0 * .5); PAD = {}
for g in FING + ('thumb',):
    for j in (1, 2, 3):
        b = '%s_%02d_r' % (g, j); n = padnormal(b, n0 if g != 'thumb' else tn); V = np.array(own.get(b, [sk.P0[b]])); PAD[b] = (n, max(.004, float(np.percentile((V - sk.P0[b]) @ n, 88))))
print('pads mm', {b: round(1000 * v[1], 1) for b, v in PAD.items()})
R = np.array(rot(Z, stage['yaw'])); off = np.array([stage['x'], -stage['z'], -pm.SOLE]); N = 72; TREE = []
for f in range(N):
    bpy.context.scene.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); V = []; F = []
    for o in coat: e = o.evaluated_get(dg); me = e.to_mesh(); k = len(V); V += [Vector((R @ np.array(o.matrix_world @ v.co) + off).tolist()) for v in me.vertices]; F += [[k + i for i in q.vertices] for q in me.polygons]; e.to_mesh_clear()
    TREE.append(BVHTree.FromPolygons(V, F))
def sd(f, x):
    c, n, _, d = TREE[f].find_nearest(Vector(x.tolist())); return d if (Vector(x.tolist()) - c).dot(n) >= 0 else -d
def pads(p, b, at=(.3, .65, 1.)):
    n, r = PAD[b]; D = p.D(b); return [p.at(b, lerp(sk.P0[b], sk.T0[b], s)) + D @ n * r * (1 if s < .9 or not b[-4:-2] == '03' else .8) for s in at]
def bent(p, k, q):
    """finger k with the bends q added to the rest pose (same formula as poses.fingers)"""
    g = FING[k]
    for j in range(len(q)):
        b = '%s_%02d_r' % (g, j + 1); d = unit(sk.T0[b] - sk.P0[b]); T = rot(np.cross(d, n0), q[j])
        if j == 0: T = rot(n0, -FANW[k]) @ T
        p.d.pop(b, None); p.add(b, T)
    for j in range(len(q), 3): p.d.pop('%s_%02d_r' % (g, j + 1), None)
FANW = [pm.PET_FAN[k] for k in range(4)]; GOAL = -.0015; LO, HI = (-30, -22, -16), (24, 30, 18)
def solve(p, f, k, h):
    q = []
    for j in range(3):
        b = '%s_%02d_r' % (FING[k], j + 1); best = HI[j]
        for a in range(LO[j], HI[j] + 1, 2):
            bent(p, k, q + [a]); d = min(sd(f, x) for x in pads(p, b))
            if d <= GOAL + h: best = a; break
        q.append(best if j == 0 or best < HI[j] else HI[j])
    bent(p, k, q); return q
def thumb(p, t):
    for j in (1, 2, 3): p.d.pop('thumb_%02d_r' % j, None)
    pm.thumb_turn(p, 'r', t)
def solve_thumb(p, f, h):
    """the thumb comes down from the open position beside the index finger until it touches"""
    best = None
    for op in range(46, -14, -3):
        thumb(p, (TH0[0], TH0[1], TH0[2], op)); d = min(sd(f, x) for b in ('thumb_02_r', 'thumb_03_r') for x in pads(p, b, (.2, .6, 1.)))
        if d <= GOAL + h: break
        best = op
    return best if best is not None else 46
TH0 = pm.TH; Q = np.zeros((N, 4, 3)); O = np.zeros(N); lifts = np.zeros(N)
for f in range(N):
    p = pm.pet_pose(sk, f / N, plain=True); h = p.touch[2]; lifts[f] = h
    for k in range(4): Q[f, k] = solve(p, f, k, min(h, .03))
    O[f] = solve_thumb(p, f, min(h, .03))
# smooth over time; bending less is the safe side, so the smallest bend nearby counts
def soft(a, w=1, s=1.9):
    a = np.min([np.roll(a, i, 0) for i in range(-w, w + 1)], 0); k = np.arange(-6, 7); g = np.exp(-(k / s) ** 2 / 2); g /= g.sum(); return sum(g[i] * np.roll(a, int(k[i]), 0) for i in range(len(k)))
def lowest(Q, O):
    r = []
    for f in range(N):
        p = pm.pet_pose(sk, f / N, plain=True); [bent(p, k, Q[f, k]) for k in range(4)]; thumb(p, (TH0[0], TH0[1], TH0[2], O[f])); r.append([min(sd(f, x) for j in (1, 2, 3) for x in pads(p, '%s_%02d_r' % (g, j))) for g in FING + ('thumb',)])
    return np.array(r) * 1000
free = np.array([[8., 14, 8], [11, 16, 9], [12, 17, 9], [12, 17, 9]]); w = np.clip((lifts - .02) / .05, 0, 1)[:, None, None]; Q2 = soft(Q * (1 - w) + free * w); O2 = -soft(-(O * (1 - w[:, 0, 0]) + 14 * w[:, 0, 0]))
L = lowest(Q2, O2); print('deepest point of each finger (mm, negative = in the coat) every 4th frame'); print('\n'.join('%4d h %4.0f  ' % (f, lifts[f] * 1000) + ' '.join('%6.1f' % v for v in L[f]) + '   bend1 ' + ' '.join('%4.0f' % v for v in Q2[f, :, 0]) + '  thumb %4.0f' % O2[f] for f in range(0, N, 4)))
d = json.load(open(strokef)); d['fingers'] = np.round(Q2, 2).tolist(); d['thumb'] = np.round(O2, 2).tolist(); json.dump(d, open(strokef, 'w')); print('fingers fitted: worst', L[lifts < .005].min(0).round(1), 'mean', L[lifts < .005].mean(0).round(1), 'largest change per frame', float(np.abs(np.diff(Q2, axis=0)).max().round(1)))
