# wip/base.npz -> wip/maps.npz : per texel 3D position, smooth normal, triangle id and barycentrics (2048 x 2048, MakeHuman UVs)
import numpy as np, sys, time
from paths import A
def body_tris(z):
    n=list(z['gnames']); i=n.index('body'); ids=z['gid'][z['gptr'][i]:z['gptr'][i+1]]; m=np.zeros(len(z['co']),bool); m[ids]=True
    Q=z['Q']; k=m[Q].all(1); Q=Q[k]; U=z['QUV'][k]; T=np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]]]); UV=np.concatenate([U[:,[0,1,2]],U[:,[0,2,3]]]); g=(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2]); return T[g],UV[g],np.where(k)[0]
def vnormals(co,T):
    a,b,c=co[T[:,0]],co[T[:,1]],co[T[:,2]]; fn=np.cross(b-a,c-a); n=np.zeros_like(co)
    for k in range(3): np.add.at(n,T[:,k],fn)
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
def rasterize(UV,R):
    tid=np.full((R,R),-1,'i4'); bar=np.zeros((R,R,3),'f4'); X=UV[...,0]*R-.5; Y=(1-UV[...,1])*R-.5
    for t in range(len(UV)):
        x,y=X[t],Y[t]; x0,x1=max(int(np.floor(x.min())),0),min(int(np.ceil(x.max())),R-1); y0,y1=max(int(np.floor(y.min())),0),min(int(np.ceil(y.max())),R-1)
        d=(y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2])
        if abs(d)<1e-12 or x1<x0 or y1<y0: continue
        gy,gx=np.mgrid[y0:y1+1,x0:x1+1]; l0=((y[1]-y[2])*(gx-x[2])+(x[2]-x[1])*(gy-y[2]))/d; l1=((y[2]-y[0])*(gx-x[2])+(x[0]-x[2])*(gy-y[2]))/d; l2=1-l0-l1; e=-.02; m=(l0>=e)&(l1>=e)&(l2>=e)
        if m.any(): s=tid[y0:y1+1,x0:x1+1]; m&=(s<0)|((l0>=0)&(l1>=0)&(l2>=0)); s[m]=t; bar[y0:y1+1,x0:x1+1][m]=np.stack([l0,l1,l2],-1)[m]
    return tid,bar
if __name__=='__main__':
    t0=time.time(); R=int(sys.argv[1]) if len(sys.argv)>1 else 2048; z=np.load(A+'/wip/base.npz'); T,UV,_=body_tris(z); co=z['co']; N=vnormals(co,T); tid,bar=rasterize(UV,R); m=tid>=0; P=np.zeros((R,R,3),'f4'); NN=np.zeros((R,R,3),'f4'); P[m]=(co[T[tid[m]]]*bar[m][:,:,None]).sum(1); n=(N[T[tid[m]]]*bar[m][:,:,None]).sum(1); NN[m]=n/np.linalg.norm(n,axis=1,keepdims=True)
    np.savez(A+f'/wip/maps{R}.npz',tid=tid,bar=bar,P=P,N=NN); print('tris',len(T),'filled',round(m.mean(),3),round(time.time()-t0,1),'s')
