# mouth_part.py [seg=1] : inside of the mouth: two rows of teeth (worn, yellowish, one gap), gums, tongue, dark cavity that starts at the lips; and the wet edge of the lower lids with the pink corner of the eye -> wip/part_teeth.npz, tex/teeth.png
from follow import *
opt=dict(a.split('=') for a in sys.argv[1:]); LO=opt.get('lo','0')=='1'; Fo=Follow(); H=Fo.H; bi=Fo.F.B.bi; mm=1e-3; R=256; K=len(H.KEYS)
VV,TT,UU,NN,DD=[],[],[],[],[]; n0=0
def add(V,T,U,D,N=None,flip=None):
    """V (n,3) m, U (n,2) px of the 256 picture (y down)"""
    global n0
    V=np.asarray(V,float); T=np.asarray(T); U=np.asarray(U,float)
    N=vnorm(V,T,False) if N is None else N
    if flip is not None and ((N*flip).sum(1).mean()<0): T=T[:,::-1]; N=-N
    VV.append(V); TT.append(T+n0); UU.append(np.stack([U[:,0]/R,1-U[:,1]/R],1)[T]); NN.append(N[T]); DD.append(D); n0+=len(V)
def grid(m,n,close=False):
    i=np.arange(m*n).reshape(m,n); j=np.roll(i,-1,1) if close else i[:,1:]; i=i if close else i[:,:-1]; a,b,c,d=i[:-1],j[:-1],j[1:],i[1:]; return np.stack([a,b,c,a,c,d],-1).reshape(-1,3)
# ------------------------------------------------------------------ teeth on an arch
WU_=[8.4,6.5,7.6,6.9,6.8,9.0]; WL_=[5.3,5.9,6.9,7.0,7.0,9.5]; rng=np.random.default_rng(4)
def arch(a,b,y0):
    f=np.linspace(0,math.pi/2,400); x,y=a*np.sin(f),y0-b*np.cos(f); s=np.r_[0,np.cumsum(np.hypot(np.diff(x),np.diff(y)))]
    def at(q): u=np.abs(q); X_=np.interp(u,s,x)*np.sign(q); Y_=np.interp(u,s,y); t=np.interp(u,s,f); n=np.stack([np.sin(t)*np.sign(q)/a,-np.cos(t)/b],-1); return X_,Y_,n/np.linalg.norm(n,axis=-1,keepdims=True)
    return at
def lowmove(P):
    """lower row: turns with the jaw; the wide open lip uncovers it a little more"""
    D=Fo.jawturn(P); D[H.KEYS.index('open')]+=np.array([0,0,3.4])*mm*np.interp(np.abs(P[:,:1])*1000,[10,20],[1,.35]); return D
def row(at,W_,edge,gum,up,gap=()):
    s=1 if up else -1; D0=(lambda P:np.zeros((K,len(P),3))) if up else lowmove; bounds=np.r_[0,np.cumsum(W_)]
    for sg in (-1,1):
        for i,w in enumerate(W_):
            if (sg,i) in gap: continue
            q=np.array([bounds[i]+.12,bounds[i]+w*.5,bounds[i+1]-.12])*sg; cx,cy,n=at(q); jit=rng.normal(0,.28,4); set_=np.array([-.55,.25,-.55]); e=edge(i)+jit[0]*.7+np.array([-.45,0,-.45])*-s*.0+s*np.array([.50,0,.45]); out=jit[1]*.6
            rows=[(gum+s*1.0,-.5),((gum+edge(i))/2,.35),(None,0.),(None,-1.9)]; P=[]; rows=[rows[k] for k in (0,2,3)] if LO else rows
            for z_,o in rows:
                zz=np.full(3,z_) if z_ is not None else (e if o==0. else e+s*.35); d=(set_+out+o)[:,None]*n; P.append(np.stack([cx+d[:,0],cy+d[:,1],zz],-1))
            P=np.array(P); tile=(rng.integers(0,3) if i<2 else rng.integers(3,6) if i<4 else rng.integers(6,8)); u=np.tile(np.array([2,16,30.])+32*tile,(len(rows),1)); v_=np.repeat(np.array([4,56,62.] if LO else [4,30,56,62.])[:,None],3,1); V=P.reshape(-1,3)*mm; nn=np.repeat(np.concatenate([n,0*n[:,:1]],1)[None],len(rows),0).reshape(-1,3); add(V,grid(len(rows),3),np.stack([u,v_],-1).reshape(-1,2),D0(V),flip=nn)
    # gum: scalloped edge over the necks of the teeth
    b=[0.]; zz=[gum-s*.6]
    for i,w in enumerate(W_):
        mis=False; b+=[bounds[i]+w*.5,bounds[i+1]]; zz+=[gum+s*1.3,gum-s*.7]
    q=np.r_[-np.array(b[:0:-1]),b]; ze=np.r_[zz[:0:-1],zz]
    for sg,i in gap: k=np.argmin(np.abs(q-sg*(bounds[i]+W_[i]/2))); ze[k-1:k+2]=gum-s*.4
    cx,cy,n=at(q); P=[]
    for o,dz in ((-.15,0),(.55,s*2.2),(-.6,s*8.)): P.append(np.stack([cx+n[:,0]*o,cy+n[:,1]*o,ze*(1 if dz==0 else 0)+(0 if dz==0 else gum+dz)],-1))
    P=np.array(P); m=len(q); V=P.reshape(-1,3)*mm; dark=np.abs(q)/np.abs(q).max(); u=np.tile(4+120*dark,(3,1)); v_=np.repeat(np.array([70,80,92.])[:,None],m,1); nn=np.repeat(np.concatenate([n,0*n[:,:1]],1)[None],3,0).reshape(-1,3); add(V,grid(3,m),np.stack([u,v_],-1).reshape(-1,2),D0(V),flip=nn)
    # plate behind the teeth (roof or floor side), dark: no view through a gap to the outside
    P=np.stack([np.stack([cx-n[:,0]*2.2,cy-n[:,1]*2.2,np.full(m,gum-s*2.0)],-1),np.stack([cx*.72,(cy+108)*.72-104,np.full(m,gum+s*3.0)],-1)]); V=P.reshape(-1,3)*mm; add(V,grid(2,m),np.stack([np.tile(100+20*dark,(2,1)),np.repeat(np.array([84,92.])[:,None],m,1)],-1).reshape(-1,2),D0(V),flip=np.tile([0,0,-s*1.],(2*m,1)))
UPZ=1474.6; LOZ=1474.2
row(arch(24.8,32.3,-108.4),WU_,lambda i:UPZ+[0,.5,-.3,.5,.8,1.2][i],1486.0,True)
row(arch(22.6,29.6,-108.8),WL_,lambda i:LOZ-[0,.1,-.3,.4,.8,1.4][i],1465.5,False,gap=((1,1),))
NROW=len(NN)            # teeth and gums end here
# ------------------------------------------------------------------ tongue
nu,nv=(7,5) if not LO else (5,4); u=np.linspace(0,1,nu); w=np.linspace(-1,1,nv+2 if not LO else nv+1); G,U=[],[]
for a in u:                                                             # a: 0 tip, 1 root
    yc=-132.5+54*a; hw=np.interp(a,[0,.12,.35,1],[4.5,12.5,16.8,17.5]); zt=np.interp(a,[0,.10,.4,.75,1],[1467.4,1469.6,1471.8,1473.0,1468.])
    for t in w: G.append((hw*t,yc+2.4*t*t*(1-a)*2,zt-5.2*abs(t)**2.4-1.0*np.exp(-(t/.16)**2)*(1-.5*a))); U.append((178+44*t*np.interp(a,[0,.12,1],[.35,.8,1]),8+84*a))
V=np.array(G)*mm; T=grid(nu,len(w)); D=Fo.jawturn(V)*.96; k=H.KEYS.index; lift=np.interp(V[:,1]*1000,[-133,-110,-80],[.6,1,1.])
D[k('ee')]+=np.stack([0*lift,-1.0*lift,2.2*lift],1)*mm; D[k('oo')]+=np.stack([0*lift,4.0*lift,.6*lift],1)*mm; D[k('open')]+=np.stack([0*lift,-1.5*lift,1.6*lift],1)*mm; add(V,T,U,D,flip=np.tile([0,0,1.],(len(V),1)))
NTONG=len(NN)
# ------------------------------------------------------------------ cavity: starts exactly at the edge of the lips and follows them
lp=H.loop; P=Fo.F.co[lp]*1000; low=H.low; lx=np.sqrt(np.clip(1-(np.abs(P[:,0])/27.6)**2,0,1)); sg=np.where(low,-1.,1.)*np.minimum(1,lx*1.6); D0=Fo.D[:,lp]
rings=[(P,D0,3.)]; J=lambda Q,kk:Fo.jawturn(Q*mm)*np.where(low,kk,0)[None,:,None]
Q=np.stack([P[:,0]*.985,P[:,1]+1.2+3.6*(1-lx),P[:,2]+3.6*sg],1); rings.append((Q,D0*1.,22.))
Q=np.stack([P[:,0]*.99,P[:,1]+3.0+7.*(1-lx),P[:,2]+np.where(low,9.5,10.)*sg],1); rings.append((Q,D0*.45+J(Q,.55),48.))
Q=np.stack([P[:,0]*1.12,P[:,1]*.55-46,1476+np.where(low,14.,13.)*sg],1); rings.append((Q,D0*.15+J(Q,.85),72.))
Q=np.stack([P[:,0]*.80,0*P[:,0]-76,1475+np.where(low,12.,10.)*sg],1); rings.append((Q,J(Q,.7),90.)); Q=np.stack([P[:,0]*0,0*P[:,0]-60,1473+0*sg],1); rings.append((Q,J(Q,.4)*0,94.))
if LO: rings=[rings[i] for i in (0,1,2,5)]
m=len(P); V=np.concatenate([r[0] for r in rings])*mm; D=np.concatenate([r[1] for r in rings],1); a_=np.linspace(0,1,m); U=np.concatenate([np.stack([226+28*np.abs(2*a_-1),np.full(m,r[2])],1) for r in rings]); c=np.array([0,-105,1475.])*mm; T=grid(len(rings),m,True); Nn=vnorm(V,T,False); add(V,T,U,D,flip=c-V)
NMOUTH=len(NN)          # pieces up to here lie inside the mouth
# ------------------------------------------------------------------ wet edge of the lower lid and the pink corner of the eye
for sd in 'lr':
    L=Fo.L; ce,r,_=L.E[sd]; sx=1 if sd=='l' else -1; v=L.R[sd]['out1'][np.r_[14,L.lo]]; p=Fo.F.co[v]; o=np.argsort(np.abs(p[:,0])); p=p[o]; n_=6 if LO else 11; t=np.linspace(.03,.97,n_); s_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]; s_/=s_[-1]; e=np.stack([np.interp(t,s_,p[:,k]) for k in range(3)],1); nr=nrm(e-ce); e=ce+nr*r; upv=np.array([0,0,1.])-nr*nr[:,2:3]; upv=nrm(upv); th=np.sin(np.pi*t)**.5
    a=e+nr*.00012+upv*(.00062*th)[:,None]; b=e+nr*(.00050*th+.00012)[:,None]+upv*(.00018*th)[:,None]; q=e+nr*(.00040)-upv*.00055; V=np.concatenate([a,b,q]); nn=np.concatenate([nrm(nr+upv*1.1),nrm(nr+upv*.35),nrm(nr-upv*.2)]); U=np.concatenate([np.stack([8+40*t,np.full(n_,y)],1) for y in (104.,112.,120.)]); T=grid(3,n_); k=(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])*nn[T[:,0]]).sum(1).sum()<0; T=T[:,::-1] if k else T; add(V,T,U,Fo.lid(V,sd,False,'out1'),N=nn)
    # corner of the eye: small wet lump
    i=L.R[sd]['out1'][0]; q=Fo.F.co[i]; nr=nrm(q-ce); side=nrm(np.cross(nr,[0,0,1.]))*(1 if np.cross(nr,[0,0,1.])[0]*sx>0 else -1); upv=np.cross(side,nr); upv*=np.sign(upv[2]); g=[]; uu=[]; gg=[]; n1,n2=(4,3) if LO else (6,4); C_=ce+nrm(q-ce+side*.0011)*(r-.00015)
    for a1 in np.linspace(0,1,n1):
        for b1 in np.linspace(-1,1,n2): w_=math.sqrt(max(0,1-(2*a1-1)**2)); g.append(C_+side*(2*a1-1)*.0021+upv*b1*w_*.00125*(1-.35*(a1))+nr*(.00055*w_*math.sqrt(max(0,1-b1*b1)))); uu.append((60+18*a1,112+8*b1)); 
    V=np.array(g); T=grid(n1,n2); add(V,T,uu,.5*(Fo.lid(V,sd,False,'out1')+Fo.lid(V,sd,True,'out1')),flip=np.tile(nr,(len(V),1)))
# the shadow picture of the game is too coarse to darken the inside of a mouth: the sun would shine on the tongue and the sky would gleam on the palate. so all normals in there look down and forward, away from sun and sky (the winding stays: visible side = front side)
# but looking straight down they got no light at all and the open mouth was a black hole: the front teeth look forward, the tip of the tongue half forward, the deeper the more down
for i_ in range(NMOUTH):
    y_=VV[i_][:,1][TT[i_]-(TT[i_].min())][...,None]; k_=sstep(-.112,-.134,y_)*(1. if i_<NROW else .60 if i_<NTONG else 0.); NN[i_]=nrm(.22*NN[i_]+np.array([0,-.50,-.85])*(1-k_)+np.array([0,-.95,-.12])*k_)
V,T,TU,NC,D=np.concatenate(VV),np.concatenate(TT),np.concatenate(UU),np.concatenate(NN),np.concatenate(DD,1); W=np.zeros((len(V),len(bi))); W[:,bi['head']]=1; a=np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1)>1e-12; T,TU,NC=T[a],TU[a],NC[a]
save_part('teeth'+('_m' if LO else ''),V,T,TU,NC,W,D=D,material='tomeu_teeth',tex='teeth.png',rough=.3,double=False)          # one-sided: the backs of the far teeth stay invisible
# ------------------------------------------------------------------ picture 256 x 256
def picture():
    k=4; n=R*k; im=np.zeros((n,n,3),'f4'); y,x=np.mgrid[0:n,0:n]/k; r2=np.random.default_rng(9); ss=sstep; col=lambda *c:np.array(c,'f4')
    def noise(sc,seed): g=np.random.default_rng(seed).random((n//sc+2,n//sc+2)); return np.asarray(Image.fromarray((g*255).astype('u1')).resize((n,n),Image.BICUBIC),'f4')/255-.5
    for t in range(8):
        d=(1.,.93,.98,.62,.56,.50,.27,.20)[t]; m=(x>=32*t)&(x<32*t+32)&(y<66); q=(x-32*t-16)/16; v=y/64; c=col(222,206,170)*(1-.0*v[...,None])+0; c=c*(1-ss(.36,.0,v)[...,None]*np.array([.22,.32,.42])); c=c*(1-(ss(.62,1.,np.abs(q))*.42)[...,None]*np.array([.8,1,1.2])); c=c*(1-(np.exp(-((v-.55-.05*np.sin(q*3+t))/.05)**2)*.05)[...,None]); c=c+np.array([12,16,22.])*ss(.80,.97,v)[...,None]*(1-np.abs(q))[...,None]; c=c*(1+noise(10,t)*.10+noise(40,t+9)*.16)[...,None]; im[m]=(c*d)[m]
    m=(y>=66)&(y<96)&(x<128); c=(col(178,88,80)*(1-ss(0,1,(x-4)/120)*.74)[...,None])*(1+noise(12,31)*.16)[...,None]*(1-.25*ss(80,94,y))[...,None]; im[m]=c[m]
    m=(x>=128)&(x<222)&(y<98); q=(x-178)/44; c=col(205,104,96)*(1-ss(.0,1.,(y-8)/84)*.76)[...,None]; c=c*(1-.28*np.exp(-(q/.07)**2)*ss(0,30,y)*(1-ss(60,90,y)))[...,None]; c=c*(1+noise(5,41)*.20+noise(16,42)*.16)[...,None]; c=c+(col(176,150,140)-c)*(.18*ss(14,40,y)*(1-ss(40,70,y))*(1-np.abs(q)))[...,None]; im[m]=c[m]
    m=(x>=222)&(y<98); c=col(158,80,72)*(1-ss(4,66,y)*.84)[...,None]*(1+noise(12,51)*.10)[...,None]; im[m]=c[m]
    m=(y>=98)&(y<126)&(x<54); c=col(186,132,118)+(col(164,98,86)-col(186,132,118))*ss(104,120,y)[...,None]; im[m]=c[m]; m=(y>=98)&(y<126)&(x>=54)&(x<84); c=col(196,112,102)*(1+noise(8,61)*.2)[...,None]; im[m]=c[m]
    im[(y>=126)]=col(60,22,20); im=np.clip(im,0,255).reshape(R,k,R,k,3).mean((1,3)); Image.fromarray((im+.5).astype('u1')).save(A+'/tex/teeth.png')
if not LO: picture()
