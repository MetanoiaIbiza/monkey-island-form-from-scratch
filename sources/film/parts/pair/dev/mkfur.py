# fur of the dog: roots on the film mesh as mkdog.py makes it (dev/_dog0.npz, before fixsit.py), comb directions, length and colour per strand -> data/fur.npz (rest pose).  dev/mkfur.py [number, 220000]
import sys,time; sys.path.insert(0,'.'); sys.path.insert(0,'dev'); from pair_kit import *; from PIL import Image; from scipy import sparse; from scipy.spatial import cKDTree; import pair_act as A, proj
t0=time.time(); N=int(sys.argv[1]) if len(sys.argv)>1 else 220000; J=4; rg=np.random.default_rng(5); B=np.load('dev/_dog0.npz'); D=Skel(B,'d.'); H=Skel(np.load('data/base.npz'),'h.')
co,vi,ls,uv,bi,bw=(B['dog_coat.'+k].astype('i8' if k in('vi','ls','bi') else 'f8') for k in ('co','vi','ls','uv','bi','bw')); n=len(co); lt=np.diff(np.append(ls,len(vi))); T=[]; 
for k in range(1,lt.max()-1): m=lt>k+1; T.append(np.stack([ls[m],ls[m]+k,ls[m]+k+1],1))
TL=np.concatenate(T); T=vi[TL]; a,b,c=co[T[:,0]],co[T[:,1]],co[T[:,2]]; fn=np.cross(b-a,c-a); ar=np.linalg.norm(fn,axis=1)/2; vn=np.zeros((n,3)); [np.add.at(vn,T[:,k],fn) for k in range(3)]; vn/=np.linalg.norm(vn,axis=1,keepdims=True)+1e-12
E=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); G=sparse.csr_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)); G.data[:]=1; G=sparse.diags(1/np.maximum(np.asarray(G.sum(1)).ravel(),1))@G
# ---- comb direction and length per bone (rest pose: he stands, nose to -y), blended with the weights, smoothed over the surface
side=np.abs(vn[:,0]); W=np.zeros((n,len(D.names))); np.add.at(W,(np.arange(n)[:,None].repeat(bi.shape[1],1),bi),bw)
DIR={'hips':(0,1,-.45),'spine':(0,1,-.30),'chest':(0,1,-.45),'neck':(0,.80,-.62),'head':(0,1,-.05),'ear.L':(.40,.75,-.42),'ear.R':(-.40,.75,-.42),'scap':(0,.55,-.85),'humer':(0,.35,-.95),'fore':(0,.18,-1),'pastern':(0,-.1,-1),'fpaw':(0,-.8,-.5),'tail1':(0,.98,-.2),'tail2':(0,.93,-.36),'tail3':(0,.76,-.65),'thigh':(0,.62,-.80),'shin':(0,.55,-.85),'meta':(0,-.1,-1),'hpaw':(0,-.8,-.5),'lid':(0,1,0)}
LEN={'hips':.0115,'spine':.0110,'chest':.0125,'neck':.0135,'head':.0062,'ear.L':.0050,'ear.R':.0050,'scap':.0110,'humer':.0085,'fore':.0060,'pastern':.0050,'fpaw':.0042,'tail1':.0130,'tail2':.0140,'tail3':.0125,'thigh':.0110,'shin':.0080,'meta':.0055,'hpaw':.0042,'lid':.003}
tag,edir=B['dog_coat.tag'],B['dog_coat.edir'].astype('f8')
for k in D.names:
    if k[0]=='e' and k[1].isdigit(): DIR[k]=(0,0,0); LEN[k]=.0058
    if k[0]=='t' and k[1:].isdigit(): DIR[k]=tuple(unit(D.T0[k]-D.P0[k])); LEN[k]=.0135+.002*math.sin(int(k[1:])/11*math.pi)
g=lambda d,nm:d.get(nm,d.get(nm.split('.')[0])); d=np.stack([W@np.array([g(DIR,x)[k] for x in D.names]) for k in range(3)],1); L=W@np.array([g(LEN,x) for x in D.names])
bel=np.clip(-vn[:,2]-.3,0,1)*np.clip((co[:,2]-.25)/.1,0,1)*(W[:,[D.ix[x] for x in('hips','spine','chest')]].sum(1)); d[:,2]+=bel*.6; L*=1-.35*bel
fr=np.clip(-vn[:,1]-.3,0,1)*W[:,[D.ix[x] for x in('chest','neck','scap.L','scap.R')]].sum(1); d+=fr[:,None]*np.array([0,.1,-1.6])          # chest front: down
d+=edir*1.0*(tag>0)[:,None]; L[tag==1]=.0062; L[tag==2]=.0045
hd=W[:,D.ix['head']]; mz=np.clip((-co[:,1]-.50)/.08,0,1)*hd; L*=1-.40*mz; d[:,2]-=.5*mz*np.clip(side,0,1)            # muzzle short, cheeks down
for _ in range(60): d-=(d*vn).sum(1,keepdims=True)*vn; d=.4*d+.6*(G@d); L=.6*L+.4*(G@L)
d-=(d*vn).sum(1,keepdims=True)*vn; d/=np.linalg.norm(d,axis=1,keepdims=True)+1e-9
def sm(f,k):
    r=np.random.default_rng(int(f*7+k)); K=r.normal(0,1,(9,3))*f; P=r.uniform(0,6.28,9); return np.sin(co@K.T+P).sum(1)/3
an=np.radians(16)*sm(9.,1)+np.radians(9)*sm(26.,2)                                             # gentle swirls
for c0,r0,s0 in (((.105,-.18,.47),.055,1.1),((-.105,-.18,.47),.055,-1.1),((0,-.30,.40),.06,.9),((.07,.30,.42),.05,.9),((-.07,.30,.42),.05,-.9)): an+=s0*np.exp(-(((co-np.array(c0))**2).sum(1)/r0**2))      # whorls on shoulders, chest and rump
d=d*np.cos(an)[:,None]+np.cross(vn,d)*np.sin(an)[:,None]
# ---- where the camera looks: dense there, thin elsewhere
Mh,Md,_=A.act(H,D,12.,proj.ns['gust']); vis=np.zeros(n)
EYE={8.6:(0.5737569027055414,-1.0831134099706605,0.38485517373806),9.0:(0.5280862569614023,-1.5614938086353778,0.36134123750885516),9.4:(0.46262954735625694,-2.0912222393831965,0.32494255927361804),10.0:(0.35374593212761585,-2.8583362977748914,0.26368903330901766),10.3:(0.3066539359865413,-3.1729801378346023,0.23719221955859118),12.0:(0.22123788476889186,-3.788773246780155,0.19061516773771495)}      # time: place of the camera (x, y, height above the stone). Fixed numbers, so that a change of the camera path does not give a different fur
for t,q in EYE.items():
    Md=A.act(H,D,t,proj.ns['gust'])[1]; X=np.einsum('nk,nkij->nij',bw,Md[bi]); p=np.einsum('nij,nj->ni',X[:,:,:3],co)+X[:,:,3]; nn=np.einsum('nij,nj->ni',X[:,:,:3],vn); nn/=np.linalg.norm(nn,axis=1,keepdims=True); e=np.array([q[0],q[1],A.LED+.62+q[2]])-p; e/=np.linalg.norm(e,axis=1,keepdims=True); vis=np.maximum(vis,np.clip(((nn*e).sum(1)+.45)/.35,0,1))
for _ in range(6): vis=np.maximum(vis,G@vis)*.5+.5*(G@vis)
hdw=W[:,[i for i,x in enumerate(D.names) if x in('head','neck') or (x[0]=='e' and x[1].isdigit())]].sum(1); dens=(.10+.90*vis)*(1+1.6*hdw)*(.012/np.maximum(L,.004))**.8; from scipy.spatial import cKDTree as _K; dcol=_K(B['dog_collar.co']).query(co)[0]; dens*=np.clip((dcol-.004)/.004,0,1); L*=np.clip(.22+.78*(dcol-.006)/.026,.22,1); dens[tag==1]*=2.6; dens[tag==2]*=.8
edge=np.zeros(n); 
wt=ar*dens[T].mean(1); f=rg.choice(len(T),N,p=wt/wt.sum()); r1=np.sqrt(rg.random(N)); r2=rg.random(N); w=np.stack([1-r1,r1*(1-r2),r1*r2],1); V=T[f]; ip=lambda F:(F[V]*(w[...,None] if F.ndim>1 else w)).sum(1)
P=ip(co); Nn=ip(vn); Nn/=np.linalg.norm(Nn,axis=1,keepdims=True); Dd=ip(d); Dd-=(Dd*Nn).sum(1,keepdims=True)*Nn; Dd/=np.linalg.norm(Dd,axis=1,keepdims=True); Bb=np.cross(Nn,Dd); Ln=ip(L)*rg.uniform(.72,1.18,N)
guard=rg.random(N)<.09; Ln[guard]*=1.38; hdr=ip(hdw)
# small tufts: neighbouring hairs lean together
ck=cKDTree(P); cs=rg.choice(N,N//22,replace=False); ci=cKDTree(P[cs]).query(P)[1]; cd=P[cs][ci]-P; ca=rg.normal(0,1,N//22)
ja=np.radians(rg.normal(0,11,N)+9*ca[ci]+np.where(guard,rg.normal(0,12,N),0)); T1=Dd*np.cos(ja)[:,None]+Bb*np.sin(ja)[:,None]; lift0=np.radians(np.clip(rg.normal(37,8,N),12,70)+np.where(guard,10,0)); lift1=np.radians(rg.normal(7,6,N)+np.where(guard,8,0)); cur=np.radians(rg.normal(0,10,N))
O=np.zeros((N,J,3)); pt=np.zeros((N,3))-Nn*.0006; O[:,0]=pt; B1=np.cross(Nn,T1)
for j in range(1,J):
    s=(j-.5)/(J-1); th=lift0*(1-s)+lift1*s; cu=cur*s; pt=pt+(Ln/(J-1))[:,None]*((T1*np.cos(cu)[:,None]+B1*np.sin(cu)[:,None])*np.cos(th)[:,None]+Nn*np.sin(th)[:,None]); O[:,j]=pt
O[:,1:]+= (cd*.30)[:,None]*np.linspace(.3,1,J-1)[None,:,None]
# ---- colour from the coat picture
im=np.asarray(Image.open('tex/d_coat_c.png').convert('RGB')).astype('f4')/255; from scipy.ndimage import gaussian_filter
im=np.where(im<=.04045,im/12.92,((im+.055)/1.055)**2.4); im=np.stack([gaussian_filter(im[...,k],1.6) for k in range(3)],-1); q=(uv[TL[f]]*w[...,None]).sum(1); h_,w_=im.shape[:2]; C=im[np.clip(((1-q[:,1])*h_).astype(int),0,h_-1),np.clip((q[:,0]*w_).astype(int),0,w_-1)]
ti=np.round(ip(tag.astype(float))).astype(int); er=ip((tag>0).astype(float))>.5; C[er&(ti==1)]=(.020,.016,.015); C[er&(ti==2)]=(.060,.036,.029); lu=C@[.3,.6,.1]; print('coat brightness percentiles',np.percentile(lu,[2,10,30,50,70,90,98]).round(3)); 
flex=np.clip((ip(L)-.004)/.010,0,1); print('strands',N,'length mm',np.percentile(Ln*1000,[5,50,95]).round(1),'area m2',ar.sum().round(3),'white',(lu>.25).mean().round(3))
tailw=np.clip(ip(W[:,[i for i,x in enumerate(D.names) if x[0]=='t' and x[1].isdigit()]].sum(1)),0,1); C=C*(1-.62*tailw*(lu>.12))[:,None]      # white tip of the tail: less bright, otherwise it looks like a pebble on the dark ground
rnd=rg.random(N).astype('f4')
def lic(M,ln):
    """noise drawn out along the direction of the fur: streaks as wide as a tuft and ln metres long, so that dark fur keeps its drawing in the shade"""
    i=rg.choice(N,M,replace=False); tr=cKDTree(P[i]); v=rg.normal(0,1,M); u=np.linspace(-1,1,9); g=np.cos(u*1.35)**2; o=sum(gk*v[tr.query(P+Dd*(uk*ln/2))[1]] for uk,gk in zip(u,g)); o-=o.mean(); return o/o.std()
st=.62*lic(N//3,.026)+.62*lic(7000,.075); st=np.clip(st/st.std(),-2.4,2.4)
np.savez('data/fur.npz',st=st.astype('f4'),V=V.astype('i4'),w=w.astype('f4'),O=O.astype('f4'),C=C.astype('f4'),L=Ln.astype('f4'),flex=flex.astype('f4'),N=Nn.astype('f4'),hd=hdr.astype('f4'),guard=guard,rnd=rnd); print(round(time.time()-t0,1),'s')
