# pose toolbox for the pair, numpy only (no bpy): skeletons, poses, inverse kinematics, legs/hands of the person, legs/tail/ears of the dog
# figure space of both: x = own left, -y = forward, z = up. pitch > 0 nose down, yaw > 0 to the own left, roll > 0 lean to the own left (degrees)
import math, numpy as np
I3=np.eye(3); X,Y,Z=I3
def unit(v): v=np.asarray(v,float); n=np.linalg.norm(v); return v/n if n>1e-12 else v
def rot(axis,deg):
    a=unit(axis); t=math.radians(deg); c,s=math.cos(t),math.sin(t); K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]); return I3*c+s*K+(1-c)*np.outer(a,a)
def ypr(yaw=0.,pitch=0.,roll=0.): return rot(Z,yaw)@rot(X,pitch)@rot(Y,roll)
def frame(d,n): d=unit(d); n=np.asarray(n,float); n=unit(n-d*(n@d)); return np.stack([d,n,np.cross(d,n)],1)
def align(d0,n0,d1,n1): return frame(d1,n1)@frame(d0,n0).T
def rv(R):
    """rotation vector of a matrix"""
    c=(np.trace(R)-1)/2; c=max(-1.,min(1.,c)); a=math.acos(c); w=np.array([R[2,1]-R[1,2],R[0,2]-R[2,0],R[1,0]-R[0,1]]); s=np.linalg.norm(w)
    return w*.5 if s<1e-9 else w/s*a
def rexp(w): a=np.linalg.norm(w); return I3 if a<1e-9 else rot(w/a,math.degrees(a))
def slerp(A,B,t): return A@rexp(rv(A.T@B)*t)
def twist(R,axis):
    a=unit(axis); q=[math.sqrt(max(0,1+R[0,0]+R[1,1]+R[2,2]))/2]; w=rv(R); ang=np.linalg.norm(w); v=w/ang*math.sin(ang/2) if ang>1e-9 else w*0; return (math.degrees(2*math.atan2(a@v,math.cos(ang/2)))+180)%360-180
def lerp(a,b,t): return a+(b-a)*t
def ease(t): t=min(1.,max(0.,t)); return t*t*(3-2*t)
def smooth(t): t=min(1.,max(0.,t)); return t*t*t*(t*(t*6-15)+10)
def wave(u,k=1,ph=0.): return math.sin(2*math.pi*(k*u+ph))
def pulse(u,at,w): d=(u-at+.5)%1-.5; return math.exp(-(d/w)**2)
class Curve:
    """smooth curve through (time, value) keys, monotone cubic, values may be tuples; flat outside"""
    def __init__(s,keys):
        s.t=np.array([k[0] for k in keys],float); s.v=np.stack([np.atleast_1d(np.asarray(k[1],float)) for k in keys]); h=np.diff(s.t)[:,None]; d=np.diff(s.v,axis=0)/h; m=np.zeros_like(s.v)
        for i in range(1,len(keys)-1):
            a,b=d[i-1],d[i]; w1,w2=2*h[i]+h[i-1],h[i]+2*h[i-1]; ok=a*b>0; m[i]=np.where(ok,(w1+w2)/(w1/np.where(ok,a,1)+w2/np.where(ok,b,1)),0)
        s.m=m
    def __call__(s,t):
        if t<=s.t[0]: r=s.v[0]
        elif t>=s.t[-1]: r=s.v[-1]
        else: i=int(np.searchsorted(s.t,t,side='right')-1); h=s.t[i+1]-s.t[i]; u=(t-s.t[i])/h; r=(2*u**3-3*u*u+1)*s.v[i]+(u**3-2*u*u+u)*h*s.m[i]+(3*u*u-2*u**3)*s.v[i+1]+(u**3-u*u)*h*s.m[i+1]
        return float(r[0]) if len(r)==1 else r
class Skel:
    def __init__(s,D,pre):
        s.names=[str(n) for n in D[pre+'bones']]; s.ix={n:i for i,n in enumerate(s.names)}; pa=D[pre+'par']; s.par={n:(s.names[pa[i]] if pa[i]>=0 else None) for i,n in enumerate(s.names)}; s.P0={n:D[pre+'head'][i].astype(float) for i,n in enumerate(s.names)}; s.T0={n:D[pre+'tail'][i].astype(float) for i,n in enumerate(s.names)}; s.fr={n:D[pre+'fr'][i] for i,n in enumerate(s.names)} if pre+'fr' in D else {}
    def len(s,a,b): return float(np.linalg.norm(s.P0[a]-s.P0[b]))
    def pose(s): return Pose(s)
class Pose:
    """D[bone] = turn of the bone against its rest orientation in figure space, t = extra shift"""
    def __init__(p,sk): p.s=sk; p.d={}; p.t={}
    def D(p,n):
        while n is not None:
            if n in p.d: return p.d[n]
            n=p.s.par[n]
        return I3
    def Dp(p,n): return p.D(p.s.par[n]) if p.s.par[n] else I3
    def pos(p,n): a=p.s.par[n]; r=p.s.P0[n].copy() if a is None else p.pos(a)+p.D(a)@(p.s.P0[n]-p.s.P0[a]); return r+p.t[n] if n in p.t else r
    def at(p,n,x0): return p.pos(n)+(np.asarray(x0,float)-p.s.P0[n])@p.D(n).T
    def set(p,n,R): p.d[n]=R; return p
    def add(p,n,R): p.d[n]=p.Dp(n)@R; return p
    def move(p,n,v): p.t[n]=p.t.get(n,0)+np.asarray(v,float); return p
    def aim(p,n,to0,d,side0=X,side=X): p.d[n]=align(np.asarray(to0)-p.s.P0[n],side0,d,side); return p
    def ik(p,a,b,end0,target,pole,n0=None):
        s=p.s; A=p.pos(a); end0=np.asarray(end0,float); L1=np.linalg.norm(s.P0[b]-s.P0[a]); L2=np.linalg.norm(end0-s.P0[b]); v=np.asarray(target,float)-A; d=np.linalg.norm(v); far=d>(L1+L2)*.9995; w=v/d; d=min(max(d,abs(L1-L2)*1.001),(L1+L2)*.9995)
        x=(L1*L1-L2*L2+d*d)/(2*d); h=math.sqrt(max(L1*L1-x*x,1e-12)); pl=np.asarray(pole,float); pl=unit(pl-w*(pl@w)); M=A+w*x+pl*h; T=A+w*d; u0,f0=unit(s.P0[b]-s.P0[a]),unit(end0-s.P0[b]); n0=unit(np.cross(u0,f0)) if n0 is None else unit(n0); u,f=unit(M-A),unit(T-M); n=unit(np.cross(u,f)); p.d[a]=align(u0,n0,u,n); p.d[b]=align(f0,n0,f,n); return M,not far
    def mats(p):
        """(bones,3,4): figure space rest -> posed"""
        s=p.s; o=np.empty((len(s.names),3,4)); W={}; T={}
        for i,n in enumerate(s.names):
            a=s.par[n]; W[n]=p.d.get(n,W[a] if a else I3); T[n]=(s.P0[n] if a is None else T[a]+W[a]@(s.P0[n]-s.P0[a]))+p.t.get(n,0); o[i,:,:3]=W[n]; o[i,:,3]=T[n]-W[n]@s.P0[n]
        return o
def bend(p,chain,R,share=None):
    share=share or [1/len(chain)]*len(chain); w=rv(R)
    for n,k in zip(chain,share): p.add(n,rexp(w*k))
# ---------------------------------------------------------------- person
FING=('index','middle','ring','pinky'); SPINE=['spine_01','spine_02','spine_03']
def palm(sk,s):
    w,m,i,l=(sk.P0[n+'_'+s] for n in ('hand','middle_01','index_01','pinky_01')); f=unit(m-w); a=unit(i-l); n=unit(np.cross(f,a))*(1 if s=='l' else -1); return f,n,a
def leg(p,s,ball,yaw,heel=0.,toe=0.,knee=0.,roll=0.):
    sk=p.s; o=1 if s=='l' else -1; R=rot(Z,yaw)@rot(Y,roll); b=sk.P0['ball_'+s]; t=np.array([ball[0],ball[1],b[2]+ball[2]]); Rf=R@rot(X,heel); a=t+Rf@(sk.P0['foot_'+s]-b); ok=p.ik('thigh_'+s,'calf_'+s,sk.P0['foot_'+s],a,rot(Z,o*knee)@np.array([0,-1,.3])); p.set('foot_'+s,Rf); p.set('ball_'+s,R@rot(X,-toe)); return ok[1]
def hand_R(sk,s,fing,palm_n): f,n,_=palm(sk,s); return align(f,n,fing,palm_n)
def set_hand(p,s,R,share=.55): c=unit(p.s.P0['hand_'+s]-p.s.P0['lowerarm_'+s]); Df=p.D('lowerarm_'+s); tw=twist(Df.T@R,c); p.set('lowerarm_'+s,Df@rot(c,tw*share)); p.set('hand_'+s,R); return tw
FAN0,FANR=(21.1,5.8,-4.7,-12.2),(7.,2.5,.5,2.0)
def fingers(p,s,curl,spread=0.,thumb=(0,0,0),fan=1.):
    sk=p.s; f,n,a=palm(sk,s); o=1 if s=='l' else -1
    for k,g in enumerate(FING):
        q=curl[g] if isinstance(curl,dict) else curl
        for j in (1,2,3):
            b='%s_%02d_%s'%(g,j,s); d=unit(sk.T0[b]-sk.P0[b]); R=rot(np.cross(d,n),q[j-1])
            if j==1: R=rot(n,o*(spread*(1.2,.3,-.6,-1.6)[k]+min(1.,(1-fan)/.62)*(FANR[k]-FAN0[k])))@R
            p.add(b,R)
    t=unit(sk.P0['thumb_03_'+s]-sk.P0['thumb_01_'+s]); inward=unit(np.cross(t,unit(n*.8+f*.3-a*.5))); up=unit(np.cross(t,n)); up=up if np.cross(up,t)@n<0 else -up
    p.add('thumb_01_'+s,rot(up,thumb[3] if len(thumb)>3 else 0)@rot(inward,thumb[0])); p.add('thumb_02_'+s,rot(inward,thumb[1])); p.add('thumb_03_'+s,rot(inward,thumb[2]))
RELAX=dict(index=(8,14,8),middle=(14,18,10),ring=(18,21,12),pinky=(20,22,12))
def torso(p,pel,pr,sp,head,clav=(0,0,0,0),neck=.5):
    p.move('pelvis',pel); p.set('pelvis',ypr(*pr)); bend(p,SPINE,ypr(*sp),(.3,.35,.35)); H=ypr(*head); p.set('neck_01',slerp(p.D('spine_03'),H,neck)); p.set('head',H); p.add('clavicle_l',rot(Y,-clav[0])@rot(Z,-clav[2])); p.add('clavicle_r',rot(Y,clav[1])@rot(Z,clav[3]))
def arm_down(p,s,abd,fwd,elbow,turn):
    o=1 if s=='l' else -1; sk=p.s; C=slerp(I3,p.D('spine_03'),.35); u=C@rot(Y,-o*abd)@rot(X,-fwd)@-Z; n=C@rot(Z,-o*turn)@-X; n=unit(n-u*(n@u)); f=rot(n,elbow)@u
    u0=unit(sk.P0['lowerarm_'+s]-sk.P0['upperarm_'+s]); f0=unit(sk.P0['hand_'+s]-sk.P0['lowerarm_'+s]); n0=unit(np.cross(u0,f0)); p.set('upperarm_'+s,align(u0,n0,u,n)); p.set('lowerarm_'+s,align(f0,n0,f,n)); return f,n
# ---------------------------------------------------------------- dog
PAW=dict(fpaw=np.array([(-.080,-.0294),(-.061,-.0352),(-.058,-.0357),(-.010,-.0359),(.000,-.0348),(.010,-.0300),(.0175,-.0150)]),hpaw=np.array([(-.091,-.0334),(-.073,-.0385),(-.067,-.0397),(-.012,-.0398),(.000,-.0362),(.0102,-.0251),(.0140,-.0139)])); _ROLL={}
def roll_(n,toe):
    k=(n[:4],round(float(toe),2))
    if k not in _ROLL:
        O=PAW[n[:4]]; R2=lambda d:np.array([[math.cos(math.radians(d)),-math.sin(math.radians(d))],[math.sin(math.radians(d)),math.cos(math.radians(d))]]); g=O[:,1].min(); x=np.zeros(2); m=max(1,int(abs(toe)/1.5)); h=toe/m
        for i in range(m): q=x+O@R2(i*h).T; c=q[q[:,1].argmin()]; x=c+R2(h)@(x-c)
        x[1]+=g-(x+O@R2(toe).T)[:,1].min(); _ROLL[k]=x
    x=_ROLL[k]; return np.array([0,x[0],x[1]])
def fore_leg(p,s,paw,yaw=0.,past=0.,scap=None,toe=0.):
    sk=p.s; o=1 if s=='L' else -1; R=rot(Z,yaw); Fp=np.array([paw[0],paw[1],sk.P0['fpaw.'+s][2]+paw[2]])+R@roll_('fpaw',toe); Rp=R@rot(X,past); C=Fp-Rp@(sk.P0['fpaw.'+s]-sk.P0['pastern.'+s])
    if scap is not None: p.set('scap.'+s,rot(Z,yaw*.3)@rot(X,scap))
    ok=p.ik('humer.'+s,'fore.'+s,sk.P0['pastern.'+s],C,rot(Z,yaw)@unit([0,1.,.15]))[1]; p.set('pastern.'+s,Rp); p.set('fpaw.'+s,R@rot(X,toe)); return ok
def hind_leg(p,s,paw,yaw=0.,meta=0.,out=0.,toe=0.):
    sk=p.s; o=1 if s=='L' else -1; R=rot(Z,yaw); H=np.array([paw[0],paw[1],sk.P0['hpaw.'+s][2]+paw[2]])+R@roll_('hpaw',toe); Rm=R@rot(X,-meta); K=H-Rm@(sk.P0['hpaw.'+s]-sk.P0['meta.'+s]); ok=p.ik('thigh.'+s,'shin.'+s,sk.P0['meta.'+s],K,rot(Z,o*out)@np.array([0,-1.,.1]))[1]; p.set('meta.'+s,Rm); p.set('hpaw.'+s,R@rot(X,toe)); return ok
def aimdir(az,el): a,e=math.radians(az),math.radians(el); return np.array([math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e)])
def tail(p,a):
    sk=p.s
    for n,to0,(az,el) in zip(('tail1','tail2','tail3'),(sk.P0['tail2'],sk.P0['tail3'],sk.T0['tail3']),a): d=aimdir(az,el); p.aim(n,to0,d,X,unit(np.cross(d,Z)))
def ear_chain(p,s,back=0.,out=0.,fold=0.,tw=0.,w=()):
    """film ear, 6 bones: back = whole ear laid back (degrees), out = opened to the side, fold = tip more (+) or less (-) folded, w = extra bend per bone (wind)"""
    o=1 if s=='L' else -1; F=p.s.fr
    for j in range(6):
        n=f'e{j}.{s}'; f=F[n]; a,b,nn=f[:,0],f[:,1],f[:,2]; bk=back*(.62,.38,0,0,0,0)[j]+(w[j] if len(w) else 0)-fold*(0,0,.12,.38,.35,.15)[j]
        p.add(n,rot(np.cross(a,nn),bk)@rot(nn,-o*out*(.6,.4,0,0,0,0)[j])@rot(a,o*tw*(.5,.3,.2,0,0,0)[j]))
def tail_chain(p,az,el0,rad=(.024,.010),floor=0.,n=12,steep=52.):
    """film tail, 12 bones: az(s) direction in degrees along the tail (0 = straight back, + = own left); it falls to the ground and lies on it"""
    sk=p.s; z=p.pos('t0')[2]; L=np.linalg.norm(sk.T0['t0']-sk.P0['t0']); lim=math.sin(math.radians(steep))
    for j in range(n):
        u=(j+.5)/n; r=rad[0]+(rad[1]-rad[0])*u; e=max(-lim,min(.5,(floor+r-z)/L*.55)); e=e if j else max(e,math.sin(math.radians(el0))); a=math.radians(az(u)); c=math.sqrt(1-e*e); d=np.array([math.sin(a)*c,math.cos(a)*c,e]); z+=e*L; p.aim(f't{j}',sk.T0[f't{j}'],d,X,unit(np.cross(d,Z)))
def ear(p,ul,ur,bl=0,br=0): p.add('ear.L',rot(Z,bl)@rot(Y,-ul)); p.add('ear.R',rot(Z,-br)@rot(Y,ur))
SIT=dict(T=(0,-.100,-.369),hips=-65,spine=-61,chest=-55,neck=-5,head=-2,front=(.088,-.122),hind=(.128,-.006),hyaw=24)
def sit(p,T=(0,0,0),dh=(0,0,0),ds=(0,0,0),dc=(0,0,0),neck=(0,0,0),head=(0,0,0),ears=(0,0,0,0),scap=(8,8),front=None,fyaw=6,hyaw=(24,24)):
    c=SIT; p.move('hips',np.array(c['T'])+T); p.set('hips',ypr(dh[0],c['hips']+dh[1],dh[2])); p.set('spine',ypr(ds[0],c['spine']+ds[1],ds[2])); p.set('chest',ypr(dc[0],c['chest']+dc[1],dc[2])); p.set('neck',ypr(neck[0],c['neck']+neck[1],neck[2])); p.set('head',ypr(head[0],c['head']+head[1],head[2])); (ear(p,*ears) if ears is not None else None)
    for s,o,sc,hy in (('L',1,scap[0],hyaw[0]),('R',-1,scap[1],hyaw[1])): f=front or ((c['front'][0],c['front'][1]-.012),(c['front'][0],c['front'][1]+.012)); x,y=f[0 if s=='L' else 1]; fore_leg(p,s,(o*x,y,0),o*fyaw,0,scap=-sc); hind_leg(p,s,(o*c['hind'][0],c['hind'][1]+(.008 if s=='L' else -.008),0),o*hy,76,30)
