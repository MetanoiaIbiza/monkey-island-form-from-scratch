# face.py : head surface of Tomeu with the matching point on head A (mm) for every vertex, so that places can be named by head A's numbers. used by cap, hair, beard, brows, eyes
from tbase import *; from uvmap import body_tris
class Face:
    def __init__(s):
        s.B=B=load(); z=np.load(A+'/wip/base.npz'); T,_,_=body_tris(z); isl=np.load(A+'/wip/islands.npz')['isl']; cA=np.load(S+'/hero/heads/A/wip/base.npz')['co']*1000; nk=(isl==0)&(B.W[:,[B.bi['neck_01'],B.bi['head']]].sum(1)[T].min(1)>.05); s.T=T[(isl==1)|nk]; s.co=B.co; s.cA=cA; s.bvh=BVH(B.co,s.T); s.N=vnorm(B.co,s.T,False); f=T[isl==1]; vA=cA*[1.,1,1]; s.fA=BVH(np.where(np.isin(np.arange(len(cA)),f)[:,None],cA,1e6),f); s.f=f; s.sA=75*np.arctan2(cA[:,0],-(cA[:,1]+75)); s.head=B.head['head']
    def at(s,xA,zA,yA=None):
        """point and normal on Tomeu's face for the front view position (xA,zA) of head A (mm)"""
        xA,zA=np.broadcast_arrays(np.atleast_1d(np.asarray(xA,float)),np.asarray(zA,float)); H,F=s.fA.ray(np.stack([xA,np.full(xA.shape,-400.),zA],-1),np.tile([0,1.,0],(xA.size,1)),900.); return s._map(np.stack([xA,-400.+H,zA],-1),F)
    def ats(s,sA,zA):
        """the same with the unrolled coordinate s round the head axis (0 front, +-118 side, 236 back)"""
        sA,zA=np.broadcast_arrays(np.atleast_1d(np.asarray(sA,float)),np.asarray(zA,float)); a=sA/75; D=np.stack([np.sin(a),-np.cos(a),0*a],-1); O=np.stack([0*a,-75+0*a,zA],-1); H,F=s.fA.ray(O+D*300,-D,300.); return s._map(O+D*(300-H[:,None]),F)
    def _map(s,q,F):
        L,F,D,b=s.fA.near(q); t=s.f[F]; return (s.co[t]*b[:,:,None]).sum(1),nrm((s.N[t]*b[:,:,None]).sum(1))
    def field(s,v,P):
        """vertex field v at the skin points next to P"""
        L,F,D,b=s.bvh.near(P); t=s.T[F]; return (v[t]*(b if np.ndim(v)==1 else b[:,:,None])).sum(1)
