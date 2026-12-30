# hairs.py [m] : hair under the beret (part hair), and moustache, chin beard, brows and lashes with the 14 face shapes (part face). solid tapered locks (tent section) and flat cards, all with the picture hair.png -> wip/part_hair.npz, wip/part_face.npz, wip/morph_face.npz. m = light version for the phone (names with _m)
from face import *; from facelib import Head; from shapes import Lids,NAMES; from style import *
from scipy.interpolate import PchipInterpolator as PC
LT='m' in sys.argv[1:]; SUF='_m' if LT else ''; f=Face(); B=f.B; bi=B.bi; h=Head(); rng=np.random.default_rng(8); COL=102/1024.; mm=1e-3
Zs=np.load(A+'/wip/shapes.npz'); DS=Zs['D'].astype('f8'); assert list(Zs['names'])==NAMES
earv=(np.abs(f.cA[:,0])>69)&(f.cA[:,1]>-66)&(f.cA[:,2]<1722)&(f.cA[:,2]>1630); skull=BVH(f.co,f.T[~earv[f.T].any(1)]); skin=f.bvh
class Locks:
    def __init__(s): s.V=[];s.T=[];s.U=[];s.N=[];s.R=[];s.n=0;s.k=0;s.out_=0
    def add(s,P,w,h,up,col,soft=.45,twist=0.,v0=.0,v1=1.,shr=.96,flat=False,tag=0):
        """P (k,3) centre line, w (k,) width, h (k,) ridge height, up (k,3) outward direction, col picture column. flat: a card of two columns instead of the tent"""
        P=np.asarray(P,float); k=len(P); t_=nrm(np.gradient(P,axis=0)); up=nrm(np.broadcast_to(up,P.shape)); b=nrm(np.cross(t_,up)); n=np.cross(b,t_); a=np.linspace(0,1,k)*twist; b,n=b*np.cos(a)[:,None]+n*np.sin(a)[:,None],n*np.cos(a)[:,None]-b*np.sin(a)[:,None]; w=np.broadcast_to(np.asarray(w,float),(k,))[:,None]; g=lambda q:nrm(q*(1-soft)+up*soft); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; v=v0+(v1-v0)*l/l[-1]; uw=shr*(1. if flat or tag else (w[:,0]/w.max())**.72); u0=(col+.5-uw/2)*COL; u1=(col+.5+uw/2)*COL       # the picture gets narrower with the lock, otherwise the strands zigzag
        if rng.random()<.5 and col!=8: u0,u1=u1,u0
        if flat: X=np.stack([P-b*w/2,P+b*w/2],1).reshape(-1,3); N=np.repeat(g(n),2,0); U=np.stack([np.c_[np.full(k,u0),v],np.c_[np.full(k,u1),v]],1).reshape(-1,2); T=[q for i in range(k-1) for q in ((2*i,2*i+1,2*i+3),(2*i,2*i+3,2*i+2))]
        else:
            h=np.broadcast_to(np.asarray(h,float),(k,))[:,None]; sl=np.arctan2(2.4*h,w); X=np.stack([P-b*w/2,P+n*h,P+b*w/2],1).reshape(-1,3); N=np.stack([g(-b*np.sin(sl)+n*np.cos(sl)),g(n),g(b*np.sin(sl)+n*np.cos(sl))],1).reshape(-1,3); fu=lambda q:np.broadcast_to(q,(k,)); U=np.stack([np.c_[fu(u0),v],np.c_[fu((u0+u1)/2),v],np.c_[fu(u1),v]],1).reshape(-1,2); T=[]
            for i in range(k-1): j=3*i; T+=[(j,j+1,j+4),(j,j+4,j+3),(j+1,j+2,j+5),(j+1,j+5,j+4)]
        T=np.array(T); c=np.cross(X[T[:,1]]-X[T[:,0]],X[T[:,2]]-X[T[:,0]])
        if (c*N[T].mean(1)).sum()<0: T=T[:,::-1]
        if tag==0 and through_ear(P): s.out_+=1; return
        s.V.append(X); s.N.append(N[T]); s.U.append(U[T]); s.T.append(T+s.n); s.R.append(np.c_[np.tile(P[0],(len(X),1)),np.full(len(X),tag)]); s.n+=len(X); s.k+=1
    def out(s): return np.concatenate(s.V),np.concatenate(s.T),np.concatenate(s.U),np.concatenate(s.N),np.concatenate(s.R)
def wid(k,w,a=.70,b=.42): t=np.linspace(0,1,k); return w*np.minimum(1,a+(1-a)*t/.25)*(1-(1-b)*sstep(.42,1,t))
def hgt(k,h,r0=.55): t=np.linspace(0,1,k); return h*(r0+(1-r0)*sstep(0,.3,t))*(1-.65*sstep(.6,1,t))
def outside(P,m,b=None):
    """keeps points at least m outside the skin"""
    b=b or skin; q=P.reshape(-1,3); sd,L,F,_=b.signed(q,.3); return (q+b.fn[np.maximum(F,0)]*(np.clip(np.broadcast_to(m,P.shape[:-1]).ravel()-sd,0,.035))[:,None]).reshape(P.shape)
cyl=lambda an,r,z:np.stack([C0[0]+np.sin(an)*r,C0[1]-np.cos(an)*r,z+0*an],-1); outw=lambda an,dz=.2:nrm(np.stack([np.sin(an),-np.cos(an),0*an+dz],-1)); rad=math.radians
pick=lambda c,p:int(rng.choice(c,p=p))
# ------------------------------------------------------------------ hair under the beret
hair=Locks(); few=(lambda n:max(2,int(round(n*.62)))) if LT else (lambda n:n); K6,K5,KS,KF=(4,4,5,8) if LT else (5,5,8,11)          # points along a lock: back, thin ones, sides and temples, forelock
def few_pts(P,K,sg=2.2,keep=1.1):
    """finely sampled centre line P -> K points, more of them where it bends; gives the points and their place 0..1 on the line"""
    from scipy.ndimage import gaussian_filter1d as g1; Q=g1(P,sg,axis=0,mode='nearest'); Q[0],Q[-1]=P[0],P[-1]; d=np.diff(Q,axis=0); l=np.linalg.norm(d,axis=1); u=d/np.maximum(l,1e-9)[:,None]; tn=np.r_[0,np.arccos(np.clip((u[1:]*u[:-1]).sum(1),-1,1)),0]; m=np.r_[0,np.cumsum(l/l.sum()+keep*.5*(tn[1:]+tn[:-1]))]; tt=np.linspace(0,1,len(P)); t=np.interp(np.linspace(0,m[-1],K),m,tt); return np.stack([np.interp(t,tt,Q[:,i]) for i in range(3)],-1),t
NF=48
def through_ear(P):
    """a lock that dives into the ear and comes out again in its bowl would look like twigs there, one that ends on the jaw looks like a loose thread: both are left out (locks behind the ear and in front of it stay)"""
    if P[-1,2]<1.672 and abs(math.degrees(math.atan2(P[-1,0]-C0[0],-(P[-1,1]-C0[1]))))<88: return True
    t=np.linspace(0,1,len(P)); q=np.linspace(0,1,70); Q=np.stack([np.interp(q,t,P[:,i]) for i in range(3)],-1); sx=np.sign(Q[:,0].mean()); O=np.c_[np.full(70,sx*.2),Q[:,1:]]; d,F=skin.ray(O,np.tile([-sx,0.,0.],(70,1)),.2); X=O+np.array([-sx,0,0])*d[:,None]; an=np.arctan2(X[:,0]-C0[0],-(X[:,1]-C0[1])); ear=(F>=0)&(np.hypot(X[:,0]-C0[0],X[:,1]-C0[1])>R0(an,Q[:,2])+.0045)&(np.abs(np.degrees(an))>70)&(np.abs(np.degrees(an))<125)&(Q[:,2]<1.765)&(Q[:,2]>1.655); g=(Q[:,0]-X[:,0])*sx; return bool((ear&(g<-.0006)).sum()>1 and (ear&(g>.0004)).sum()>1)
def R0(an,z): return ring(skull,an,np.maximum(z,1.712))[0]
def lock(an,z,off,w,hh,col,up_dz=.2,tw=.3,m=.0035,free=0.,v0=.06):
    """an, z along the lock; off = distance from the skull (above the occiput) or from the hanging outline below it"""
    K=len(an); tk=np.linspace(0,1,K); t=np.linspace(0,1,NF); up_=lambda q:PC(tk,np.broadcast_to(np.asarray(q,float),(K,)))(t); an,z,off=up_(an),up_(z),up_(off); r=R0(an,z); hang=np.maximum(1.712-z,0); r=r-hang*(.155+free); P=outside(cyl(an,r+off,z),.0008+(m-.0008)*sstep(.04,.22,t)); P,ts=few_pts(P,K); w,hh=(np.interp(ts,tk,np.broadcast_to(np.asarray(q,float),(K,))) for q in (w,hh)); hair.add(P,w,hh,outw(np.interp(ts,t,an),up_dz)-np.outer(ts,[0,0,.35]),col,.45,rng.normal(0,tw),v0=v0); return P
for layer,cnt in ((0,few(22)),(1,few(22))):                          # back: down to the neck, the tips flick outwards
    for i in range(cnt):
        a0=rad(116+128*(i+rng.uniform(.15,.85))/cnt); s_=abs(math.degrees(a0)-180)/64; t=np.linspace(0,1,K6); z0=rim(a0)+.012-.012*layer; z1=(1.612 if layer==0 else 1.652)+.020*s_+rng.uniform(-.012,.014); z=z0-(z0-z1)*t**.95; an=a0+rad(rng.normal(0,5))*t+rad(6)*np.sin(t*rng.uniform(3.5,6)+rng.uniform(0,6.3))*t; of=.0025+(.004+.0055*layer)*sstep(.12,.5,t)+.004*np.sin(np.pi*t)+rng.uniform(.004,.017)*sstep(.62,1,t)**1.5; lock(an,z,of,wid(K6,rng.uniform(.019,.026),.8,.42),hgt(K6,rng.uniform(.0045,.0068),.3),pick([0,1,2,3,4],[.26,.24,.12,.22,.16]))
for sx in (-1,1):
    for i in range(few(16)):                                          # sides: from the temple back over the upper half of the ear
        q=(i+rng.uniform(.15,.85))/few(16); a0=58+50*q; a1=a0+(46-22*q)+rng.normal(0,4); t=np.linspace(0,1,KS); z0=rim(sx*rad(a0))+.012; z1=1.676+.030*(1-q)+rng.uniform(-.012,.012); z=z0-(z0-z1)*(.55*t+.45*t**1.9); an=sx*np.radians(a0+(a1-a0)*t**.9); ear=np.exp(-((np.degrees(np.abs(an))-97)/24)**2)*(1-sstep(1.742,1.800,z)); of=.0025+.0035*sstep(.1,.4,t)+.0175*ear+.0035*(i%2)*sstep(.2,.5,t)+rng.uniform(.0,.010)*sstep(.7,1,t); lock(an,z,of,wid(KS,rng.uniform(.016,.022),.8,.40),hgt(KS,rng.uniform(.0040,.0060),.3),pick([0,1,2,3,4],[.28,.24,.10,.22,.16]),m=.0045)
    for i in range(few(7)):                                           # in front of the ear, thin towards the cheek
        q=(i+rng.uniform(.2,.8))/few(7); a0=56+19*q; t=np.linspace(0,1,K5); z0=rim(sx*rad(a0))+.010; z1=1.712-.014*q+rng.uniform(-.008,.010); z=z0-(z0-z1)*t; an=sx*np.radians(a0+7*np.sin(t*2.2)*(1-.4*q)); lock(an,z,.0015+.0035*np.sin(np.pi*t)+rng.uniform(0,.003)*t,wid(K5,rng.uniform(.013,.018),.8,.35),hgt(K5,rng.uniform(.0028,.0042),.3),pick([0,1,3,4],[.32,.24,.26,.18]),m=.0016)
    for i in range(few(5)):                                           # loose locks that fall straight over the ear
        a0=rng.uniform(80,112); t=np.linspace(0,1,K5); z0=rim(sx*rad(a0))+.008; z1=rng.uniform(1.700,1.735); z=z0-(z0-z1)*t; an=sx*np.radians(a0+rng.uniform(-4,14)*t+3*np.sin(t*5)); lock(an,z,.004+.021*sstep(0,.55,t)*np.exp(-((np.degrees(np.abs(an))-95)/26)**2)+rng.uniform(.0,.008)*t**2,wid(K5,rng.uniform(.011,.016),.8,.35),hgt(K5,.0038,.3),pick([3,4,0],[.4,.35,.25]),m=.006)
for i in range(few(14)):                                              # thin wisps break the outline
    a0=rng.uniform(66,294); a0=rad(a0); t=np.linspace(0,1,K5); z0=rim(a0)+.004; L=rng.uniform(.07,.14); z=z0-L*t; an=a0+rad(rng.normal(0,12))*t+rad(7)*np.sin(t*5+rng.uniform(0,6))*t; lock(an,z,.004+.008*sstep(0,.7,t)+rng.uniform(.003,.013)*t**1.8,wid(K5,rng.uniform(.008,.013),.8,.5),hgt(K5,.0022,.3),1,m=.005,tw=.9)
# forelock on his left and a few fine hairs on the right, all from under the beret
FL=((9,.056,17,.0105,0,.0075),(15,.068,20,.0120,1,.0095),(22,.062,18,.0110,0,.0085),(29,.050,16,.0095,1,.0060),(12,.044,24,.0065,2,.0115),(36,.056,13,.0090,0,.0050),(-26,.034,-11,.0060,1,.0050),(-33,.042,-11,.0072,0,.0045),(-41,.048,-8,.0080,1,.0040))      # closed locks only: single loose hairs look like bent wires on the forehead
for a0,L,sw,w,cl,bw_ in (FL[:4]+FL[7:8] if LT else FL):
    t=np.linspace(0,1,64); a0=rad(a0+rng.uniform(-1,1)); z0=rim(a0)+.013; L+=.012; z=z0-L*(t-.10*np.sin(np.pi*t)*t); an=a0+rad(sw)*(sstep(.12,.95,t)**1.15)-rad(3.5)*np.sin(np.pi*np.clip((t-.1)/.6,0,1))*np.sign(sw); r_,_=ring(skin,an,z); P=cyl(an,r_+.0012+bw_*np.sin(np.pi*np.clip((t-.10)/.90*.90,0,1))**1.5,z); P=outside(P,.0006+.0008*sstep(.06,.24,t)); P,ts=few_pts(P,KF,3.); hair.add(P,w*np.interp(ts,[0,.25,.6,1],[1,1,.80,.22]),np.interp(ts,np.linspace(0,1,24),hgt(24,.0024,.8)),outw(np.interp(ts,t,an),.35),cl,.55,rng.normal(0,.45),v0=.16)
# temples: locks that come from under the beret and are swept back over the ear, so that no bare painted patch is left between forelock and side hair
rng_,rng=rng,np.random.default_rng(31)
for sx in (-1,1):
    for i in range(few(11)):
        q=(i+rng.uniform(.25,.75))/few(11); a0=(26 if sx>0 else 31)+(34 if sx>0 else 30)*q; t=np.linspace(0,1,NF); z0=rim(sx*rad(a0))+.013; z1=1.744-.012*q+rng.uniform(-.008,.008); z=z0-(z0-z1)*(.62*t+.38*t**1.6); an=sx*np.radians(a0+(19-3*q+rng.normal(0,2.5))*t**1.15); r_,_=ring(skin,an,z); P=cyl(an,r_+.0014+(.0030+.0018*(i%2))*np.sin(np.pi*np.clip(t*.92,0,1)),z); P=outside(P,.0006+.0010*sstep(.06,.24,t)); P,ts=few_pts(P,KS-1); fw=lambda q:np.interp(ts,np.linspace(0,1,24),q); hair.add(P,fw(wid(24,rng.uniform(.0125,.0170),.85,.34)),fw(hgt(24,rng.uniform(.0024,.0034),.5)),outw(np.interp(ts,t,an),.3),pick([0,1,2,3,4],[.28,.24,.12,.20,.16]),.5,rng.normal(0,.22),v0=.10)
rng=rng_
# dark sheet behind the hanging locks, its lower edge runs out in single strands
ns_=9 if LT else 14; az=np.radians(np.linspace(103,257,ns_+1)); zz=np.array([1.792,1.755,1.720,1.688,1.655,1.622]); AN,ZZ=np.meshgrid(az,zz); rr=R0(AN,ZZ)-np.maximum(1.712-ZZ,0)*.16+.0015; G=outside(cyl(AN,rr,ZZ),.002); n,m=AN.shape; i=np.arange(n*m).reshape(n,m); X=G.reshape(-1,3); N1=outw(AN,.1).reshape(-1,3); T1,U1=[],[]; vv=np.array([.04,.22,.42,.60,.80,.99])
for b_ in range(m-1):
    u0,u1=((b_%3)+.02)*COL,((b_%3)+.98)*COL; u0,u1=(u1,u0) if b_%2 else (u0,u1)
    for a_ in range(n-1): q=[i[a_,b_],i[a_,b_+1],i[a_+1,b_+1],i[a_+1,b_]]; uq=[(u0,vv[a_]),(u1,vv[a_]),(u1,vv[a_+1]),(u0,vv[a_+1])]; T1+=[(q[0],q[1],q[2]),(q[0],q[2],q[3])]; U1+=[(uq[0],uq[1],uq[2]),(uq[0],uq[2],uq[3])]
T1,U1=np.array(T1),np.array(U1); c=np.cross(X[T1[:,1]]-X[T1[:,0]],X[T1[:,2]]-X[T1[:,0]])
if (c*N1[T1].mean(1)).sum()<0: T1,U1=T1[:,::-1],U1[:,::-1]
V,T,U,N,_=hair.out(); T=np.concatenate([T,T1+len(V)]); U=np.concatenate([U,U1]); N=np.concatenate([N,N1[T1]]); V=np.concatenate([V,X]); W=np.zeros((len(V),len(B.bones))); W[:,bi['head']]=1; MAT=dict(material='bruno_hair',tex='hair.png',alpha='MASK',cut=.42,double=True,rough=.90); save_part('hair'+SUF,V,T,U,N,W,**MAT); print('hair locks',hair.k,'left out at the ears',hair.out_)
# ------------------------------------------------------------------ moustache, chin beard, brows: tag 1, 2, 3 (the brows lie on the underside of the ridge over the eyes: they get normals that look forward, else a high sun leaves them black)
fa=Locks(); front=lambda x,z:(lambda r:np.where(r[1]>=0,-.4+r[0],-.12))(skin.ray(np.stack([x,0*x-.4,z],-1),np.tile([0,1.,0],(np.size(x),1)),.6))
gs=np.array([0,.10,.24,.40,.56,.72,.86,1.]); gx=np.array([-2.6,5.4,15.0,24.5,34.5,43.5,50.0,53.0]); gz=np.array([1669.0,1668.6,1666.4,1663.4,1662.6,1666.4,1673.6,1681.5]); ht=np.array([7.0,8.2,8.8,8.2,6.6,4.4,2.6,1.2]); gy=np.array([2.2,3.4,4.6,5.8,7.5,10.5,14.0,16.0])       # the waxed line: x, z, height, distance from the skin (mm)
Gx,Gz,Gh,Gy=(PC(gs,q) for q in (gx,gz,ht,gy)); sg=np.linspace(0,1,60); ysk=front(Gx(sg)*mm,Gz(sg)*mm); yl=ysk*1e3-Gy(sg); yl=np.minimum(yl,np.interp(sg,[0,.45,.7,1],[-167,-151,-141,-137])); from scipy.ndimage import gaussian_filter1d as gf; yl=gf(yl,2.5,mode='nearest'); Yl=lambda s:np.interp(s,sg,yl)
KM=5 if LT else 8
for sx in (-1,1):
    M=[]                                                              # s0, s1, place over the height, layer
    for row,(cnt,l_) in enumerate(((5,0.),(5,1.),(3,2.))):
        cnt=max(2,cnt-1) if LT else cnt
        for i in range(cnt): q=(i+.5+rng.uniform(-.25,.25))/cnt; M.append((.40*q*(1-.15*row),min(1.,.62+.42*q+rng.uniform(-.05,.05)),rng.uniform(-.8,.8) if row else np.interp(q,[0,1],[.75,-.75]),l_))
    for s0,s1,p,l_ in M+[(.30,1.,.35,2.2),(.42,1.,-.25,2.4)]:
        t=np.linspace(0,1,KM); s=s0+(s1-s0)*t; root=1-sstep(0,.28,t); x=Gx(s)*mm; hh_=Gh(s)*mm; z=Gz(s)*mm+p*.5*hh_*(1-.55*sstep(.5,1,s))+.0024*root*(1 if p>-.3 else .35); y=Yl(s)*mm-(l_*.0011)*(1-root)*np.interp(s,[0,.6,1],[1,.8,.1]); ys=front(x,z); y=np.minimum(y*(1-root)+(ys+.0006)*root,ys+.0006); P=np.stack([sx*x,y,z],-1); up=nrm(np.stack([sx*np.interp(s,[0,.4,1],[.15,.75,.9]),-np.ones(KM),np.interp(s,[0,.5,1],[.25,.15,.0])+.3*p],-1)); fa.add(P,np.interp(s,[0,.4,.7,.88,1],[.0066,.0066,.0050,.0032,.0012])*(1-.45*root),np.interp(s,[0,.5,.9,1],[.0021,.0026,.0015,.0005])*(1-.75*root),up,6 if rng.random()<.62 or s1>.97 else pick([0,1],[.6,.4]),.32,rng.normal(0,.12)*sx,v0=.0,tag=1)
KC=4 if LT else 5; tip=np.array([.0012,-.1665,1.5835])
for row,(cnt,z0,dz) in enumerate(((7,1.6100,.026),(8,1.6175,.031),(7,1.6245,.033),(6,1.6305,.031))):      # chin: rows from below upwards, all run to one soft point
    cnt=max(3,int(cnt*.7)) if LT else cnt
    for i in range(cnt):
        q=((i+.5+rng.uniform(-.25,.25))/cnt*2-1); x0=q*(.0125-.0016*row); z=max(z0+rng.uniform(-.0024,.0024)-.0055*q*q,1.6092); y0=front(np.array([x0]),np.array([z]))[0]; p0=np.array([x0,y0+.0006,z]); t=np.linspace(0,1,KC); L=dz+rng.uniform(-.004,.005); end=np.array([x0*.34+tip[0]+rng.normal(0,.0011),tip[1]+.0052-.0026*row+rng.normal(0,.0010),max(z-L*1.12,tip[2]+rng.uniform(0,.007)+.004*abs(q))]); mid=np.array([x0*.92,min(y0-.0036-.0010*row,-.158-.0018*row),z-.45*L]); P=np.outer((1-t)**2,p0)+np.outer(2*t*(1-t),mid)+np.outer(t**2,end); ys=front(P[:,0],P[:,2]); P[1:,1]=np.minimum(P[1:,1],np.where(P[1:,2]>1.606,ys[1:]-.0012,9)); fa.add(P,wid(KC,rng.uniform(.0068,.0090)*(1-.10*row),.45,.30),hgt(KC,rng.uniform(.0022,.0030),.12),nrm(np.c_[P[:,0]*45,-np.ones(KC),np.interp(t,[0,1],[.1,-.15])]),pick([0,1,3,4],[.34,.26,.24,.16]),.38,rng.normal(0,.25),v0=.0,tag=2)
st_=rng.bit_generator.state                                           # locks with the flat side to the left and right close the beard in profile (own random numbers, so that the brows stay as they are)
for sx in (-1,1):
    for j,(z0,xw) in enumerate(((1.6112,.0062),(1.6150,.0078)) if LT else ((1.6100,.0050),(1.6120,.0064),(1.6150,.0078),(1.6200,.0084))):
        x0=sx*xw; y0=front(np.array([x0]),np.array([z0]))[0]; q=j/(1 if LT else 3); t=np.linspace(0,1,KC); end=np.array([sx*.0021,tip[1]+.0058-.0062*q,tip[2]+.0045-.0030*q]); p0=np.array([x0,y0+.0008,z0+.0006]); mid=np.array([sx*xw*.95,min(y0-.0020-.0030*q,-.1525-.0060*q),z0-.0075]); P=np.outer((1-t)**2,p0)+np.outer(2*t*(1-t),mid)+np.outer(t**2,end)
        fa.add(P,wid(KC,.0098 if LT else .0082,.60,.34),hgt(KC,.0016,.2),nrm(np.array([[sx*1.,-.22,-.05]])),(0,3,1,4)[j],.40,0.,v0=.0,tag=2)
rng.bit_generator.state=st_
for i in range(4 if LT else 7):                                       # small tuft below the lower lip
    q=((i+.5)/(4 if LT else 7)*2-1); x0=q*.0052; z=1.6465-.0012*abs(q); y0=front(np.array([x0]),np.array([z]))[0]; t=np.linspace(0,1,4); zz_=z-.0125*t; ys=front(x0*(1-.55*t),zz_); P=np.stack([x0*(1-.55*t),ys-.0022*np.sin(np.pi*np.clip(t*1.2,0,1))-.0006*t+.0004*(t==0),zz_],-1); fa.add(P,wid(4,.0050,.7,.4),hgt(4,.0014,.2),nrm(np.c_[P[:,0]*30,-np.ones(4),0*t+.1]),pick([3,0],[.5,.5]),.45,rng.normal(0,.2),v0=.0,tag=2)

KB=3
for sx in (1,-1):
    bx,bz=BROW[sx]; bz=np.array(bz)+(1.0 if sx>0 else .6); xi,xo=bx[0]-.5,bx[-1]+1.5; rows=((15,-.62),(16,-.05),(14,.55)) if not LT else ((9,-.45),(9,.35))
    for cnt,dz in rows:
        for i in range(cnt):
            tb=(i+rng.uniform(.15,.85))/cnt*.97; d_=dz+rng.normal(0,.13); xa=xi+(xo-xi)*tb; za=np.interp(xa,bx,bz)+d_*np.interp(tb,*BTH); p,n=f.at(sx*xa,za); p,n=p[0],n[0]; an=rad(np.interp(tb,[0,.13,.26,.44,.61,.77,.92],[76,50,27,9,-6,-22,-36])-24*d_+rng.normal(0,5)); d=np.array([sx*math.cos(an),0,math.sin(an)]); d=nrm(d-n*(d@n)); L=rng.uniform(.0088,.0125)*np.interp(tb,[0,.15,.6,1],[.80,1,1.05,.80]); t=np.linspace(0,1,KB); lift=math.tan(rad(rng.uniform(7,17))); P=p-n*.0005+d*(L*t)[:,None]+n*(L*lift*t*(1-.42*t))[:,None]; P=outside(P,np.array([-.0008,.0005,.0007])); fa.add(P,wid(KB,rng.uniform(.0050,.0066),.95,.75),0,n,8,.55,0,v0=.06,flat=True,tag=3)
# loose hairs (flat cards, own random numbers): they hide the blunt inner ends of the moustache and join the tuft and the chin beard, so that neither looks stuck on
rng=np.random.default_rng(64); KL=3 if LT else 4
for sx in (-1,1):
    for s0,s1,p,l_ in (((.02,.36,.45,3.6),(.05,.42,-.55,3.9)) if LT else ((.00,.30,.75,3.4),(.02,.36,.20,3.9),(.05,.42,-.35,4.1),(.12,.55,-.95,3.0))):
        t=np.linspace(0,1,KL); s=s0+(s1-s0)*t; root=1-sstep(0,.40,t); x=Gx(s)*mm+.0016*root; z=Gz(s)*mm+p*.5*Gh(s)*mm+.0020*root; ys=front(x,z); y=np.minimum((Yl(s)*mm-l_*.0011)*(1-root)+(ys-.0002)*root,ys-.0002); fa.add(np.stack([sx*x,y,z],-1),np.array([.0062,.0070,.0062,.0042])[:KL] if KL==4 else np.array([.0064,.0072,.0046]),0,nrm(np.stack([sx*.35+0*t,-1+0*t,.25+0*t],-1)),(3,4,3,5)[rng.integers(3)],.6,rng.normal(0,.1)*sx,v0=.02,flat=True,tag=1)
for i in range(4 if LT else 7):
    m_=4 if LT else 7; q=((i+.5)/m_*2-1); x0=q*.0105; t=np.linspace(0,1,KL); z0=1.6370-.0135*abs(q)**1.4+rng.uniform(-.001,.001); z=z0-(.024-.004*abs(q)+rng.uniform(0,.004))*t; x=x0*(1-.30*t); zs=np.maximum(z,1.6085); ys=front(x,zs); y=ys-.0004-(.0058-.0016*abs(q))*sstep(.10,.75,t); fa.add(np.stack([x,y,z],-1),np.array([.0036,.0066,.0062,.0042])[:KL] if KL==4 else np.array([.0068,.0092,.0054]),0,nrm(np.stack([x*40,-1+0*t,.05+0*t],-1)),(3,4)[i%2],.6,rng.normal(0,.12),v0=.03,flat=True,tag=2)
# ------------------------------------------------------------------ all of them follow the skin
V,T,U,N,R=fa.out(); tag=R[:,3].astype(int); b3=tag[T].min(1)==3; N[b3]=nrm(N[b3]*np.array([.9,.9,.2])+np.array([0,-.12,0])); M=np.zeros((14,len(V),3)); sv=np.unique(h.T[h.isl==1]); lowlip=(h.co[:,2]<1.6592)&(np.abs(h.co[:,0])<.0236)
def at_skin(P,vs=None):
    """movement of the skin at the points of the skin next to P"""
    L,F,D,b=skin.near(P); t=skin.T[F]; return (DS[:,t]*b[None,:,:,None]).sum(2)
def soft(P,ok,s0,far=.45):
    """movement averaged over the skin round P"""
    from scipy.spatial import cKDTree; v=sv[ok[sv]]; tr=cKDTree(h.co[v]); d,_=tr.query(P); o=np.zeros((14,len(P),3))
    for i,p in enumerate(P): sg_=s0+far*max(d[i]-.004,0); j=np.array(tr.query_ball_point(p,d[i]+2.2*sg_)); w=np.exp(-.5*((h.co[v[j]]-p)**2).sum(1)/sg_**2); o[:,i]=(DS[:,v[j]]*(w/w.sum())[None,:,None]).sum(1)
    return o
m=tag==1; M[:,m]=soft(V[m],~lowlip&(h.co[:,1]<-.06),.0055)
tp=sstep(.022,.053,np.abs(V[m,0])); M[NAMES.index('smile'),m,2]+=.0060*tp; M[NAMES.index('frown'),m,2]-=.0035*tp                       # the waxed tips lift with a smile and sink with a frown
ch=sv[(np.abs(h.co[sv,0])<.013)&(h.co[sv,2]>1.608)&(h.co[sv,2]<1.634)&(h.co[sv,1]<-.14)]; ci=np.flatnonzero(tag==2)
for k in range(14):
    a,b_=h.co[ch],h.co[ch]+DS[k,ch]; ca,cb=a.mean(0),b_.mean(0); u,_,vt=np.linalg.svd((a-ca).T@(b_-cb)); d=np.sign(np.linalg.det(vt.T@u.T)); Rk=vt.T@np.diag([1,1,d])@u.T; M[k,ci]=(V[ci]-ca)@Rk.T+cb-V[ci]
loc=at_skin(R[ci,:3]); w=np.exp(-(np.linalg.norm(V[ci]-R[ci,:3],axis=1)/.007)**2)*.85; w=np.where(R[ci,2]>1.640,np.maximum(w,.8),w); M[:,ci]=M[:,ci]*(1-w)[None,:,None]+loc*w[None,:,None]
bw=tag==3; M[:,bw]=at_skin(R[bw,:3])
# lashes: base on the visible edge of the lid, the hairs turn with the lid
lv,lt,lu,ln,lm=[],[],[],[],[]; o=len(V)
for sd in 'lr':
    sx=1 if sd=='l' else -1; o_=h.lid[sd]; L=Lids(h,sd); j=np.flatnonzero(L.n==3); mid=L.pu+L.pl
    for up,nc in ((1,6 if LT else 11),):                                # upper lashes only: lower ones look like make-up on him
        q=j[(L.up[j] if up else ~L.up[j])]; a,b_=j[np.argmin(L.t[j])],j[np.argmax(L.t[j])]; q=np.unique(np.r_[q,a,b_]); q=q[np.argsort(L.t[q])]; vi=L.i[q]; tt=L.t[q]; s=np.linspace(.10 if up else .30,.995 if up else .93,nc); ts=tt[0]+(tt[-1]-tt[0])*s; k=np.clip(np.searchsorted(tt,ts)-1,0,len(tt)-2); fr=(ts-tt[k])/(tt[k+1]-tt[k]); lin=lambda X:X[...,vi[k],:]*(1-fr)[:,None]+X[...,vi[k+1],:]*fr[:,None]; base=lin(h.co); mv=lin(DS)
        ln_=(np.interp(s,[0,.2,.55,.85,1],[.0026,.0046,.0062,.0068,.0052]) if up else np.interp(s,[0,.5,1],[.0012,.0021,.0020])); fan=np.interp(s,[0,.35,1],[-.35,-.05,.85]); out=nrm(np.outer(fan,o_['e1'])*1.+o_['e3'][None]*1.+o_['e2'][None]*(-.10 if up else -.62)); cur=np.outer(np.ones(nc),o_['e2'])*(1. if up else -.25); rows=[base-out*.0012,base+out*(ln_*.52)[:,None]+cur*(ln_*.10)[:,None],base+out*(ln_*.93)[:,None]+cur*(ln_*.42)[:,None]]; rows=rows if up else [rows[0],rows[2]]; X=np.stack(rows,1); nr=X.shape[1]; vv=(np.array([.02,.52,.97]) if nr==3 else np.array([.10,.92])); U_=np.stack([np.repeat((9.03+.94*s)*COL,nr),np.tile(vv,nc)],-1); T_=[z_ for i in range(nc-1) for r_ in range(nr-1) for z_ in ((nr*i+r_,nr*i+r_+1,nr*(i+1)+r_+1),(nr*i+r_,nr*(i+1)+r_+1,nr*(i+1)+r_))]; T_=np.array(T_); X_=X.reshape(-1,3); nn=nrm(o_['e2']*.75+o_['e3']*.65) if up else nrm(o_['e3']+o_['e2']*.3); mo=np.zeros((14,)+X.shape)
        for kk in range(14):
            nb=base+mv[kk]; ph0,ph1=h.pol(o_,base)[1],h.pol(o_,nb)[1]; dph=ph1-ph0; e1=o_['e1']; Y=X-base[:,None]; c_,s_=np.cos(dph)[:,None,None],np.sin(dph)[:,None,None]; ax=-e1; Yr=Y*c_+np.cross(ax,Y)*s_+(Y@ax)[...,None]*ax*(1-c_); chk=h.pol(o_,o_['c']+o_['r']*(o_['e3']*math.cos(.2)+o_['e2']*math.sin(.2)))[1]
            Y2=Y*c_-np.cross(ax,Y)*s_+(Y@ax)[...,None]*ax*(1-c_); test=np.array([o_['e3']]); up_=lambda Q_:Q_@o_['e2']; A1=np.cross(ax,o_['e3'])@o_['e2']; Yr=Yr if A1>0 else Y2; mo[kk]=nb[:,None]+Yr-X
        lv.append(X_); lt.append(T_+o); lu.append(U_[T_]); ln.append(np.tile(nn,(len(T_),3,1))); lm.append(mo.reshape(14,-1,3)); o+=len(X_)
V,T,U,N,M=np.concatenate([V]+lv),np.concatenate([T]+lt),np.concatenate([U]+lu),np.concatenate([N]+ln),np.concatenate([M]+lm,1); W=np.zeros((len(V),len(B.bones))); W[:,bi['head']]=1; MAT['cut']=.40; save_part('face'+SUF,V,T,U,N,W,**MAT); np.savez_compressed(A+f'/wip/morph_face{SUF}.npz',names=np.array(NAMES),D=M.astype('f4')); print('face hair: locks and cards',fa.k,'largest movement mm',{n:round(float(np.linalg.norm(M[i],axis=1).max()*1e3),1) for i,n in enumerate(NAMES)})
