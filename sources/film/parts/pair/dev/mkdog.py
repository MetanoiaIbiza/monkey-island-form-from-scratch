# film version of the dog: old button ears flattened into the skull, new half-pricked ears with folded tips, neck, shoulder blades, waist, haunches, smooth tail (12 bones) -> data/dog.npz
import sys,time; sys.path[:0]=['.','dev']; from pair_kit import *; from scipy import sparse; from scipy.sparse.linalg import spsolve
t0=time.time(); B=np.load('data/base.npz'); D=Skel(B,'d.'); nb0=len(D.names); ss=lambda a,b,x:(lambda q:q*q*(3-2*q))(np.clip((x-a)/(b-a),0,1))
co,vi,ls,uv,bi,bw=(B['dog_coat.'+k].astype('i8' if k in('vi','ls','bi') else 'f8') for k in ('co','vi','ls','uv','bi','bw')); n=len(co)
W=np.zeros((n,nb0)); np.add.at(W,(np.arange(n)[:,None].repeat(bi.shape[1],1),bi),bw); ix=D.ix; lt=np.diff(np.append(ls,len(vi)))
def fan(ls,lt,vi):
    T=[]
    for k in range(1,lt.max()-1): m=lt>k+1; T.append(np.stack([ls[m],ls[m]+k,ls[m]+k+1],1))
    return vi[np.concatenate(T)]
T=fan(ls,lt,vi); E=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); A=sparse.csr_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)); A.data[:]=1; G=sparse.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
def vnorm(v): fn=np.cross(v[T[:,1]]-v[T[:,0]],v[T[:,2]]-v[T[:,0]]); o=np.zeros_like(v); [np.add.at(o,T[:,k],fn) for k in range(3)]; return o/(np.linalg.norm(o,axis=1,keepdims=True)+1e-12)
# ---- old ears become a smooth patch of the skull
base={}
for s,o in (('L',1),('R',-1)):
    e=W[:,ix['ear.'+s]]; m=e>.10
    for _ in range(2): m=(A@m.astype(float))>0
    ring=((A@m.astype(float))>0)&~m; base[s]=co[ring].mean(0); print('ear ring',s,ring.sum(),'centre',base[s].round(4),'min',co[ring].min(0).round(3),'max',co[ring].max(0).round(3))
    I=np.flatnonzero(m); L=(sparse.eye(n)-G).tocsr(); L2=(L@L).tocsr(); Lf=L2[I][:,I]; rhs=-(L2[I][:,np.flatnonzero(~m)]@co[~m]); co[I]=np.stack([spsolve(Lf.tocsc(),rhs[:,k]) for k in range(3)],1)
    W[I]=0; W[I,ix['head']]=1.
# ---- body forms (rest pose: he stands, nose to -y)
def forms(co,vn=None,W=None):
    x,y,z=co.T; q=co.copy(); g=lambda a,c,r: np.exp(-((a-c)/r)**2)
    up=ss(.40,.50,z)                                                          # upper half of the body
    kx=1-.17*g(y,-.285,.060)*ss(.44,.52,z)-.12*g(y,.105,.085)*ss(.33,.45,z)+.05*g(y,-.075,.07)*up+.05*g(y,.25,.06)*ss(.40,.48,z); q[:,0]=x*kx
    if vn is not None:
        ax=np.abs(x); d=.0090*g(ax,.052,.024)*g(y,-.150,.045)*ss(.50,.55,z)                                        # shoulder blades
        d-=.0045*g(ax,0,.016)*(g(y,-.15,.06)+.7*ss(-.08,0,y)*(1-ss(.16,.24,y)))*ss(.50,.54,z)                   # groove between them and along the spine
        d+=.0035*g(ax,.030,.014)*ss(-.08,0,y)*(1-ss(.16,.24,y))*ss(.50,.54,z)                                   # long muscles of the back
        d+=.0060*g(ax,.055,.020)*g(y,.225,.030)*ss(.48,.52,z)                                                  # hip bones
        th=W[:,[ix['thigh.L'],ix['thigh.R']]].sum(1); sh=W[:,[ix['shin.L'],ix['shin.R']]].sum(1); out=np.clip(np.sign(x)*vn[:,0],0,1); d+=.026*np.sqrt(np.clip(th,0,1))*out*g(z,.37,.10)+.010*sh*out*g(z,.27,.06)       # thighs
        d+=.0050*g(z,.335,.05)*W[:,[ix['humer.L'],ix['humer.R'],ix['scap.L'],ix['scap.R']]].sum(1)*out     # upper arm
        q+=vn*d[:,None]
    return q
vn=vnorm(co); co=forms(co,vn,W)
for _ in range(3): lap=G@co-co; w=np.clip(W[:,[ix[k] for k in('hips','spine','chest','neck','thigh.L','thigh.R')]].sum(1),0,1)[:,None]*.35; co+=lap*w
# ---- new ears: leaf shaped shell, 6 bones along the axis. s=0 base .. 1 tip
NU,NV=46,22; LEN=.134; earB=[]; EV=[]; EF=[]; EW=[]; EUV=[]; EIN=[]; EDIR=[]
def ear(o,anchor):
    a=unit([.46*o,.10,.88]); b=np.array([.84*o,.46,-.30]); b=unit(b-a*(a@b)); nn=np.cross(a,b)*o                                       # axis, across (inner to outer edge), back side of the ear
    s=np.linspace(0,1,NU); P=[np.array(anchor,float)]; Fr=[]; fa=unit(b*math.cos(math.radians(26))+a*math.sin(math.radians(26)))
    prof=lambda q: 128*ss(.42,.74,q)+14*ss(.74,1,q)-12*ss(0,.35,q)                                      # degrees turned towards the front: first a little back, then the fold
    for i in range(NU):
        R=rot(fa*o,prof(s[i])); Fr.append(np.stack([R@a,R@b,R@nn],1)); 
        if i<NU-1: P.append(P[-1]+Fr[-1][:,0]*LEN/(NU-1))
    P=np.array(P); Fr=np.array(Fr); hw=np.interp(s,[0,.10,.25,.45,.62,.78,.90,.96,1.],[.0290,.0325,.0345,.0320,.0275,.0205,.0130,.0075,.0008]); th=np.radians(np.interp(s,[0,.2,.42,.55,.7,1],[88,66,40,26,30,22])); tk=np.interp(s,[0,.2,.6,1],[.0060,.0040,.0030,.0018])
    V=[]; c=np.linspace(-1,1,NV); 
    for side in (1,-1):                                                                                     # back side with fur, inner side
        for i in range(NU):
            R=hw[i]/th[i]; f=c*th[i]; lx=R*np.sin(f); ln=-R*(1-np.cos(f)); ed=np.sqrt(np.clip(1-c**6,0,1)); nx,nz=np.sin(f),np.cos(f); lx=lx+side*tk[i]/2*nx*ed; ln=ln+side*tk[i]/2*nz*ed; V.append(P[i]+lx[:,None]*Fr[i][:,1]+ln[:,None]*Fr[i][:,2])
    return np.concatenate(V),P,Fr,s
names=list(D.names); par=[(names.index(D.par[k]) if D.par[k] else -1) for k in names]; fr=[np.eye(3) for k in names]; head=[D.P0[k] for k in names]; tail_=[D.T0[k] for k in names]; NEB=6
allV=[co]; allF=[vi]; allLs=[ls]; allUV=[uv]; allW=[W]; off=n; tag=[np.zeros(n)]; ED=[np.zeros((n,3))]
for s,o in (('L',1),('R',-1)):
    an=base[s]+np.array([-.006*o,.004,-.010]); V,P,Fr,su=ear(o,an); m=len(V); q=np.arange(2*NU*NV).reshape(2,NU,NV); f=[]
    for k in (0,1):
        a_,b_,c_,d_=q[k,:-1,:-1],q[k,:-1,1:],q[k,1:,1:],q[k,1:,:-1]; w=np.stack([a_,b_,c_,d_] if (k==0)==(o>0) else [a_,d_,c_,b_],-1).reshape(-1,4); f.append(w)
    for e in (0,-1):                                                                                           # rims
        a_,b_,c_,d_=q[0,:-1,e],q[0,1:,e],q[1,1:,e],q[1,:-1,e]; f.append(np.stack([a_,b_,c_,d_] if (e==0)==(o>0) else [a_,d_,c_,b_],-1))
    f=np.concatenate(f); ids=[]; pos=np.linspace(0,1,NEB+1)[:-1]
    for j in range(NEB): i=int(round(pos[j]*(NU-1))); i2=int(round((pos[j]+1/NEB)*(NU-1))); names.append(f'e{j}.{s}'); par.append(ix['head'] if j==0 else len(names)-2); head.append(P[i]); tail_.append(P[min(i2,NU-1)]); ids.append(len(names)-1); fr.append(Fr[(i+min(i2,NU-1))//2])
    w=np.zeros((m,60)); sv=np.tile(np.repeat(su,NV),2); 
    for i in range(m):                                                                                         # smooth weights along the chain, the very base belongs to the head
        x=sv[i]*NEB-.0; j=int(np.clip(math.floor(x-.5),-1,NEB-1)); k=np.clip(x-.5-j,0,1); k=k*k*(3-2*k)
        if j<0: w[i,ix['head']]+= (1-k)*1. ; w[i,ids[0]]+=k
        elif j>=NEB-1: w[i,ids[NEB-1]]+=1
        else: w[i,ids[j]]+=1-k; w[i,ids[j+1]]+=k
    allV.append(V); allF.append((f[:,::-1]+off).ravel()); allLs.append(np.arange(len(f))*4+sum(len(x) for x in allF[:-1])); allUV.append(np.tile([[.5,.5]],(4*len(f),1)).astype(float)); allW.append(w); tag.append(np.repeat([1,2],NU*NV).astype(float)); ED.append(np.tile(np.repeat(Fr[:,:,0],NV,0),(2,1))); off+=m
    print('ear',s,'top',V[:,2].max().round(3),'tip',P[-1].round(3),'anchor',an.round(3))
# ---- tail: 12 bones along the axis
NT=12; tw=W[:,[ix['tail1'],ix['tail2'],ix['tail3']]].sum(1); axis=np.array([D.P0['tail1']-(0,.02,0),D.P0['tail1'],D.P0['tail2'],D.P0['tail3'],D.T0['tail3']]); 
u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(axis,axis=0),axis=1))]; from scipy.interpolate import CubicSpline; cs=CubicSpline(u,axis); us=np.linspace(u[1],u[-1],400); pts=cs(us)
m=tw>.02; from scipy.spatial import cKDTree; sv=(us[cKDTree(pts).query(co[m])[1]]-u[1])/(u[-1]-u[1]); ids=[]
for j in range(NT): names.append(f't{j}'); par.append(ix['hips'] if j==0 else len(names)-2); head.append(cs(u[1]+(u[-1]-u[1])*j/NT)); tail_.append(cs(u[1]+(u[-1]-u[1])*(j+1)/NT)); ids.append(len(names)-1); fr.append(np.eye(3))
W2=np.zeros((len(co),60)); W2[:,:nb0]=W; r=np.flatnonzero(m); W2[r][:,[ix['tail1'],ix['tail2'],ix['tail3']]]; 
for k,i in enumerate(r):
    a=tw[i]; W2[i,[ix['tail1'],ix['tail2'],ix['tail3']]]=0; x=sv[k]*NT-.5; j=int(np.clip(math.floor(x),-1,NT-1)); f=np.clip(x-j,0,1)
    if j<0: W2[i,ids[0]]+=a
    elif j>=NT-1: W2[i,ids[NT-1]]+=a
    else: W2[i,ids[j]]+=a*(1-f); W2[i,ids[j+1]]+=a*f
allW[0]=W2; V=np.concatenate(allV); vi2=np.concatenate(allF); ls2=np.concatenate(allLs); uv2=np.concatenate(allUV); Wt=np.concatenate([np.pad(w,((0,0),(0,60-w.shape[1]))) for w in allW])[:,:len(names)]
o_=np.argsort(-Wt,1)[:,:5]; bw2=np.take_along_axis(Wt,o_,1); bw2/=bw2.sum(1,keepdims=True)
out={'d.bones':np.array(names),'d.par':np.array(par),'d.head':np.array(head),'d.tail':np.array(tail_),'d.fr':np.array(fr)}
def add(nm,co,vi,ls,uv,bi,bw,**k):
    for a,b in dict(co=co.astype('f4'),vi=vi.astype('i4'),ls=ls.astype('i4'),uv=uv.astype('f4'),bi=bi.astype('i2'),bw=bw.astype('f4'),**k).items(): out[f'{nm}.{a}']=b
add('dog_coat',V,vi2,ls2,uv2,o_,bw2,tag=np.concatenate(tag).astype('i1'),edir=np.concatenate(ED).astype('f4'))
for nm in ('dog_collar','dog_ring','dog_eye','dog_nose'): add(nm,forms(B[nm+'.co'].astype('f8')) if nm in('dog_collar','dog_ring') else B[nm+'.co'],B[nm+'.vi'],B[nm+'.ls'],B[nm+'.uv'],B[nm+'.bi'],B[nm+'.bw'])
top=[(yy,round(float(V[:n][(abs(V[:n,0])<.02)&(abs(V[:n,1]-yy)<.006),2].max()),3)) for yy in (-.34,-.32,-.30,-.28,-.26,-.24,-.22,-.20,-.16,-.1,0,.1,.2)]; print('back line',top); cc=out['dog_collar.co']; print('collar',cc.min(0).round(3),cc.max(0).round(3))
np.savez('data/dog.npz',**out); print('verts',len(V),'faces',len(ls2),'bones',len(names),round(time.time()-t0,1),'s')
