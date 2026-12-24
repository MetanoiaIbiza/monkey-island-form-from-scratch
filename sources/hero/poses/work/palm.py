# measures the palm and finger pads of the right hand on the base mesh (rest pose) -> palm.json
import sys, json; sys.path[:0] = ['/tmp/vedra/hero', '/tmp/vedra/hero/poses']
from herolib import *
from posekit import *
h, rig = make_player(face=False); co = eval_co(h).astype(float); sk = Skel(rig); gn = {g.index: g.name for g in h.vertex_groups}
hand = [v.index for v in h.data.vertices if any(gn[g.group] == 'body' for g in v.groups) and any(gn[g.group].endswith('_r') and gn[g.group].startswith(('hand', 'index', 'middle', 'ring', 'pinky')) and g.weight > .3 for g in v.groups)]
q = co[hand]; w, m, i, l = (sk.P0[n + '_r'] for n in ('hand', 'middle_01', 'index_01', 'pinky_01')); f = unit(m - w); a = unit(i - l); n = -unit(np.cross(f, a)); L = np.linalg.norm(m - w); out = {'len': L}
b = np.cross(n, f)     # across the palm
print('palm normal', n.round(3), 'finger dir', f.round(3), 'len', round(L, 3))
for t in (.2, .4, .6, .8, 1.0):
    c = w + f * L * t; r = q - c; s = (abs(r @ f) < .012) & (abs(r @ b) < .02); d = r[s] @ n; print('along', t, 'palm side', round(float(d.max()), 4), 'back side', round(float(d.min()), 4), 'half width', round(float(abs((r[(abs(r @ f) < .012)]) @ b).max()), 4))
c = w + f * L * .72; r = q - c; s = (abs(r @ f) < .012) & (abs(r @ b) < .02); d = float((r[s] @ n).max()); P = c + n * d; out['contact'] = P.tolist(); print('contact point', P.round(4), 'offset', round(d, 4))
for g in ('index', 'middle', 'ring', 'pinky'):
    tip = sk.T0[g + '_03_r']; j2 = sk.P0[g + '_02_r']; r = q - (j2 + tip) / 2; s = np.linalg.norm(r, axis=1) < .02; print(g, 'pad thickness', round(float((r[s] @ n).max()), 4), 'finger length', round(sum(sk.len(g + '_0%d_r' % k, g + '_0%d_r' % (k + 1)) for k in (1, 2)) + float(np.linalg.norm(sk.T0[g + '_03_r'] - sk.P0[g + '_03_r'])), 3))
json.dump(out, open(S + '/hero/poses/palm.json', 'w'))
