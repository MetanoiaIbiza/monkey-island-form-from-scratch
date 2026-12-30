# gl.py: reads what unpack.mjs wrote. M = Model(folder); M['hero_skin'] -> part with pos (metres), nor, uv (real picture uv), uvn, tri, joints (names), wt
import json, numpy as np
class Part: pass
class Model:
    def __init__(s, d):
        j = json.load(open(d + '/parts.json')); raw = open(d + '/parts.bin', 'rb').read(); s.joints = j['joints']; s.nodes = j['nodes']; s.j = j; s.arr = j['arrays']; s.raw = raw; s.parts = []
        for q in j['parts']:
            p = Part(); p.__dict__.update(q); i = q['id']; g = lambda k: s.get('%d/%s' % (i, k)); p.P = g('POSITION'); p.pos = p.P.astype(float) * np.array(q['scale']) + np.array(q['translation']); p.N = g('NORMAL'); n = p.N.astype(float); p.nor = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
            p.T = g('TEXCOORD_0') if '%d/TEXCOORD_0' % i in s.arr else None; t = p.T.astype(float) / 65535 if p.T is not None else None
            f = lambda x: None if t is None else t * np.array(x['scale']) + np.array(x['offset']) if x else t
            p.uv0 = t; p.uvp = f(q['uv']); p.uvnp = f(q['uvn']); p.J = g('JOINTS_0'); p.W = g('WEIGHTS_0'); p.wt = p.W.astype(float) / 255; p.tri = g('idx').reshape(-1, 3).astype(int); s.parts.append(p)
    def get(s, k): a = s.arr[k]; return np.frombuffer(s.raw, dtype=np.dtype('<' + a['dt']), count=a['shape'][0] * a['shape'][1], offset=a['off']).reshape(a['shape'])
    def all(s, name): return [p for p in s.parts if p.material == name]
    def __getitem__(s, name): return s.all(name)[0]
def comps(n, tri, weld=None):
    """connected pieces: label per vertex. weld = positions: points at the same place count as one"""
    import scipy.sparse as sp, scipy.sparse.csgraph as cg
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]]]); 
    if weld is not None: _, inv = np.unique(np.round(weld, 6), axis=0, return_inverse=True); inv = inv.ravel(); first = np.full(inv.max() + 1, -1); first[inv[::-1]] = np.arange(n)[::-1]; e = np.concatenate([e, np.stack([np.arange(n), first[inv]], 1)])
    return cg.connected_components(sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)[1]
