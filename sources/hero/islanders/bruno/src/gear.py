# gear.py [name ...] : beret, neckerchief, red sash, shoes, palette and brush of Bruno -> wip/lo_<name>.npz (same arrays as garments.py)
from props import *; from style import *
def beret():
    f_=B.W[:,[bi['head'],bi['neck_01']]].sum(1); hv=B.tri[(f_[B.tri]>.5).all(1)]; cA=np.load(S+'/hero/heads/A/wip/base.npz')['co']*1000; ear=(np.abs(cA[:,0])>69)&(cA[:,1]>-66)&(cA[:,2]<1722)&(cA[:,2]>1630); n0=len(cA); e_=np.zeros(len(body),bool); e_[:n0]=ear[:len(body)]; sk=BVH(body,hv[~e_[hv].any(1)])
    n=120; an=np.linspace(0,2*np.pi,n,endpoint=False); r,_=ring(sk,an,rim(an)+.008); P=np.stack([np.sin(an)*r,-np.cos(an)*r],1); H=P[ConvexHull(P).vertices]; R=[]
    for q in np.stack([np.sin(an),-np.cos(an)],1):
        e=np.roll(H,-1,0)-H; nn=np.stack([e[:,1],-e[:,0]],1); d0=(H*nn).sum(1); d1=(q*nn).sum(1); c=d0/np.where(np.abs(d1)<1e-9,1e-9,d1); R.append(c[(d1*np.sign(d0)>1e-9)].min())
    R=np.array(R); R=gaussian_filter(R,2.5,mode='wrap')+.0050; cir=lambda r_,z:np.stack([C0[0]+np.sin(an)*r_,C0[1]-np.cos(an)*r_,z],-1); z0=rim(an)
    DC=np.array([-.021,-.036]); AX_=np.array([.112,.133]); lob=1+.016*np.sin(2*an+.6)+.012*np.sin(3*an+2.1)+.005*np.sin(7*an); wx=np.stack([DC[0]+AX_[0]*np.sin(an)*lob,DC[1]-AX_[1]*np.cos(an)*lob],1)                    # outline of the flat top, pulled to his right and back
    top=lambda x,y:1.8320+.0145*(x-DC[0])/.11-.005*(y-DC[1])/.13; zw=top(wx[:,0],wx[:,1])-.0045*np.sin(2*an+.4)-.0035*np.sin(5*an+1); rows=[cir(R-.0055,z0+.011),cir(R-.0010,z0+.0005),cir(R+.0018,z0-.0004),cir(R+.0032,z0+.0030),cir(R+.0034,z0+.0080),cir(R+.0026,z0+.0130),cir(R+.0024,z0+.0158)]; kb=len(rows)
    a=rows[-1]; W_=np.c_[wx,zw]; gath=.0024*np.sin(13*an+.7*np.sin(3*an))+.0018*np.sin(21*an+1.3)+.0010*np.sin(34*an); er=.0120; qe=.76; nrm2=np.c_[np.sin(an),-np.cos(an)]
    for q in (.07,.18,.32,.47,.62,.76,.86,.93,.975):                  # underside: swells out from the band, gathered folds near it, then a round soft edge
        p=a*(1-q)+W_*q; s1=min(1,q/qe); lowz=a[:,2]*(1-s1)+(zw-er)*s1-.0050*np.sin(np.pi*s1)+.0045*np.sin(np.pi*s1)**2*np.exp(-s1/.2); p[:,2]=lowz if q<=qe else zw-er*math.sqrt(1-((q-qe)/(1-qe))**2); g_=gath*(1-q)**1.2*min(1,q/.07); p[:,:2]+=nrm2*g_[:,None]; p[:,2]+=.7*g_; rows.append(p)
    fold=lambda x,y,x0,y0,dx,dy,w_,l_:np.exp(-(((x-x0)*-dy+(y-y0)*dx)/w_)**2-(((x-x0)*dx+(y-y0)*dy)/l_)**2)
    dent=lambda x,y:-.0095*np.exp(-((x+.080)/.036)**2-((y-.005)/.050)**2)-.0050*np.exp(-((x-.045)/.030)**2-((y+.090)/.028)**2)-.0052*fold(x,y,-.060,-.085,.80,-.60,.0085,.040)+.0034*fold(x,y,-.048,-.072,.80,-.60,.0085,.042)-.0046*fold(x,y,-.085,-.045,.94,-.34,.0080,.034)+.0030*fold(x,y,-.080,-.028,.94,-.34,.0080,.034)-.0040*fold(x,y,.030,.045,.5,.86,.0100,.034)
    for q in (1.,.985,.955,.91,.84,.75,.64,.52,.40,.29,.18,.10,.035):   # top
        x,y=DC[0]+(wx[:,0]-DC[0])*q,DC[1]+(wx[:,1]-DC[1])*q; flat=zw*q**3+top(x,y)*(1-q**3); z=flat+.0375*np.maximum(1-q**2.5,0)**.60*np.interp(x,[-.13,-.02,.1],[.90,1.,.92])+dent(x,y)*(1-q**8); rows.append(np.stack([x,y,z],-1))
    X=np.array(rows); hsd=sk.signed(X[kb:].reshape(-1,3),.2); sd=hsd[0]; nn=sk.fn[np.maximum(hsd[2],0)]; q=X[kb:].reshape(-1,3); q=q+nn*np.clip(.0085-sd,0,.03)[:,None]; X[kb:]=q.reshape(X[kb:].shape); L=np.linalg.norm(np.diff(X,axis=0),axis=2).mean(1); m=len(X); s_=np.r_[np.cumsum(L[::-1])[::-1],0][kb-1:]+.004; parts=[]
    a1=np.r_[an,2*np.pi]; per=np.r_[0,np.cumsum(np.linalg.norm(np.roll(X[3],-1,0)-X[3],axis=1))]; v=np.r_[0,np.cumsum(L[:kb-1])]; V1,T1,U1=gridmesh(X[:kb],np.stack(np.broadcast_arrays(per[None],v[:,None]),-1),True); uv=np.stack([np.sin(a1)[None]*s_[:,None],-np.cos(a1)[None]*s_[:,None]],-1); V2,T2,U2=gridmesh(X[kb-1:],uv,True); c_=X[-1].mean(0); k=len(V2); V2=np.r_[V2,[c_]]; T3=[(k-n+i,k-n+(i+1)%n,k) for i in range(n)]; U3=[[uv[-1,i],uv[-1,i+1],(0,0)] for i in range(n)]; T2=np.concatenate([T2,np.array(T3)]); U2=np.concatenate([U2,np.array(U3)])
    def outw_(V_,T_,U_,c=np.array([DC[0],DC[1],1.830])): g=np.cross(V_[T_[:,1]]-V_[T_[:,0]],V_[T_[:,2]]-V_[T_[:,0]]); return (T_[:,::-1],U_[:,::-1]) if (g*(V_[T_].mean(1)-c)).sum()<0 else (T_,U_)
    T1,U1=outw_(V1,T1,U1,np.array([0,-.05,1.79])); T2,U2=outw_(V2,T2,U2); th=np.linspace(0,2*np.pi,6,endpoint=False); st=np.array([np.stack([c_[0]+np.cos(th)*r_+dx,c_[1]+np.sin(th)*r_,c_[2]+dz+0*th],-1) for r_,dz,dx in ((.0048,-.004,0),(.0034,.0035,.0004),(.0026,.0110,.0016),(.0006,.0128,.0021))]); V4,T4,U4=gridmesh(st,np.stack(np.broadcast_arrays(np.linspace(.0,.022,7)[None]+.10,np.linspace(0,.02,4)[:,None]),-1),True); T4,U4=outw_(V4,T4,U4,c_)
    Wh=lambda k_:(lambda w:(w.__setitem__((slice(None),bi['head']),1.),w)[1])(np.zeros((k_,len(B.bones)))); store('beret',[('band',V1,T1,U1,Wh(len(V1)),80),('crown',V2,T2,U2,Wh(len(V2)),80),('stalk',V4,T4,U4,Wh(len(V4)),80)]); print('beret: top',X[:,:,2].max().round(4),'clear of the skull by',sk.signed(X[kb:].reshape(-1,3),.2)[0].min().round(4),'outline x',X[...,0].min().round(3),X[...,0].max().round(3),'y',X[...,1].min().round(3),X[...,1].max().round(3))
def out_(V,T,U,c):
    """turns the faces away from the point (or the points per face) c"""
    g=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); return (T[:,::-1],U[:,::-1]) if (g*(V[T].mean(1)-c)).sum()<0 else (T,U)
def smockbvh(extra=True,trunk=False):
    d=lo('smock'); k=d['TK']!=2; k=k&~np.isin(d['TP'],[i for i,n in enumerate(d['pieces']) if str(n) in ('Sl','Sr')]) if trunk else k; V,T=d['Vs'],d['T'][k]
    if extra: aw=wsum(B,('upperarm','lowerarm','hand','index','middle','ring','pinky','thumb')); T=np.concatenate([T,B.tri[(aw[B.tri]<.25).all(1)]+len(V)]); V=np.concatenate([V,body])
    return BVH(V,T),BVH(d['Vs'],d['T'][k&(d['TK']==0)]),d
def wsm(d,v): b=BVH(d['Vs'],d['T'][d['TK']==0]); return b.attr(d['W'],v)[0]
def frames(P,up,closed=False):
    """tangent, direction away from the body (up made perpendicular) and side for a line of points"""
    t=np.gradient(P,axis=0) if not closed else np.roll(P,-1,0)-np.roll(P,1,0); t=nrm(t); n=nrm(up-(up*t).sum(1,keepdims=True)*t); return t,n,np.cross(t,n)
KN=np.array([.010,-.127,1.522])                                      # the knot of the neckerchief
def knot_part():
    """one soft cushion with creases that run round it, open at both sides where the roll goes in"""
    a1=nrm(np.array([.16,0,1.])); a3=np.array([0,-1.,0]); a2=np.cross(a3,a1); a2=a2 if a2[0]>0 else -a2; k,m=9,11; t=np.linspace(-1.50,1.50,k); u=np.sin(t)/np.sin(1.34); e=np.linspace(0,2*np.pi,m,endpoint=False); r=(np.cos(t)**.50)[:,None]*(1+.085*np.cos(6.6*u[:,None]+.9*np.sin(e[None]+.4)+.5)+.035*np.cos(12*u[:,None]-1.2*np.cos(e[None])))*(1+.05*np.cos(2*e[None]+.5)); X=KN+[0,-.0040,-.0005]+(.0142*u[:,None]+.0022*np.sin(e[None]+.6)*np.cos(t)[:,None])[...,None]*a2+(.0150*r*np.cos(e[None]))[...,None]*a1+(.0122*r*np.sin(e[None]))[...,None]*a3
    V_,T_,U_=gridmesh(X,np.stack(np.broadcast_arrays(np.linspace(0,.045,m+1)[None],np.linspace(0,.030,k)[:,None]),-1),True); T_,U_=out_(V_,T_,U_,KN+[0,-.004,0]); W_=np.zeros((len(V_),len(B.bones))); W_[:,bi['spine_03']]=1; return ('knot0',V_,T_,U_,W_,80)
def roll_part(P,b):
    """the twisted roll along its centre line (30 points from the knot round the neck and back to the knot)"""
    from scipy.ndimage import median_filter,gaussian_filter1d
    e0,e1=P[0].copy(),P[-1].copy(); n=len(P); P=median_filter(P,(5,1),mode='nearest'); P[0],P[-1]=e0,e1; q=gaussian_filter1d(np.concatenate([2*e0-P[4:0:-1],P,2*e1-P[-2:-6:-1]]),1.1,axis=0)[4:4+n]; q[0],q[-1]=e0,e1; P=q       # single rings must not jump
    o=P-[0,-.012,0]; o[:,2]=0; o=nrm(o); fr=np.clip(-o[:,1],0,1)[:,None]; up=nrm(o*(.70+.25*fr)+np.array([0,0,1.])*(.72-.34*fr)); t,nr,sd_=frames(P,up); m=11; th=np.linspace(0,2*np.pi,m,endpoint=False)
    w=np.interp(np.linspace(0,1,n),[0,.035,.07,.16,.5,.84,.93,.965,1],[.0040,.0075,.0120,.0180,.0200,.0180,.0120,.0075,.0040]); h=np.interp(np.linspace(0,1,n),[0,.035,.1,.5,.9,.965,1],[.0036,.0066,.0095,.0115,.0095,.0066,.0036]); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; tw=L*15+.7*np.sin(L*14)
    k=1+.165*np.cos(2*(th[None]-tw[:,None]))+.115*np.cos(3*(th[None]+.6*tw[:,None])+1.); w=w*(1+.10*np.sin(L*31+.8)+.06*np.sin(L*57)); h=h*(1-.08*np.sin(L*31+.8)+.07*np.sin(L*43+2)); R=P[:,None]+(np.cos(th)[None]*h[:,None]*k)[...,None]*nr[:,None]+(np.sin(th)[None]*w[:,None]*k)[...,None]*sd_[:,None]
    for _ in range(3): sd,L_,F_,_=b.signed(R.reshape(-1,3),.1); sd=np.where(np.abs(sd)<.016,sd,.01).reshape(n,m); lift=gaussian_filter1d(np.maximum(.0010-sd,0).max(1),1.0); lift[[0,-1]]=0; R=R+nr[:,None]*(lift[:,None]*.6)[...,None]; R=R+nr[:,None]*(np.maximum(.0010-sd-lift[:,None]*.6,0)*np.where(np.arange(n)%(n-1)>0,1,0)[:,None])[...,None]          # out of the cloth: the whole ring first, then single points
    per=np.linspace(0,.082,m+1); V1,T1,U1=gridmesh(R,np.stack(np.broadcast_arrays(L[:,None],per[None]),-1),True); cm=R.mean(1); T1,U1=out_(V1,T1,U1,cm[np.argmin(((V1[T1].mean(1)[:,None]-cm[None])**2).sum(-1),1)])
    W1=np.zeros((len(V1),len(B.bones))); z=V1[:,2]; ne=sstep(1.545,1.62,z); W1[:,bi['neck_01']]=.42*ne; W1[:,bi['spine_03']]=1-.42*ne-.10*(1-ne)
    for s_ in 'lr': W1[:,bi['clavicle_'+s_]]=.05*(1-ne)
    W1/=W1.sum(1,keepdims=True); return ('roll',V1,T1,U1,W1,80)
def scarf():
    """new roll and new knot on the finished neckerchief"""
    d=lo('kerchief'); b,_,_=smockbvh(); parts=[]
    for j,n in enumerate(d['pieces']):
        k=d['TP']==j; i,t=np.unique(d['T'][k],return_inverse=True)
        if n=='roll': parts.append(roll_part(d['Vs'][i].reshape(30,11,3).mean(1),b))
        elif str(n).startswith('knot'): parts.append(knot_part())
        else: parts.append((str(n),d['Vs'][i],t.reshape(-1,3),d['TU'][k],d['W'][i],70))
    store('kerchief',parts)
def kerchief():
    """loose neckerchief: twisted roll round the neck, knot a little to his left, two short ends"""
    b,bs,d=smockbvh()
    C=np.array([(.010,-.121,1.524),(.040,-.110,1.538),(.070,-.082,1.558),(.090,-.040,1.583),(.093,.005,1.602),(.074,.048,1.614),(.036,.073,1.620),(0,.079,1.621),(-.036,.073,1.620),(-.074,.048,1.613),(-.093,.005,1.599),(-.090,-.040,1.578),(-.069,-.083,1.551),(-.036,-.110,1.533),(.006,-.121,1.523)]); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; cs=CubicSpline(s,C); X=cs(np.linspace(0,s[-1],120)); ends=X[[0,-1]].copy(); need=.0095
    for it in range(80):
        sd,L_,F_,_=b.signed(X,.2); nn=b.fn[np.maximum(F_,0)]; X=X+nn*np.clip(need-sd,-.0012,.006)[:,None]*np.where(sd<need,1.,.25)[:,None]; X[1:-1]=X[1:-1]+.42*((X[2:]+X[:-2])/2-X[1:-1]); X[[0,-1]]=ends
    sd,L_,F_,_=b.signed(X,.2); X[1:-1]+=(b.fn[np.maximum(F_,0)]*np.maximum(need-sd,0)[:,None])[1:-1]; n=30; q=np.linspace(0,119,n); P=np.stack([np.interp(q,np.arange(120),X[:,k]) for k in range(3)],1); sd,L_,F_,_=b.signed(P,.2); parts=[roll_part(P,b)]
    parts.append(knot_part())
    # two ends that lie on the chest
    for j,(x1,z1,ln,wd,seed) in enumerate(((.050,1.424,.112,.046,1),(-.034,1.412,.118,.043,2))):
        m2=9; q=np.linspace(0,1,m2); cx=KN[0]+(x1-KN[0])*q**.85+.006*np.sin(5*q+seed); cz=KN[2]-.006-(KN[2]-.006-z1)*q; wq=wd/2*np.interp(q,[0,.10,.35,.70,.90,1],[.26,.42,.85,1,.86,.62]); e=np.linspace(-1,1,6); Xx=cx[:,None]+e[None]*wq[:,None]; sl=(x1-KN[0])/(KN[2]-z1); Zz=cz[:,None]+e[None]*wq[:,None]*sl*.9-(.012*(1-np.abs(e))**1.0)[None]*(q[:,None]**6)
        O=np.stack([Xx,0*Xx-.45,Zz],-1).reshape(-1,3); h_,F_=b.ray(O,np.tile([0,1.,0],(len(O),1)),.6); Yy=np.where(F_>=0,-.45+h_,-.12).reshape(Xx.shape); Yy=np.minimum(Yy,Yy.min(1,keepdims=True)+.006); fold=.0052*np.cos(e*np.pi*1.5+seed+q[:,None]*1.2)*np.sin(np.pi*np.clip(q[:,None]*.95+.05,0,1))**.5; Yy=Yy-.0050-.0040*(j==0)-fold*.8-.004*np.exp(-q[:,None]/.12); kk=np.clip(1-q[:,None]/.62,0,1)**1.4; ky=KN[1]-.002+.003*np.abs(e); Yy=np.minimum(Yy,Yy*(1-kk)+ky*kk); Yy[0]=ky                # the ends hang from the knot and only meet the chest further down
        F1=np.stack([Xx,Yy,Zz],-1); F1=np.concatenate([F1[:,:1]+[0,.0032,0],F1,F1[:,-1:]+[0,.0032,0]],1); F1=np.concatenate([F1,F1[-1:]+[0,.0034,.0010]]); e2=np.r_[-1.12,e,1.12]; uv=np.stack(np.broadcast_arrays(e2[None]*wd/2,-ln*np.r_[q,1.03][:,None]),-1); V4,T4,U4=gridmesh(F1,uv); T4,U4=out_(V4,T4,U4,np.array([0,.3,1.45])); parts.append((f'end{j}',V4,T4,U4,None if False else wsm(d,V4),70))
    store('kerchief',parts); print('kerchief: roll clear of cloth',b.signed(P,.2)[0].min().round(4))
def sash():
    """red sash over the smock: flat folded band round the waist, knot at his left hip, two hanging ends. the seam of the pattern (first column, 40 degrees) lies behind the knot"""
    global ZC
    ZC=lambda a:1.093+.006*np.cos(a)-.004*np.sin(a); b,bs,d=smockbvh(trunk=True); fa=np.linspace(0,2*np.pi,180,endpoint=False); n=36; an=np.roll(np.linspace(0,2*np.pi,n,endpoint=False),-4); rows=[(.031,-.0065),(.034,.0025),(.024,.0072),(.011,.0052),(.001,.0082),(-.012,.0056),(-.024,.0078),(-.034,.0030),(-.031,-.0070)]; X=[]; hull={}
    for z,of in rows:
        zz=ZC(fa)+z; r,D=radius(b,fa,zz); P=AX+D[:,:2]*r[:,None]; H=P[ConvexHull(P).vertices]; h_=[]
        for q in D[:,:2]:
            e=np.roll(H,-1,0)-H; nn=np.stack([e[:,1],-e[:,0]],1); d0=((H-AX)*nn).sum(1); d1=(q*nn).sum(1); c=d0/np.where(np.abs(d1)<1e-9,1e-9,d1); h_.append(c[(d1*np.sign(d0)>1e-9)].min())
        R_=np.array(h_); R_=.6*R_+.4*np.maximum(r,R_-.012); R_=gaussian_filter(R_,1.6,mode='wrap'); w=.0013*np.sin(5*fa+z*190)+.0011*np.sin(8*fa+1+z*130)+.0007*np.sin(15*fa+z*260); R_=np.maximum(R_,gaussian_filter(r,1.,mode='wrap')*(of>0))+of+w*(of>0); hull[z]=R_; r2=np.interp(an,np.r_[fa,2*np.pi],np.r_[R_,R_[0]]); X.append(np.c_[AX+np.stack([np.sin(an),-np.cos(an)],1)*r2[:,None],ZC(an)+z+.0018*np.sin(3*an+z*60)*(abs(z)<.03)])
    X=np.array(X); per=np.r_[0,np.cumsum(np.linalg.norm(np.roll(X[4],-1,0)-X[4],axis=1))]; v=np.r_[0,np.cumsum(np.abs(np.diff([r[0] for r in rows]))+.004)]; V_,T_,U_=gridmesh(X,np.stack(np.broadcast_arrays(per[None],-v[:,None]),-1),True); T_,U_=out_(V_,T_,U_,V_[T_].mean(1)*[0,0,1]+[AX[0],AX[1],0]); parts=[('band',V_,T_,U_,wsm(d,V_),75)]; print('sash: girth',per[-1].round(3))
    A0=math.radians(38); rk=np.interp(A0,fa,hull[.001])                      # knot at his left front
    ck=np.r_[AX+np.array([math.sin(A0),-math.cos(A0)])*(rk+.006),ZC(A0)-.002]; o3=np.array([math.sin(A0),-math.cos(A0),0]); s3=np.array([math.cos(A0),math.sin(A0),0]); u3=np.array([0,0,1.])
    for j,(rx,tilt,of) in enumerate((((.020,.017,.027),.35,0.),((.017,.020,.021),-.75,.003))):
        a=np.linspace(.15,np.pi-.15,6); e=np.linspace(0,2*np.pi,9,endpoint=False); D=np.stack([np.sin(a)[:,None]*np.cos(e)[None],np.sin(a)[:,None]*np.sin(e)[None],np.repeat(np.cos(a)[:,None],9,1)],-1)*(1+.09*np.cos(3*e[None]+3*a[:,None]))[...,None]*np.array(rx); ct,st_=math.cos(tilt),math.sin(tilt); ax=np.stack([s3*ct+u3*st_,o3,-s3*st_+u3*ct]); V2,T2,U2=gridmesh(ck+o3*of+D@ax,np.stack(np.broadcast_arrays(np.linspace(0,.08,10)[None],np.linspace(0,.05,6)[:,None]),-1),True); T2,U2=out_(V2,T2,U2,ck); parts.append((f'knot{j}',V2,T2,U2,wsm(d,V2),80))
    for j,(a0,wd,ln,lean,off) in enumerate(((math.radians(33),.066,.330,.05,.0105),(math.radians(43),.062,.265,.13,.0055))):
        m=10; tt=np.linspace(0,1,m); sec=[]; e=np.array([-1,-.45,.05,.5,1.])
        for q in tt:
            z=ZC(A0)-.010-ln*q; a=a0+(A0-a0)*(1-q)**2+lean*q; w_=wd*(.42+.58*min(1,q*2.0)**.8)/2/.19; aa=a+e*w_; r,_=radius(bs,aa,z+0*aa); r=np.maximum(r,r.max()-.012); r0=np.interp(aa%(2*np.pi),np.r_[fa,2*np.pi],np.r_[hull[-.034],hull[-.034][0]]); r=np.maximum(r,(r0+.004)*(1-q)**1.2+r*(1-(1-q)**1.2)); r=r+off+.0050*np.cos(e*4.2+j*1.7+q*1.5)*(.35+.65*q)*np.exp(-q*.4)+.006*np.exp(-q/.08); D=np.stack([np.sin(aa),-np.cos(aa)],1); sec.append(np.c_[AX+D*r[:,None],z+0*aa-.007*e*q])
        X2=np.array(sec); ed=np.array([np.sin(a0),-np.cos(a0),0])*-.0045; X2=np.concatenate([X2[:,:1]+ed,X2,X2[:,-1:]+ed],1); u_=np.r_[0,.003,.003+(e[1:-1]+1)/2*wd,wd+.003,wd+.006]; V2,T2,U2=gridmesh(X2,np.stack(np.broadcast_arrays(u_[None],-ln*tt[:,None]),-1)); T2,U2=out_(V2,T2,U2,V2[T2].mean(1)*[0,0,1]+[AX[0],AX[1],0]); E_=X2[-1,1:-1]; k_=8; pts=np.stack([np.interp(np.linspace(0,1,k_+1),(e+1)/2,E_[:,i]) for i in range(3)],1); rng=np.random.default_rng(j); fv,ft,fu=[],[],[]; o=len(V2)
        for i in range(k_): L_=rng.uniform(.026,.040); tip=(pts[i]+pts[i+1])/2+[rng.normal(0,.003),rng.normal(0,.002),-L_]; fv+=[pts[i],pts[i+1],tip]; b_=o+3*i; ft.append((b_,b_+1,b_+2)); x0,x1=wd*i/k_,wd*(i+1)/k_; fu.append([(x0,-ln),(x1,-ln),((x0+x1)/2,-ln-.04)])
        vv=np.concatenate([V2,np.array(fv)]); ft,fu=np.array(ft),np.array(fu); g=np.cross(vv[ft[:,1]]-vv[ft[:,0]],vv[ft[:,2]]-vv[ft[:,0]]); q=vv[ft].mean(1); bad=(g[:,:2]*(q[:,:2]-AX)).sum(1)<0; ft[bad]=ft[bad][:,::-1]; fu[bad]=fu[bad][:,::-1]; parts.append((f'end{j}',vv,np.concatenate([T2,ft]),np.concatenate([U2,fu]),wsm(d,vv),80))
    store('sash',parts)
def press():
    """the smock lies flat under the sash: nothing of it stands out between the folds of the band"""
    d=lo('smock'); q=lo('sash'); t=q['T'][q['TP']==0]; bv=BVH(q['Vs'],t); V=d['Vs']; ar=wsum_(d['W']); r_=V[:,:2]-AX; l=np.linalg.norm(r_,axis=1); D=np.c_[r_/l[:,None],0*l]; o=np.c_[np.broadcast_to(AX,(len(V),2)),V[:,2]]; h,f=bv.ray(o,D,.40); hit=(f>=0)&(ar<.2); z0,z1=q['Vs'][np.unique(t)][:,2].min(),q['Vs'][np.unique(t)][:,2].max(); mv=np.where(hit,np.minimum(0,h-.0045-l),0); print('press: vertices',int((mv<0).sum()),'deepest mm',round(-mv.min()*1000,1)); d['Vs']=V+D*mv[:,None]; d['V']=d['V']+D*mv[:,None]; np.savez_compressed(A+'/wip/lo_smock.npz',**d)
def throat():
    """the smock is buttoned up to the knot: the two edges of the front opening meet in the middle, only the neckline above stays open"""
    d=lo('smock'); T=d['T'][d['TK']==0]; _,ix,inv=np.unique(np.round(d['V']/2e-5).astype(np.int64),axis=0,return_index=True,return_inverse=True); inv=inv.ravel(); t=inv[T]
    e,n=np.unique(np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1),axis=0,return_counts=True); b=np.unique(e[n==1]); P=d['V'][ix[b]]; k=(np.abs(P[:,0])<.040)&(P[:,1]<-.06)&(P[:,2]>1.40)&(P[:,2]<1.550); b,P=b[k],P[k]
    L,R=[np.flatnonzero(P[:,0]*s>0) for s in (1,-1)]; L,R=L[np.argsort(P[L,2])],R[np.argsort(P[R,2])]; Z0,Z1=1.512,1.542; f=lambda z:1-sstep(Z0,Z1,z)
    for q in ('Vs','V'):
        X=d[q].copy(); E=X[ix[b]]; s=np.where(X[:,0]>=0,1,-1); g=np.where(s>0,np.interp(X[:,2],E[L,2],E[L,0],left=0),np.interp(X[:,2],E[R,2],-E[R,0],left=0)); w=1-sstep(0,.045,np.abs(X[:,0])-g); m=(X[:,1]<-.06)&(X[:,2]>1.40)&(X[:,2]<Z1); X[m,0]-=(s*g*w*f(X[:,2]))[m]; d[q]=X
    n=0
    for i in L:                                                      # edge points that face each other become one point
        j=R[np.argmin(np.abs(P[R,2]-P[i,2]))]
        if P[i,2]>Z0 or abs(P[j,2]-P[i,2])>.004: continue
        a,c=inv==b[i],inv==b[j]; n+=1; w=(d['W'][ix[b[i]]]+d['W'][ix[b[j]]])/2; d['W'][a|c]=w
        for q in ('Vs','V'): x=(d[q][ix[b[i]]]+d[q][ix[b[j]]])/2; x[0]=0 if q=='V' else x[0]; d[q][a|c]=x
    print('throat: pairs joined',n,'edge points',len(L),len(R),'widest opening mm',round(1000*(P[L,0].max()-P[R,0].min()),1)); underlap(d,P[L],P[R]); np.savez_compressed(A+'/wip/lo_smock.npz',**d)
def underlap(d,L,R):
    """a small piece of cloth behind the top of the front opening, 3 mm further in: nobody can look into the smock through the front opening (mark 3: never reduced, not painted)"""
    zs,xs=np.array([1.488,1.504,1.518]),np.array([-.010,0,.010]); o=d['TK']==0; pr=[str(n) for n in d['pieces']].index('Fr'); fr=o&(d['TP']==pr); X=np.zeros((9,3)); b=BVH(d['V'],d['T'][o]); bf=BVH(d['V'],d['T'][fr])
    for i,(z,x) in enumerate((z,x) for z in zs for x in xs):
        q=np.array([[x+dx,-.4,z+dz] for dx in (-.004,0,.004) for dz in (-.007,0,.007)]); h,f=b.ray(q,np.tile([0,1.,0],(9,1)),.4); h=h[(f>=0)&(h<.33)]; X[i]=x,-.4+h.max()+.0030,z          # behind the deepest cloth round it
    t=np.array([(3*r+c,3*r+c+1,3*r+c+4,3*r+c,3*r+c+4,3*r+c+3) for r in range(2) for c in range(2)]).reshape(-1,3); g=np.cross(X[t[:,1]]-X[t[:,0]],X[t[:,2]]-X[t[:,0]]); t[g[:,1]>0]=t[g[:,1]>0][:,::-1]; vn=np.zeros((9,3)); np.add.at(vn,t.ravel(),np.repeat(np.cross(X[t[:,1]]-X[t[:,0]],X[t[:,2]]-X[t[:,0]]),3,0)); vn=nrm(vn)
    c=np.c_[-np.abs(X[:,0])-.003,X[:,1:]]; _,f,_,w=bf.near(c); uv=(d['TU'][fr][f]*w[:,:,None]).sum(1)                    # linen of the right front, mirrored
    k=len(d['V']); W=b.attr(d['W'],X)[0]; d['V']=np.concatenate([d['V'],X]).astype(d['V'].dtype); d['Vs']=np.concatenate([d['Vs'],X]).astype(d['Vs'].dtype); d['W']=np.concatenate([d['W'],W]).astype(d['W'].dtype); d['T']=np.concatenate([d['T'],t+k]).astype(d['T'].dtype); d['TU']=np.concatenate([d['TU'],uv[t]]).astype(d['TU'].dtype)
    for q in ('N','Ns'): d[q]=np.concatenate([d[q],vn[t]]).astype(d[q].dtype)
    d['TK']=np.r_[d['TK'],np.full(len(t),3)].astype(d['TK'].dtype); d['TP']=np.r_[d['TP'],np.full(len(t),pr)].astype(d['TP'].dtype); print('underlap:',len(t),'triangles, y mm',(X[:,1]*1000).round(1).reshape(3,3).tolist())
def wsum_(W): return sum(W[:,bi[b+x]] for b in ('upperarm_','lowerarm_') for x in 'lr')
def shoes():
    """low leather shoes: welted sole with heel, closed upper up to the ankle; laces and stitches come from the picture"""
    parts=[]
    for s in 'lr':
        sg=1 if s=='l' else -1; fw=B.W[:,[bi['foot_'+s],bi['ball_'+s]]].sum(1); v=body[(fw>.5)&(body[:,2]<.045)&B.isbody]; heel=np.array([v[v[:,1].argmax()][0],v[:,1].max()]); toe=v[v[:,1]<v[:,1].min()+.02][:,:2].mean(0); toe=np.array([toe[0],v[:,1].min()]); d=nrm(toe-heel); e=np.array([-d[1],d[0]])*sg; Ln=np.linalg.norm(toe-heel); q=v[:,:2]-heel; a=(q@d)/Ln; l=q@e          # e = towards the outside of the foot
        st=np.array([-.055,-.030,.04,.15,.28,.42,.55,.67,.79,.90,.99,1.05,1.075]); hi_,lo_=[],[]
        for x in st:
            k=np.abs(a-np.clip(x,.02,.97))<.055; hi_.append(l[k].max()); lo_.append(l[k].min())
        hi_,lo_=np.array(hi_)+.0070,np.array(lo_)-.0060; mid=(hi_+lo_)/2; hw=(hi_-lo_)/2; mid=gaussian_filter(mid,.7,mode='nearest'); hw=gaussian_filter(hw,.6,mode='nearest')*np.array([.40,.78,.98,1,.97,.96,.98,1,1,.93,.76,.50,.24]); f=lambda x,l_,z:np.stack([heel[0]+d[0]*x*Ln+e[0]*l_,heel[1]+d[1]*x*Ln+e[1]*l_,z+0*x],-1); I_=lambda y,x:np.interp(x,st,y)
        o_=np.concatenate([np.stack([st,mid+hw],1),np.stack([st,mid-hw],1)[::-1]]); R0=f(o_[:,0],o_[:,1],np.zeros(len(o_))); cen=R0.mean(0); arch=.0075*np.exp(-((o_[:,0]-.40)/.10)**4); spring=.007*sstep(.80,1.05,o_[:,0]); nrw=nrm(R0[:,:2]-f(np.clip(o_[:,0],.12,.90),I_(mid,np.clip(o_[:,0],.12,.90)),0*o_[:,0])[:,:2]); grow=lambda k_,z:np.c_[R0[:,:2]+nrw*np.asarray(k_)[...,None] if np.ndim(k_) else R0[:,:2]+nrw*k_,z+spring]
        X=np.stack([grow(-.028,.0004+arch),grow(-.0010,.0002+arch),grow(.0022,.0040+arch*.6),grow(.0030,.0130),grow(.0042,.0165),grow(.0040,.0215),grow(-.0050,.0232)]); per=np.r_[0,np.cumsum(np.linalg.norm(np.roll(R0,-1,0)-R0,axis=1))]; uv=np.stack(np.broadcast_arrays(per[None],np.array([-.030,0,.0050,.0140,.0180,.0232,.0325])[:,None]),-1); V1,T1,U1=gridmesh(X,uv,True); T1,U1=out_(V1,T1,U1,V1[T1].mean(1)*[0,0,1]+cen*[1,1,0]+0*V1[T1].mean(1)); parts.append(('sole'+s,V1,T1,U1,None,50))
        fb=BVH(body,B.tri[(fw[B.tri]>.4).all(1)]); nc=11; ph=np.linspace(0,np.pi,nc); f1=lambda x,l_,z:f(np.array(float(x)),np.array(float(l_)),float(z))
        # toe and instep: arches over the foot
        xt=[.40,.47,.55,.64,.74,.84,.93,1.0]; top=[]
        for x in xt:
            row=[]; tall=np.interp(x,[.40,.55,.74,.90,1.0],[.082,.071,.053,.0445,.036])
            for p_ in ph:
                cs_,sn=math.cos(p_),math.sin(p_); c0=f1(min(x,.95),I_(mid,x),.018); dr=np.array([e[0]*cs_,e[1]*cs_,sn]); h_,F_=fb.ray(c0[None]+dr*.13,-dr[None],.13); r=(.13-h_[0] if F_[0]>=0 else .02)+.0055; hx=I_(hw,x); el=1/math.sqrt((cs_/hx)**2+(sn/(tall-.018))**2); r=max(min(r,1.12*el),el) if x>.60 else max(r,el*.96); row.append(f1(x,I_(mid,x),.018+spring.max()*sstep(.8,1.05,x))+dr*r)
            top.append(row)
        top=np.array(top); top[1:-1]=.5*top[1:-1]+.25*(top[:-2]+top[2:]); top[:,1:-1]=.6*top[:,1:-1]+.2*(top[:,:-2]+top[:,2:]); e1=np.array([f1(1.045-.02*abs(math.cos(p_)),I_(mid,1.03)+I_(hw,1.03)*.98*math.cos(p_),.0232+.0135*math.sin(p_)+.006) for p_ in ph]); e2=np.array([f1(1.068-.02*abs(math.cos(p_)),I_(mid,1.05)+I_(hw,1.05)*.92*math.cos(p_),.0225+.0035*math.sin(p_)+.006) for p_ in ph]); top=np.concatenate([top,e1[None],e2[None]]); xt_=np.array(xt+[1.055,1.09]); vv_=np.linspace(-.075,.075,nc); V2,T2,U2=gridmesh(top,np.stack(np.broadcast_arrays(xt_[:,None]*Ln,vv_[None]),-1))
        # quarters and heel
        def side(x,sd,z):
            c0=f1(np.clip(x,.03,.96),I_(mid,x),z); dr=np.array([e[0]*sd,e[1]*sd,0]); h_,F_=fb.ray(c0[None]+dr*.13,-dr[None],.13); r=.13-h_[0] if F_[0]>=0 else I_(hw,x); r=max(r,I_(hw,x)*np.interp(z,[.018,.05,.085],[.98,.72,.62]))+.0045*(z>.03); return f1(x,I_(mid,x),z)+dr*r*(1 if x>.03 else .93)
        rim=lambda x:np.interp(x,[-.05,.05,.16,.28,.40],[.086,.080,.070,.071,.082]); zs=lambda x:(.0195,.0195+(rim(x)-.0195)*.35,.0195+(rim(x)-.0195)*.70,rim(x)); xs=[.32,.22,.12,.035,-.020]; k0=[0,2,3,4]; col_=[top[0,::-1][k0]]; us=[.40]
        for x in xs: col_.append(np.array([side(x,-1,z_) for z_ in zs(x)])); us.append(x)
        hb=np.array([f1(xx,I_(mid,-.02),z_) for xx,z_ in ((-.058,.0195),(-.066,.040),(-.056,.064),(-.040,.086))]); col_.append(hb); us.append(-.05)
        for x in xs[::-1]: col_.append(np.array([side(x,1,z_) for z_ in zs(x)])); us.append(x)
        col_.append(top[0][k0]); C_=np.array(col_); axis=np.r_[(heel+d*.22*Ln),0]; inn=C_[:,3]+(axis-C_[:,3])*[1,1,0]*.09+[0,0,.0012]; inn2=C_[:,3]+(axis-C_[:,3])*[1,1,0]*.16-[0,0,.010]; C_=np.concatenate([C_,inn[:,None],inn2[:,None]],1); per_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C_[:,1],axis=0),axis=1))]; UU=np.zeros(C_.shape[:2]+(2,)); UU[...,0]=per_[:,None]; UU[...,1]=np.array([0,.022,.044,.064,.069,.080])
        V4,T4,U4=gridmesh(C_,UU); T2,U2=out_(V2,T2,U2,cen+[0,0,.012]); ci=V4[T4].mean(1)*[0,0,1]+np.r_[(heel+d*.25*Ln),0]; T4,U4=out_(V4,T4,U4,ci); lip=(np.abs(U4[...,1]-.0745)<.0056).all(1); g=np.cross(V4[T4[:,1]]-V4[T4[:,0]],V4[T4[:,2]]-V4[T4[:,0]]); bad=lip&((g*(V4[T4].mean(1)-ci)).sum(1)>0); T4[bad]=T4[bad][:,::-1]; U4[bad]=U4[bad][:,::-1]
        parts+=[('toe'+s,V2,T2,U2,None,75),('quarter'+s,V4,T4,U4,None,75)]; print('shoe',s,'length',round(Ln,3),'rim',C_[:,3,2].min().round(3),C_[:,3,2].max().round(3))
    for s in 'lr':                                                    # socks between shoe and trousers
        W_=B.W[:,[bi['calf_'+s],bi['foot_'+s]]].sum(1); lb=BVH(body,B.tri[(W_[B.tri]>.5).all(1)]); n=10; an=np.linspace(0,2*np.pi,n,endpoint=False); D=np.stack([np.sin(an),-np.cos(an),0*an],-1); rows=[]
        for z0 in (.058,.080,.104,.150): pc=body[(W_>.5)&(np.abs(body[:,2]-max(z0,.085))<.012)][:,:2].mean(0); O=np.c_[np.tile(pc,(n,1)),np.full(n,z0)]; h_,F_=lb.ray(O+D*.13,-D,.13); rr=np.where(F_>=0,.13-h_,.04); rr=np.minimum(rr,.062)+.0030; rows.append(O+D*rr[:,None])
        X=np.array(rows); V5,T5,U5=gridmesh(X,np.stack(np.broadcast_arrays(np.linspace(0,.25,n+1)[None],np.array([0,.022,.046,.092])[:,None]),-1),True); T5,U5=out_(V5,T5,U5,V5[T5].mean(1)*[0,0,1]+np.r_[X[...,:2].reshape(-1,2).mean(0),0]); parts.append(('sock'+s,V5,T5,U5,None,80))
    store('shoes',parts)
# ---------------------------------------------------------------- palette and brush: rigid on the hand bones, built round the grip of acts.py (hand in its rest orientation)
def grip(s,curl,thumb,fan):
    import acts; from posekit import Skel,mats; sk=Skel.stored(A+'/wip/rig.npz'); p=sk.pose(); acts.fingers(p,s,curl,0,thumb,fan); Mx=mats(sk,p); h=np.load(A+'/wip/skin_hi.npz'); k=h['W'][:,[bi[b] for b in bi if b.endswith('_'+s) and b.split('_')[0] in ('hand','index','middle','ring','pinky','thumb')]].sum(1)>.5; return sk,p,lbs(h['V'][k],h['W'][k],Mx),h['W'][k],acts.palm(sk,s)
def rigid(name,parts,bone):
    """pieces in the rest pose, hung on one bone -> wip/lo_<name>.npz"""
    V,T,TU,N,P,o=[],[],[],[],[],0
    for k,(nm,v,t,u,cr) in enumerate(parts):
        fn=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); key=np.unique(np.round(v,5),axis=0,return_inverse=True)[1].ravel(); vn=np.zeros((key.max()+1,3)); np.add.at(vn,key[t].ravel(),np.repeat(fn,3,0)); vn=nrm(vn); n=vn[key[t]]; fnn=nrm(fn)[:,None]; sharp=(n*fnn).sum(-1)<math.cos(math.radians(cr)); n=np.where(sharp[...,None],fnn,n); V.append(v); T.append(t+o); TU.append(u); N.append(n); P.append(np.full(len(t),k)); o+=len(v)
    V,T,TU,N,P=map(np.concatenate,(V,T,TU,N,P)); W=np.zeros((len(V),len(B.bones))); W[:,bi[bone]]=1; np.savez_compressed(A+f'/wip/lo_{name}.npz',Vs=V,Ns=N,V=V,N=N,T=T,TU=TU,TK=np.zeros(len(T),int),TP=P,W=W,pieces=np.array([q[0] for q in parts])); print(f'{name}: {len(T)} tris',{q[0]:len(q[2]) for q in parts})
BL=[(.096,.86,.0125),(.108,.50,.0115),(.118,.16,.0125),(.117,-.18,.0110),(.106,-.52,.0120),(.090,-.90,.0110),(.078,-1.36,.0105),(.048,.18,.0150),(.050,-.80,.0135)]              # colour heaps on the board: distance and angle from the middle (m, rad), radius. the order of the colours is in tex_cloth.py
def ellipse(P,rounds=400):
    """smallest ellipse round the points: middle, half axes, directions"""
    n=len(P); Q=np.c_[P,np.ones(n)].T; u=np.full(n,1/n)
    for _ in range(rounds): m=np.einsum('ij,jk,ki->i',Q.T,np.linalg.inv(Q@(u[:,None]*Q.T)),Q); i=int(m.argmax()); a=(m[i]-3)/(3*(m[i]-1)); u=(1-a)*u; u[i]+=a
    c=u@P; S=(P-c).T@(u[:,None]*(P-c)); w,R=np.linalg.eigh(S); r=np.sqrt(w*2); return c,r[1],r[0],R[:,1],R[:,0]
def thumb_cut(V,cc,X_,Y_,nn,hs,at):
    """outline of the thumb where it passes through the board, in the axes of the board (points)"""
    h=np.load(A+'/wip/skin_hi.npz'); k=h['W'][:,[bi[b] for b in bi if b.endswith('_l') and b.split('_')[0] in ('hand','index','middle','ring','pinky','thumb')]].sum(1)>.5; n_=np.full(len(k),-1); n_[k]=np.arange(k.sum()); t=n_[h['T']]; t=t[(t>=0).all(1)]; q=np.stack([(V-cc)@X_,(V-cc)@Y_,(V-cc)@nn],1); out=[]
    for z_ in hs:
        for a,b in ((0,1),(1,2),(2,0)): p0,p1=q[t[:,a]],q[t[:,b]]; c=(p0[:,2]-z_)*(p1[:,2]-z_)<0; w=((z_-p0[c,2])/(p1[c,2]-p0[c,2]))[:,None]; out.append((p0[c]+(p1[c]-p0[c])*w)[:,:2])
    P=np.concatenate(out); return P[np.linalg.norm(P-np.array(at),axis=1)<.034]
def palette():
    """kidney shaped board on the left hand, thumb through the hole"""
    import acts; from scipy.spatial import Delaunay; sk,p,V,W,(f,n,a)=grip('l',acts.PAL,acts.PALT,acts.PALF); th=W[:,[bi[f'thumb_0{k}_l'] for k in (1,2,3)]].sum(1)>.4; c0=p.pos('hand_l')+(p.pos('middle_01_l')-p.pos('hand_l'))*.6
    F_=V[~th]; pf,pn=(F_-c0)@f,(F_-c0)@n; k=(pf>-.075); hu=ConvexHull(np.c_[pf[k],pn[k]]); q=np.c_[pf[k],pn[k]][hu.vertices]; q2=np.roll(q,-1,0); up=[(abs((a_[0]+b_[0])/2),a_,b_) for a_,b_ in zip(q,q2) if (b_[0]-a_[0])<0 and min(a_[0],b_[0])<.012<max(a_[0],b_[0])]; a_,b_=up[0][1:]; tl=math.atan2(a_[1]-b_[1],a_[0]-b_[0]); nn=nrm(n*math.cos(tl)-f*math.sin(tl)); print('palette leans on the hand at',a_.round(3),b_.round(3)); sup=((F_[k]-c0)@nn).max()+.0008; J=np.array([p.pos('thumb_01_l'),p.pos('thumb_02_l'),p.pos('thumb_03_l'),p.at('thumb_03_l',sk.T0['thumb_03_l'])]); hh=(J-c0)@nn; print('palette: plane above palm',sup.round(4),'thumb joints',hh.round(4)); k=int(np.clip(np.searchsorted(hh,sup+.0025)-1,0,2)); q=(sup+.0025-hh[k])/(hh[k+1]-hh[k]); H=J[k]+(J[k+1]-J[k])*q; H=H-nn*((H-c0)@nn-sup)
    X_=nrm(f-(f@nn)*nn); Y_=np.cross(nn,X_); Y_=Y_*(1 if Y_@a>0 else -1); cc=H+X_*.086-Y_*.040; hx,hy=(H-cc)@X_,(H-cc)@Y_; m0=32; an=np.linspace(0,2*np.pi,m0,endpoint=False); r=1/np.sqrt((np.cos(an)/.144)**2+(np.sin(an)/.104)**2); A1=math.atan2(-.066,-.080); nd=lambda c_,w_:np.exp(-(np.angle(np.exp(1j*(an-c_)))/w_)**2); r=r*(1+.04*np.cos(3*an+.8))-.036*nd(A1,.24)+.010*nd(A1+.50,.24)+.010*nd(A1-.62,.24); O2=np.stack([np.cos(an)*r,np.sin(an)*r],1)
    m1=12; ha=np.linspace(0,2*np.pi,m1,endpoint=False); td=J[k+1]-J[k]; ux=nrm(np.array([td@X_,td@Y_])+1e-9); uy=np.array([-ux[1],ux[0]]); tk=.0052; sec=thumb_cut(V,cc,X_,Y_,nn,(0.,tk/2,tk),(hx,hy)); hc,ra,rb,ux,uy=ellipse(sec); ra,rb=ra+.0012,rb+.0012; print('thumb hole mm: moved',((hc-[hx,hy])*1000).round(1),'half axes',round(ra*1000,1),round(rb*1000,1)); hole=hc+np.cos(ha)[:,None]*ra*ux+np.sin(ha)[:,None]*rb*uy; pt=np.concatenate([O2*(1-.0016/np.linalg.norm(O2,axis=1,keepdims=True)),hole+nrm(hole-hole.mean(0))*.0012]); D=Delaunay(np.concatenate([O2,hole])).simplices; from kit import sstep
    def inside(q_,poly): x,y=q_.T; x0,y0=poly.T; x1,y1=np.roll(poly,-1,0).T; c=((y0>y[:,None])!=(y1>y[:,None]))&(x[:,None]<(x1-x0)*(y[:,None]-y0)/np.where(y1==y0,1e-12,y1-y0)+x0); return c.sum(1)%2==1
    ce=np.concatenate([O2,hole])[D].mean(1); D=D[inside(ce,O2)&~inside(ce,hole)]; P3=lambda q_,h_:cc+q_[:,:1]*X_+q_[:,1:]*Y_+nn*h_; top=P3(pt,tk); bot=P3(pt,0.); vt=np.concatenate([top,bot]); nt=len(pt); uvp=np.concatenate([pt,pt+[0,-.30]]); T0,U0=[],[]
    for t in D: T0+= [t,t[::-1]+nt]; U0+=[uvp[t],uvp[t[::-1]+nt]]
    T0,U0=np.array(T0),np.array(U0); g=np.cross(vt[T0[:,1]]-vt[T0[:,0]],vt[T0[:,2]]-vt[T0[:,0]])@nn; want=np.where((T0<nt).all(1),1,-1); bad=g*want<0; T0[bad]=T0[bad][:,::-1]; U0[bad]=U0[bad][:,::-1]; parts=[('board',vt,T0,U0,40)]
    for nm,ring_,inn,sg in (('rim',O2,pt[:m0],1),('hole',hole,pt[m0:],-1)): X=np.stack([P3(inn,tk),P3(ring_,tk-.0016),P3(inn,0.)]); L=np.r_[0,np.cumsum(np.linalg.norm(np.roll(ring_,-1,0)-ring_,axis=1))]; V2,T2,U2=gridmesh(X,np.stack(np.broadcast_arrays(L[None],np.array([0,.0022,.0060])[:,None]),-1),True); c_=P3(ring_.mean(0)[None],tk/2)[0]; g=np.cross(V2[T2[:,1]]-V2[T2[:,0]],V2[T2[:,2]]-V2[T2[:,0]]); q_=V2[T2].mean(1)-c_; q_-=(q_@nn)[:,None]*nn; T2,U2=(T2[:,::-1],U2[:,::-1]) if (g*q_).sum()*sg<0 else (T2,U2); parts.append((nm,V2,T2,U2,50))
    rng=np.random.default_rng(3)
    for b_,(d_,an_,rr) in enumerate(BL):
        c2=np.array([math.cos(an_),math.sin(an_)])*d_; e=np.linspace(0,2*np.pi,7,endpoint=False)+rng.uniform(0,1); lob=1+.16*np.cos(2*e+rng.uniform(0,6))+.09*np.cos(3*e+rng.uniform(0,6)); R1=c2+np.stack([np.cos(e),np.sin(e)],1)*(rr*lob)[:,None]; R2=c2+[rng.uniform(-.002,.002),rng.uniform(-.002,.002)]+np.stack([np.cos(e),np.sin(e)],1)*(rr*.60*lob)[:,None]; hb=rr*rng.uniform(.30,.46); X=np.concatenate([P3(R1,tk-.0002),P3(R2,tk+hb*.8),P3((c2+rng.uniform(-.002,.002,2))[None],tk+hb*1.15)]); T3=[(i_,(i_+1)%7,7+(i_+1)%7) for i_ in range(7)]+[(i_,7+(i_+1)%7,7+i_) for i_ in range(7)]+[(7+i_,7+(i_+1)%7,14) for i_ in range(7)]; T3=np.array(T3); u_=np.concatenate([np.stack([np.cos(e),np.sin(e)],1)*.5,np.stack([np.cos(e),np.sin(e)],1)*.30,[[0,0]]])*.020+[.022*b_,.10]; g=np.cross(X[T3[:,1]]-X[T3[:,0]],X[T3[:,2]]-X[T3[:,0]])@nn; T3[g<0]=T3[g<0][:,::-1]; parts.append((f'heap{b_}',X,T3,u_[T3],80))
    rigid('palette',parts,'hand_l'); json.dump(dict(nn=nn.tolist(),X=X_.tolist(),Y=Y_.tolist(),cc=cc.tolist(),hole=[float(hx),float(hy)]),open(A+'/wip/palette.json','w'))
AB,BB=(.098,.034,.034),(.030,.030,-.020)          # two points of the brush axis in the hand frame (fingers, out of the palm, towards the index finger), metres from the wrist
def brush():
    """long handled flat brush, held like a baton near its end: across the palm, thumb and index finger lead it"""
    import acts; sk,p,V,W,(f,n,a)=grip('r',acts.PEN,acts.PENT,acts.PENF); D_=lambda b:p.D(b); q=lambda g,k,t:p.at(f'{g}_0{k}_r',sk.P0[f'{g}_0{k}_r']*(1-t)+sk.T0[f'{g}_0{k}_r']*t); w=p.pos('hand_r'); L_=lambda x:[round(float((x-w)@k)*1000) for k in (f,n,a)]
    surf=lambda g,k:V[(W[:,bi[f'{g}_0{k}_r']]>.55)]; th=surf('thumb',3); ax=nrm(q('thumb',3,1)-q('thumb',3,0)); ix=q('index',2,.55); print('mm in the hand frame (fingers, out of the palm, towards the index finger): thumb tip',L_(q('thumb',3,1)),'thumb pad',L_(th.mean(0)),'index middle',L_(ix),'middle',L_(q('middle',2,.4)),'ring',L_(q('ring',2,.3)),'pinky',L_(q('pinky',2,.2)))
    b_=BVH(V,np.load(A+'/wip/skin_hi.npz')['T'][:0]) if 0 else None
    A0=w+f*AB[0]+n*AB[1]+a*AB[2]; B0=w+f*BB[0]+n*BB[1]+a*BB[2]; d=nrm(A0-B0); print('brush: direction in the hand f,n,a',[round(float(d@q_),2) for q_ in (f,n,a)]); from scipy.spatial import cKDTree; t_=np.linspace(-.17,.05,23); dd,_=cKDTree(V).query(A0+d*t_[:,None]); print('nearest skin point to the axis, mm',dict(zip((t_*1000).round().astype(int).tolist(),(dd*1000).round(1).tolist())))
    s_=[-.190,-.186,-.160,-.080,.000,.040,.052,.056,.058,.088,.0885,.093,.106,.118,.1235]; rw=[.0006,.0021,.0030,.0036,.0046,.0044,.0036,.0040,.0043,.0052,.0050,.0066,.0072,.0054,.0008]; rt=[.0006,.0021,.0030,.0036,.0046,.0044,.0036,.0040,.0043,.0026,.0025,.0034,.0030,.0017,.0005]; e=np.linspace(0,2*np.pi,8,endpoint=False); s1=nrm(np.cross(d,n)); s2=np.cross(d,s1); O=A0; X=np.array([O+d*x+np.cos(e)[:,None]*s1*w+np.sin(e)[:,None]*s2*t_ for x,w,t_ in zip(s_,rw,rt)]); X[12:14]+=s2*.0010; U=np.stack(np.broadcast_arrays(np.linspace(0,.028,9)[None],np.array(s_)[:,None]+.19),-1); parts=[]
    for nm,i0,i1,cr in (('handle',0,8,60),('ferrule',7,11,60),('hair',10,15,80)): V2,T2,U2=gridmesh(X[i0:i1],U[i0:i1],True); g=np.cross(V2[T2[:,1]]-V2[T2[:,0]],V2[T2[:,2]]-V2[T2[:,0]]); q=V2[T2].mean(1)-O; q-=(q@d)[:,None]*d; T2,U2=(T2[:,::-1],U2[:,::-1]) if (g*q).sum()<0 else (T2,U2); parts.append((nm,V2,T2,U2,cr))
    rigid('brush',parts,'hand_r'); json.dump(dict(tip=(O+d*.12).tolist(),d=d.tolist(),A=A0.tolist()),open(A+'/wip/brush.json','w'))
if __name__=='__main__':
    for n in sys.argv[1:]: globals()[n]()
