# lib.py: the head of the player as numbers: game points <-> points of the body library, face units, small helpers. Axes everywhere: x = own left, y = up, z = forward, metres
import os, sys, gzip, glob, json, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.dirname(HERE); sys.path.insert(0, HERE)
from gl import *; from store import Store; from scipy.spatial import cKDTree
UNITS = os.environ.get('UNITS', '/tmp/vedra/hero/ext/mpfb2/src/mpfb/data/targets/expression/units')
NAMES = 'blink_l blink_r squint wide brow_up brow_down brow_sad open ee oo mbp fv smile frown'.split()
M = Model(A + '/wip/game'); B = np.load(A + '/wip/base.npz'); CO = B['co'].astype(float); NB = len(CO); STEP = M['hero_skin'].scale[0]; F4 = B['face4']
SK = M['hero_skin']; _t = cKDTree(CO[np.sort(B['g:body'])]); GID = np.sort(B['g:body'])[_t.query(SK.pos)[1]]      # base id of every game skin point
PIECE = comps(len(SK.pos), SK.tri, SK.pos); HEADP = np.argmax(np.bincount(PIECE, weights=SK.pos[:, 1])/np.bincount(PIECE)); HV = np.flatnonzero(PIECE == HEADP); HT = SK.tri[PIECE[SK.tri[:, 0]] == HEADP]      # points and triangles of head + neck
def unit(name, race='caucasian'):
    """one face unit as an array over all points of the body library, metres"""
    d = np.zeros((NB, 3))
    for l in gzip.open(f'{UNITS}/{race}/{name}.target.gz', 'rt'):
        q = l.split()
        if len(q) == 4 and not l.startswith('#') and int(q[0]) < NB: d[int(q[0])] = [float(x) * .1 for x in q[1:]]
    return d
def both(name, race='caucasian'): return unit(name.replace('*', 'left'), race) + unit(name.replace('*', 'right'), race)
def smooth(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def rot(axis, deg): a = np.asarray(axis, float); a /= np.linalg.norm(a); t = np.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K
def edges(): 
    """neighbours of the body mesh points (body part only): list of index pairs"""
    f = F4; e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], np.stack([f[:, 2], np.where(f[:, 3] >= 0, f[:, 3], f[:, 0])], 1), np.stack([f[:, 3], f[:, 0]], 1)[f[:, 3] >= 0]]); e.sort(1); e = np.unique(e, axis=0); return e
def vnormals(P, tri, weld=None):
    n = np.zeros_like(P); a, b, c = P[tri[:, 0]], P[tri[:, 1]], P[tri[:, 2]]; f = np.cross(b - a, c - a)
    for k in range(3): np.add.at(n, tri[:, k], f)
    if weld is not None: m = np.zeros((weld.max() + 1, 3)); np.add.at(m, weld, n); n = m[weld]
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
def node_of(part): return part.node
