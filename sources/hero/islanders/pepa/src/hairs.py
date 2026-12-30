# hairs.py : Pepa's hair -> wip/part_hair.npz. combed back loosely into a full bun: closed base with soft locks, thin strands over it, fine short hair at the hairline, curls at temples and nape, some loose hairs
# measures in mm (scaled at the end). picture: tex_hair.py, places in it: hairuv.py. python hairs.py [lo] builds the thinner version for phones
from skull import *; from hairuv import uv as UV
LO='lo' in sys.argv; K=Skull(); rng=np.random.default_rng(8); V_,N_,U_,T_=[],[],[],[]; n_=0; CNT={}; NA_=[]
def add(V,N,U,T,name):
    global n_; NA_.append(name); V_.append(np.asarray(V,float)); N_.append(nrm(np.asarray(N,float))); U_.append(np.asarray(U,float)); T_.append(np.asarray(T,int)+n_); n_+=len(V); CNT[name]=CNT.get(name,0)+len(T)
mm=1000.; ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
def grid(nu,nv,wrap=False):
    o=[]
    for j in range(nv-1):
        for i in range(nu if wrap else nu-1): a,b=j*nu+i,j*nu+(i+1)%nu; o+=[(a,b,b+nu),(a,b+nu,a+nu)]
    return np.array(o)
def orient(V,N,T): V,N,T=np.asarray(V,float),np.asarray(N,float),np.asarray(T); f=(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])*N[T].sum(1)).sum(1)<0; T=T.copy(); T[f]=T[f][:,::-1]; return T
# ------------------------------------------------ closed base
SG=lambda s: .13*np.sin(np.clip(np.abs(s)/118,0,1)*np.pi)*-np.sign(s)          # the hair at the sides sags a little before it rises to the bun
def bumps(n,seed,wmin=2.0,wmax=4.4):      # round locks of different widths over n columns, 0..1 profile
    r=np.random.default_rng(seed); e=[0.]; 
    while e[-1]<n: e.append(e[-1]+r.uniform(wmin,wmax))
    e=np.array(e)*n/e[-1]; h=r.uniform(.45,1.,len(e)); x=np.arange(n)+.0; k=np.clip(np.searchsorted(e,x,'right')-1,0,len(e)-2); q=(x-e[k])/(e[k+1]-e[k]); return h[k]*np.sin(np.pi*np.clip(q,0,1))**.7
NA,NT=(44,7) if LO else (72,10)
def liftf(s,t):      # height of the combed hair over the skull (mm)
    a=np.abs(s); top=np.interp(a,[0,40,75,100,120,150,185,236],[11.5,11.0,10.0,8.5,8.0,7.5,6.5,6.0]); return -.1+(top+.1)*(1-np.exp(-(np.clip(np.asarray(t,float),0,None)/np.interp(a,[0,60,110,236],[.27,.25,.14,.14]))**1.22))+3.0*np.exp(-((np.asarray(t)-1)/.2)**2)
def cap_at(s,t,extra=0.):
    """points on the surface of the combed hair for hairline positions s (k,) and way t (k,m)"""
    s=np.atleast_1d(np.asarray(s,float)); d0=K.line(s,5.); t=np.asarray(t,float); t=np.tile(t,(len(s),1)) if t.ndim==1 else t; o=np.stack([K.way(d0[i:i+1],t[i],SG(s[i:i+1])[:,None])[0] for i in range(len(s))]); k,m,_=o.shape; L=liftf(s[:,None],t)+extra; d=o.reshape(-1,3); return (K.P(d,L.reshape(-1)/mm)*mm).reshape(k,m,3),K.N(d).reshape(k,m,3)
TE=.90; s_=np.linspace(-236,236,NA,endpoint=False)+2.3; tt=np.r_[0,.05,.12,.22,.34,.47,.60,.73,.86,1.][:NT] if not LO else np.r_[0,.06,.16,.32,.54,.78,1.]; b0,b1=bumps(NA,3),bumps(NA,9,2.4,5.2); br=np.stack([b0*(1-u)+np.roll(b1,1)*u for u in tt],1); amp=(2.9*np.sin(np.pi*np.clip(tt*1.05,0,1))**.95+.12)[None]*np.interp(np.abs(s_),[0,30,110,236],[.8,1,1,.8])[:,None]
P,Nn=cap_at(s_,tt*TE,br*amp); P=P.reshape(-1,3); Tc=[]
g=grid(NT,NA); last=np.array([[(NA-1)*NT+j,j,j+1,(NA-1)*NT+j+1] for j in range(NT-1)]); g=np.concatenate([g,last[:,[0,1,2]],last[:,[0,2,3]]]); g=orient(P,Nn.reshape(-1,3),g); vn=vnorm(P,g,False); vn=np.where((vn*Nn.reshape(-1,3)).sum(1,keepdims=True)<0,-vn,vn); vn=nrm(.62*vn+.38*Nn.reshape(-1,3))
BA=(br*amp); 
def BH(s,t,wd=0.):
    """height of the locks of the base over the combed surface at s,t (the highest place over the width wd)"""
    x=(np.asarray(s,float)[...,None]+np.linspace(-.5,.5,5)*wd-s_[0])/(s_[1]-s_[0]); i=np.floor(x).astype(int); f=x-i; j=np.clip(np.interp(np.asarray(t,float)/TE,tt,np.arange(NT)),0,NT-1.001)[...,None]; k=np.floor(j).astype(int); g=j-k; q=(BA[i%NA,k]*(1-f)+BA[(i+1)%NA,k]*f)*(1-g)+(BA[i%NA,k+1]*(1-f)+BA[(i+1)%NA,k+1]*f)*g; return q.max(-1)
G=4 if not LO else 4; w=(np.arange(NA)+(1 if LO else 2))/NA*G; tri=lambda x:1-np.abs((x%2)-1); uu=np.repeat(tri(w)[:,None],NT,1); vv=np.tile(tt[None]*.98+.0,(NA,1)); add(P,vn,UV('cap',uu.reshape(-1),vv.reshape(-1)),g,'base')
# ------------------------------------------------ strips and ribbons
def ribbon(P,up,w,reg,name,u=(0,1),v=(0,1),rnd=.55,soft=None,vol=None,tip=True):
    """flat strand along P (k,3), lies with its back to `up`; w width per point"""
    P=np.asarray(P,float); k=len(P); T=nrm(np.gradient(P,axis=0)); up=np.asarray(up,float); B=nrm(np.cross(T,up)); Nn=np.cross(B,T); w=np.broadcast_to(np.asarray(w,float),(k,))[:,None]; L,R=P-B*w/2,P+B*w/2; l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; vv=v[0]+(v[1]-v[0])*l/l[-1]; nn=Nn if vol is None else nrm(Nn*(1-(soft or .5))+vol*(soft or .5))
    V=np.stack([L,R],1).reshape(-1,3); N=np.stack([nrm(nn-B*rnd),nrm(nn+B*rnd)],1).reshape(-1,3); U=np.stack([UV(reg,np.full(k,u[0]),vv),UV(reg,np.full(k,u[1]),vv)],1).reshape(-1,2); add(V,N,U,orient(V,N,grid(2,k)),name)
def spread(n,seed,dens):       # n places over the hairline with a density function
    x=np.linspace(-236,236,2000); c=np.cumsum(dens(np.abs(x))); c/=c[-1]; r=np.random.default_rng(seed); return np.interp((np.arange(n)+r.uniform(.1,.9,n))/n,c,x)
STR=[]; ROW=tt[1:]*TE      # the points of the strands lie on the rows of the base: so both run side by side and none dips into the other
def strips(n,seed,t0,ln,w,ex,regs,name,dens=lambda a:np.interp(a,[0,60,110,150,236],[1.2,1.2,1.,.7,.6]),drift=5.,seg=6,rnd=.14):          # the strands take their light from the shape of the head (soft), hardly from their own roundness (rnd): so they melt together
    r=np.random.default_rng(seed)
    for i_,s in enumerate(spread(n,seed,dens)):
        a=r.uniform(*t0); b=min(a+r.uniform(*ln),.985); t=np.r_[a,ROW[(ROW>a+.025)&(ROW<b-.025)],b]; seg=len(t); q=(t-a)/(b-a); ds=r.normal(0,drift)*q**1.3+r.normal(0,1.6)*np.sin(q*np.pi*r.uniform(1,2.2)); e=r.uniform(*ex)*0+ex[0]+(ex[1]-ex[0])*((i_*.618034+seed*.37)%1); k=regs[r.integers(len(regs))]; f=r.random()<.5; W_=r.uniform(*w); lift=BH(s+ds,t,W_*.7)+e*np.sin(np.pi*np.clip(q*.9+.05,0,1))**.8+.35; pts=[]; ups=[]
        for j in range(seg): p,nn=cap_at([s+ds[j]],[t[j]],lift[j]); pts.append(p[0,0]); ups.append(nn[0,0])
        ww=W_*(.55+.45*np.sin(np.pi*np.clip(q*.8+.15,0,1)))*(1-.35*q); STR.append([np.array(pts),np.array(ups),ww,k,name,(1,0) if f else (0,1),rnd,.30+e*(.35+.65*np.sin(np.pi*np.clip(q*.9+.05,0,1))**.8),t<TE+.004])
if not LO:
    strips(66,21,(.045,.10),(.86,.94),(11,17),(.2,1.3),('s0','s1','s2'),'strands',seg=7); strips(32,22,(.10,.34),(.52,.75),(10,15),(.5,2.),('s0','s1','s2','g0'),'strands'); strips(19,23,(.045,.10),(.72,.92),(7,12),(.5,1.7),('g0',),'strands',seg=7,dens=lambda a:np.exp(-((a-70)/24)**2)+.16); strips(20,24,(.08,.4),(.4,.6),(9,14),(1.3,3.3),('w0','w1'),'loose',drift=16.,seg=7)      # most strands run through from the hairline to the ribbon: no ends show on top of the head
else: strips(46,21,(.045,.10),(.86,.94),(15,22),(.3,1.5),('s0','s1','s2','s0'),'strands',seg=5); strips(18,23,(.045,.10),(.74,.92),(8,13),(.6,1.9),('g0',),'strands',seg=5,dens=lambda a:np.exp(-((a-70)/24)**2)+.20); strips(9,24,(.08,.3),(.5,.6),(10,15),(1.3,2.8),('w0','w1'),'loose',drift=14.,seg=5)      # the strands run through from the hairline to the ribbon, so that no ends show
# both edges of a strand follow the base at the strand's own height (neighbours differ clearly): the order never changes along the way, no cut off pieces of strands are seen. where the base still comes through between two points both are raised
from kit import BVH
cap_=BVH(P/mm,g); fq=np.array([0,.25,.5,.75]); aq=(.1,.5,.9)
def high(X,O): L_=cap_.near(X/mm)[0]*mm; d=((X-L_)*O).sum(1); return np.where(np.linalg.norm(X-L_,axis=1)<9,d,np.nan)
E_=[]
for p,up,ww,*_ in STR: B=nrm(np.cross(nrm(np.gradient(p,axis=0)),up)); E_.append([p-B*ww[:,None]/2,p+B*ww[:,None]/2])
cut_=np.cumsum([0]+[len(q[0]) for q in STR]); UP=np.concatenate([q[1] for q in STR]); HT=np.concatenate([q[7] for q in STR]); ON=np.concatenate([q[8] for q in STR]); ED=[np.concatenate([q[a] for q in E_]) for a in (0,1)]; sid=np.repeat(np.arange(len(STR)),np.diff(cut_)); J=np.flatnonzero(sid[:-1]==sid[1:]); J=J[ON[J]&ON[J+1]]
for _ in range(3):
    for a in (0,1): h_=high(ED[a],UP); k_=ON&~np.isnan(h_); ED[a][k_]+=UP[k_]*np.clip(HT-h_,-4,4)[k_][:,None]
for it in range(5):
    M_=[ED[0]*(1-a)+ED[1]*a for a in aq]; X=np.stack([[m_[J]*(1-f)+m_[J+1]*f for f in fq] for m_ in M_]); O=np.broadcast_to(nrm(UP[J]+UP[J+1])[None,None],X.shape); h_=high(X.reshape(-1,3),O.reshape(-1,3)).reshape(X.shape[:3]); miss=np.nan_to_num(np.maximum(0,.22-h_)).max((0,1)); up_=np.zeros(len(UP)); np.maximum.at(up_,J,miss); np.maximum.at(up_,J+1,miss)
    for a in (0,1): ED[a]+=UP*up_[:,None]
    if it in (0,4): print('strands in the base: pieces',int((miss>.02).sum()),'of',len(J),'deepest %.2f mm'%miss.max())
for i,(p,up,ww,k,name,u_,rnd,*_) in enumerate(STR):
    L_,R_=ED[0][cut_[i]:cut_[i+1]],ED[1][cut_[i]:cut_[i+1]]; m=len(L_); B=nrm(R_-L_); nn=nrm(.12*nrm(np.cross(B,nrm(np.gradient((L_+R_)/2,axis=0))))+.88*up); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff((L_+R_)/2,axis=0),axis=1))]; vv=.03+.96*l/l[-1]
    V=np.stack([L_,R_],1).reshape(-1,3); N=np.stack([nrm(nn-B*rnd),nrm(nn+B*rnd)],1).reshape(-1,3); U=np.stack([UV(k,np.full(m,u_[0]),vv),UV(k,np.full(m,u_[1]),vv)],1).reshape(-1,2); add(V,N,U,orient(V,N,grid(2,m)),name)
# ------------------------------------------------ fine short hair along the hairline, rooted in the skin
sk=Face() if False else K.F
def onskin(p,up=.35):
    """nearest place of the skin, up mm above it, with its normal"""
    L_,F_,D_,b_=sk.bvh.near(np.atleast_2d(p)/mm); n=nrm((sk.N[sk.T[F_]]*b_[:,:,None]).sum(1)); return L_*mm+n*up,n
def baby(n,seed,dz,L,w,lift,dens,regs,ang=.30,name='fine',m=4):
    """short hair that starts on the skin in front of and in the hairline and runs back over the front of the combed hair"""
    r=np.random.default_rng(seed)
    for s in spread(n,seed,dens):
        z0=r.uniform(*dz); ln=r.uniform(*L); a=np.clip(r.normal(0,ang),-.8,.8); q=np.linspace(0,1,m); d0=K.line([s],5.); wl=np.arccos(np.clip(d0@K.dB,-1,1))[0]*100.; t=(z0+q*ln*math.cos(a))/wl; ds=q*ln*math.sin(a)*(1+.4*q); e=r.uniform(*lift); pts=[]; ups=[]
        for j in range(m):
            ps,ns=onskin(K.P(K.way(K.line([s+ds[j]],5.),[t[j]],0.)[0])*mm,.30+.5*q[j])
            if t[j]>0:
                pc,nc=cap_at([s+ds[j]],[t[j]],BH(np.array([s+ds[j]]),np.array([t[j]]),6.)*ss(.0,.06,t[j])+.35+e*q[j]); pc,nc=pc[0,0],nc[0,0]; pts.append(pc if (pc-ps[0])@ns[0]>0 else ps[0]); ups.append(nc)
            else: pts.append(ps[0]); ups.append(ns[0])
        ups=nrm(np.array(ups)); ribbon(pts,ups,r.uniform(*w)*np.array([.85,1.,1.05,.95])[:m],regs[r.integers(len(regs))],name,(1,0) if r.random()<.5 else (0,1),(.02,.98),vol=ups,soft=.86,rnd=.10)
fd=lambda a:np.interp(a,[0,40,60,84,90,94,150,156,236],[1.,1.15,1.6,1.7,.9,.0,.0,.8,.9])
if not LO: baby(52,31,(-8,3),(20,34),(11,17),(.1,.8),fd,('h0','h1','h2','h0')); baby(74,32,(-3,10),(24,40),(12,18),(.2,1.3),fd,('h0','h1','h2','h3','h0'),ang=.24)
else: baby(46,31,(-8,3),(20,34),(12,18),(.1,.8),fd,('h0','h1','h2','h0'),m=3); baby(52,32,(-3,10),(24,40),(13,19),(.2,1.3),fd,('h0','h1','h2','h3','h0'),ang=.24,m=3)
# ------------------------------------------------ curls: ringlets that hang from the temples and at the nape
def curl(root,dirs,L,r0,r1,turns,w,reg,seed,seg=9,flat=.75,name='curls',ph=0.,vr=(.02,.98)):
    """root point, dirs = way of the axis (list of directions along the length), radius r0->r1; the ribbon lies on the outside of the helix"""
    r=np.random.default_rng(seed); n=max(4,int(turns*seg)+1); t=np.linspace(0,1,n); D=np.array([np.interp(t,np.linspace(0,1,len(dirs)),[d[i] for d in dirs]) for i in range(3)]).T; D=nrm(D); ax=np.asarray(root,float)+np.r_[[np.zeros(3)],np.cumsum((D[1:]+D[:-1])/2*L/(n-1),0)]; a0=nrm(np.cross(D,np.tile([0.3,1.,0],(n,1)))); b0=np.cross(D,a0); th=ph+2*np.pi*turns*t; rr=(r0+(r1-r0)*t)*ss(-.05,.22,t)*(1-.25*ss(.8,1,t)); o=(np.cos(th)[:,None]*a0+np.sin(th)[:,None]*b0*flat); P=ax+o*rr[:,None]; ww=w*(1-.45*ss(.55,1.,t)); T=nrm(np.gradient(P,axis=0)); B=nrm(D+.25*T); N=nrm(o+1e-6); L_,R_=P-B*ww[:,None]/2,P+B*ww[:,None]/2; vv=vr[0]+(vr[1]-vr[0])*t; V=np.stack([L_,R_],1).reshape(-1,3); Nn=np.stack([nrm(N-B*.45),nrm(N+B*.45)],1).reshape(-1,3); U=np.stack([UV(reg,np.zeros(n),vv),UV(reg,np.ones(n),vv)],1).reshape(-1,2); add(V,Nn,U,orient(V,Nn,grid(2,n)),name)
def root(s,dz,out=1.5): d=K.line([s],dz)[0]; p=K.P(d,out/mm)[0]*mm; L_,F_,D_,b_=sk.bvh.near(p[None]/mm); return p,K.N(d)[0]
def wisp(root,dirs,L,amp,waves,w,reg,seed,seg=9,ph=0.,name='curls',vr=(.02,.98)):
    """loose wavy lock: swings from side to side on its way down and turns a little with it"""
    n=max(4,int(waves*seg)+2); t=np.linspace(0,1,n); D=nrm(np.array([np.interp(t,np.linspace(0,1,len(dirs)),[d[i] for d in dirs]) for i in range(3)]).T); ax=np.asarray(root,float)+np.r_[[np.zeros(3)],np.cumsum((D[1:]+D[:-1])/2*L/(n-1),0)]; o=nrm(np.asarray(root,float)*[1,1,0]-np.array([0,-55.,0])); sd=nrm(np.cross(D,o)); a=ph+2*np.pi*waves*t; en=ss(0,.25,t)*(1+.35*t); P=ax+sd*(amp*np.sin(a)*en)[:,None]+o*(amp*.55*(np.cos(a)-np.cos(ph))*en)[:,None]; B=nrm(sd+o*(.75*np.cos(a+.6)*en)[:,None]); N=nrm(np.cross(B,nrm(np.gradient(P,axis=0)))); N*=np.sign((N@o).sum()); ww=w*np.interp(t,[0,.2,.6,1],[.75,1.,.85,.35]); V=np.stack([P-B*ww[:,None]/2,P+B*ww[:,None]/2],1).reshape(-1,3); Nn=np.stack([nrm(N-B*.5),nrm(N+B*.5)],1).reshape(-1,3); vv=vr[0]+(vr[1]-vr[0])*t; U=np.stack([UV(reg,np.zeros(n),vv),UV(reg,np.ones(n),vv)],1).reshape(-1,2); add(V,Nn,U,orient(V,Nn,grid(2,n)),name)
#      s   dz  way of the axis (three directions)              length r0 r1 turns width region
CURLS=[(-90,3,(-.10,-.26,-.60),(-.08,-.02,-1),(.05,.06,-1),84,4.4,8.0,1.6,17,'c0'),(-80,5,(-.34,-.34,-.62),(-.20,-.02,-1),(.12,.10,-1),66,3.2,6.0,1.15,11.,'c1'),(89,3,(.12,-.28,-.55),(.10,-.02,-1),(-.05,.08,-1),76,4.2,7.4,1.45,16.,'c0'),(76,4,(.36,-.30,-.60),(.22,-.02,-1),(-.02,.08,-1),72,3.4,6.2,1.15,11.,'c1')]
#      s   dz  directions                                     length amp waves width region
WISPS=[(-168,9,(-.35,.25,-.7),(-.12,.12,-1),(.05,.05,-1),60,4.2,1.15,11.,'c0'),(-193,11,(-.2,.5,-.7),(-.05,.20,-1),(.08,.10,-1),76,4.8,1.35,12,'c0'),(-216,10,(-.1,.6,-.7),(.03,.24,-1),(.02,.12,-1),50,3.2,.95,8.,'c1'),(231,11,(.05,.6,-.7),(.0,.26,-1),(-.06,.13,-1),66,4.4,1.2,10.,'c1'),(199,10,(.2,.5,-.7),(.05,.22,-1),(-.05,.1,-1),71,4.6,1.3,11,'c0'),(171,9,(.35,.25,-.7),(.12,.12,-1),(-.05,.05,-1),53,3.6,1.0,9,'c1')]
for i,(s,dz,a,b,c,L,r0,r1,tu,w,reg) in enumerate(CURLS):
    p,nn=root(s,dz); curl(p-nn*1.,[a,b,c,c],L,r0,r1,tu,w,reg,50+i,seg=7 if LO else 12,ph=i*1.7,name='curls')
    if not LO: curl(p-nn*.6+[0,0,1.5],[np.array(a)*[1.25,1.1,1],b,c,c],L*.82,r0*.8,r1*1.25,tu*.85,w*.45,'w1' if i%2 else 'w0',70+i,seg=9,ph=i*1.7+2.2,name='curls')
for i,(s,dz,a,b,c,L,am_,wv,w,reg) in enumerate(WISPS):
    p,nn=root(s,dz); wisp(p-nn*1.,[a,b,c,c],L,am_,wv,w,reg,60+i,seg=6 if LO else 9,ph=i*2.1)
    if not LO: wisp(p-nn*.6+[0,0,1.5],[np.array(a)*[1.2,1.1,1],b,c,c],L*.78,am_*1.5,wv*.8,w*.5,'w1' if i%2 else 'w0',80+i,seg=8,ph=i*2.1+1.9)
# ------------------------------------------------ the bun: thick locks laid round each other over a dark core
dB=K.dB; E1=np.array([1.,0,0]); AX=nrm(dB+np.array([.05,.05,.12])); E2=np.cross(AX,E1); E1=np.cross(E2,AX); BR=(K.P(dB)[0])*mm; CB=BR+dB*26.; RB=52.
def onbun(a,rho,h): a=np.asarray(a,float); return CB+(np.cos(a)[...,None]*E1+np.sin(a)[...,None]*E2)*np.asarray(rho)[...,None]+AX*np.asarray(h)[...,None]
def tube(P,out,ra,rb,reg,name,sides=6,tw=0.,v=(0,1),ph=0.,urep=1,dark=0.):
    """closed lock along P; section ra (sideways) x rb (outwards), turned by tw over the length"""
    k=len(P); T=nrm(np.gradient(P,axis=0)); o=nrm(out-T*(out*T).sum(1,keepdims=True)); B=np.cross(T,o); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]/1.; l/=l[-1]; V=[];N=[];U=[]
    for j in range(sides+1):
        a=2*np.pi*j/sides+ph+tw*l; c,s=np.cos(a)[:,None],np.sin(a)[:,None]; V.append(P+B*c*ra[:,None]+o*s*rb[:,None]); N.append(B*c/np.maximum(ra,.5)[:,None]+o*s/np.maximum(rb,.5)[:,None]); q=j/sides*2*urep; q=1-abs((q%2)-1); U.append(UV(reg,np.full(k,.02+.96*q),v[0]+(v[1]-v[0])*l))
    V=np.stack(V,1).reshape(-1,3); N=nrm(np.stack(N,1).reshape(-1,3)); U=np.stack(U,1).reshape(-1,2); cen=np.repeat(P,sides+1,0); N=np.where((N*(V-cen)).sum(1,keepdims=True)<0,-N,N); g=grid(sides+1,k); add(V,N,U,orient(V,V-cen+1e-9*N,g),name)
# core
nu,nvv=(12,5) if LO else (16,7); a=np.linspace(0,2*np.pi,nu+1); e=np.linspace(-.35,1.,nvv)*np.pi/2; V=np.array([onbun(a,np.full(nu+1,(RB-9)*np.cos(x)),np.full(nu+1,-4+30*np.sin(x))) for x in e]).reshape(-1,3); cen=CB-AX*4; U=np.stack([UV('coil',np.full(nu+1,.02+.96*j/(nvv-1)),.02+.96*(1-np.abs((a/(2*np.pi)*2+.18*j/(nvv-1))%2-1))) for j in range(nvv)]).reshape(-1,2); N=nrm(V-cen); add(V,N,U,orient(V,N,grid(nu+1,nvv)),'bun')
rb=np.random.default_rng(77)
#      start  span  rho0 rho1  h0  h1  ra  rb  twist
LK=[( 0.3, 4.6, 39, 36,  -9, -3, 13, 12, 3.),(3.6, 4.8, 40, 34, -7,  1, 13, 12, 3.4),(1.9, 4.3, 37, 27,  3, 12, 12.5, 11.5, 3.2),(5.0, 4.4, 35, 22,  6, 16, 12, 11, 3.2),(0.9, 4.2, 26, 12, 15, 23, 11.5, 10.5, 3.0),(3.9, 3.6, 21, 5, 19, 26, 11, 10., 2.6)]
for i,(a0,sp,r0,r1,h0,h1,ra,rbb,tw) in enumerate(LK):
    k=12 if LO else 15; q=np.linspace(0,1,k); a=a0+sp*q; wob=1+.05*np.sin(q*7+i*2.1); rho=(r0+(r1-r0)*q)*wob; h=h0+(h1-h0)*q+1.6*np.sin(q*9+i); en=np.minimum(1,np.sin(np.pi*np.clip(q*.985+.0075,0,1))**.5*1.12); P=onbun(a,rho-4*(1-en),h-7*(1-en)); out=nrm(P-(CB-AX*6)); tube(P,out,ra*en*(1+.10*np.sin(q*11+i)),rbb*en,'coil','bun',5 if LO else 7,tw*.45,(.02,.98),i*.9)
if 1:
    for i in range(9 if LO else 20):       # thin strands round the bun, some of them stand off
        a0=rb.uniform(0,6.28); sp=rb.uniform(1.2,2.6); k=7 if LO else 10; q=np.linspace(0,1,k); r0=rb.uniform(28,50); el=np.arccos(np.clip(r0/54,0,1)); st=rb.uniform(1.,3.5) if i%3 else rb.uniform(4,7); P=onbun(a0+sp*q,(r0+st*np.sin(np.pi*q))*(1-.10*q),30*np.sin(el)-6+st*.8*np.sin(np.pi*q)+rb.uniform(-6,6)*q); out=nrm(P-(CB-AX*8)); ribbon(P,out,rb.uniform(7,13)*(1-.4*q),('s1','s2','w0','s2','s0')[i%5],'bun',vol=out,soft=.4)
    for i in range(3 if LO else 13):       # ends of hair that have come loose
        a0=rb.uniform(0,6.28); r0=rb.uniform(20,48); el=np.arccos(np.clip(r0/54,0,1)); p=onbun(np.array([a0]),np.array([r0]),np.array([28*np.sin(el)-4]))[0]; o=nrm(p-(CB-AX*8)); g=nrm(o*.7+rb.normal(0,.5,3)+[0,.1,-.15]); q=np.linspace(0,1,5)[:,None]; P=p+g*q*rb.uniform(16,34)+np.array([0,0,-1.])*q**2*rb.uniform(4,14)+np.cross(g,o)*np.sin(q*4)*3; ribbon(P,np.tile(nrm(np.cross(np.cross(g,o),g)),(5,1)),np.linspace(6,3,5),('w0','w1')[i%2],'loose')
# the ribbon round the bun: a taut band, so it lies on the convex hull of the locks; the hair is pulled in where it lies (the thinned version uses the band of the full one)
HB=16.5; eb=nrm(np.cross(AX,[1.,0,0])); fb=np.cross(AX,eb); VV=np.concatenate(V_); NM_=np.concatenate([np.full(len(v),n) for v,n in zip(V_,NA_)]); FAT=np.concatenate([np.full(len(v),len(v)>=60) for v in V_]); rl=VV-BR; hh=rl@AX; x_,y_=rl@eb,rl@fb; k_=np.clip(hh/15.,0,1); k_=k_*k_*(3-2*k_)*(np.isin(NM_,['bun','loose'])&(np.hypot(x_,y_)<85)); r_k=np.clip((hh*(1+k_*.24)-HB-5)/20.,0,1); r_k=r_k*r_k*(3-2*r_k)*.13*(k_>0); VV=VV+AX*(hh*k_*.24)[:,None]+(x_*r_k)[:,None]*eb+(y_*r_k)[:,None]*fb; rl=VV-BR; hh=rl@AX; x_,y_=rl@eb,rl@fb; ra_=np.hypot(x_,y_); an_=np.arctan2(y_,x_)
if LO: rib=np.array(json.load(open(A+'/wip/bun.json'))['ribbon'])
else:
    from scipy.spatial import ConvexHull
    k=(NM_=='bun')&FAT&(np.abs(hh-HB)<8); q=np.stack([x_[k],y_[k]],1); H_=q[ConvexHull(q).vertices]; aa=np.linspace(-np.pi,np.pi,73); d=np.stack([np.cos(aa),np.sin(aa)],1); rib=[]
    for u in d: p,n_=H_,np.roll(H_,-1,0); c=u[0]*(n_-p)[:,1]-u[1]*(n_-p)[:,0]; c=np.where(np.abs(c)<1e-9,1e-9,c); w_=(p[:,0]*(n_-p)[:,1]-p[:,1]*(n_-p)[:,0])/c; l_=(p[:,0]*u[1]-p[:,1]*u[0])/c; g_=(w_>0)&(l_>=-1e-6)&(l_<=1+1e-6); rib.append(w_[g_].max())
    rib=np.array(rib)*.955; rib[-1]=rib[0]
lim=np.interp(an_,np.linspace(-np.pi,np.pi,73),rib)-1.1+np.clip(np.abs(hh-HB)-7.,0,None)*1.25; sq=8.; pin=np.isin(NM_,['bun','loose','strands'])&(hh>HB-26)&(hh<HB+30)&(ra_>lim-sq); new=lim-sq*np.exp(-(ra_-(lim-sq))/sq); VV[pin]-=((ra_-new)/np.maximum(ra_,1e-6))[pin][:,None]*(x_[:,None]*eb+y_[:,None]*fb)[pin]         # pressed together, not cut off: the locks keep their order
if 1:        # strands whose middle still crosses the band end under it
    TT=np.concatenate(T_); bc=np.array([[1,1,1],[4,1,1],[1,4,1],[1,1,4],[1,1,0],[0,1,1],[1,0,1]],float); bc/=bc.sum(1,keepdims=True); S=np.einsum('ij,tjk->tik',bc,VV[TT])-BR; h_=S@AX; X_,Y_=S@eb,S@fb; r_=np.hypot(X_,Y_); bad=((np.abs(h_-HB)<6.8)&(r_>np.interp(np.arctan2(Y_,X_),np.linspace(-np.pi,np.pi,73),rib)-.2)).any(1)&np.isin(NM_[TT[:,0]],['bun','loose','strands']); print('strands under the ribbon',bad.sum()); T_=[TT[~bad]]
V_=[VV]
# locks lie on the skin, never in it; no short hairs across the ears
VV=V_[0]; k_=np.flatnonzero(NM_=='curls')
for _ in range(2): L_,F_,D_,b_=sk.bvh.near(VV[k_]/mm); ns_=nrm((sk.N[sk.T[F_]]*b_[:,:,None]).sum(1)); d_=((VV[k_]-L_*mm)*ns_).sum(1); VV[k_]+=ns_*np.maximum(0,1.5-d_)[:,None]
# curls and wisps show their front to the outside everywhere and take their light from the shape of the head like the other hair: a back side would be lit from inside the head and look black
N_=[np.concatenate(N_)]; O_=nrm(nrm(VV*[1,1,0]-np.array([0,-55.,0]))+[0,0,.35]); ku=NM_[T_[0][:,0]]=='curls'; T_[0][ku]=orient(VV,O_,T_[0][ku]); q_=N_[0][k_]; q_=q_*np.sign((q_*O_[k_]).sum(1,keepdims=True)+1e-9); N_[0][k_]=nrm(.38*q_+.62*O_[k_])
TT=T_[0]; cc_=VV[TT].mean(1); zb=np.load(A+'/wip/base.npz'); gi=list(zb['gnames']).index('ears'); ev=np.unique(zb['gid'][zb['gptr'][gi]:zb['gptr'][gi+1]]); ep=zb['co'][ev[ev<13380]]*mm
from scipy.spatial import cKDTree as KD_; de,ie=KD_(ep).query(cc_); er=(de<6.5)&(np.abs(cc_[:,0])>np.abs(ep[ie,0])-1.2)&np.isin(NM_[TT[:,0]],['fine','strands','loose']); T_=[TT[~er]]; print('hairs across the ears removed',int(er.sum()))
V=np.concatenate(V_)/mm; N=np.concatenate(N_); U=np.concatenate(U_); T=np.concatenate(T_)
W=np.zeros((len(V),len(sk.B.bones))); W[:,sk.B.bi['head']]=1; ne=ss(1.452,1.418,V[:,2])*(V[:,1]>-.05)*.42; W[:,sk.B.bi['neck_01']]=ne; W[:,sk.B.bi['head']]=1-ne
save_part('hair'+('_lo' if LO else ''),V,T,U[T],N[T],W,material='pepa_hair',tex='hair.png',rough=.9,alpha='MASK',cut=.45,double=True); print(CNT); json.dump(dict(centre=CB.tolist(),axis=AX.tolist(),base=BR.tolist(),dB=dB.tolist(),ribbon=rib.tolist(),height=HB),open(A+'/wip/bun.json','w'))
