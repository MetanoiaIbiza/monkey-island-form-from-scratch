# common parts of the cloth simulations of the film: pose, colliders, wind, recording, compression
import os,sys,time; HERE=os.path.dirname(os.path.abspath(__file__)); os.environ.setdefault('NUMBA_CACHE_DIR',HERE+'/nbcache'); sys.dont_write_bytecode=True; sys.path[:0]=[HERE+'/..',HERE]
import numpy as np, numba as nb; from clothkit import *; import proj, pair_act as A; from pair_geo import Geo,tris,skin; from pair_kit import rot,Y as AY
CI=HERE+'/../clothes/'; gust=proj.ns['gust']; WINDV=np.array([.55,-.83,0.])
G=Geo(); H,D=G.H,G.D; M0,Md0,_=A.still(H,D); q=H.pose(); q.set('upperarm_l',rot(AY,28)); q.set('upperarm_r',rot(AY,-28)); MS=q.mats()
def posed(n,M): p=G.p[n]; return skin(p['co'].astype('f8'),p['bi'],p['bw'].astype('f8'),M)[0],p['vi'].astype('i8')[tris(p)]
def inv34(M): R=np.transpose(M[:,:,:3],(0,2,1)); o=np.empty(M.shape); o[:,:,:3]=R; o[:,:,3]=-np.einsum('nij,nj->ni',R,M[:,:,3]); return o
def mul34(A_,B_): o=np.empty(A_.shape); o[:,:,:3]=np.einsum('nij,njk->nik',A_[:,:,:3],B_[:,:,:3]); o[:,:,3]=np.einsum('nij,nj->ni',A_[:,:,:3],B_[:,:,3])+A_[:,:,3]; return o
def move(x,W,Ma,Mb): T=np.einsum('nk,kij->nij',W,mul34(Mb,inv34(Ma))); return np.einsum('nij,nj->ni',T[:,:,:3],x)+T[:,:,3]
def near_w(P,x,W,k=6): d,i=cKDTree(P).query(x,k=k); w=1/(d+.002)**2; w/=w.sum(1,keepdims=True); return (W[i]*w[...,None]).sum(1)
@nb.njit(cache=True,fastmath=True)
def normals(x,T,N):
    N[:]=0
    for t in range(len(T)):
        a,b,c=T[t]; ux,uy,uz=x[b,0]-x[a,0],x[b,1]-x[a,1],x[b,2]-x[a,2]; vx,vy,vz=x[c,0]-x[a,0],x[c,1]-x[a,1],x[c,2]-x[a,2]; nx,ny,nz=uy*vz-uz*vy,uz*vx-ux*vz,ux*vy-uy*vx
        for i in (a,b,c): N[i,0]+=nx; N[i,1]+=ny; N[i,2]+=nz
    for i in range(len(N)): l=(N[i,0]**2+N[i,1]**2+N[i,2]**2)**.5+1e-20; N[i,0]/=l; N[i,1]/=l; N[i,2]/=l
Rw=A.Wh[:,:3]; wdir=Rw.T@WINDV; 
def wind(t,x,v,N,c=1.6,ct=.5,v0=.50,v1=1.85,turb=.5):
    """air drag of a moving sheet: wind from the rock with the gusts of the film, small whirls travel with it (period 8 s)"""
    w=x@Rw.T+A.Wh[:,3]; g=gust(t,w[:,0],w[:,1],.0); k=2*np.pi/8*t; s=(w[:,0]*.55-w[:,1]*.83)/.75; z=w[:,2]
    a=np.sin(k*9-6.0*s+5*z+.4)+.8*np.sin(k*13-8.5*s-8*z+2.1)+.7*np.sin(k*19-12*s+13*w[:,0]+4.0); b=np.sin(k*7-5*s+7*z+1.)+.7*np.sin(k*15-9*s-11*z+3.); c_=np.sin(k*11-7*s+9*w[:,0]+5.)
    sp=(v0+v1*g)*(1+turb*.5*a*(.4+.6*g)); U=wdir[None]*sp[:,None]+np.stack([b*.40*(.3+g),b*0,c_*.35*(.3+g)],1)*.8-v; un=(U*N).sum(1,keepdims=True); return c*un*np.abs(un)*N+ct*(U-un*N)
def pack(path,X,rank,**k):
    """X (pictures, n, 3) -> mean + time weights x shapes"""
    F=len(X); Y=X.reshape(F,-1).astype('f8'); m=Y.mean(0); Y=Y-m; w,U=np.linalg.eigh(Y@Y.T); o=np.argsort(-w)[:rank]; U=U[:,o]; V=U.T@Y; R=U@V-Y; e=np.linalg.norm(R.reshape(F,-1,3),axis=2); print('rank',rank,'error mm mean',(e.mean()*1000).round(2),'99.9%',(np.percentile(e,99.9)*1000).round(2),'max',(e.max()*1000).round(1)); s=np.abs(V).max(1,keepdims=True)/32000; np.savez(path,mean=m.reshape(-1,3).astype('f4'),U=(U*s.T).astype('f4'),V=np.round(V/s).astype('i2'),**k)
