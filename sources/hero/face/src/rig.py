# rig.py: skeleton of the player out of the file of the game for the pose tools of sources/hero/poses, without Blender; and the bent model for quick pictures.
#   sk = load_sk()   posekit.Skel          skinner(M, sk)(pose) -> function for Fig.objs(skin=...)          Played(M).at(name, seconds) -> the same function for a clip as it stands in the file, .bones(name, seconds) -> place and turn of every bone
import os, sys, json, types, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(HERE); POSES = os.environ.get('POSES', '/tmp/vedra/hero/poses'); sys.dont_write_bytecode = True
sys.path[:0] = [HERE, HERE + '/stub', POSES, POSES + '/moves']
from posekit import *; import poses; from poses import *; import kit
UP = kit.UP; FPS = 30
class _B: pass
def load_sk():
    L = kit.rest(); at = {n: p for n, _, p, _ in L}; bones = {}; rig = types.SimpleNamespace(data=types.SimpleNamespace(bones=[]))
    for n, par, p, r in L:
        b = _B(); follow = [at[m] for m, q, _, _ in L if q == n and abs(unit(at[m] - p) @ r[:, 1]) > .999]; ln = np.linalg.norm(follow[0] - p) if follow else kit.LEAF.get(n[:-2] if n[-2:] in ('_l', '_r') else n, .1); b.name = n; b.parent = bones.get(par); b.head_local = p; b.tail_local = p + r[:, 1] * ln; b.matrix_local = types.SimpleNamespace(to_3x3=lambda r=r: r); bones[n] = b; rig.data.bones.append(b)
    return Skel(rig)
def skinner(M, sk):
    """points of the model in the pose p (game axes: y up, z forward)"""
    J = M.joints; idx = {n: i for i, n in enumerate(J)}
    def of(p):
        R = np.stack([UP.T @ p.D(n) @ UP for n in J]); H = np.stack([UP.T @ sk.P0[n] for n in J]); T = np.stack([UP.T @ p.pos(n) for n in J])
        def f(part, pos, nor):
            q = np.zeros_like(pos); m = np.zeros_like(nor)
            for k in range(4):
                j, w = part.J[:, k], part.wt[:, k:k + 1]; g = w[:, 0] > 0
                if not g.any(): continue
                q[g] += w[g] * ((R[j[g]] @ (pos[g] - H[j[g]])[..., None])[..., 0] + T[j[g]]); m[g] += w[g] * (R[j[g]] @ nor[g][..., None])[..., 0]
            return q, m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)
        return f
    return of
class Played:
    """clips exactly as the game plays them: read back from the packed file (unpack.mjs), straight line between keys, bones by the tree of the file"""
    def __init__(s, M):
        s.M = M; N = M.nodes; s.n = [n['name'] for n in N]; s.i = {n: k for k, n in enumerate(s.n)}; s.par = np.full(len(N), -1); s.ibm = M.get('ibm').astype(float).reshape(-1, 4, 4).transpose(0, 2, 1); s.j = [s.i[b] for b in M.joints]; s.clips = {c['name']: (q, c) for q, c in enumerate(M.j['clips'])}
        for k, n in enumerate(N):
            for c in n['c']: s.par[c] = k
        s.order = []; todo = [k for k in range(len(N)) if s.par[k] < 0]
        while todo: k = todo.pop(); s.order.append(k); todo += N[k]['c']
        s.T = {}
        for name, (q, c) in s.clips.items(): s.T[name] = [(s.i[h['bone']], h['path'], M.get(f'clip{q}/{k}/t').ravel().astype(float), M.get(f'clip{q}/{k}/v').astype(float) / (32767. if M.arr[f'clip{q}/{k}/v']['dt'] == 'i2' else 1.)) for k, h in enumerate(c['ch'])]
        s.dur = {n: max(t[-1] for _, _, t, _ in l) for n, l in s.T.items()}
    def world(s, name, t):
        N = s.M.nodes; tr = {k: [np.array(N[k]['t'], float), np.array(N[k]['r'], float), np.array(N[k]['s'], float)] for k in range(len(N))}
        for k, path, tt, v in s.T[name]:
            i = int(np.clip(np.searchsorted(tt, t, 'right') - 1, 0, max(len(tt) - 2, 0))); u = 0. if len(tt) == 1 else np.clip((t - tt[i]) / (tt[i + 1] - tt[i]), 0, 1); a = v[i]; b = v[min(i + 1, len(tt) - 1)]
            if path == 'rotation':
                a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); d = a @ b; b = -b if d < 0 else b; d = min(abs(d), 1); w = np.arccos(d); q = a * (1 - u) + b * u if w < 1e-4 else (np.sin((1 - u) * w) * a + np.sin(u * w) * b) / np.sin(w); tr[k][1] = q / np.linalg.norm(q)
            else: tr[k][0 if path == 'translation' else 2] = a * (1 - u) + b * u
        W = np.zeros((len(N), 4, 4))
        for k in s.order:
            p, (x, y, z, w), c = tr[k]; m = np.eye(4); m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * c; m[:3, 3] = p; W[k] = m if s.par[k] < 0 else W[s.par[k]] @ m
        return W
    def bones(s, name, t): W = s.world(name, t); return {b: W[k] for b, k in zip(s.M.joints, s.j)}
    def at(s, name, t):
        K = s.world(name, t)[s.j] @ s.ibm; p0 = s.M.parts[0]; tr, sc = np.array(p0.translation), np.array(p0.scale); R = K[:, :3, :3] / np.linalg.norm(K[:, :3, :3], axis=1, keepdims=True)
        def f(part, pos, nor):
            raw = (pos - tr) / sc; q = np.zeros_like(pos); m = np.zeros_like(nor)
            for k in range(4):
                j, w = part.J[:, k], part.wt[:, k:k + 1]; g = w[:, 0] > 0
                if g.any(): q[g] += w[g] * ((K[j[g], :3, :3] @ raw[g][..., None])[..., 0] + K[j[g], :3, 3]); m[g] += w[g] * (R[j[g]] @ nor[g][..., None])[..., 0]
            return q, m / np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9)
        return f
