# props.py [name ...] : sash with hanging end (pushes the waistcoat out a little), coil of rope over the left shoulder, rope-soled sandals -> wip/lo_<name>.npz (same arrays as garments.py)
from garments import *
from scipy.interpolate import splprep,splev,CubicSpline
from scipy.spatial import ConvexHull
def lo(n): return dict(np.load(A+f'/wip/lo_{n}.npz'))
def gridmesh(X,uv,closed=False,flip=False):
    """X (rows,cols,3), uv (rows,cols+closed,2) -> V,T,TU ; quads split on the shorter diagonal"""
    n,m=X.shape[:2]; i=np.arange(n*m).reshape(n,m); j=np.arange(m if closed else m-1); q=(j+1)%m; Q=np.stack([i[:-1][:,j],i[:-1][:,q],i[1:][:,q],i[1:][:,j]],-1).reshape(-1,4); U=np.stack([uv[:-1][:,j],uv[:-1][:,j+1],uv[1:][:,j+1],uv[1:][:,j]],2).reshape(-1,4,2); V=X.reshape(-1,3); c=np.linalg.norm(V[Q[:,0]]-V[Q[:,2]],axis=1)<=np.linalg.norm(V[Q[:,1]]-V[Q[:,3]],axis=1); ix=np.where(c[:,None],[[0,1,2]],[[0,1,3]]),np.where(c[:,None],[[0,2,3]],[[1,2,3]]); R=np.arange(len(Q))[:,None]; T=np.concatenate([Q[R,ix[0]],Q[R,ix[1]]]); TU=np.concatenate([U[R,ix[0]],U[R,ix[1]]])
    if flip: T,TU=T[:,::-1],TU[:,::-1]
    ok=(np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1)>1e-10); return V,T[ok],TU[ok]
def store(name,parts,Wf=None):
    """parts: list of (piece name, V, T, TU, W or None, crease angle)"""
    V,T,TU,N,W,P,o=[],[],[],[],[],[],0
    for k,(nm,v,t,u,w,cr) in enumerate(parts):
        fn=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); key=np.unique(np.round(v,5),axis=0,return_inverse=True)[1].ravel(); vn=np.zeros((key.max()+1,3)); np.add.at(vn,key[t].ravel(),np.repeat(fn,3,0)); vn=nrm(vn); n=vn[key[t]]; fnn=nrm(fn)[:,None]; sharp=(n*fnn).sum(-1)<math.cos(math.radians(cr)); n=np.where(sharp[...,None],fnn,n); w=bb.attr(BW,v)[0] if w is None else w; V.append(v); T.append(t+o); TU.append(u); N.append(n); W.append(w); P.append(np.full(len(t),k)); o+=len(v)
    V,T,TU,N,W,P=map(np.concatenate,(V,T,TU,N,W,P)); h=bi['head']; W=limit4(W); R=unlbs(V,W,M); Nr=unlbs_n(N.reshape(-1,3),W[T].reshape(-1,W.shape[1]),M).reshape(N.shape); np.savez_compressed(A+f'/wip/lo_{name}.npz',Vs=V,Ns=N,V=R,N=Nr,T=T,TU=TU,TK=np.zeros(len(T),int),TP=P,W=W,pieces=np.array([p[0] for p in parts])); print(f'{name}: {len(T)} tris',{p[0]:len(p[2]) for p in parts})
AX=np.array([0,-.03]); ZC=lambda a:.962+.010*np.cos(a)
def radius(b,an,z): D=np.stack([np.sin(an),-np.cos(an),0*an],-1); O=np.stack([AX[0]+0*an,AX[1]+0*an,np.broadcast_to(z,an.shape)],-1); d,F=b.ray(O+D*.6,-D,.6); return np.where(F>=0,.6-d,0),D
def sash():
    s,t=lo('shirt'),lo('trousers'); k=s['TP']<4; b=BVH(np.concatenate([s['Vs'],t['Vs'],body]),np.concatenate([s['T'][k],t['T']+len(s['Vs']),B.tri[(wsum(B,ARMB)[B.tri]<.3).all(1)]+len(s['Vs'])+len(t['Vs'])])); n=34; an=(np.pi+np.linspace(0,2*np.pi,n,endpoint=False))%(2*np.pi); fa=np.linspace(0,2*np.pi,180,endpoint=False)
    rows=[(.047,-.006),(.052,.0035),(.037,.0085),(.019,.0060),(.000,.0095),(-.020,.0065),(-.037,.0090),(-.050,.0035),(-.046,-.008)]; X=[]; hull={}
    for z,of in rows:
        zz=ZC(fa)+z; r,D=radius(b,fa,zz); P=AX+D[:,:2]*r[:,None]; H=P[ConvexHull(P).vertices]; h_=[]           # taut band: convex outline
        for q in D[:,:2]:
            e=np.roll(H,-1,0)-H; nn=np.stack([e[:,1],-e[:,0]],1); d0=((H-AX)*nn).sum(1); d1=(q*nn).sum(1); c=d0/np.where(np.abs(d1)<1e-9,1e-9,d1); h_.append(c[(d1*np.sign(d0)>1e-9)].min())
        R_=np.array(h_); R_=.75*R_+.25*(np.roll(R_,2)+np.roll(R_,-2))/2; w=.0014*np.sin(5*fa+z*160)+.0010*np.sin(9*fa+1+z*90); R_=R_+of+w*(of>0); hull[z]=R_; r2=np.interp(an,np.r_[fa,2*np.pi],np.r_[R_,R_[0]]); X.append(np.c_[AX+np.stack([np.sin(an),-np.cos(an)],1)*r2[:,None],ZC(an)+z])
    X=np.array(X); per=np.r_[0,np.cumsum(np.linalg.norm(np.roll(X[4],-1,0)-X[4],axis=1))]; v=np.r_[0,np.cumsum(np.abs(np.diff([r[0] for r in rows]))+.004)]; uv=np.stack(np.broadcast_arrays(per[None],-v[:,None]),-1); V_,T_,U_=gridmesh(X,uv,True); c=np.cross(V_[T_[:,1]]-V_[T_[:,0]],V_[T_[:,2]]-V_[T_[:,0]]); q=V_[T_].mean(1); 
    if (c[:,:2]*(q[:,:2]-AX)).sum()<0: T_,U_=T_[:,::-1],U_[:,::-1]
    # hanging end on his left: two tails over the trousers
    tb=BVH(t['Vs'],t['T']); parts=[('band',V_,T_,U_,None,70)]
    for j,(a0,wd,ln,lean,off) in enumerate(((math.radians(40),.078,.265,.10,.0115),(math.radians(47),.070,.205,-.05,.0060))):
        m=8; tt=np.linspace(0,1,m); sec=[]; 
        for q in tt:
            z=.925-ln*q; a=a0+lean*q; w_=wd*(.62+.38*min(1,q*2.2))/2/.18; aa=a+np.array([-w_,-w_*.34,w_*.36,w_]); r,D=radius(tb,aa,z+0*aa); r=np.maximum(r,r.max()-.010); r0=np.interp(aa,np.r_[fa,2*np.pi],np.r_[hull[-.050],hull[-.050][0]]); r=np.maximum(r,r0*(1-q)**2-.004*q)+off+.004*np.array([0,1,-.4,.3])*np.sin(3.2*q+j)+np.array([-.004,.002,.002,-.004]); sec.append(np.c_[AX+D[:,:2]*r[:,None],z+0*aa+.004*np.array([1,0,0,-1])*q])
        X2=np.array(sec); u2=np.stack(np.broadcast_arrays(np.linspace(0,wd,4)[None],-ln*tt[:,None]),-1); V2,T2,U2=gridmesh(X2,u2); c=np.cross(V2[T2[:,1]]-V2[T2[:,0]],V2[T2[:,2]]-V2[T2[:,0]]); q=V2[T2].mean(1); fl=(c[:,:2]*(q[:,:2]-AX)).sum()<0
        if fl: T2,U2=T2[:,::-1],U2[:,::-1]
        # fringe: small pointed tassels
        e=X2[-1]; o=len(V2); fv,ft,fu=[],[],[]; k_=9; pts=np.stack([np.interp(np.linspace(0,1,k_+1),np.linspace(0,1,4),e[:,i]) for i in range(3)],1); rng=np.random.default_rng(j)
        for i in range(k_): L_=rng.uniform(.030,.042); tip=(pts[i]+pts[i+1])/2+[rng.normal(0,.004),rng.normal(0,.002),-L_]; fv+=[pts[i],pts[i+1],tip]; b_=o+3*i; ft.append((b_,b_+1,b_+2)); x0,x1=wd*i/k_,wd*(i+1)/k_; fu.append([(x0,-ln),(x1,-ln),((x0+x1)/2,-ln-.04)])
        ft,fu=np.array(ft),np.array(fu); vv=np.concatenate([V2,np.array(fv)]); c=np.cross(vv[ft[:,1]]-vv[ft[:,0]],vv[ft[:,2]]-vv[ft[:,0]]); q=vv[ft].mean(1); bad=(c[:,:2]*(q[:,:2]-AX)).sum(1)<0; ft[bad]=ft[bad][:,::-1]; fu[bad]=fu[bad][:,::-1]; parts.append((f'end{j}',vv,np.concatenate([T2,ft]),np.concatenate([U2,fu]),None,80))
    store('sash',parts)
    # the waistcoat lies on the band
    d=lo('vest'); V=d['Vs'].copy(); a=np.arctan2(V[:,0],-(V[:,1]-AX[1]))%(2*np.pi); r=np.linalg.norm(V[:,:2]-AX,axis=1); lev=sorted(hull); G=np.array([np.interp(a,np.r_[fa,2*np.pi],np.r_[hull[z],hull[z][0]]) for z in lev]); zr=V[:,2]-ZC(a); Rm=G.max(0); inner=np.zeros(len(V),bool); inner[np.unique(d['T'][d['TK']==2])]=True; outer=np.zeros(len(V),bool); outer[np.unique(d['T'][d['TK']==0])]=True; need=Rm+np.where(outer,.0078,.0036)-r; w=1-sstep(.045,.125,zr); dr=np.maximum(need,0)*w; V[:,:2]+=(V[:,:2]-AX)/r[:,None]*dr[:,None]; print('waistcoat pushed out by up to',dr.max().round(4)); d['Vs']=V; d['V']=unlbs(V,d['W'],M)
    T=d['T']; fn=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); o=d['TK']==0; key=np.unique(np.round(V,5),axis=0,return_inverse=True)[1].ravel(); vn=np.zeros((key.max()+1,3)); np.add.at(vn,key[T[o]].ravel(),np.repeat(fn[o],3,0)); vn=nrm(vn); N=d['Ns'].copy(); N[o]=vn[key[T[o]]]; d['Ns']=N; d['N']=unlbs_n(N.reshape(-1,3),d['W'][T].reshape(-1,N.shape[-1] if 0 else d['W'].shape[1]),M).reshape(N.shape); np.savez_compressed(A+'/wip/lo_vest.npz',**d)
def rope(n=27,name='rope'):
    """n rings per strand; the phone version (rope_m) has fewer"""
    d=[lo(n) for n in ('shirt','vest','trousers','sash')]; V=np.concatenate([q['Vs'] for q in d]+[body]); o=np.r_[0,np.cumsum([len(q['Vs']) for q in d])]; aw=wsum(B,('upperarm','lowerarm','hand','index','middle','ring','pinky','thumb')); T=np.concatenate([q['T'][(q['TK']!=2)&(True if i else q['TP']<4)]+o[i] for i,q in enumerate(d)]+[B.tri[(aw[B.tri]<.25).all(1)]+o[-1]]); b=BVH(V,T); parts=[]; RR=.0072
    base_=np.array([(.146,-.010,1.440),(.152,-.105,1.385),(.150,-.180,1.260),(.143,-.205,1.128),(.158,-.195,1.020),(.205,-.110,.945),(.212,-.010,.930),(.196,.085,.985),(.160,.120,1.120),(.146,.112,1.300),(.142,.060,1.405)]); up=np.array([1,.55,.1,0,0,0,0,0,.1,.4,.9])
    for j,(dx,dz,lay) in enumerate(((-.016,.000,0),(.000,-.030,0),(.016,.014,0),(-.004,-.055,1))):
        C=base_.copy(); low_=np.clip((1.15-C[:,2])/.2,0,1); C[:,0]+=dx*(1-.4*low_)*(1-.38*np.exp(-((C[:,2]-1.128)/.05)**2)); C[:,2]+=dz*low_+.0; C[:,1]+=.006*math.sin(j*2.1)*low_; Cc=np.r_[C,C[:1]]; s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(Cc,axis=0),axis=1))]; cs=CubicSpline(s,Cc,bc_type='periodic'); tt=np.linspace(0,s[-1],240,endpoint=False); X=cs(tt); mind=RR*(1.15 if lay==0 else 2.75)
        for it in range(60):
            sd,L_,F_,_=b.signed(X,.2); nn=b.fn[np.maximum(F_,0)]; push=np.maximum(mind-sd,0); X+=nn*np.minimum(push,.01)[:,None]; X=X+.35*((np.roll(X,1,0)+np.roll(X,-1,0))/2-X); 
        sd=b.signed(X,.2)[0]; X=X+b.fn[np.maximum(b.signed(X,.2)[2],0)]*np.maximum(mind-sd,0)[:,None]
        seg=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.r_[X,X[:1]],axis=0),axis=1))]; L=seg[-1]; tan=np.roll(X,-1,0)-np.roll(X,1,0); curv=np.linalg.norm(np.roll(X,-3,0)+np.roll(X,3,0)-2*X,axis=1); dens=.5/240+.5*curv/curv.sum(); cd=np.r_[0,np.cumsum(dens)]; ii=np.interp(np.linspace(0,cd[-1],n,endpoint=False),cd,np.arange(241)); f=lambda a:np.stack([np.interp(ii,np.arange(241),np.r_[a[:,k],a[0,k]]) for k in range(a.shape[1])],1); Pc=f(X); tn=nrm(f(tan)); sv=np.interp(ii,np.arange(241),seg); k_=5
        ref=nrm(np.cross(tn,np.array([0,0,1.])+1e-3)); n1=ref.copy()
        for i in range(1,n): v_=n1[i-1]-tn[i]*(n1[i-1]@tn[i]); n1[i]=v_/np.linalg.norm(v_)
        v_=n1[-1]-tn[0]*(n1[-1]@tn[0]); v_/=np.linalg.norm(v_); tw=math.atan2(np.cross(n1[0],v_)@tn[0],v_@n1[0]); n2=np.cross(tn,n1); th=np.linspace(0,2*np.pi,k_,endpoint=False)[None]-np.linspace(0,tw,n,endpoint=False)[:,None]; ring=Pc[:,None]+RR*(np.cos(th)[...,None]*n1[:,None]+np.sin(th)[...,None]*n2[:,None]); ring=np.concatenate([ring,ring[:1]]); 
        REP=.30; nr=max(1,round(L/REP)); sp=np.r_[sv,L]/L*nr; VV,TT,UU=[],[],[]; 
        for i in range(n):
            a0=math.floor(sp[i]+1e-6); v0,v1=sp[i]-a0,sp[i+1]-a0
            if v1>1.235: sh=min(v0,v1-1.235); v0,v1=v0-sh,v1-sh             # one ring may reach past the strip: strip is painted 1.25 periods long; long rings slip back a little
            uv=np.stack(np.broadcast_arrays(np.linspace(0,2*np.pi*RR,k_+1)[None],np.array([v0,v1])[:,None]*REP),-1); v2,t2,u2=gridmesh(ring[i:i+2],uv,True); TT.append(t2+len(VV)*2*k_); VV.append(v2); UU.append(u2)
        VV,TT,UU=np.concatenate(VV),np.concatenate(TT),np.concatenate(UU); key,inv=np.unique(np.round(VV,6),axis=0,return_inverse=True); VV,TT=key,inv.ravel()[TT]; c=np.cross(VV[TT[:,1]]-VV[TT[:,0]],VV[TT[:,2]]-VV[TT[:,0]]); q=VV[TT].mean(1); nr_=q-Pc[np.argmin(((q[:,None]-Pc[None])**2).sum(-1),1)]
        if (c*nr_).sum()<0: TT,UU=TT[:,::-1],UU[:,::-1]
        W=np.zeros((len(VV),len(B.bones))); z=VV[:,2]; top=sstep(1.36,1.43,z)*.45; lowr=1-sstep(.96,1.10,z); W[:,bi['clavicle_l']]=top; W[:,bi['spine_02']]=lowr*.55; W[:,bi['spine_01']]=lowr*.25; W[:,bi['spine_03']]=1-W.sum(1); parts.append((f'rope{j}',VV,TT,UU,W,85))
        if j==0: i0=np.argmin(np.abs(X[:,2]-1.128)+(X[:,1]>-.1)*9); print('front strand at z 1.128',X[i0].round(3))
    store(name,parts)
def sandals():
    parts=[]
    for s in 'lr':
        sg=1 if s=='l' else -1; fw=B.W[:,[bi['foot_'+s],bi['ball_'+s]]].sum(1); v=body[(fw>.5)&(body[:,2]<.045)&B.isbody]; heel=np.array([v[v[:,1].argmax()][0],v[:,1].max()]); toe=v[v[:,1]<v[:,1].min()+.02][:,:2].mean(0); toe=np.array([toe[0],v[:,1].min()]); d=nrm(toe-heel); e=np.array([-d[1],d[0]])*sg; Ln=np.linalg.norm(toe-heel); q=v[:,:2]-heel; a=(q@d)/Ln; l=q@e          # e = towards the outside of the foot
        st=np.array([-.045,-.012,.06,.17,.30,.43,.55,.67,.79,.90,.985,1.045]); hi_,lo_=[],[]
        for x in st:
            k=np.abs(a-np.clip(x,.02,.97))<.055; hi_.append(l[k].max()); lo_.append(l[k].min())
        hi_,lo_=np.array(hi_)+.0045,np.array(lo_)-.0045; mid=(hi_+lo_)/2; hw=(hi_-lo_)/2; rnd=np.array([.42,.80,1,1,1,1,1,1,1,.93,.72,.34]); hw=hw*rnd; f=lambda x,l_,z:np.stack([heel[0]+d[0]*x*Ln+e[0]*l_,heel[1]+d[1]*x*Ln+e[1]*l_,z+0*x],-1)
        # rope sole: closed ring wall and a flat bottom rim
        out=np.concatenate([np.stack([st,mid+hw],1),np.stack([st,mid-hw],1)[::-1]]); R0=f(out[:,0],out[:,1],np.full(len(out),.0)); cen=R0.mean(0); grow=lambda k_,z:np.c_[R0[:,:2]+nrm(R0[:,:2]-cen[:2])*k_,np.full(len(R0),z)]; X=np.stack([grow(-.030,.0002),grow(.000,.0),grow(.0035,.009),grow(.0025,.019),grow(-.006,.0225)]); per=np.r_[0,np.cumsum(np.linalg.norm(np.roll(R0,-1,0)-R0,axis=1))]; uv=np.stack(np.broadcast_arrays(per[None],np.array([-.030,0,.0098,.020,.029])[:,None]),-1); V1,T1,U1=gridmesh(X,uv,True); c=np.cross(V1[T1[:,1]]-V1[T1[:,0]],V1[T1[:,2]]-V1[T1[:,0]]); q_=V1[T1].mean(1)-cen; 
        if (c*q_)[:,:2].sum()<0: T1,U1=T1[:,::-1],U1[:,::-1]
        parts.append(('sole'+s,V1,T1,U1,None,60))
        # canvas upper: closed arch over the toes, side walls and heel in one strip, open for the ankle; u along the foot, v over it
        fb=BVH(body,B.tri[(fw[B.tri]>.4).all(1)]); nc=9; ph=np.linspace(0,np.pi,nc); f1=lambda x,l_,z:f(np.array(float(x)),np.array(float(l_)),float(z)); I_=lambda y,x:np.interp(x,st,y)
        def side(x,sd,z):
            c0=f1(np.clip(x,.03,.96),I_(mid,x),z); dr=np.array([e[0]*sd,e[1]*sd,0]); h_,F_=fb.ray(c0[None]+dr*.13,-dr[None],.13); r=.13-h_[0] if F_[0]>=0 else I_(hw,x); r=max(r,I_(hw,x)*.55)+.0035; return f1(x,I_(mid,x),z)+dr*r*(1 if x>.03 else .93)
        xt=[.47,.56,.66,.77,.87,.95,1.0]; top=[]
        for x in xt:
            row=[]
            for p_ in ph:
                cs_,sn=math.cos(p_),math.sin(p_); c0=f1(min(x,.95),I_(mid,x),.018); dr=np.array([e[0]*cs_,e[1]*cs_,sn]); h_,F_=fb.ray(c0[None]+dr*.13,-dr[None],.13); r=(.13-h_[0] if F_[0]>=0 else .02)+.0035; w_=I_(hw,x)*abs(cs_)+.034*sn; r=np.clip(r,.75*w_,1.6*w_ if x>.8 else 9); row.append(f1(x,I_(mid,x),.018)+dr*r*(1 if x<.97 else .80))
            top.append(row)
        top=np.array(top); top[1:-1]=.5*top[1:-1]+.25*(top[:-2]+top[2:]); end=np.array([f1(1.035-.035*abs(math.cos(p_)),I_(mid,1.0)+I_(hw,1.0)*.95*math.cos(p_),.0205) for p_ in ph]); top=np.concatenate([top,end[None]]); xt_=np.array(xt+[1.035]); V2,T2,U2=gridmesh(top,np.stack(np.broadcast_arrays(xt_[:,None]*Ln,np.linspace(0,.15,nc)[None]),-1))
        xs=[.36,.25,.14,.045,-.018]; rim=lambda x:np.interp(x,[-.05,.06,.17,.30,.47],[.068,.064,.052,.049,.060]); zs=lambda x:(.018,.018+(rim(x)-.018)*.5,rim(x)); col_=[top[0,8:5:-1]]; us=[.47]; vs=[-1]
        for x in xs: col_.append(np.array([side(x,-1,z_) for z_ in zs(x)])); us.append(x); vs.append(-1)
        hb=np.array([f1(-.050,I_(mid,-.02),z_) for z_ in (.018,.044,.070)]); hb[2]+=np.r_[d*Ln*.008,0]; col_.append(hb); us.append(-.05); vs.append(0)
        for x in xs[::-1]: col_.append(np.array([side(x,1,z_) for z_ in zs(x)])); us.append(x); vs.append(1)
        col_.append(top[0,:3]); us.append(.47); vs.append(1); C_=np.array(col_); inn=C_[:,2]+(np.r_[(heel+d*.25*Ln),0]-C_[:,2])*[1,1,0]*.10-[0,0,.002]; C_=np.concatenate([C_,inn[:,None]],1); vv=np.array([0,.019,.0375,.041]); UU=np.zeros(C_.shape[:2]+(2,)); per_=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C_[:,1],axis=0),axis=1))]; UU[...,0]=(per_/per_[-1]*Ln*1.02)[:,None]; UU[...,1]=vv
        V4,T4,U4=gridmesh(C_,UU); out_=lambda V_,T_,U_,c_:(lambda cr,q_:(T_[:,::-1],U_[:,::-1]) if (cr*(q_-c_)).sum()<0 else (T_,U_))(np.cross(V_[T_[:,1]]-V_[T_[:,0]],V_[T_[:,2]]-V_[T_[:,0]]),V_[T_].mean(1)); T2,U2=out_(V2,T2,U2,cen+[0,0,.005]); T4,U4=out_(V4,T4,U4,cen+[0,0,.03]); parts.append(('upper'+s,np.concatenate([V2,V4]),np.concatenate([T2,T4+len(V2)]),np.concatenate([U2,U4]),None,75))
        # ribbon round the ankle: two flat bands crossing in front
        W_=B.W[:,[bi['calf_'+s],bi['foot_'+s]]].sum(1); lb=BVH(body,B.tri[(W_[B.tri]>.5).all(1)]); pc=body[(W_>.5)&(np.abs(body[:,2]-.115)<.012)][:,:2].mean(0)
        for r_,(z0,tilt) in enumerate(((.100,.022),(.112,-.020))):
            n=12; an=np.linspace(0,2*np.pi,n,endpoint=False); D=np.stack([np.sin(an),-np.cos(an),0*an],-1); zz=z0+tilt*np.sin(an)*sg-.010*np.cos(an); O=np.c_[np.tile(pc,(n,1)),zz]; h_,F_=lb.ray(O+D*.12,-D,.12); rr=np.where(F_>=0,.12-h_,.045)+.0022+.0012*r_; XX=np.stack([np.c_[O[:,:2]+D[:,:2]*(rr-.003)[:,None],zz-.0085],np.c_[O[:,:2]+D[:,:2]*rr[:,None],zz-.0065],np.c_[O[:,:2]+D[:,:2]*rr[:,None],zz+.0065],np.c_[O[:,:2]+D[:,:2]*(rr-.003)[:,None],zz+.0085]]); uv=np.stack(np.broadcast_arrays(np.linspace(0,.26,n+1)[None],np.array([0,.003,.016,.019])[:,None]),-1); V3,T3,U3=gridmesh(XX,uv,True); c=np.cross(V3[T3[:,1]]-V3[T3[:,0]],V3[T3[:,2]]-V3[T3[:,0]]); q_=V3[T3].mean(1)[:,:2]-pc
            if (c[:,:2]*q_).sum()<0: T3,U3=T3[:,::-1],U3[:,::-1]
            parts.append((f'tie{r_}{s}',V3,T3,U3,None,80))
    store('sandals',parts)
def rope_m(): rope(16,'rope_m')
if __name__=='__main__':
    for n in sys.argv[1:] or ('sash','rope','rope_m','sandals'): globals()[n]()
