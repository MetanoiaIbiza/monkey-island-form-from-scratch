# body data for the clothes build (generated in memory each time; the undressed body is never written to disk)
import sys, os, json, math, time
S = '/tmp/vedra'; HERE = S + '/hero/clothes_island'
sys.path.insert(0, S + '/hero'); sys.path.append(S + '/hero/pylib')
import numpy as np
import herolib as H
from herolib import bpy, Vector, Matrix, Quaternion

class Body: pass

def load():
    h, rig = H.make_player(face=False); co = H.eval_co(h).astype('f8'); me = h.data
    B = Body(); B.h, B.rig, B.co = h, rig, co; n = len(co)
    vg = h.vertex_groups['body'].index; B.isbody = np.array([any(g.group == vg for g in v.groups) for v in me.vertices])
    B.bones = [b.name for b in rig.data.bones]; bi = {b: i for i, b in enumerate(B.bones)}; gn = {g.index: g.name for g in h.vertex_groups}
    W = np.zeros((n, len(B.bones)))
    for v in me.vertices:
        for g in v.groups:
            nm = gn[g.group]
            if nm in bi: W[v.index, bi[nm]] = g.weight
    s = W.sum(1); s[s == 0] = 1; B.W = W / s[:, None]; B.bi = bi
    tri = []
    for p in me.polygons:
        vs = list(p.vertices)
        if all(B.isbody[i] for i in vs):
            for k in range(1, len(vs) - 1): tri.append((vs[0], vs[k], vs[k + 1]))
    B.tri = np.array(tri); B.rest = {b.name: np.array(b.matrix_local) for b in rig.data.bones}; B.parent = {b.name: (b.parent.name if b.parent else None) for b in rig.data.bones}
    return B

def pose_mats(B, rot):
    """rot: {bone: 3x3 rotation in armature space applied about the bone head, inherited by the children}. returns (nb,4,4) skin matrices (rest -> pose)"""
    M = {}
    for b in B.bones:
        p = B.parent[b]; P = M[p] if p else np.eye(4); L = np.eye(4)
        if b in rot: c = B.rest[b][:3, 3]; L[:3, :3] = rot[b]; L[:3, 3] = c - rot[b] @ c
        M[b] = P @ L
    return np.stack([M[b] for b in B.bones])

def lbs(co, W, M):
    T = np.einsum('ij,jkl->ikl', W, M); return np.einsum('ikl,il->ik', T[:, :3, :3], co) + T[:, :3, 3]

def unlbs(co, W, M):
    T = np.einsum('ij,jkl->ikl', W, M); return np.linalg.solve(T[:, :3, :3], (co - T[:, :3, 3])[..., None])[..., 0]

def rot_y(deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rot_x(deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def rot_z(deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
