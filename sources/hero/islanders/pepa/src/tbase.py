# tbase.py : body data for clothes and poses from wip/base.npz + wip/rig.npz (no Blender needed). the undressed body only lives in memory and in wip/, which build.sh empties at the end
from kit import *
class Body: pass
def load(quick=False):
    z=np.load(A+('/wip/base_q.npz' if quick else '/wip/base.npz')); r=np.load(A+'/wip/rig.npz'); B=Body(); B.co=z['co']; n=len(B.co); gn=list(z['gnames']); g=lambda k:z['gid'][z['gptr'][gn.index(k)]:z['gptr'][gn.index(k)+1]]; B.group=g; B.isbody=np.zeros(n,bool); B.isbody[g('body')]=True
    B.bones=[str(b) for b in r['names']]; B.bi={b:i for i,b in enumerate(B.bones)}; B.W=z['W'].astype('f8'); B.rest={b:r['mat'][i] for i,b in enumerate(B.bones)}; B.parent={b:(str(p) or None) for b,p in zip(B.bones,r['parent'])}; B.head={b:r['head'][i] for i,b in enumerate(B.bones)}; B.tail={b:r['tail'][i] for i,b in enumerate(B.bones)}
    Q=z['Q'][B.isbody[z['Q']].all(1)]; T=np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]]]); B.tri=T[(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2])]; B.Q=z['Q']; B.QUV=z['QUV']; return B
ARMB=('upperarm','lowerarm','hand','index','middle','ring','pinky','thumb'); FOREB=ARMB[1:]
def wsum(B,names): return B.W[:,[i for b,i in B.bi.items() if b.split('_')[0] in names or b in names]].sum(1)
def pose_mats(B,rot,move={}):
    """rot: {bone: 3x3 rotation in armature space about the bone head, inherited by the children} -> (nb,4,4) skin matrices rest -> pose"""
    M={}
    for b in B.bones:
        p=B.parent[b]; P=M[p] if p else np.eye(4); L=np.eye(4)
        if b in rot: c=B.rest[b][:3,3]; L[:3,:3]=rot[b]; L[:3,3]=c-rot[b]@c
        M[b]=P@L
    return np.stack([M[b] for b in B.bones])
def lbs(co,W,M): T=np.einsum('ij,jkl->ikl',W,M); return np.einsum('ikl,il->ik',T[:,:3,:3],co)+T[:,:3,3]
def unlbs(co,W,M): T=np.einsum('ij,jkl->ikl',W,M); return np.linalg.solve(T[:,:3,:3],(co-T[:,:3,3])[...,None])[...,0]
def unlbs_n(N,W,M): T=np.einsum('ij,jkl->ikl',W,M); return nrm(np.einsum('nki,nk->ni',T[:,:3,:3],N))
def lbs_n(N,W,M): T=np.einsum('ij,jkl->ikl',W,M); return nrm(np.einsum('nik,nk->ni',np.transpose(np.linalg.inv(T[:,:3,:3]),(0,2,1)),N))
def _r(a,ax): a=math.radians(a); c,s=math.cos(a),math.sin(a); return np.array({'x':[[1,0,0],[0,c,-s],[0,s,c]],'y':[[c,0,s],[0,1,0],[-s,0,c]],'z':[[c,-s,0],[s,c,0],[0,0,1]]}[ax])
rot_x=lambda a:_r(a,'x'); rot_y=lambda a:_r(a,'y'); rot_z=lambda a:_r(a,'z')
ARM=26.
def sim_pose(B): return pose_mats(B,{'upperarm_l':rot_y(ARM),'upperarm_r':rot_y(-ARM)})
def clip_mats(name=None):
    """skin matrices of every stored frame: wip/clips.npz written by clips.py"""
    d=np.load(A+'/wip/clips.npz'); M,c=d['M'],d['clip']; return (M,c) if name is None else M[c==name]
