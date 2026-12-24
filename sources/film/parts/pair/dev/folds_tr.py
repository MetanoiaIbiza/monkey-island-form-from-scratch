# sculpts creases into the mean shape of the simulated trousers: hollow of the knee, under the seat, stacking above the shoe, long soft folds.  data/trousers_a.npz -> data/trousers.npz
import numpy as np, sys
from scipy import sparse
G=float(sys.argv[1]) if len(sys.argv)>1 else 1.
d=dict(np.load('data/trousers_a.npz')); m=d['mean'].astype('f8'); q=d['quad'].astype('i8'); T=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]); n=len(m)
f=np.cross(m[T[:,1]]-m[T[:,0]],m[T[:,2]]-m[T[:,0]]); N=np.zeros_like(m); [np.add.at(N,T[:,k],f) for k in range(3)]; N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-15
i,j=np.r_[q[:,0],q[:,1],q[:,2],q[:,3]],np.r_[q[:,1],q[:,2],q[:,3],q[:,0]]; A=sparse.csr_matrix((np.ones(2*len(i)),(np.r_[i,j],np.r_[j,i])),shape=(n,n)); A.data[:]=1; A=sparse.diags(1/np.asarray(A.sum(1)).ravel())@A
side=np.zeros(n); side[np.unique(q[d['piece']<4])]=1; side[np.unique(q[d['piece']>=4])]=-1
if (side==1).any() and np.median(m[side==1,0])<0: side=-side
z=m[:,2]; D=np.zeros(n); rng=np.random.default_rng(7)
def ridge(x,s): return np.exp(-(x/s)**2)-.42*np.exp(-((x+1.75*s)/(.85*s))**2)
def win(x,c,w,soft=.45): u=np.clip((w-np.abs(x-c))/(soft*w),0,1); return u*u*(3-2*u)
for sd in (1,-1):
    k=side==sd; zz=z[k]; p=m[k]; lv=np.linspace(.03,1.05,52); cx=np.array([p[np.abs(zz-l)<.02,0].mean() if (np.abs(zz-l)<.02).any() else np.nan for l in lv]); cy=np.array([p[np.abs(zz-l)<.02,1].mean() if (np.abs(zz-l)<.02).any() else np.nan for l in lv]); ok=~np.isnan(cx); X=p[:,0]-np.interp(zz,lv[ok],cx[ok]); Y=p[:,1]-np.interp(zz,lv[ok],cy[ok]); o=np.arctan2(X*sd,Y); h=np.zeros(len(p)); bent=1.25 if sd<0 else .85      # o=0 back, + outer side, - inner side
    # hollow of the knee: creases that fan out from the back to both sides
    for z0,c,w,a,b,A_,s in ((.565,-.15,1.5,.030,.018,4.2,.0095),(.527,.35,1.3,-.022,.022,5.4,.0085),(.493,-.25,1.4,.026,.012,5.8,.0085),(.459,.25,1.35,-.030,.006,5.0,.009),(.421,-.10,1.2,.020,-.010,3.4,.010)): z0+=rng.normal(0,.006); l=z0+a*(o-c)+b*(o-c)**2+.004*np.sin(3*o+rng.uniform(0,6)); h+=bent*A_*ridge(zz-l,s)*win(o,c,w)
    # stacking above the shoe
    for z0,c,w,a,A_,s in ((.205,.9,1.6,.022,3.4,.0095),(.166,-.5,1.9,-.018,4.8,.0085),(.129,.6,2.2,.016,5.4,.0080),(.094,-.9,1.7,-.012,4.6,.0075)): z0+=rng.normal(0,.004); l=z0+a*(o-c)+.007*np.sin(2*o+rng.uniform(0,6)); dd=(o-c+np.pi)%(2*np.pi)-np.pi; h+=A_*ridge(zz-z0-a*dd-.007*np.sin(2*o+z0*90),s)*win(dd,0,w)*np.clip((zz-.062)/.018,0,1)
    # from the crotch down and out below the seat, and across the hip
    for z0,sl,c,w,A_,s in ((.800,-.050,-.1,1.35,4.8,.011),(.765,-.062,-.35,1.15,4.2,.010),(.722,-.050,-.6,1.0,3.2,.010),(.868,.040,.55,1.1,2.6,.012)): l=z0+sl*(o-c)+.010*(o-c)**2; h+=(1.15 if sd>0 else .9)*A_*ridge(zz-l,s)*win(o,c,w)
    # long soft folds of the loose cloth
    for c,w0,z1,z2,A_ in ((.75,.20,.56,.86,2.2),(-.8,.17,.57,.78,1.8),(.45,.22,.20,.44,2.6),(-.55,.20,.17,.42,2.2),(1.5,.24,.22,.80,1.6)): c2=c+.25*np.sin(zz*9+c*4); h+=A_*(np.exp(-((o-c2)/w0)**2)-.35*np.exp(-((o-c2-1.9*w0)/w0)**2))*win(zz,(z1+z2)/2,(z2-z1)/2,.6)
    D[k]=np.maximum(D[k],h) if False else h
D*=G/1000
for _ in range(2): D=D+.5*(A@D-D)
m=m+N*D[:,None]
# the hem stays free of the boots during the whole loop
sys.dont_write_bytecode=True; sys.path[:0]=['.']; from pair_geo import Geo,FILM,tris,skin
b=Geo(cloth=FILM).p['hero_boots']; bv=skin(b['co'].astype('f8'),b['bi'],b['bw'].astype('f8'),d['M0'].astype('f8'))[0]; bt=b['vi'].astype('i8')[tris(b)]; fn=np.cross(bv[bt[:,1]]-bv[bt[:,0]],bv[bt[:,2]]-bv[bt[:,0]]); ar=np.linalg.norm(fn,axis=1); vn=np.zeros_like(bv); [np.add.at(vn,bt[:,k],fn) for k in range(3)]; vn/=np.linalg.norm(vn,axis=1,keepdims=True)+1e-15
r=rng.random((60000,2)); r1=np.sqrt(r[:,0]); w=np.stack([1-r1,r1*(1-r[:,1]),r1*r[:,1]],1); f=rng.choice(len(bt),60000,p=ar/ar.sum()); BP=(bv[bt[f]]*w[...,None]).sum(1); BN=(vn[bt[f]]*w[...,None]).sum(1); BN/=np.linalg.norm(BN,axis=1,keepdims=True)+1e-15; from scipy.spatial import cKDTree; tr=cKDTree(BP); near=np.flatnonzero(m[:,2]<.17); U,V=d['U'].astype('f8'),d['V'].astype('f8').reshape(len(d['V']),-1,3)[:,near]; best=np.zeros(len(near)); dirv=np.zeros((len(near),3))
for i in range(0,240,4):
    x=m[near]+np.tensordot(U[i],V,1); dd,j=tr.query(x); sg=((x-BP[j])*BN[j]).sum(1); need=np.where(dd<.040,np.clip(.0058-sg,0,.03),0); u=need>best; best[u]=need[u]; dirv[u]=BN[j][u]
dirv[:,2]*=.25; E=np.zeros((n,3)); E[near]=dirv*best[:,None]; E0=E.copy()
for _ in range(3): E=E+.5*(A@E-E); L0,L1=np.linalg.norm(E0,axis=1),np.linalg.norm(E,axis=1); E=np.where((L0>L1)[:,None],E0,E)
m=m+E; print('hem pushed out: vertices',int((best>.0005).sum()),'max mm',(best.max()*1000).round(1))
d['mean']=m.astype('f4'); np.savez('data/trousers.npz',**d); print('creases mm',np.percentile(D*1000,[1,50,99]).round(1),'n',n)
