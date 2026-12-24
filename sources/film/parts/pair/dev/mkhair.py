# hair of the figure -> data/hair.npz (roots on the skin mesh, offsets in the rest pose). Only for reading: it needs two files of the head model that are not in the repository, therefore data/hair.npz itself is kept
import sys,time; sys.path[:0]=['.','dev']; from pair_kit import *; from scipy.spatial import cKDTree
t0=time.time(); rg=np.random.default_rng(11); B=np.load('data/base.npz'); ss=lambda a,b,x:(lambda q:q*q*(3-2*q))(np.clip((x-a)/(b-a),0,1)); un=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
co,vi,ls=(B['skin.'+k].astype('f8' if k=='co' else 'i8') for k in ('co','vi','ls')); lt=np.diff(np.append(ls,len(vi))); T=[]
for k in range(1,lt.max()-1): m=lt>k+1; T.append(np.stack([ls[m],ls[m]+k,ls[m]+k+1],1))
T=vi[np.concatenate(T)]; T=T[(co[T].mean(1)[:,2]>1.55)&(np.abs(co[T].mean(1)[:,0])<.12)]; vn=np.zeros_like(co); fn=np.cross(co[T[:,1]]-co[T[:,0]],co[T[:,2]]-co[T[:,0]]); [np.add.at(vn,T[:,k],fn) for k in range(3)]; vn=un(vn); ar=np.linalg.norm(fn,axis=1)/2*1e6      # mm2
S_=np.load('../../../hero/heads/A/wip/skinmaps.npz'); sp=S_['p'].astype('f8'); tr=cKDTree(sp); u=np.unique(T); dd,ii=tr.query(co[u]*1000); print('distance of the maps to the mesh mm',np.percentile(dd,[50,95,100]).round(2)); mp=lambda k:(lambda o:(o.__setitem__(u,S_[k][ii].astype('f8')),o)[1])(np.zeros((len(co),)+S_[k].shape[1:]))
hair,long_,beard,sdir,bdir=(mp(k) for k in ('hair','long','beard','sdir','bdir')); far=np.zeros(len(co)); far[u]=dd; [h.__imul__(far<4) for h in (hair,long_,beard)]
def roots(dens,N):
    wt=ar*np.maximum(dens[T].mean(1),0); f=rg.choice(len(T),N,p=wt/wt.sum()); a=np.sqrt(rg.random(N)); b=rg.random(N); w=np.stack([1-a,a*(1-b),a*b],1); V=T[f]; ip=lambda F:(F[V]*(w[...,None] if F.ndim>1 else w)).sum(1); return V,w,ip
def short(dens,N,dirs,Lf,l0,l1,J,jit=14):
    V,w,ip=roots(dens,N); P=ip(co)*1000; n=un(ip(vn)); d=ip(dirs); d-=(d*n).sum(1,keepdims=True)*n; d=un(d); L=Lf(P)*rg.uniform(.75,1.2,N); ja=np.radians(rg.normal(0,jit,N)); d=d*np.cos(ja)[:,None]+np.cross(n,d)*np.sin(ja)[:,None]; a0=np.radians(np.clip(rg.normal(l0,9,N),8,80)); a1=np.radians(rg.normal(l1,7,N)); O=np.zeros((N,J,3)); x=-n*.5; O[:,0]=x
    for j in range(1,J): s=(j-.5)/(J-1); th=a0*(1-s)+a1*s; x=x+(L/(J-1))[:,None]*(d*np.cos(th)[:,None]+n*np.sin(th)[:,None]); O[:,j]=x
    return V,w,O/1000,L/1000,n
# ---- sides and nape: fade. the shortest hairs are only the painted shadow of the skin
zl=lambda P: np.interp(75*np.abs(np.arctan2(P[:,0],-(P[:,1]+75))),[0,56,63,72,90,110,150,200,236],[1768.,1765.5,1764,1760,1757,1756,1757,1755,1753])
fade=lambda P: 1.6+14.5*ss(1674,1758,P[:,2]+4*np.sin(P[:,0]*.11))**1.5; low=1-ss(1664,1674,co[:,2]*1000)
A=short(np.clip(hair-long_*1.0,0,1)*(1-.0*low),26000,sdir,fade,34,16,5)
# ---- top: strands traced over the skull along a comb field, bundled into pointed locks
src=open('../../../hero/heads/A/src/part_top.py').read(); a=src.index('G=np.array(['); G=eval(src[a+2:src.index('],float)',a)+8],dict(np=np,float=float)); WH=np.array([10.,-2.,1838.]); hs=np.unique(T[(hair[T].mean(1)+long_[T].mean(1))>.2]); st=cKDTree(co[hs]*1000)
def surf(x): d,i=st.query(x,k=6); w=1/(d+2.); w/=w.sum(1,keepdims=True); q=hs[i]; n=un((vn[q]*w[...,None]).sum(1)); return ((x[:,None]-co[q]*1000)*vn[q]).sum(-1).__mul__(w).sum(1),n
def flow(x): w=(np.linalg.norm(x[:,None]-G[None,:,:3],axis=2)+4)**-3.; w/=w.sum(1,keepdims=True); f=un(w@G[:,3:6]); q=x-WH; r=np.linalg.norm(q[:,:2],axis=1); k=np.exp(-(r/30)**2)[:,None]; rad=un(np.stack([q[:,0],q[:,1],-.35*r],1)); tan=un(np.cross([0,0,1.],rad)); return un(f*(1-k)+(rad*.72+tan*.70)*k),w@G[:,6]*(1-.25*k[:,0]),w@G[:,7]*(1-.6*k[:,0])
Kn=rg.normal(0,1,(3,6,3)); Pn=rg.uniform(0,6.28,(3,6)); noise=lambda p,wl: np.stack([np.sin(p@Kn[i].T*(2.2/wl)+Pn[i]).sum(1)/2.45 for i in range(3)],1)
def trace(P,lay,L,jit,seed,K=24,curl=0.):
    N=len(P); r=np.random.default_rng(seed); jd=r.normal(0,jit,(N,3))+noise(P,26)*.30; x=P.copy(); out=[x.copy()]; e=P[:,2]-zl(P); vol=(7+21*ss(2,34,e))*(1-.30*ss(-20,25,P[:,1])); cu=r.normal(0,curl,(N,3)); d=None
    for k in range(1,K+1):
        s=k/K; f,_,lv=flow(x); h,n=surf(x); g=un(f+jd+cu*s); g=un(g-n*(g*n).sum(1,keepdims=True)*.9); d=g if d is None else un(d*.55+g*.45); x=x+d*(L/K)[:,None]; h,n=surf(x); rise=(1-(1-min(s/.42,1))**2); want=lay*vol*rise*(1-.18*ss(.6,1,s))+lay*lv*7*ss(.55,1,s)+.5; x=x+n*((want-h)*(.55 if s>.12 else .8))[:,None]; out.append(x.copy())
    return np.stack(out,1)
NT=36000; V,w,ip=roots(np.clip(long_*hair*1.2+np.clip(hair-.6,0,1)*(np.abs(co[:,2]*1000-1757)<3)*.0,0,1),NT); P=ip(co)*1000; NG=900; gi=rg.choice(NT,NG,replace=False); layg=rg.beta(2.2,1.3,NG); tap=lambda q: .40+.60*ss(0,34,(q[:,2]-zl(q))*(1+.55*ss(-10,25,q[:,1]))*1.); Lg=flow(P[gi])[1]*rg.uniform(.80,1.18,NG)*tap(P[gi]); Gd=trace(P[gi],layg,Lg,.26,5,curl=.55); cl=cKDTree(P[gi]).query(P+rg.normal(0,2.2,(NT,3)))[1]
lay=np.clip(layg[cl]*.72+.28*rg.random(NT),.05,1.05); L=Lg[cl]*rg.uniform(.78,1.10,NT); fly=rg.random(NT)<.035; lay[fly]=rg.uniform(1.0,1.35,fly.sum()); L[fly]*=1.12; own=trace(P,lay,L,.12,6,curl=.25); s=np.linspace(0,1,25)[None,:,None]; c=(.80*s**1.1)*(~fly)[:,None,None]*rg.uniform(.6,1.,NT)[:,None,None]
gd=Gd[cl]; Q=own*(1-c)+(gd+(P-P[gi][cl])[:,None]*(1-s)*.55+rg.normal(0,.35,(NT,1,3))*s)*c; J=8; Q=Q[:,np.round(np.linspace(0,24,J)).astype(int)]; n=un(ip(vn)); O=(Q-P[:,None])/1000; O[:,0]-=n*.0006
C0=np.array([.052,.030,.0185]); cg=np.exp(rg.normal(0,.20,NG))
def col(N,k,li=.08): c=C0*(k*np.exp(rg.normal(0,.16,N)))[:,None]; m=rg.random(N)<li; c[m]*=np.array([2.3,2.05,1.75]); return c
top=dict(V=V,w=w,O=O,L=L/1000,N=n,C=col(NT,cg[cl]*1.0),flex=np.clip(ss(4,26,P[:,2]-zl(P))*.6+.4,0,1),cl=cl); 
Bd=short(np.clip(beard,0,1),9000,bdir,lambda P: 7.5*np.ones(len(P)),38,22,5,18); mk=lambda q,c,fx:dict(V=q[0],w=q[1],O=q[2],L=q[3],N=q[4],C=c,flex=np.full(len(q[0]),fx),cl=np.zeros(len(q[0]),int))
side=mk(A,col(len(A[0]),.95,.05),.1); brd=mk(Bd,col(len(Bd[0]),1.15,.12),.05); out={}
for nm,d in (('top',top),('side',side),('beard',brd)):
    for k,v in d.items(): out[f'{nm}.{k}']=np.asarray(v).astype('i4' if k in('V','cl') else 'f4')
    out[nm+'.rnd']=rg.random(len(d['V'])).astype('f4'); print(nm,len(d['V']),'length mm',np.percentile(d['L']*1000,[5,50,95]).round(1))
np.savez('data/hair.npz',**out); print(round(time.time()-t0,1),'s')
