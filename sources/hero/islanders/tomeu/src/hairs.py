# hairs.py [lo=1] : beard, moustache, hair under the cap, bushy brows and lashes as narrow strips of painted hair over a closed inner volume; every piece follows the 14 face shapes (moustache = upper lip, beard = jaw)
# -> wip/part_hair.npz (beard, moustache, hair; vertex colour = depth), wip/part_brows.npz (brows, lashes), src/beardline.json. lo=1: thinner version for phones (part_hair_m, part_brows_m)
from follow import *
opt=dict(a.split('=') for a in sys.argv[1:]); LO=opt.get('lo','0')=='1'; SUF='_m' if LO else ''; q_=lambda n:max(2,int(round(n*(.475 if LO else 1)))); wk=1.62 if LO else 1.
Fo=Follow(); f=Fo.F; H=Fo.H; B=f.B; bi=B.bi; rng=np.random.default_rng(int(opt.get('seed',8))); NK=Fo.nk; ki=H.KEYS.index
ear=(np.abs(f.cA[:,0])>69)&(f.cA[:,1]>-66)&(f.cA[:,2]<1722)&(f.cA[:,2]>1630); Ts=f.T[~ear[f.T].any(1)]; skin=BVH(f.co,Ts)
class Strips:
    def __init__(s): s.V,s.T,s.U,s.N,s.R,s.t,s.K,s.S=[],[],[],[],[],[],[],[]; s.n=0; s.k=0
    def add(s,P,w,up,col,h=0.,bend=.45,soft=.7,tilt=0.,v=(0.,1.),sub=(0.,1.),kind=0,root=None,grow=False):
        """P (k,3) centre line, w (k,) width, up (k,3) outward direction, col column of the picture (8), h (k,) ridge height (0: flat strip with round normals), sub part of the column, kind 0 beard 1 moustache 2 hair"""
        P=np.asarray(P,float); k=len(P); t_=nrm(np.gradient(P,axis=0)); up=nrm(np.broadcast_to(up,P.shape)); b=nrm(np.cross(t_,up)); n=np.cross(b,t_); a=np.linspace(.3,1,k)*tilt; b,n=b*np.cos(a)[:,None]+n*np.sin(a)[:,None],n*np.cos(a)[:,None]-b*np.sin(a)[:,None]; w=np.broadcast_to(w,(k,))[:,None]; m=nrm(n*(1-soft)+up*soft); hh=np.broadcast_to(h,(k,))[:,None]; tent=np.max(hh)>0
        X=[P-b*w/2,P+n*hh,P+b*w/2] if tent else [P-b*w/2,P+b*w/2]; N=[nrm(m-b*bend),m,nrm(m+b*bend)] if tent else [nrm(m-b*bend),nrm(m+b*bend)]; c=len(X); X=np.stack(X,1).reshape(-1,3)
        if grow: X=outside(X,np.repeat(.0008+.0022*sstep(0,.5,np.linspace(0,1,k)),c))          # both edges stay above the skin
        N=np.stack(N,1).reshape(-1,3); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]/max(1e-9,np.linalg.norm(np.diff(P,axis=0),axis=1).sum()); vv=v[0]+(v[1]-v[0])*l; u0,u1=(col+.03+.94*sub[0])/8,(col+.03+.94*sub[1])/8
        if rng.random()<.5: u0,u1=u1,u0
        U=np.stack([np.stack([np.full(k,u),vv],1) for u in np.linspace(u0,u1,c)],1).reshape(-1,2); i=np.arange(k*c).reshape(k,c); Q=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4); T=np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]]]); cr=np.cross(X[T[:,1]]-X[T[:,0]],X[T[:,2]]-X[T[:,0]])
        if (cr*N[T].mean(1)).sum()<0: T=T[:,::-1]
        s.V.append(X); s.N.append(N); s.U.append(U); s.T.append(T+s.n); s.R.append(np.tile(P[0] if root is None else root,(len(X),1))); s.t.append(np.repeat(l,c)); s.K.append(np.full(len(X),kind)); s.S.append(np.full(len(X),float(grow))); s.n+=len(X); s.k+=1
    def out(s): return [np.concatenate(q) for q in (s.V,s.T,s.U,s.N,s.R,s.t,s.K)]
def wid(k,w,a=.75,b=.50,at=.45): t=np.linspace(0,1,k); return w*wk*np.minimum(1,a+(1-a)*t/.22)*(1-(1-b)*sstep(at,1,t))
# ------------------------------------------------------------------ outline of the beard: horizontal sections; a half width, yf front, yc centre. close to the skin round the mouth, full below the chin
ZS=np.array([1.160,1.175,1.195,1.220,1.260,1.300,1.340,1.380,1.400,1.420,1.440,1.460,1.475,1.490,1.520,1.570]); AS=np.array([.014,.029,.045,.062,.082,.096,.1035,.1045,.1015,.096,.0885,.0790,.0755,.0735,.0700,.0680]); YF=np.array([-.182,-.190,-.198,-.206,-.214,-.2185,-.2190,-.2110,-.2005,-.1855,-.1685,-.1525,-.1445,-.1400,-.1380,-.1380]); YC=np.array([-.160,-.155,-.148,-.140,-.128,-.115,-.103,-.092,-.084,-.076,-.068,-.060,-.058,-.056,-.054,-.052]); EX=2.15
fi=lambda q,z:np.interp(z,ZS,q)
def env(ph,z,off=0.):
    """point and outward normal of the outline at the section angle ph (degrees, 0 = front, + = his left)"""
    ph,z=np.broadcast_arrays(np.asarray(ph,float),np.asarray(z,float)); a=np.radians(ph); s,c=np.sin(a),np.cos(a); rr=(np.abs(s)**EX+np.abs(c)**EX)**(-1/EX); A_,b,y0=fi(AS,z),fi(YC,z)-fi(YF,z),fi(YC,z); x=A_*s*rr; y=y0-np.where(c>0,b,.55*b)*c*rr; P=np.stack([x,y,z],-1); n=nrm(np.stack([x/A_**2,(y-y0)/b**2,0*x],-1)); dz=1e-3; z2=z+dz; A2,b2,y2=fi(AS,z2),fi(YC,z2)-fi(YF,z2),fi(YC,z2); P2=np.stack([A2*s*rr,y2-np.where(c>0,b2,.55*b2)*c*rr,z2],-1); tz=nrm(P2-P); n=nrm(n-tz*(n*tz).sum(-1,keepdims=True)); P=P+n*np.asarray(off)[...,None]; P[...,0]*=1-.36*sstep(82,103,np.abs(ph))*sstep(1.300,1.36,z)*(1-sstep(1.475,1.50,z)); return P,n          # the rear edge rolls in towards the neck
def outside(P,m):
    """keeps points at least m outside the skin"""
    q=P.reshape(-1,3); sd,L,F,_=skin.signed(q,.3); nn=skin.fn[np.maximum(F,0)]; q=q+nn*(np.clip(np.broadcast_to(m,P.shape[:-1]).ravel()-sd,0,.035)*sstep(1.31,1.37,q[:,2]))[:,None]; return q.reshape(P.shape)
phi_of=lambda p:np.degrees(np.arctan2(p[0],-(p[1]-fi(YC,p[2])))); zlow=lambda ph:np.interp(np.abs(ph),[0,18,36,55,72,88,104],[1.162,1.183,1.228,1.286,1.332,1.370,1.405])
def skinfront(x,z): h,F=skin.ray([[x,-.4,z]],[[0,1.,0]],.5); p=np.array([x,-.4+h[0],z]); return p,nrm(vN(p))
_vn=vnorm(f.co,Ts,False)
def vN(p): L,F,D,b=skin.near(p); return (_vn[Ts[F[0]]]*b[0][:,None]).sum(0)
# waves that neighbours share, so that the beard flows in tufts
wvf=lambda ph,z:3.5*np.sin(z*42+ph*.050+.6)+.5*np.sin(z*62-ph*.085+2.)+1.9*np.sin(z*27+ph*.12+4.)
hair=Strips(); K=5 if LO else 6; GRID=.0300 if LO else .0236
def lock(ph0,z0,L,w,lift=(0.,.005),inset=0.,col=None,root=None,conv=.16,pc=None,pull=.0,tent=0.,wave=1.,tw=.25,soft=.72,v0=None,out=.0,L0=None,lean=None):
    """one lock down the outline from the section angle ph0 and the height z0. pc, pull: tuft it runs into; root: (point, normal) on the skin. L0: length that the lift refers to; lean: fixed turn about the own axis, front edge up. Equal lift and lean within a row and a steady rise from root to tip lay the locks over each other like shingles, so that no lock cuts through another"""
    lv=np.arange(1.10,1.60,GRID); lv=lv[(lv<z0-.0045)&(lv>z0-L+.0060)][::-1]; lv=lv if len(lv) else np.array([z0-L*.5]); z=np.r_[z0,lv,z0-L]; K_=len(z); t=((z0-z)/L)**(1/.95); inset=inset+(.015*float(sstep(82,95,abs(ph0))) if root is None else 0.);          # all bends lie on common heights: neighbours are bent alike and do not cut through each other
    ph=ph0*(1-conv*t*np.clip((1.40-z)/.2,0,1)); 
    if pc is not None: ph=ph+(pc-ph0)*pull*t**1.3
    ph=ph+wave*(wvf(ph0,z)-wvf(ph0,z0))*sstep(0,.5,t)+rng.normal(0,1.6)*t; q=t*L/(L0 or L); off=lift[0]-inset+(inset+lift[1]-lift[0])*q**(.8 if inset else 1.15)+out*t**4; P,n=env(ph,z,off); sk=root is not None
    if sk: p0,n0=root; k=sstep(0,.45,t)[:,None]; P=P*k+(p0+n0*.0008+(P-P[0])*.95+n0*(.0030*np.sin(np.pi*np.clip(t*2,0,1)))[:,None])*(1-k); n=nrm(n*k+n0*(1-k))
    P=outside(P,.0009+.0048*sstep(0,.50,t) if sk else np.interp(t,[0,.12,.35,.6,1],[-.03,-.02,-.003,.0022,.0042])); hair.add(P,wid(K_,w,.62 if sk else .85),n,int(rng.choice([0,1,2,3],p=[.34,.32,.12,.22])) if col is None else col,h=tent,tilt=rng.normal(0,tw) if lean is None else lean*np.sign(ph0+1e-6)+rng.normal(0,.015),soft=soft,v=(.0 if v0 is None else v0,1.),root=None if not sk else p0,grow=sk)
def row(zr,cnt,lim,L,w,inset,lift,cols,pull=.30):
    m=max(1,q_(cnt)//3); c=((np.arange(m)+.5+rng.uniform(-.18,.18,m))/m*2-1)*lim
    for pc in c:
        Lc=L*rng.uniform(.86,1.16); lf=rng.uniform(*lift); cc=int(rng.choice([0,1,2],p=cols)); sp=lim*2/m/3; ou=rng.choice([0,0,.004,.008])
        for j in (-1,0,1):
            ph=pc+j*sp*rng.uniform(.85,1.15); z0=zr+rng.uniform(-.009,.009); low=zlow(ph)
            if z0-low<.040: continue
            lock(ph,z0,min(Lc*rng.uniform(.88,1.10),z0-low+rng.uniform(-.004,.012)),w*rng.uniform(.85,1.15),(0,lf),inset,col=cc if rng.random()<.7 else 3,pc=pc+rng.normal(0,1.6),pull=pull,tent=0,out=ou,L0=L,lean=.12)
for zr,cnt,lim,L,w,cols in ((1.236,9,34,.078,.0170,(.2,.45,.35)),(1.268,15,50,.092,.0175,(.2,.5,.3)),(1.302,21,68,.100,.0180,(.25,.5,.25)),(1.336,27,84,.106,.0180,(.3,.5,.2)),(1.368,28,93,.108,.0180,(.38,.47,.15)),(1.398,28,97,.106,.0175,(.45,.45,.1)),(1.424,26,97,.100,.0165,(.5,.42,.08))): row(zr,cnt,lim,L,w,.0066,(.0044,.0046),cols)
# rows that grow out of the skin: below the lower lip, along the beard line on the cheeks
for i in range(q_(18)):
    n=q_(18); x=((i+.5+rng.uniform(-.22,.22))/n*2-1)*.0325; z=1.4592-.0010*max(0,1-abs(x)/.0285)*rng.uniform(.4,1.6)+.0035*sstep(.020,.0285,abs(x)); r=skinfront(x,z); lock(phi_of(r[0])*1.0,z,rng.uniform(.070,.100),.0135*rng.uniform(.85,1.15),(.0024,.0082),root=r,conv=.0,wave=.7,L0=.09,lean=.12,col=int(rng.choice([0,1,3],p=[.45,.2,.35])),pc=0,pull=.10)
if LO:                                                                # the phone version has fewer locks: four more close the corners of the chin
    st_=rng.bit_generator.state
    for x in (-.0262,-.0205,.0205,.0262): z=1.4605+.0035*sstep(.020,.0285,abs(x)); r=skinfront(x,z); lock(phi_of(r[0]),z,.078,.0135,(.0030,.0084),root=r,conv=.0,wave=.7,L0=.09,lean=.12,col=0,pc=0,pull=.10)
    rng.bit_generator.state=st_
BL=np.array([(30,1639),(36,1641),(44,1646),(52,1652),(66,1662),(78,1676),(88,1690),(97,1702),(103,1712)],float)      # beard line on head A (|s|, z) mm
def line(s,dz=0.): p,n=f.ats(s,np.interp(abs(s),BL[:,0],BL[:,1])+dz); return p[0],n[0]
for sx in (-1,1):
    n=q_(17)
    for i,s in enumerate(np.linspace(31,103,n)):
        s=s+rng.uniform(-1.6,1.6); r=line(sx*s,rng.uniform(-3,1)); ph=phi_of(r[0]); lock(ph,r[0][2]+.001,rng.uniform(.085,.118)*np.interp(s,[30,60,101],[.78,1,1.05]),.0145*rng.uniform(.85,1.2),(.0024,.0088),root=r,conv=.03,wave=.6,L0=.10,lean=.13,col=int(rng.choice([0,1,3],p=[.40,.25,.35])),pc=ph*.96,pull=1.)
    for i in range(q_(20)): s=31+72*(i+rng.uniform(0,1))/q_(20); r=line(sx*s,rng.uniform(0,5)); ph=phi_of(r[0]); lock(ph,r[0][2]+.001,rng.uniform(.026,.042),.0095*rng.uniform(.8,1.2),(.0036,.0056),root=r,conv=0,wave=.2,col=int(rng.choice([4,3])),L0=.04,lean=.12)                 # short thin hairs: soft edge on the cheek
    for z_,n,p0_,p1_ in ((1.478,7,58,96),(1.452,8,52,98)):
        for i in range(q_(n)): ph=p0_+(p1_-p0_)*(i+rng.uniform(.2,.8))/q_(n); lock(sx*ph,z_+rng.uniform(-.010,.010),rng.uniform(.085,.110),.0170*rng.uniform(.85,1.15),(.0006,.0042),.0066,conv=.05,wave=.8,L0=.10,lean=.12,col=int(rng.choice([0,1,3],p=[.35,.4,.25])))
    E_=np.array([(1703,118),(1690,122),(1676,125),(1662,126),(1650,125),(1638,122),(1626,117),(1614,110),(1603,102)],float)[::-1]      # rear edge of the beard on head A: in front of the ear, under the lobe, along the jaw
    def edge_(zA,ds): p,n=f.ats(sx*(np.interp(zA,E_[:,0],E_[:,1])-ds),zA); return p[0],n[0]
    for zr_,ds,n,Lr,wr,cs in ((1706,5,1,(.055,.075),.0125,(0,3)),(1698,14,3,(.06,.085),.0135,(0,1,3)),(1690,2,1,(.055,.075),.0120,(3,4)),(1684,9,3,(.065,.090),.0145,(0,1,3)),(1674,2,2,(.055,.080),.0125,(3,0)),(1666,11,3,(.070,.095),.0155,(1,0)),(1657,3,2,(.060,.085),.0135,(3,0)),(1648,12,3,(.070,.100),.0165,(1,0)),(1640,3,2,(.060,.085),.0140,(3,0)),(1632,12,2,(.075,.100),.0165,(1,2)),(1624,3,2,(.060,.085),.0140,(0,3)),(1614,9,2,(.070,.095),.0165,(1,2)),(1606,2,2,(.060,.085),.0140,(0,3)))[::2 if LO else 1]:
        for k_ in range(n): r=edge_(zr_+rng.uniform(-4.5,4.5),ds+(k_*6.5)+rng.uniform(-2.2,2.2)); ph=phi_of(r[0]); lock(ph,r[0][2]+.001,rng.uniform(*Lr),wr*rng.uniform(.9,1.15),(.0012,.0066),root=r,conv=.05,wave=.35,col=int(rng.choice(cs)),L0=.085,lean=.12,pc=sx*min(abs(ph)*.97,98),pull=1.)
for i in range(q_(50)):                                                 # loose thin wisps break the outline
    ph=rng.uniform(-95,95); lo=zlow(ph); z0=rng.uniform(lo+.05,1.44); lock(ph,z0,rng.uniform(.055,.100),rng.uniform(.0085,.0130),(.002,rng.uniform(.006,.013)),.002,col=int(rng.choice([4,4,3])),wave=1.5,tw=.6)
# below the corners of the mouth and at the lower flanks the inner volume lay bare, on the phone also in the middle, where no tuft of any row stands: locks of their own (the random numbers of everything else stay as they are)
st_=rng.bit_generator.state
own=lambda ph,z,L,w: lock(ph,z,L*rng.uniform(.93,1.07),w*rng.uniform(.9,1.1),(.0002,.0042),.0066,conv=.05,wave=.8,L0=.105,lean=.12,col=int(rng.choice([0,1,3],p=[.4,.35,.25])))
for sx in (-1,1):
    n=5 if LO else 8
    for i in range(n): own(sx*(13+51*(i+.5+rng.uniform(-.12,.12))/n),1.449+rng.uniform(-.004,.004),.107,.0172)
    for z_,ph_ in ((1.340,57),(1.306,45),(1.270,33)): own(sx*(ph_+rng.uniform(-2,2)),z_,z_-zlow(ph_)+.004,.0160)
if LO:
    for z_,ph_ in ((1.432,-4),(1.428,5),(1.388,-6),(1.382,3),(1.345,-3),(1.340,6)): own(ph_,z_,.102,.0170)
rng.bit_generator.state=st_
# ------------------------------------------------------------------ moustache: from under the nose outwards and down; its lower edge lies on the line of the lips, longer beyond the corners of the mouth
def front(x,z):
    h,F=f.bvh.ray(np.stack([x,0*x-.4,z],-1),np.tile([0,1.,0],(len(x),1)),.5); ys=np.where(F>=0,-.4+h,0.); a=fi(AS,z); q=np.clip(1-np.abs(x/a)**EX,0,1)**(1/EX); e=fi(YC,z)-(fi(YC,z)-fi(YF,z))*q; k=sstep(.027,.036,np.abs(x))*sstep(1.476,1.466,z); return np.minimum(ys,ys*(1-k)+np.minimum(ys,e)*k)
Km=6 if LO else 7
def whisker(sx,q,ln,off,bul,w,col,z0=None,h=.0022):
    x0=.0012+.0262*q; z0=1.4893+.0022*np.sin(np.pi*min(1,q*1.1))-.0030*sstep(.78,1,q)+rng.uniform(-.0008,.0008) if z0 is None else z0; t=np.linspace(0,1,Km); x1=x0+np.interp(q,[0,.35,1],[.0215,.0285,.0330])*ln; z1=np.interp(q,[0,.25,.5,.75,1],[1.4790,1.4740,1.4640,1.4530,1.4460])+(1-ln)*.010; x=x0+(x1-x0)*t**np.interp(q,[0,1],[1.12,.92]); z=z0+(z1-z0)*t**np.interp(q,[0,.5,1],[1.05,1.35,1.55])+.0012*np.sin(t*6+q*5); y=front(x,z)-off-bul*np.sin(np.pi*np.clip(t*.94+.03,0,1))**.8; y[0]=front(x[:1],z[:1])[0]+.0010; P=np.stack([x*sx,y,z],-1); up=nrm(np.stack([sx*(x*10+.15*t),-np.ones(Km),.42-.75*t],-1)); hair.add(P,wid(Km,w,.70,.42,.5),up,col,h=h,bend=.40,soft=.75,tilt=rng.normal(0,.12)*sx,kind=1)
for sx in (-1,1):
    for n,off,ln,bul,w,h in ((10,.0008,1.,.0030,.0098,.0),(10,.0024,.92,.0046,.0100,.0022),(8,.0046,.74,.0056,.0092,.0022)):
        n=max(4,int(round(n*(.62 if LO else 1))))
        for i in range(n): q=(i+rng.uniform(.25,.75))/n; whisker(sx,q,ln*rng.uniform(.92,1.08),off+rng.uniform(0,.0008),bul,w*rng.uniform(.88,1.12),int(rng.choice([0,1,3],p=[.50,.22,.28])),h=h)
    for i in range(3 if LO else 5):                                     # short hairs of the middle fall straight over the lip
        x0=.0006+.0085*(i+rng.uniform(.3,.7))/(3 if LO else 5); t=np.linspace(0,1,4); x=x0+.0060*t; z=1.4900+(1.4772-1.4900)*t; y=front(x,z)-.0016-.0030*np.sin(np.pi*t*.8+.2); y[0]+=.002; hair.add(np.stack([x*sx,y,z],-1),wid(4,.0082,.8,.6),np.array([sx*.12,-1,.05]),int(rng.choice([0,3])),soft=.7,kind=1)
# ------------------------------------------------------------------ closed inner volume of the beard
nz,nc=(8,11) if LO else (12,17); ph=np.r_[-108,np.linspace(-90,90,nc),108]; G,Nn=[],[]
for j in range(nz):
    r1,r2=[],[]
    for p_ in ph: top=np.interp(abs(p_),[0,18,26,38,60,90,108],[1.4530,1.4540,1.4600,1.4700,1.4760,1.4520,1.4300]); z=top+(zlow(p_)+.018-top)*(j/(nz-1))**1.05; q,n=env(p_,z,-.0075-.010*(j==nz-1)); q=q*[.56,1,1]+[0,.004,0] if abs(p_)>100 else q; r1.append(q); r2.append(n)
    G.append(r1); Nn.append(r2)
G=outside(np.array(G),.0012); G[0]=outside(np.array(G[0]),-.0008); Nn=np.array(Nn); m=len(ph); i=np.arange(nz*m).reshape(nz,m); Q=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4); T=np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]]]); X=G.reshape(-1,3); N=Nn.reshape(-1,3); c=np.cross(X[T[:,1]]-X[T[:,0]],X[T[:,2]]-X[T[:,0]]); T=T[:,::-1] if (c*N[T].mean(1)).sum()<0 else T; uu=np.abs(((np.arange(m)*.75)%2)-1); vv=np.abs(((np.arange(nz)*.30)%2)-1); U=np.stack(np.broadcast_arrays((5.03+.94*uu)[None]/8,(.04+.92*vv)[:,None]),-1).reshape(-1,2); ncore=len(X); hair.V.append(X); hair.N.append(N); hair.U.append(U); hair.T.append(T+hair.n); hair.R.append(X.copy()); hair.t.append(np.zeros(len(X))); hair.K.append(np.full(len(X),3)); hair.S.append(np.zeros(len(X))); core=(hair.n,hair.n+len(X)); hair.n+=len(X); nb_=hair.k
# lining: past the corner of the mouth one looks behind the far half of the beard. locks are seen from outside only, so there one saw through it to the background: an inner side of its own closes that
r_=np.arange(0,6 if LO else 9); c_=np.flatnonzero(np.abs(.5*(ph[1:]+ph[:-1]))>3); q=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1)[np.ix_(r_,c_)].reshape(-1,4); t_=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]); cr=np.cross(X[t_[:,1]]-X[t_[:,0]],X[t_[:,2]]-X[t_[:,0]]); t_=t_[:,::-1] if (cr*N[t_].mean(1)).sum()>0 else t_
u_,ix=np.unique(t_,return_inverse=True); X2=X[u_]-N[u_]*.0006; N2=nrm(-.45*N[u_]+np.array([0,-.75,.35])); hair.V.append(X2); hair.N.append(N2); hair.U.append(U[u_]); hair.T.append(ix.reshape(-1,3)+hair.n); hair.R.append(X2.copy()); hair.t.append(np.zeros(len(X2))); hair.K.append(np.full(len(X2),3)); hair.S.append(np.zeros(len(X2))); lining=(hair.n,hair.n+len(X2)); hair.n+=len(X2)
# ------------------------------------------------------------------ hair curling out under the cap, short locks in front of the ears
C0=np.array([0,-.048]); rim=lambda an:1.572+.0165*np.cos(an)+.004*np.sin(an)-.003*np.cos(2*an)
_an=np.radians(np.arange(0,360,3.)); _z=np.arange(1.42,1.625,.005); _A,_Z=np.meshgrid(_an,_z,indexing='ij'); _D=np.stack([np.sin(_A),-np.cos(_A),0*_A],-1).reshape(-1,3); _O=np.stack([0*_A+C0[0],0*_A+C0[1],_Z],-1).reshape(-1,3); _h,_F=skin.ray(_O+_D*.25,-_D,.25); _r=np.where(_F>=0,.25-_h,-1.).reshape(_A.shape)
_ok=(_r>.035)
for _k in range(2): _ok&=np.roll(_ok,1,0)&np.roll(_ok,-1,0)                         # the edge of the hole where the ear sits is not used either
_r=np.where(_ok,_r,0.); _w=_ok.astype(float); from scipy.ndimage import gaussian_filter as _gf, map_coordinates as _mc
for _s in (2,4,8): _g=_gf(_r*1.,(_s,_s*.6),mode=('wrap','nearest'))/np.maximum(_gf(_w,(_s,_s*.6),mode=('wrap','nearest')),1e-6); _n=(_w<.5)&(_gf(_ok.astype(float),(_s,_s*.6),mode=('wrap','nearest'))>.02); _r=np.where(_n,_g,_r); _w=np.where(_n,1.,_w)
def scalp(an,z,off): D=np.stack([np.sin(an),-np.cos(an),0*an],-1); O=np.stack([0*an+C0[0],0*an+C0[1],z],-1); r=_mc(_r,[np.degrees(an)/3.,(z-_z[0])/.005],order=1,mode=('grid-wrap','nearest')) if False else _mc(np.concatenate([_r,_r[:2]]),[(np.degrees(an)%360)/3.,(z-_z[0])/.005],order=1,mode='nearest'); return O+D*(r+off)[:,None],D
Kh=5 if LO else 6
for cnt,Lr,of in ((44,(.046,.062),.0035),(40,(.036,.054),.0075)):
    cnt=q_(cnt)
    for i in range(cnt):
        a=math.radians(64+(360-128)*(i+rng.uniform(.2,.8))/cnt); deg=math.degrees(a); side=min(deg,360-deg); z0=rim(a)+.016; L=.014+rng.uniform(*Lr)*np.interp(side,[66,80,95,120,150,180],[.50,.72,1.0,1.30,1.38,1.42]); kh=max(4,min(Kh,int(round(L/.0145))+1)); t=np.linspace(0,1,kh); sw=1 if deg<180 else -1; z=z0-L*t**.95; back=np.interp(side,[66,80,100,130,180],[.52,.30,.30,.14,0.])*sw; an=a+back*t+.06*np.sin(t*4.2+deg*.09)*t; curl=of+.004*np.sin(np.pi*t)+rng.uniform(.003,.017)*t**2.4; tr=np.clip(.020/L,.2,.5); P,D=scalp(an,z,curl*sstep(tr-.05,tr+.22,t)+.0004); up=nrm(D+np.array([0,0,.25])-np.outer(t,[0,0,.5])); w_=wid(kh,rng.uniform(.0115,.0160),.9,.5); hair.add(P,w_,up,int(rng.choice([0,1,2,3,4],p=[.26,.28,.10,.24,.12])),tilt=rng.normal(0,.35),kind=2)
        if side<104: hair.add(P-D*.0006,w_,nrm(-up*[.35,1.,0]+[0,-.75,.35]),int(rng.choice([0,1,3])),bend=.3,soft=.8,kind=2)          # the hair is drawn from one side only: what hangs beside and behind the ears has a front of its own
for sx in (-1,1):
    n=q_(20)
    for i in range(n):
        q=(i+rng.uniform(.2,.8))/n; s0=88+35*q; t=np.linspace(0,1,Kh); zt=1744-4*(i%3)-14*(i%4==3); L=np.interp(q,[0,.25,.7,1],[40,66,70,58])*rng.uniform(.82,1.12); s_=s0+(3.0*np.sin(t*2.6+i*.9)+np.interp(q,[0,.5,1],[2.5,1.5,-4.5])*t); p_,n_=f.ats(sx*s_,zt-L*t); lift=(.0052*np.sin(np.pi*np.clip(t*.96,0,1))**.8+.0030*(i%2)*t+rng.uniform(0,.0025)*t**2); P=p_+n_*(.0007+lift)[:,None]; hair.add(P,wid(Kh,rng.uniform(.0090,.0125),.8,.5),n_,int(rng.choice([0,1,3,4],p=[.26,.26,.34,.14])),tilt=rng.normal(0,.25),soft=.6,kind=2,grow=True)
    for i in range(q_(13)):                                             # single short wisps in front of the sideburns: no straight edge
        q=(i+rng.uniform(.1,.9))/q_(13); t=np.linspace(0,1,4); z0=1738-42*q; s0=rng.uniform(80,87)+2.5*q; L=rng.uniform(13,24); p_,n_=f.ats(sx*(s0+rng.uniform(2,6)*t),z0-L*t); hair.add(p_+n_*(.0007+.0026*np.sin(np.pi*np.clip(t*.9,0,1)))[:,None],wid(4,rng.uniform(.0060,.0085),.8,.5),n_,int(rng.choice([4,4,3])),soft=.7,kind=2,grow=True)
V,T,U,N,R0,tt,KD=hair.out(); KD=KD.astype(int); GR=np.concatenate(hair.S)
# ------------------------------------------------------------------ how it follows the face
co=f.co; jt=f.T[(Fo.jaw[f.T].min(1)>.60)&(co[f.T][...,2].min(1)>1.402)]; jb=BVH(co,jt); chin=Fo.D[:,5162]
def beardmove(P):
    any_=Fo.skin(P); L,F,D,b=skin.near(P); L2,F2,D2,b2=jb.near(P); ja=np.einsum('knvc,nv->knc',Fo.D[:,jt[F2]],b2); z=P[:,2]; fr=sstep(1.432,1.405,z)*np.exp(-(np.abs(P[:,0])/.055)**2); ja=ja*(1-fr)[None,:,None]+chin[:,None]*fr[None,:,None]; g=np.interp(z,[1.17,1.24,1.32,1.40,1.44],[.26,.42,.72,1.,1.]); gy=g*np.interp(z,[1.25,1.36,1.43],[.12,.55,1.]); ja=ja*np.stack([g,gy,g],1)[None]; w=1-sstep(.005,.024,D); w=np.where(z<1.40,0,w); return any_*w[None,:,None]+ja*(1-w)[None,:,None]
Dm=np.zeros((NK,len(V),3)); s=(KD==0)|(KD==3); Dm[:,s]=beardmove(V[s])
s=KD==1; up_=Fo.skin(V[s],'up'); rt=Fo.skin(R0[s],'up'); an_=Fo.skin(V[s]); lo_=Fo.skin(V[s],'low'); t=sstep(.25,1.,tt[s])[None,:,None]; o_=sstep(.024,.040,np.abs(V[s][:,0]))[None,:,None]; tip=up_*.45+.55*(up_*(1-o_)+(.5*an_+.5*lo_)*o_); Dm[:,s]=(rt*.3+up_*.7)*(1-t)+tip*t
te=(np.clip(tt[s],0,1)**1.4*sstep(.016,.042,np.abs(V[s][:,0])))[:,None]; sg=np.sign(V[s][:,0])[:,None]          # the tips of the moustache tell the mood: they rise and spread in a smile, they hang in a frown
for k_,mv_ in (('smile',(.0048,-.0018,.0085)),('frown',(-.0014,-.0008,-.0052))): Dm[Fo.K.index(k_)][s]+=te*np.concatenate([sg*mv_[0],0*sg+mv_[1],0*sg+mv_[2]],1)
s=KD==2; Dm[:,s]=Fo.skin(V[s])*sstep(1.552,1.530,V[s][:,2])[None,:,None]
# ------------------------------------------------------------------ depth: covered hair is darker and warmer (vertex colour)
occ=[(V,T),(co,Ts)]
for p in ('clothes',):
    if os.path.exists(A+f'/wip/part_{p}.npz'): d=load_part(p,True); occ.append((d['V'],d['T']))
o=0; VV,TT=[],[]
for v_,t_ in occ: VV.append(v_); TT.append(t_+o); o+=len(v_)
bv=BVH(np.concatenate(VV),np.concatenate(TT)); a=ao(V,N,bv,48,.045,.0032,1.0); a=np.clip((a-.10)/.62,0,1)**.85; from scipy.spatial import cKDTree; bm=np.flatnonzero(KD<=1); kd=cKDTree(V[bm]); dd,jj=kd.query(V[bm],40); ww=np.exp(-(dd/.009)**2)*np.maximum(0,(N[bm][jj]*N[bm][:,None]).sum(2)); a[bm]=.30*a[bm]+.70*(a[bm][jj]*ww).sum(1)/ww.sum(1);      # crossing locks have nearly the same depth, so their crossing does not show
a=a+(1-a)*.62*GR*(1-sstep(.05,.45,tt));      # hair that grows out of the skin in the open is light down to the root
a[core[0]:core[1]]=.30+.45*a[core[0]:core[1]]; a[lining[0]:lining[1]]=.50; CC=np.array([.40,.325,.255])+(np.array([1.,1.,1.])-np.array([.40,.325,.255]))*(np.round(a*(20 if LO else 40))/(20 if LO else 40))[:,None]          # few steps: packs better
def wbeard(V): z=V[:,2]; W=np.zeros((len(V),len(B.bones))); h=np.interp(z,[1.17,1.24,1.33,1.43],[.26,.38,.70,1.]); W[:,bi['head']]=h; W[:,bi['neck_01']]=(1-h)*.45; W[:,bi['spine_03']]=(1-h)*.55; return W
W=wbeard(V); s=KD==2; W[s]=0; W[s,bi['head']]=1
save_part('hair'+SUF,V,T,U[T],N[T],W,D=Dm,C=CC,kind=KD,material='tomeu_hair',tex='hair.png',alpha='MASK',cut=.42,double=False,rough=.90)          # one-sided: the inner sides of far strips would show dark; print('strips of beard and moustache',nb_,'hair',hair.k-nb_,'mean depth',a.mean().round(2))
if not LO: l_=[env(np.array(-4.),np.array(z),.012)[0] for z in (1.400,1.335,1.268,1.212)]; json.dump([[round(float(q),4) for q in p] for p in l_],open(A+'/src/beardline.json','w'))
# ------------------------------------------------------------------ brows: single long hairs in small groups; lashes
br=Strips(); Kb=4; bx=np.array([9,14,20,28,35,41,46,50,53.]); bz=np.array([1705.5,1707.4,1709.2,1710.8,1711.8,1711.6,1710,1707.6,1705])
for sx in (-1,1):
    for cnt,dz,Lk,lf in ((17,-2.0,.92,(10,24)),(18,.4,1.,(16,34)),(12,2.6,.95,(20,40))):
        cnt=int(round(cnt*(.75 if LO else 1)))
        for i in range(cnt):
            q=(i+rng.uniform(.1,.9))/cnt; xa=8.5+44*q; za=np.interp(xa,bx,bz)+dz+rng.normal(0,.5); p,n=f.at(sx*xa,za); p,n=p[0],n[0]; an=np.interp(q,[0,.22,.6,1],[74,44,10,-26])+rng.normal(0,9); d=np.array([sx*math.cos(math.radians(an)),0,math.sin(math.radians(an))]); d=nrm(d-n*(d@n)); L=rng.uniform(.0100,.0165)*Lk*np.interp(q,[0,.3,.8,1],[.80,1,1.12,.95]); t=np.linspace(0,1,Kb); lift=math.tan(math.radians(rng.uniform(*lf)+9*max(0,1-q/.22))); P=p-n*(.0008-.0004*max(0,1-q/.22))+d*(L*t)[:,None]+n*(L*lift*t*(1-.5*t))[:,None]+np.array([0,0,-1.])*(L*.30*t*t)[:,None]*(rng.random()<.6)*min(1,q/.25)
            full=rng.random()<.6 and q>.24; br.add(P,wid(Kb,rng.uniform(.0050,.0072)*(.40+.60*min(1,q/.30))*(.76 if LO else 1),.85,.7),n,6 if full else 7,sub=(0,1) if full else (0,.5),bend=.3,soft=.8,tilt=rng.normal(0,.3),root=p)
V,T,U,N,R0,tt,_=br.out(); D=Fo.skin(R0); nb0=len(V)
lv,lt,lu,ln,ld=[V],[T],[U],[N],[D]; o=len(V)
for sd in 'lr':
    L=Fo.L; sx=1 if sd=='l' else -1; e=co[L.R[sd]['out2'][np.r_[0,L.up]]]; e=e[np.argsort(np.abs(e[:,0]))]; n_=7 if LO else 10; u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(e,axis=0),axis=1))]; u/=u[-1]; s=np.linspace(.04,1,n_); e=np.stack([np.interp(s,u,e[:,k]) for k in range(3)],1); fan=nrm(np.stack([sx*np.interp(s,[0,.5,1],[-.25,.10,.75]),-np.ones(n_),np.interp(s,[0,.5,1],[-.10,-.02,-.14])],1)); ll=np.interp(s,[0,.2,.7,1],[.0016,.0034,.0050,.0044]); a=e-fan*.0005; b=e+fan*(ll*.55)[:,None]+np.array([0,0,-.0003]); c=e+fan*ll[:,None]+np.array([0,0,1.])*(ll*.22)[:,None]; X=np.stack([a,b,c],1).reshape(-1,3); i=np.arange(n_*3).reshape(n_,3); Q=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4); T_=np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]]]); uu=np.abs(((np.arange(n_)*(1.2 if LO else .8))%2)-1); U_=np.stack([np.repeat((7.62+.26*uu)/8,3),np.tile([.004,.060,.120],n_)],-1); nn=nrm(np.array([0,-.75,.65])); lv.append(X); lt.append(T_+o); lu.append(U_); ln.append(np.tile(nn,(len(X),1))); ld.append(Fo.lid(X,sd,True,'out2')); o+=len(X)
V,T,U,N,D=np.concatenate(lv),np.concatenate(lt),np.concatenate(lu),np.concatenate(ln),np.concatenate(ld,1); W=np.zeros((len(V),len(B.bones))); W[:,bi['head']]=1; save_part('brows'+SUF,V,T,U[T],N[T],W,D=D,material='tomeu_brows',tex='hair.png',alpha='MASK',cut=.38,double=True,rough=.91)
