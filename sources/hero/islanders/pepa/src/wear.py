# wear.py [name ...] : Pepa's clothes, built as fine surfaces over her (smoothed) body in the rest pose: blouse with gathered neckline and rolled sleeves, laced bodice, pinned apron, gathered skirt, shoes -> wip/lo_<name>.npz
# every piece is a grid in cloth metres (u,v) with folds as real relief; atlas.py thins them out, tex_cloth.py bakes the folds into the normal picture. kinds: 0 cloth, 1 edge, 2 inner side
from garm import *
from scipy.ndimage import gaussian_filter1d as gf1
B=load(); bi=B.bi; ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1)); SB=smooth_body(B,B.co.copy(),24); hdw=B.W[:,bi['head']]; TB=B.tri[(hdw[B.tri]<.6).all(1)]; bs=BVH(SB,TB); bb=BVH(B.co,B.tri); DEG=np.pi/180
def _bw():
    """smoothed body weights: all layers of cloth move with the same soft field; hands never pull cloth"""
    E=np.concatenate([B.tri[:,[0,1]],B.tri[:,[1,2]],B.tri[:,[2,0]]]); E=np.unique(np.sort(E,1),axis=0); n=len(B.co); A_=sparse.csr_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)); d=np.asarray(A_.sum(1)).ravel(); d[d==0]=1; A_=sparse.diags(1/d)@A_; W=B.W.copy()
    for s in 'lr':
        k=[i for b,i in bi.items() if b.endswith('_'+s) and b.split('_')[0] in FOREB]; W[:,bi['upperarm_'+s]]+=W[:,k].sum(1); W[:,k]=0
    h=bi['head']; W[:,bi['neck_01']]+=W[:,h]; W[:,h]=0; return smooth_w(W,A_,16,.5)
BW=_bw(); wat=lambda P:bb.attr(BW,np.asarray(P).reshape(-1,3))[0].reshape(np.asarray(P).shape[:-1]+(BW.shape[1],))
def noise(n,k,seed,wrap=True):
    """smooth noise over n samples with about k waves, standard deviation 1"""
    r=np.random.default_rng(seed); w=r.standard_normal(n); w=gf1(w,n/max(k,.5)/5,mode='wrap' if wrap else 'nearest'); return (w-w.mean())/max(w.std(),1e-9)
def noise2(sh,ku,kv,seed,wrap=True): r=np.random.default_rng(seed); w=gaussian_filter(r.standard_normal(sh),(sh[0]/ku/5,sh[1]/kv/5),mode=('wrap' if wrap else 'nearest','nearest')); return (w-w.mean())/w.std()
class Gar:
    def __init__(s,name): s.name=name; s.V,s.N,s.T,s.U,s.K,s.P,s.W,s.pieces=[],[],[],[],[],[],[],[]; s.n=0
    def grid(s,piece,X,uv,W,kind=0,closed=False,out=None,N=None,kinds=None):
        """X (a,b,3). closed: the first and the last column are the same place. kinds: one kind per row of cells (b-1)"""
        X=np.asarray(X,float); a,b=X.shape[:2]
        if N is None:
            E=np.concatenate([X[-2:-1],X,X[1:2]]) if closed else X; du=np.gradient(E,axis=0); du=du[1:-1] if closed else du; N=np.cross(du,np.gradient(X,axis=1)); N=nrm(N)
        if out is not None:
            if (N*out).sum()<0: N=-N
        i=s.n+np.arange(a*b).reshape(a,b); Q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1); kk=np.broadcast_to(np.asarray(kind if kinds is None else kinds),(a-1,b-1)); fn=np.cross(X[1:,1:]-X[:-1,:-1],X[:-1,1:]-X[1:,:-1]); 
        if (fn*N[:-1,:-1]).sum()<0: Q=Q[...,::-1]
        Q=Q.reshape(-1,4); T=np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]]]); 
        if piece not in s.pieces: s.pieces.append(piece)
        s.V.append(X.reshape(-1,3)); s.N.append(N.reshape(-1,3)); s.U.append(np.asarray(uv,float).reshape(-1,2)); s.W.append(np.asarray(W,float).reshape(a*b,-1)); s.T.append(T); s.K.append(np.tile(kk.reshape(-1),2)); s.P.append(np.full(len(T),s.pieces.index(piece))); s.n+=a*b; return N
    def hem(s,piece,X,N,uv,W,row,t=.0025,w=.014,closed=False):
        """turned-in edge along a border of the grid. row: 'v0','v1' (first/last column of b) or 'u0','u1'"""
        g=lambda A:{'v0':A[:,0],'v1':A[:,-1],'u0':A[0],'u1':A[-1]}[row]; h=lambda A:{'v0':A[:,1],'v1':A[:,-2],'u0':A[1],'u1':A[-2]}[row]; e,n,u,wt=g(X),g(N),g(uv),g(W); d=nrm(e-h(X)); d=nrm(d-n*(d*n).sum(1,keepdims=True)); du=nrm(u-h(uv)); A_=np.stack([e,e-n*t*.5+d*t*.35,e-n*t,e-n*t*1.25-d*w],1); Uv=np.stack([u,u+du*.0012,u+du*.0024,u-du*w],1); Nn=np.stack([nrm(d+.6*n),d,nrm(d-n),-n],1); s.grid(piece,A_,Uv,np.repeat(wt[:,None],4,1),N=Nn,kinds=np.array([1,1,2]))
    def save(s):
        V,N,U,T,K,P,W=[np.concatenate(q) for q in (s.V,s.N,s.U,s.T,s.K,s.P,s.W)]; ok=np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1)>1e-12; T,K,P=T[ok],K[ok],P[ok]; W=limit4(np.maximum(W,0)); np.savez_compressed(A+f'/wip/lo_{s.name}.npz',Vs=V,Ns=N[T],V=V,N=N[T],T=T,TU=U[T],TK=K,TP=P,W=W,pieces=np.array(s.pieces)); print(f'{s.name}: {len(T)} fine tris',s.pieces)
# ------------------------------------------------------------ blouse
O0=np.array([0,-.022,1.232]); ZN=([0,25,50,72,90,110,135,180],[1.268,1.276,1.300,1.325,1.334,1.338,1.341,1.340]); ZE=([0,40,60,75,90,105,122,142,180],[1.150,1.152,1.178,1.222,1.236,1.226,1.188,1.170,1.165])
def dirs(az,el): return np.stack([np.sin(az)*np.cos(el),-np.cos(az)*np.cos(el),np.sin(el)],-1)
def yoke_field(na=720,nt=64):
    """distance of the body surface from the middle of the chest over (azimuth, way from the neckline outwards), smoothed so that the cloth spans the hollows"""
    az=np.linspace(0,2*np.pi,na,endpoint=False); a=np.abs((az/DEG+180)%360-180); es=np.linspace(-62,78,141)*DEG; c=az[::8]; D=dirs(np.repeat(c,len(es)),np.tile(es,len(c))); H,F=bs.ray(np.tile(O0,(len(D),1)),D,.4); H=H.reshape(len(c),-1); H=np.where((F.reshape(H.shape)<0)|(H>.30),.30,H); Z=O0[2]+H*np.sin(es)[None]; zn,ze=np.interp(np.abs((c/DEG+180)%360-180),*ZN),np.interp(np.abs((c/DEG+180)%360-180),*ZE); en,ee=np.zeros(len(c)),np.zeros(len(c))
    for i in range(len(c)): k=np.flatnonzero((Z[i]>=zn[i])&(es>-.1))[0]; en[i]=np.interp(zn[i],Z[i,k-1:k+1],es[k-1:k+1]); j=np.flatnonzero(Z[i,:k]<=ze[i])[-1]; ee[i]=np.interp(ze[i],Z[i,j:j+2],es[j:j+2])
    up=lambda q:np.interp(az,np.r_[c,2*np.pi],np.r_[q,q[:1]]); en,ee=gf1(up(gf1(en,1.,mode='wrap')),5,mode='wrap'),gf1(up(gf1(ee,1.5,mode='wrap')),9,mode='wrap'); t=np.linspace(0,1,nt); el=en[:,None]*(1-t)+ee[:,None]*t; H,F=bs.ray(np.tile(O0,(na*nt,1)),dirs(np.repeat(az,nt),el.reshape(-1)),.4); H=np.where(F<0,.2,np.minimum(H,.26)).reshape(na,nt); sm=gaussian_filter(H,(13,5),mode=('wrap','nearest')); sm=np.maximum(sm,H*.35+sm*.65); return az,t,el,sm
YF=None
def yoke():
    global YF
    if YF is None: YF=yoke_field()
    return YF
def blouse():
    g=Gar('blouse'); az,t,el,H=yoke(); na,nt=H.shape; q=az/(2*np.pi); arc=.70      # length of the neckline
    ph=2*np.pi*(58*q+.32*noise(na,14,1)); am=1+.30*noise(na,20,2); ph2=2*np.pi*(23*q+.40*noise(na,9,3)); tt=t[None]; pl=np.sin(ph)[:,None]*(am*.0021)[:,None]*np.exp(-tt/.22)+np.sin(ph2)[:,None]*.0030*ss(.03,.30,tt)*(1-.55*ss(.45,1,tt)); fl=noise2((na,nt),14,2.2,4)*.0016*ss(.1,.5,tt); L=H+.0052+.0036*np.exp(-((tt-.12)/.13)**2)+pl+fl-.0016*ss(.05,0,tt)
    D=dirs(np.repeat(az,nt),el.reshape(-1)).reshape(na,nt,3); X=O0+D*L[...,None]
    # frill above the drawstring
    Ns_=vnorm(B.co,B.tri)
    n0=nrm(X[:,0]-X[:,3]); o=nrm(np.cross(np.roll(X[:,0],-2,0)-np.roll(X[:,0],2,0),n0)); o*=np.sign((o*D[:,0]).sum(1,keepdims=True)); f=np.sin(ph)[:,None]*am[:,None]; pb=2*np.pi*(27*q+.45*noise(na,11,7)); fb_=(np.sin(pb)*(1+.35*noise(na,13,8)))[:,None]; up_=.0016*noise(na,17,9)[:,None]; rows=[]          # soft big waves for the shape, the small gathers only close to the string (and in the picture of the folds)
    for h,off,amp,big in ((-.006,-.0065,.4,0),(.004,-.0040,.5,.3),(.0105,-.0002,.5,1.),(.0095,.0020,.5,1.),(.0050,.0014,.6,.55),(.0015,.0006,.9,.1)): rows.append(X[:,0]+n0*(h+up_*(h>.006)+.0010*np.cos(pb*2)[:,None]*(h>.006))+o*(off+.0011*amp*f+.0021*big*fb_))
    for i in range(2,6):          # nowhere closer to the skin than 2.6 mm
        L_,F_,_,b_=bb.near(rows[i]); ns_=nrm((Ns_[bb.T[F_]]*b_[:,:,None]).sum(1)); d_=((rows[i]-L_)*ns_).sum(1); rows[i]=rows[i]+ns_*np.maximum(0,(.0026 if i!=2 else .0016)-d_)[:,None]
    Fr=np.stack(rows,1); X2=np.concatenate([Fr,X],1); X2=np.concatenate([X2,X2[:1]]); vv=np.r_[-.024,-.015,-.0095,-.0085,-.0045,-.0015,t*.170]; uu=np.r_[q,1.]*arc*1.35; uv=np.stack(np.broadcast_arrays(uu[:,None],vv[None]),-1); W=wat(X2-np.concatenate([D,D[:1]])[:,:1]*.004); kinds=np.r_[2,2,1,0,0,0,np.zeros(nt-1,int)]; hf=na//2
    for nm,(a,b) in (('front',(-na//4,na//4)),('back',(na//4,3*na//4))): ix=np.arange(a,b+1)%na; uvv=np.stack(np.broadcast_arrays((np.arange(a,b+1)/na*arc*1.35)[:,None],vv[None]),-1); E=X2[:-1]; Nn=nrm(np.cross(np.roll(E,-1,0)-np.roll(E,1,0),np.gradient(E,axis=1))); Nn=Nn*np.sign((Nn*np.repeat(D[:,:1],E.shape[1],1)).sum()); g.grid(nm,E[ix],uvv,W[:-1][ix],N=Nn[ix],kinds=kinds)
    # sleeves: wide, gathered into the shoulder seam and into a thick rolled cuff above the elbow
    for sd,s in ((1,'l'),(-1,'r')):
        A0,A1=B.rest['upperarm_'+s][:3,3],B.rest['lowerarm_'+s][:3,3]; d=nrm(A1-A0); Ln=np.linalg.norm(A1-A0); up=nrm(np.array([0,0,1.])-d*d[2]); fw=np.cross(up,d)*sd; fw*=np.sign(fw@np.array([0,-1.,0])); na_,ns=240,70; th=np.linspace(0,2*np.pi,na_+1); sv=np.linspace(-.030,.168,ns); dr=np.cos(th)[:,None]*up+np.sin(th)[:,None]*fw      # th 0 = upper side, 90 deg = front
        P0=A0+sv[:,None]*d; H,F=bs.ray(np.repeat(P0[None],na_+1,0).reshape(-1,3),np.repeat(dr[:,None],ns,1).reshape(-1,3),.3); H=np.where(F<0,.06,H).reshape(na_+1,ns); H=np.minimum(H,np.interp(sv,[-.03,.02,.06,.17],[.074,.072,.066,.060])[None]); H=gaussian_filter(H[:-1],(7,3),mode=('wrap','nearest')); H=np.concatenate([H,H[:1]]); med=.5-.5*np.cos(th)            # 1 on the side of the chest
        a=(sv-.0)/.150; puff=.0055+.0155*np.sin(np.pi*np.clip(a*.92+.10,0,1))**.7*(1-.55*med)[:,None]+.0075*np.exp(-((sv-.140)/.018)**2)*(1-.3*med)[:,None]; q=th/(2*np.pi); p1=2*np.pi*(17*q+.35*np.r_[noise(na_,8,11),0]*1.); p1[-1]=p1[0]+2*np.pi*17; p2=2*np.pi*(8*q+.30*np.r_[noise(na_,5,12),0]); p2[-1]=p2[0]+2*np.pi*8; nz=noise2((na_,ns),6,3,13); nz=np.concatenate([nz,nz[:1]]); sa=sv[None]
        fo=np.sin(p1)[:,None]*.0024*(np.exp(-((sa-.012)/.030)**2)+1.25*np.exp(-((sa-.158)/.026)**2))+np.sin(p2[:,None]+3.2*(sa-.07)/.1)*.0030*np.exp(-((sa-.085)/.055)**2)+nz*.0022*np.exp(-((sa-.09)/.05)**2); inn=ss(.004,-.022,sa)*(.020+.012*med)[:,None]; R_=H+puff+fo-inn; R_=np.where(sa<.0,np.minimum(R_,H+.004-inn),R_); en=ss(.150,.168,sa); R_=R_*(1-en)+(H+.0055)*en; X=P0[None]+dr[:,None]*R_[...,None]; uv=np.stack(np.broadcast_arrays((q*.46)[:,None],sv[None]),-1); W=wat(P0[None]+dr[:,None]*(H*.97)[...,None]); W=np.concatenate([gaussian_filter(W[:-1],(5,3,0),mode=('wrap','nearest','nearest'))]*1+[W[:1]*0]); W[-1]=W[0]; g.grid('sleeve'+s,X,uv,W,closed=True,out=np.repeat(dr[:,None],ns,1))
        # cuff: two turns of cloth, uneven
        pr=[(.172,.0030),(.1745,.0070),(.1700,.0108),(.1600,.0118),(.1520,.0112),(.1500,.0084),(.1512,.0066),(.1500,.0088),(.1450,.0100),(.1390,.0092),(.1375,.0060),(.1400,.0030)]; pr=[(.176,-.0010),(.1765,.0022)]+pr; js=np.array([p[0] for p in pr]); jo=np.array([p[1] for p in pr]); m=len(pr); wob=noise2((na_,m),5,1.2,14)*.0011; wob=np.concatenate([wob,wob[:1]]); ws=np.r_[noise(na_,3,15),0]*.0022; ws[-1]=ws[0]; Hc=np.interp(js,sv,np.arange(ns)); H2=np.stack([H[:,int(min(k,ns-1))] for k in Hc],1); S_=js[None]+ws[:,None]*(jo[None]>.004); X=A0+S_[...,None]*d+dr[:,None]*(H2+jo[None]+wob*(jo[None]>.004))[...,None]; vv=np.r_[0,np.cumsum(np.hypot(np.diff(js),np.diff(jo)))]; uv=np.stack(np.broadcast_arrays((q*.42)[:,None],vv[None]),-1); g.grid('cuff'+s,X,uv,wat(A0+S_[...,None]*d+dr[:,None]*(H2*.97)[...,None]),closed=True,out=np.repeat(dr[:,None],m,1),kinds=np.r_[2,1,np.zeros(m-3,int)])
    g.save()
# ------------------------------------------------------------ slices of the torso for bodice, apron and skirt
YC=lambda z:np.interp(z,[.0,.72,.85,.98,1.05,1.12,1.22],[-.030,-.030,-.032,-.052,-.055,-.050,-.045])
def torso_r(phi,zz,hull=.75,leg=True):
    """radius of the body in horizontal slices round the axis (0,YC(z)); hull 0..1 lets the cloth span hollows"""
    from scipy.spatial import ConvexHull; n=360; a=np.linspace(0,2*np.pi,n,endpoint=False); D=np.stack([np.sin(a),-np.cos(a),0*a],1); out=np.zeros((len(phi),len(zz)))
    arm=B.W[:,[i for b,i in bi.items() if b.split('_')[0] in ARMB]].sum(1); T=TB[(arm[TB]<.30).all(1)]; b_=BVH(SB,T)
    for j,z in enumerate(zz):
        o=np.array([0,YC(z),z]); H,F=b_.ray(o+D*.55,-D,.55); r=np.where(F<0,np.nan,.55-H); k=np.isfinite(r); r=np.interp(a,a[k],r[k],period=2*np.pi); p=np.stack([np.sin(a)*r,-np.cos(a)*r],1); h=ConvexHull(p); eq=h.equations; dd=np.stack([np.sin(a),-np.cos(a)],1); rh=np.min(np.where((dd@eq[:,:2].T)>1e-6,-eq[:,2]/np.maximum(dd@eq[:,:2].T,1e-6),9),1); rr=np.maximum(r,r*(1-hull)+rh*hull); out[:,j]=np.interp(phi,np.r_[a,2*np.pi],np.r_[rr,rr[:1]],period=2*np.pi)
    return out
def bodice():
    g=Gar('bodice'); na,nz=360,60; phi=np.linspace(0,2*np.pi,na+1); a=np.abs((phi/DEG+180)%360-180); zt=np.interp(a,[0,8,30,42,62,90,120,142,180],[1.186,1.190,1.212,1.214,1.190,1.166,1.190,1.215,1.205]); zt=gf1(zt,6,mode='wrap'); zb=np.interp(a,[0,25,90,180],[.962,.970,.985,.985]); v=np.linspace(0,1,nz); zz=np.linspace(.955,1.225,28); r=torso_r(phi,zz); r=gaussian_filter(r[:-1],(5,1.3),mode=('wrap','nearest')); r=np.concatenate([r,r[:1]]); Z=zb[:,None]*(1-v)+zt[:,None]*v; from scipy.interpolate import RegularGridInterpolator as RGI; f=RGI((phi,zz),r,bounds_error=False,fill_value=None); Rr=f(np.stack([np.repeat(phi[:,None],nz,1),Z],-1))
    nz_=noise2((na,nz),16,5,21); nz_=np.concatenate([nz_,nz_[:1]]); wr=np.sin((Z-1.02)/.0125*np.pi+1.6*np.sin(phi*5)[:,None]+nz_*.9)*.0013*np.exp(-((Z-1.035)/.030)**2)*ss(20,55,a)[:,None]; Rb=outer(('blouse',),phi[:,None],Z); from scipy.ndimage import maximum_filter; Rb=np.where(Rb>Rr+.022,0,Rb); Rr=Rr+.0100; nd=maximum_filter(np.maximum(Rb+.0022-Rr,0),(5,3)); nd=gaussian_filter(nd,(3,1.5)); Rr=Rr+nd+wr+nz_*.0006; dr=np.stack([np.sin(phi),-np.cos(phi),0*phi],1); X=np.stack([np.zeros_like(Z),YC(Z),Z],-1)+dr[:,None]*Rr[...,None]; per=.98; uv=np.stack(np.broadcast_arrays((phi/(2*np.pi)*per)[:,None],Z),-1); W=wat(X); N=g.grid.__self__ and None
    E=X[:-1]; N=nrm(np.cross(np.roll(E,-1,0)-np.roll(E,1,0),np.gradient(E,axis=1))); N*=np.sign((N*dr[:-1,None]).sum()); h=na//4
    for nm,(p,q) in (('front',(-h,h)),('back',(h,3*h))): ix=np.arange(p,q+1)%na; uvv=np.stack(np.broadcast_arrays((np.arange(p,q+1)/na*per)[:,None],Z[ix]),-1); g.grid(nm,E[ix],uvv,W[:-1][ix],N=N[ix]); g.hem(nm,E[ix],N[ix],uvv,W[:-1][ix],'v1',.0034,.016); g.hem(nm,E[ix],N[ix],uvv,W[:-1][ix],'v0',.0034,.012)
    # shoulder straps over the blouse, sewn onto the outside of the bodice
    n1,n2=X.shape[:2]; i_,j_=np.meshgrid(np.arange(n1-1),np.arange(n2-1),indexing='ij'); q_=(i_*n2+j_).ravel(); bdy=BVH(X.reshape(-1,3),np.concatenate([np.stack([q_,q_+n2,q_+n2+1],1),np.stack([q_,q_+n2+1,q_+1],1)]))
    az,t,el,H=yoke(); 
    from scipy.interpolate import RegularGridInterpolator as RGI
    es=np.linspace(-60,80,71)*DEG; ag=np.linspace(0,2*np.pi,145); D=dirs(np.repeat(ag,71),np.tile(es,145)); Hh,Ff=bs.ray(np.tile(O0,(len(D),1)),D,.4); Hh=np.where((Ff<0)|(Hh>.24),.24,Hh).reshape(145,71); Hh=gaussian_filter(Hh,(2.6,1.6),mode=('wrap','nearest')); fh=RGI((ag,es),Hh,bounds_error=False,fill_value=None)
    for sd,s in ((1,'l'),(-1,'r')):
        C=np.array([(.098,-.168,1.196),(.112,-.140,1.262),(.124,-.085,1.316),(.128,-.020,1.332),(.124,.035,1.300),(.112,.066,1.240),(.100,.074,1.196)]); C[:,0]*=sd; m=60; tq=np.linspace(0,1,m); from scipy.interpolate import CubicSpline; cs=CubicSpline(np.linspace(0,1,7),C); c=cs(tq); tg=nrm(cs(tq,1)); nn=nrm(c-O0); sde=nrm(np.cross(tg,nn))*sd; k=9; w=np.linspace(-1,1,k)*.0205; P=c[:,None]+sde[:,None]*w[None,:,None]; dd=nrm(P-O0); aa=np.arctan2(dd[...,0],-dd[...,1])%(2*np.pi); ee=np.arcsin(np.clip(dd[...,2],-1,1)); L=fh(np.stack([aa,ee],-1)); L=gaussian_filter(L,(2.,1.)); L=over(dd,L+.0100,('blouse',),.0030); h2,f2=bdy.ray(np.tile(O0,(m*k,1)),dd.reshape(-1,3),.6); up=np.where(f2>=0,h2,0).reshape(m,k); up=np.maximum(up,np.roll(up,1,1)*(np.arange(k)>0)); up=np.maximum(up,np.roll(up,-1,1)*(np.arange(k)<k-1)); L=np.maximum(L,up+.0030); L=np.where(up>0,L,np.maximum(L,gaussian_filter(L,(1.6,.6)))); L=L-.0010*(w/.0205)[None]**2+.0008*noise2((m,k),7,1.4,31,False); X=O0+dd*L[...,None]; ln=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X[:,k//2],axis=0),axis=1))]; uv=np.stack(np.broadcast_arrays(w[None],ln[:,None]),-1); W=wat(O0+dd*(L-.012)[...,None]); W=gaussian_filter(W,(2,2,0),mode='nearest'); N=g.grid('strap'+s,X,uv,W,out=dd); g.hem('strap'+s,X,N,uv,W,'v0',.0030,.010); g.hem('strap'+s,X,N,uv,W,'v1',.0030,.010)
    g.save()

def layer(names,W0=False):
    """outer surfaces of finished pieces as one search tree"""
    V,T,o=[],[],0
    for n in names: q=np.load(A+f'/wip/lo_{n}.npz'); V.append(q['V']); T.append(q['T'][q['TK']!=2]+o); o+=len(q['V'])
    return BVH(np.concatenate(V),np.concatenate(T))
def over(dd,L,names,gap,shell=.032,sm=1.2,o=None):
    """distance along the directions dd from O0: at least gap above the layers below"""
    b=layer(names); sh=L.shape; D=dd.reshape(-1,3); l=L.reshape(-1); H,F=b.ray(O0+D*(l+shell)[:,None],-D,shell+.012); need=np.where(F<0,0,l+shell-H+gap).reshape(sh); from scipy.ndimage import maximum_filter; need=maximum_filter(need,3); r=np.maximum(L,need); r=np.maximum(gaussian_filter(r,sm,mode='nearest'),need); return gaussian_filter(r,(.8,.5),mode='nearest')
def cyl(phi,R_,Z): return np.stack([np.sin(phi)*R_,YC(Z)-np.cos(phi)*R_,Z],-1)
def outer(names,phi,Z,shell=.05,start=None):
    """outermost radius of finished pieces seen from the axis, 0 where nothing is hit"""
    b=layer(names); D=np.stack([np.sin(phi),-np.cos(phi),0*phi],-1); D=np.broadcast_to(D,Z.shape+(3,)); o=np.stack([0*Z,YC(Z),Z],-1); H,F=b.ray((o+D*.6).reshape(-1,3),-D.reshape(-1,3),.6); return np.where(F<0,0,.6-H).reshape(Z.shape)
def skirt_w(phi,Z,x):
    """pelvis on top, below the seat the cloth follows both legs softly"""
    W=np.zeros(Z.shape+(BW.shape[1],)); k=ss(.88,.50,Z); l=ss(-.10,.10,x); W[...,bi['pelvis']]=1-k*.75; th=k*.75*(1-.45*ss(.50,.15,Z)); ca=k*.75-th; W[...,bi['thigh_l']]=th*l; W[...,bi['thigh_r']]=th*(1-l); W[...,bi['calf_l']]=ca*l; W[...,bi['calf_r']]=ca*(1-l); return W
SK=None
def skirt_r(phi,z):
    """radius of the skirt without folds"""
    global SK
    if SK is None: zz=np.linspace(.70,1.0,26); pp=np.linspace(0,2*np.pi,181); r=torso_r(pp,zz,hull=1.); r=gaussian_filter(r[:-1],(5,1.5),mode=('wrap','nearest')); SK=(pp,zz,np.concatenate([r,r[:1]]))
    from scipy.interpolate import RegularGridInterpolator as RGI
    pp,zz,r=SK; f=RGI((pp,zz),r); z,p=np.broadcast_arrays(z,phi[:,None] if np.ndim(z)==2 else phi); p=p%(2*np.pi); zc=np.clip(z,.78,1.0); r0=f(np.stack([p,zc],-1)); hang=np.clip(.78-z,0,None); return r0+.012+.020*ss(.985,.90,z)+hang*(.145-.02*np.cos(2*p))
def folds(phi,z,n,seed,a0,a1):
    m=len(phi)-1; p=2*np.pi*(n*phi/(2*np.pi)+.45*np.r_[noise(m,7,seed),0]); p[-1]=p[0]+2*np.pi*n; am=1+.35*np.r_[noise(m,9,seed+1),0]; am[-1]=am[0]; t=np.clip((.97-z)/.87,0,1); s_=np.sin(p[:,None]+.5*np.sin(3*t)); s_=s_*(1-.25*s_); return s_*am[:,None]*(a0+(a1-a0)*t**.8)
def skirt():
    g=Gar('skirt'); na,nz=432,70; phi=np.linspace(0,2*np.pi,na+1); v=np.linspace(0,1,nz); z=.976-(.976-.085)*v**1.15; Z=np.broadcast_to(z[None],(na+1,nz)).copy(); R_=skirt_r(phi,Z); t=np.clip((.97-Z)/.87,0,1); f=folds(phi,Z,44,41,.0022,.0)*np.exp(-t/.10)+folds(phi,Z,21,43,.0020,.0165); lift=np.r_[noise(na,6,47),0]*.006; lift[-1]=lift[0]; Z=Z+lift[:,None]*t; R_=R_+f; X=cyl(phi[:,None],R_,Z); W=skirt_w(phi,Z,X[...,0]); arc=1.55; E=X[:-1]; N=nrm(np.cross(np.roll(E,-1,0)-np.roll(E,1,0),np.gradient(E,axis=1))); dr=np.stack([np.sin(phi),-np.cos(phi),0*phi],1)[:-1]; N*=np.sign((N*dr[:,None]).sum()); h=na//4
    for nm,(p,q) in (('front',(-h,h)),('back',(h,3*h))): ix=np.arange(p,q+1)%na; uvv=np.stack(np.broadcast_arrays((np.arange(p,q+1)/na*arc)[:,None],z[None]),-1); g.grid(nm,E[ix],uvv,W[:-1][ix],N=N[ix]); g.hem(nm,E[ix],N[ix],uvv,W[:-1][ix],'v1',.0040,.016)
    g.save()
def apron():
    from scipy.ndimage import maximum_filter1d; g=Gar('apron'); na,nz=300,64; ph=np.linspace(-84,84,na)*DEG; v=np.linspace(0,1,nz); wd=1-.10*(1-ss(0,.30,v)); P=ph[:,None]*wd[None]; rnd=np.clip((np.abs(ph)/(84*DEG)-.86)/.14,0,1); z0,z1=.978,.375+.045*rnd**2; Z=z0+(z1[:,None]-z0)*v[None]; full=np.linspace(0,2*np.pi,721); fz=np.linspace(.30,1.0,60); FZ=np.broadcast_to(fz,(721,60)); R0=outer(('skirt',),full[:,None],FZ); R0=np.where(R0>0,R0,skirt_r(full,FZ)); m=maximum_filter1d(R0[:-1],25,axis=0,mode='wrap'); R1=gaussian_filter(.62*m+.38*R0[:-1],(9,1.6),mode=('wrap','nearest')); R1=np.maximum(R1,gaussian_filter(R0[:-1],(1.5,.8),mode=('wrap','nearest'))+.0035); R1=np.concatenate([R1,R1[:1]])
    from scipy.interpolate import RegularGridInterpolator as RGI; f=RGI((full,fz),R1,bounds_error=False,fill_value=None); R_=f(np.stack([P%(2*np.pi),Z],-1))+.0042; t=(z0-Z)/.6; rg=noise2((na,nz),7,2.0,53,False)*.0022*ss(0,.25,t); ga=np.sin(2*np.pi*(26*(np.arange(na)/na)+.5*noise(na,7,54,False)))[:,None]*.0017*np.exp(-t/.12); lf=np.sin(2*np.pi*(6.5*np.arange(na)/na+.35*noise(na,4,55,False)))[:,None]*.0060*ss(.05,.9,t); R_=R_+np.maximum(rg+ga+lf,-.0030)+.0015*np.exp(-t/.03); X=cyl(P,R_,Z); X=np.where(np.isnan(X),0,X); W=skirt_w(P,Z,X[...,0]); uv=np.stack([P*.26,Z],-1); N=g.grid('panel',X,uv,W,out=nrm(X-np.stack([0*Z,YC(Z),Z],-1)))
    for e in ('u0','u1','v1'): g.hem('panel',X,N,uv,W,e,.0030,.013)
    # bib, pinned to the bodice at its two corners
    nb,nv=90,46; zt=1.128; v=np.linspace(0,1,nv); w=(.112-.030*v**1.2); s_=np.linspace(-1,1,nb); xs=s_[:,None]*w[None]; Z=np.broadcast_to(.975+(zt-.975)*v[None],xs.shape).copy(); Z-=.0085*(1-s_[:,None]**2)*ss(.55,1,v)[None]; y0=np.full(xs.shape,-.5); b=layer(('bodice','blouse')); H,F=b.ray(np.stack([xs,y0,Z],-1).reshape(-1,3),np.tile(np.array([0,1.,0]),(xs.size,1)),.6); Y_=np.where(F<0,-.13,-.5+H).reshape(xs.shape); m=-gaussian_filter(-Y_,(4,2.5),mode='nearest'); Y1=np.minimum(gaussian_filter(np.minimum(Y_,m),(2,1.5),mode='nearest'),Y_)-.0042
    pull=lambda sx:np.exp(-(((s_[:,None]-sx)*.09)**2+((v[None]-1)*.16)**2)/.045**2); dg=np.sin(((s_[:,None]*.09)*1.0+(v[None]-1)*.16*.9)/.0125)*pull(-1)+np.sin(((-s_[:,None]*.09)+(v[None]-1)*.16*.9)/.0125)*pull(1); Y1=Y1-.0010*dg-noise2((nb,nv),4,3,57,False)*.0010-.0020*(1-s_[:,None]**2)*ss(.4,1,v)[None]; X=np.stack([xs,Y1,Z],-1); W=wat(X+[0,.012,0]); uv=np.stack([xs,Z],-1); N=g.grid('bib',X,uv,W,out=np.broadcast_to(np.array([0,-1.,0]),X.shape))
    for e in ('u0','u1','v1'): g.hem('bib',X,N,uv,W,e,.0028,.012)
    # waistband all round, tied at the back
    n=240; full=np.linspace(0,2*np.pi,n+1); prof=[(-.0185,.0004),(-.0165,.0036),(-.009,.0050),(.000,.0052),(.009,.0048),(.0165,.0036),(.0185,.0004)]; zc=.976+.0045*np.cos(full)-.0005; ZZ=zc[:,None]+np.array([p[0] for p in prof])[None]; Ro=lambda n_,z_:outer(n_,full[:,None],z_); DD=np.broadcast_to(np.stack([np.sin(full),-np.cos(full),0*full],-1)[:,None],ZZ.shape+(3,)); O_=np.stack([0*ZZ,YC(ZZ),ZZ],-1)
    pb=BVH(np.concatenate(g.V),np.concatenate(g.T)); H,F=pb.ray((O_+DD*.6).reshape(-1,3),-DD.reshape(-1,3),.6); Ra=np.where(F<0,0,.6-H).reshape(ZZ.shape); Rb=Ro(('bodice',),ZZ); Rs=Ro(('skirt',),np.minimum(ZZ,.9745)); mf=lambda q,k:np.concatenate([(lambda m:np.concatenate([m,m[:1]]))(maximum_filter1d(q[:-1],k,axis=0,mode='wrap'))]); k_=ss(.014,-.004,np.array([p[0] for p in prof]))[None]; R_=np.maximum(np.maximum(mf(Ra,3),Rb+.0016),mf(Rs,9)*k_+Rb*(1-k_)); R_=gaussian_filter(R_[:-1],(5,.8),mode=('wrap','nearest')); R_=np.concatenate([R_,R_[:1]]); R_=np.maximum(R_,np.maximum(np.maximum(mf(Ra,3),mf(Rb,5)+.0012),mf(Rs,5)*(k_>.6))+.0006)
    wv=(noise2((n,1),13,1,61)*.0006); wv=np.concatenate([wv,wv[:1]]); X=cyl(full[:,None],R_+np.array([p[1] for p in prof])[None]+wv,ZZ); u=np.r_[0,np.cumsum(np.linalg.norm(np.diff(X[:,3],axis=0),axis=1))]; vv=np.array([p[0]-.4*(p[1]-.006) for p in prof]); g.grid('band',X,np.stack(np.broadcast_arrays(u[:,None],vv[None]),-1),wat(X-DD*.02),closed=True,out=DD)
    # bow at the back
    c=np.array([0,YC(.976)+np.interp(np.pi,full,R_[:,3])+.0062,.976]); back=lambda x,z:np.array([YC(z_)+outer(('skirt',),np.array([np.pi-math.atan2(x_,.2)]),np.array([min(z_,.974)]))[0]*math.cos(math.atan2(x_,.2)) for x_,z_ in zip(x,z)])
    for sx in (1,-1):
        k=22; q=np.linspace(0,1,k); lp=np.stack([sx*(.006+.056*np.sin(np.pi*q)**.8),.013+.011*np.cos(np.pi*q),-.020*np.sin(np.pi*q)],1); strip(g,'bow',c+lp,np.array([.25*sx,0,1.]),.0150*(.42+.62*np.sin(np.pi*q)**.7),.14*(sx<0),wat(np.repeat(c[None]-[0,.02,0],k,0)))
        x=sx*(.004+.034*q+.006*np.sin(4*q)); z=c[2]-.004-.165*q; y=np.maximum(back(x,z)+.007+.003*np.sin(5*q+sx),c[1]+.003); tl=np.stack([x,gf1(y,1.5,mode='nearest'),z],1); strip(g,'bow',tl,np.array([1.,.10*sx,.16*sx]),.0105+.0055*q,.28+.19*(sx<0),skirt_w(q,tl[:,2],tl[:,0]))
    kn=np.linspace(0,2*np.pi,13); th=np.linspace(-1,1,6); S_=np.stack([.0085*np.cos(kn)[:,None]*np.sqrt(np.maximum(1-th[None]**2*.55,0)),.010+.0095*np.sin(kn)[:,None]*np.sqrt(np.maximum(1-th[None]**2*.55,0)),np.broadcast_to(.0125*th[None],(13,6))],-1); g.grid('bow',c+S_,np.stack(np.broadcast_arrays((.67+kn/100)[:,None],th[None]*.012),-1),wat(np.broadcast_to(c-[0,.02,0],S_.shape)),closed=True,out=S_)
    g.save()
def strip(g,piece,P,side,hw,u0,W,out=None):
    """flat ribbon along the points P, half width hw, broad direction side"""
    P=np.asarray(P,float); t=nrm(np.gradient(P,axis=0)); s_=np.broadcast_to(np.asarray(side,float),P.shape); s_=nrm(s_-t*(s_*t).sum(1,keepdims=True)); hw=np.broadcast_to(hw,len(P)); X=np.stack([P-s_*hw[:,None],P,P+s_*hw[:,None]],1); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; n=nrm(np.cross(t,s_)); N=np.repeat(n[:,None],3,1); g.grid(piece,X,np.stack([np.broadcast_to(l[:,None]+u0,(len(P),3)),np.stack([-hw,0*hw,hw],1)],-1),np.repeat(np.asarray(W)[:,None],3,1),N=N if out is None else None,out=out)
def torus(g,piece,C,ax,R_,r,n,m,W,a0=0.,arc=2*np.pi,uvs=1.):
    ax=nrm(np.asarray(ax,float)); e=nrm(np.cross(ax,[0,0,1.]) if abs(ax[2])<.9 else np.cross(ax,[1.,0,0])); f=np.cross(ax,e); a=a0+np.linspace(0,arc,n+1); b=np.linspace(0,2*np.pi,m+1); d=np.cos(a)[:,None]*e+np.sin(a)[:,None]*f; N=d[:,None]*np.cos(b)[None,:,None]+ax*np.sin(b)[None,:,None]; X=C+d[:,None]*R_+N*(r[:,None,None] if np.ndim(r) else r); g.grid(piece,X,np.stack(np.broadcast_arrays((a*R_)[:,None]*uvs,(b*np.mean(r))[None]*uvs),-1),np.broadcast_to(W,X.shape[:2]+(len(W),)),N=N)
def one(b): w=np.zeros(BW.shape[1]); w[bi[b]]=1; return w
def extras():
    """hoops in the ears, ribbon round the bun, lace bow on the bodice, shoes and stockings"""
    from kit import load_part; g=Gar('extras'); hd=one('head')
    lobe=np.load(A+'/wip/base.npz')['co']
    for sx,il in ((1,12041),(-1,5442)): c=lobe[il]+[-sx*.0005,.0011,-.0006-.0112]; torus(g,'hoop'+('l' if sx>0 else 'r'),c,(sx*.80,-.60,.04),.0112,.00105,40,8,hd)
    # ribbon round the foot of the bun: a flat band that follows the hair, with a knot and two short ends at the back left
    b=json.load(open(A+'/wip/bun.json')); ax=nrm(np.array(b['axis'])); bs_=np.array(b['base'])/1000; e=nrm(np.cross(ax,[1.,0,0])); f=np.cross(ax,e); n=72; an=np.linspace(-np.pi,np.pi,n+1); D=np.cos(an)[:,None]*e+np.sin(an)[:,None]*f; hs=np.array([-.0052,-.0045,-.0020,.0010,.0040,.0062,.0068]); of=np.array([-.0018,.0004,.0011,.0012,.0010,.0002,-.0020]); h0=b['height']/1000; O_=bs_+ax*(h0+hs)[:,None]; r=np.array(b['ribbon'])/1000; wv=np.r_[noise(n,9,71),0]*.0005; wv[-1]=wv[0]; X=O_[None]+D[:,None]*(r[:,None]+of+wv[:,None])[...,None]; u=(an+np.pi)*.036; vv=np.r_[0,np.cumsum(np.hypot(np.diff(hs),np.diff(of)))]; g.grid('ribbon',X,np.stack(np.broadcast_arrays(u[:,None],vv[None]),-1),np.broadcast_to(hd,(n+1,len(hs),len(hd))),closed=True,out=np.repeat(D[:,None],len(hs),1)); print('ribbon radius',r.min().round(4),r.max().round(4))
    # laces: a small bow where they are tied, on top of the bodice
    bl=layer(('bodice',)); z0=1.180; h=bl.ray(np.array([[0,-.5,z0-.004]]),np.array([[0,1.,0]]),.6)[0][0]; c=np.array([0,-.5+h-.0035,z0]); w=wat(c[None]+[0,.012,0])[0]
    fr=lambda x,z:-.5+bl.ray(np.stack([x,0*x-.5,z],-1),np.tile(np.array([0,1.,0]),(len(x),1)),.6)[0]
    for sx in (1,-1):
        k=20; q=np.linspace(0,1,k); x=sx*(.002+(.023+.003*sx)*np.sin(np.pi*q)**.9); z=z0+.004-.004*np.cos(np.pi*q)-(.007+.003*sx)*np.sin(np.pi*q)**2; y=np.minimum(fr(x,np.minimum(z,1.183)),c[1]+.004)-.0032-.0045*np.sin(np.pi*q)*(1+.4*np.cos(np.pi*q)); strip(g,'lace',np.stack([x,y,z],1),np.array([0,-.35,1.]),.0030,.065*(sx<0),np.repeat(w[None],k,0))
        ln=.060+.012*sx; x=sx*(.001+.017*q+.004*np.sin(5*q)); z=z0-.001-ln*q; y=fr(x,z)-.0030-.0012*np.sin(6*q); strip(g,'lace',np.stack([x,y,z],1),np.array([1.,0,.10*sx]),.0028,.13+.085*(sx<0),wat(np.stack([x,y+.012,z],1)))
    kn=np.linspace(0,2*np.pi,11); th=np.linspace(-1,1,5); S_=np.stack([.0042*np.cos(kn)[:,None]*np.sqrt(np.maximum(1-th[None]**2*.6,0)),-.0015-.0042*np.sin(kn)[:,None]*np.sqrt(np.maximum(1-th[None]**2*.6,0)),np.broadcast_to(.0048*th[None],(11,5))],-1); g.grid('lace',c+S_,np.stack(np.broadcast_arrays((.31+kn/250)[:,None],th[None]*.004),-1),np.broadcast_to(w,(11,5,len(w))),closed=True,out=S_)
    # shoes: dark leather, closed; stockings above them
    for sd,s in ((1,'l'),(-1,'r')):
        fw=B.W[:,[bi['foot_'+s],bi['ball_'+s]]].sum(1); tri=B.tri[(fw[B.tri]>.35).all(1)]; v=SB[(fw>.5)&(SB[:,2]<.05)&B.isbody]; heel=np.array([v[v[:,1].argmax()][0],v[:,1].max()]); k=v[:,1]<v[:,1].min()+.03; toe=np.array([v[k][:,0].mean(),v[:,1].min()]); d=nrm(toe-heel); L_=np.linalg.norm(toe-heel); e=np.array([-d[1],d[0]]); fb=BVH(SB,tri); m,nr=24,16; th=np.linspace(0,2*np.pi,m+1); xs=np.linspace(-.02,1.03,nr); X=[]; prev=None
        for x in xs:
            xc=np.clip(x,.05,.93); o=np.r_[heel+d*L_*xc,.030-.010*ss(.5,1,x)]; D=np.stack([e[0]*np.cos(th),e[1]*np.cos(th),np.sin(th)],-1); H,F=fb.ray(o+D*.16,-D,.16); r=np.where(F<0,np.nan,.16-H); r=np.where(np.isfinite(r),r,np.nanmedian(r)); top=np.interp(xc,[0,.25,.42,.60,.8,1.],[.052,.050,.052,.040,.028,.022]); r=np.minimum(r,np.where(np.sin(th)>.2,top/np.maximum(np.sin(th),.2),9)); r=gf1(r[:-1],1.2,mode='wrap'); r=np.r_[r,r[:1]]+.0045; end=np.sqrt(max(0.,1-max(0,(x-.80)/.230)**2.2)) if x>.8 else np.sqrt(max(0.,1-max(0,(.12-x)/.145)**2.4)); p=o+D*(r*(.02+.98*end))[:,None]; p[:,:2]+=d*L_*(x-xc); p[:,2]=np.maximum(p[:,2],.002); X.append(p)
        X=np.array(X); X=np.concatenate([gaussian_filter(X,(.7,0,0),mode='nearest')]); c0=X[:,:-1].mean(1,keepdims=True); W=wat(X); g.grid('shoe'+s,np.swapaxes(X,0,1),np.stack(np.broadcast_arrays((th*.045)[:,None],(xs*L_)[None]),-1),np.swapaxes(W,0,1),closed=True,out=np.swapaxes(X-c0,0,1))
        zz=np.linspace(.040,.30,12); cw=B.W[:,[bi['calf_'+s],bi['foot_'+s]]].sum(1); cb=BVH(SB,B.tri[(cw[B.tri]>.4).all(1)]); A0,A1=B.rest['foot_'+s][:3,3],B.rest['calf_'+s][:3,3]; X=[]
        for z in zz: t=(z-A0[2])/(A1[2]-A0[2]); o=A0+(A1-A0)*t; o[1]+=.004; D=np.stack([np.cos(th),np.sin(th),0*th],-1); H,F=cb.ray(o+D*.13,-D,.13); r=np.where(F<0,np.nan,.13-H); r=np.where(np.isfinite(r),r,np.nanmedian(r)); r=np.minimum(r,.062); X.append(o+D*(r+.0025)[:,None])
        X=np.array(X); g.grid('stocking'+s,np.swapaxes(X,0,1),np.stack(np.broadcast_arrays((th*.04)[:,None],zz[None]),-1),np.swapaxes(wat(X),0,1),closed=True,out=np.swapaxes(X-X[:,:-1].mean(1,keepdims=True),0,1))
    g.save()
def lathe(g,piece,C,prof,n,w,uv=None,wob=0.,seed=0):
    """turned body: prof (m,2) radius and height"""
    p=np.array(prof,float); an=np.linspace(0,2*np.pi,n+1); r=p[:,0][None]+(wob*np.sin(3*an+seed)*.5+wob*np.sin(2*an+1.3*seed))[:,None]*(p[:,0][None]>.05); X=np.stack([np.sin(an)[:,None]*r,-np.cos(an)[:,None]*r,np.broadcast_to(p[:,1][None],r.shape)],-1)+C; l=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; t=np.gradient(p,axis=0); nn=nrm(np.stack([t[:,1],-t[:,0]],1)); N=np.stack([np.sin(an)[:,None]*nn[None,:,0],-np.cos(an)[:,None]*nn[None,:,0],np.broadcast_to(nn[None,:,1],r.shape)],-1); u=an*(np.abs(p[:,0]).max()*.9); g.grid(piece,X,np.stack(np.broadcast_arrays(u[:,None],l[None]),-1),np.broadcast_to(w,X.shape[:2]+(len(w),)),N=N)
BOWL=np.array([-.020,-.590,.8925])
def bowl():
    """mixing bowl on the counter (fixed to the root bone) with what is being stirred"""
    g=Gar('bowl'); w=one('Root'); lathe(g,'clay',BOWL,[(0,.004),(.050,.003),(.066,.000),(.070,.004),(.072,.011),(.086,.024),(.108,.050),(.124,.080),(.132,.104),(.137,.109),(.139,.114),(.1375,.1195),(.133,.121)],60,w,wob=.0008); lathe(g,'glaze',BOWL,[(.133,.121),(.129,.1185),(.1265,.112),(.121,.090),(.113,.068),(.100,.048)],60,w,wob=.0008)
    n,m=60,14; an=np.linspace(0,2*np.pi,n+1); r=np.linspace(0,.1165,m); a2,r2=an[:,None],r[None]; h=.074+.0040*np.sin(2*a2+r2*62)*(r2/.11)+.0025*np.sin(5*a2-r2*90+1)*(r2/.11)**2+.0030*np.exp(-(r2/.03)**2)*-1; X=np.stack([np.sin(a2)*r2,-np.cos(a2)*r2,h],-1)+BOWL; X[-1]=X[0]; g.grid('stew',X,np.stack([np.sin(a2)*r2,np.cos(a2)*r2],-1),np.broadcast_to(w,X.shape[:2]+(len(w),)),closed=True,out=np.broadcast_to(np.array([0,0,1.]),X.shape)); g.save()
def grip(s='r'):
    """handle that lies in the closed hand (rest pose): point in the palm, direction towards the little finger side, palm normal"""
    P={n:B.head[n+'_'+s] for n in ('hand','middle_01','index_01','pinky_01')}; f=nrm(P['middle_01']-P['hand']); a=nrm(P['index_01']-P['pinky_01']); n=nrm(np.cross(f,a))*(1 if s=='l' else -1); a=nrm(a-f*(a@f)); from acts import LADG as G; return P['hand']+(P['middle_01']-P['hand'])*.80+n*(.026+G['out'])+f*G['fwd'],nrm(-a+f*G['tilt']+n*G['lean']),n,f
def ladle():
    g=Gar('ladle'); c,d,n,f=grip(); w=one('hand_r'); n=nrm(n-d*(n@d)); LB=.205; UP=.125; k=26; t=np.linspace(-UP,LB-.018,k); bend=.010*ss(.10,.19,t); e=nrm(np.cross(d,n)); th=np.linspace(0,2*np.pi,11); r=np.interp(t,[-UP,-UP+.006,-.05,.05,.15,LB],[.0045,.0085,.0072,.0066,.0072,.0082]); C=c+d*t[:,None]-n*bend[:,None]; X=C[None]+(np.cos(th)[:,None,None]*n+np.sin(th)[:,None,None]*e)*r[None,:,None]; g.grid('handle',X,np.stack(np.broadcast_arrays((th*.0075)[:,None],t[None]),-1),np.broadcast_to(w,X.shape[:2]+(len(w),)),closed=True,out=X-C[None])
    # head: a deep oval spoon whose hollow looks to the palm side
    hc=c+d*(LB+.012)-n*.012; an=np.linspace(0,2*np.pi,25); rr=np.array([0,.012,.022,.030,.0335]); dp=np.array([.020,.0190,.0150,.0070,.0005]); 
    for nm,off,rv in (('spoon',.0,0),('hollow',.0034,1)): R_=rr*(1 if not rv else .93); X=np.stack([hc+(np.cos(an)[:,None]*d*1.22+np.sin(an)[:,None]*e)*r_-n*(q-off if rv else q) for r_,q in zip(R_,dp)],1); X=X if not rv else np.concatenate([X,X[:,-1:]*0+np.stack([hc+(np.cos(an)[:,None]*d*1.22+np.sin(an)[:,None]*e)*rr[-1]-n*dp[-1]],1)],1); u=np.stack([np.cos(an)[:,None]*np.r_[R_,rr[-1]][:X.shape[1]][None],np.sin(an)[:,None]*np.r_[R_,rr[-1]][:X.shape[1]][None]],-1); g.grid(nm,X,u+(np.array([0,.0]) if not rv else np.array([.0,0])),np.broadcast_to(w,X.shape[:2]+(len(w),)),closed=True,out=np.broadcast_to(-n if not rv else n,X.shape))
    np.savez(A+'/wip/ladle.npz',tip=hc-n*.012,grip=c,d=d,n=n); print('ladle tip',(hc-n*.012).round(3)); g.save()
if __name__=='__main__':
    for n in sys.argv[1:] or ('blouse','bodice','skirt','apron','extras','bowl','ladle'): globals()[n]()
