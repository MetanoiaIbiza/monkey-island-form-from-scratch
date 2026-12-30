# skull.py : smooth skull of Pepa without ears as a radius over the direction, the hairline on it and the ways the hair takes to the bun. metres, Blender space
from face import *; from flow import hairline,hairline0
def sh(d,L=7):
    """real spherical harmonics up to order L at unit directions d (n,3)"""
    x,y,z=d.T; m=np.arctan2(y,x); r=np.sqrt(np.maximum(1-z*z,1e-12)); P={(0,0):np.ones_like(z)}
    for i in range(1,L+1): P[i,i]=-(2*i-1)*r*P[i-1,i-1]; P[i,i-1]=(2*i-1)*z*P[i-1,i-1]
    for k in range(0,L+1):
        for i in range(k+2,L+1): P[i,k]=((2*i-1)*z*P[i-1,k]-(i+k-1)*P[i-2,k])/(i-k)
    o=[]
    for i in range(L+1):
        for k in range(i+1):
            n=math.sqrt((2*i+1)*math.factorial(i-k)/math.factorial(i+k)); o.append(n*P[i,k]*np.cos(k*m)); 
            if k: o.append(n*P[i,k]*np.sin(k*m))
    return np.stack(o,1)
class Skull:
    BUN_EL=54.                       # height of the bun over the horizontal (degrees, seen from the middle of the head)
    def __init__(s,F=None):
        s.F=F=F or Face(); i=np.unique(F.f); cA=F.cA[i]; sa=np.abs(F.sA[i]); z=cA[:,2]; p=F.co[i]; k=(z>hairline0(sa)-14)&~((sa>84)&(sa<156)&(z<1722)); q=p[(z>1745)]; s.C=np.array([0,.5*(q[:,1].min()+q[:,1].max()),q[:,2].max()-.098]); d=p[k]-s.C; r=np.linalg.norm(d,axis=1); d=d/r[:,None]; Y=sh(d); w=np.ones((k.sum(),1)); s.k=i[k]; lam=np.concatenate([[(j*(j+1))**2]*(2*j+1) for j in range(8)])*2e-7*len(d); s.c=np.linalg.solve((Y*w).T@Y+np.diag(lam),(Y*w).T@r); s.err=np.abs(Y@s.c-r); e=math.radians(s.BUN_EL); s.dB=np.array([0,math.cos(e),math.sin(e)])
    def R(s,d): return sh(np.atleast_2d(d))@s.c
    def P(s,d,lift=0.): d=nrm(np.atleast_2d(d)); return s.C+d*(s.R(d)+lift)[:,None]
    def N(s,d,e=.01):
        d=nrm(np.atleast_2d(d)); a=nrm(np.cross(d,np.where(np.abs(d[:,2:])>.9,[[1.,0,0]],[[0,0,1.]]))); b=np.cross(d,a); f=lambda q:s.P(q); t1=f(d+a*e)-f(d-a*e); t2=f(d+b*e)-f(d-b*e); n=nrm(np.cross(t1,t2)); return np.where((n*d).sum(1,keepdims=True)<0,-n,n)
    def line(s,sA,dz=0.):
        """direction of the hairline at the unrolled position sA (mm on head A), moved up by dz"""
        sA=np.atleast_1d(np.asarray(sA,float)); z=hairline(sA)+dz; a=np.abs(sA); near=(a>98)&(a<150); L,_=s.F.ats(np.where(near,np.sign(sA)*98,sA),np.where(near,hairline(98.),z)); 
        # the ear stands in the way of the ray: there the place comes from the neighbouring skin by angle and height
        if near.any():
            s0,_=s.F.ats(np.full(near.sum(),0)+np.sign(sA[near])*96,z[near]); s1,_=s.F.ats(np.sign(sA[near])*154,z[near]); w=((a[near]-96)/58)[:,None]; L[near]=s0*(1-w)+s1*w
        return nrm(L-s.C)
    def way(s,d0,t,sag=0.):
        """points of a way over the skull from direction d0 (k,3) to the bun, t (m,) 0..1 -> (k,m,3) directions. sag bends it sideways/down"""
        d0=np.atleast_2d(d0); t=np.asarray(t,float); w=np.arccos(np.clip(d0@s.dB,-1,1))[:,None]; o=(np.sin((1-t)*w)/np.sin(w))[...,None]*d0[:,None]+(np.sin(t*w)/np.sin(w))[...,None]*s.dB; side=nrm(np.cross(d0,s.dB)); o=o+(np.asarray(sag)*np.sin(np.pi*t))[...,None]*side[:,None]; return nrm(o)
if __name__=='__main__':
    K=Skull(); print('centre',K.C,'fit error mm mean/max',K.err.mean()*1000,K.err.max()*1000); 
    for q in (0,30,60,80,97,109,122,142,170,200,236): d=K.line(q); print(q,(K.P(d)*1000).round(0),'R',round(float(K.R(d)[0]*1000),1))
    print('bun',(K.P(K.dB)*1000).round(1),'top',(K.P([0,0,1.])*1000).round(1),'front',(K.P([0,-1.,.3])*1000).round(1))
