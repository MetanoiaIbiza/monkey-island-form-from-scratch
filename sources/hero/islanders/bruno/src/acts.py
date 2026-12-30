# acts.py : the clips of Bruno, written pose by pose (world-space turns, two-bone arms and legs), runs without Blender -> wip/clips.npz (skin matrices of all pictures)
#   loops: idle, listen, talk      gestures: greet point shrug think laugh offer take no (begin and end near the first picture of listen)
# Axes (Blender space): x = his left, -y = forward, z = up. pitch > 0 bends forward, yaw > 0 turns to his own left, roll > 0 leans to his left.
# The palette lies on the left hand (thumb through the hole), the brush sits in a writing grip in the right hand. In the game his easel stands on his left.
import json,math,os,sys; from paths import S,A
from posekit import *
FPS=30; FING=('index','middle','ring','pinky'); SPINE=['spine_01','spine_02','spine_03']
# ---------------------------------------------------------------- building blocks
def palm(sk,s):
    w,m,i,l=(sk.P0[n+'_'+s] for n in ('hand','middle_01','index_01','pinky_01')); f=unit(m-w); a=unit(i-l); n=unit(np.cross(f,a))*(1 if s=='l' else -1); return f,n,a
def foot(p,s,ball,yaw,heel=0.,toe=0.,roll=0.):
    sk=p.s; R=rot(Z,yaw)@rot(Y,roll); b=sk.P0['ball_'+s]; t=np.array([ball[0],ball[1],b[2]+ball[2]]); Rf=R@rot(X,heel); return t+Rf@(sk.P0['foot_'+s]-b),Rf,R@rot(X,-toe)
def leg(p,s,ball,yaw,heel=0.,toe=0.,knee=0.,roll=0.):
    o=1 if s=='l' else -1; a,Rf,Rt=foot(p,s,ball,yaw,heel,toe,roll); ok=p.ik('thigh_'+s,'calf_'+s,p.s.P0['foot_'+s],a,rot(Z,o*knee)@np.array([0,-1,.3])); p.set('foot_'+s,Rf); p.set('ball_'+s,Rt); return ok[1]
def hand_R(sk,s,f_,n_): f,n,_=palm(sk,s); return align(f,n,f_,n_)
def set_hand(p,s,R,share=.55):
    c=unit(p.s.P0['hand_'+s]-p.s.P0['lowerarm_'+s]); Df=p.D('lowerarm_'+s); tw=twist(Df.T@R,c); p.set('lowerarm_'+s,Df@rot(c,tw*share)); p.set('hand_'+s,R); return tw,angle(rot(c,-tw)@Df.T@R)
FAN0,FANR=(21.1,5.8,-4.7,-12.2),(7.,2.5,.5,2.0)
def fingers(p,s,curl,spread=0.,thumb=(0,0,0),fan=.38):
    sk=p.s; f,n,a=palm(sk,s); o=1 if s=='l' else -1
    for k,g in enumerate(FING):
        q=curl[g] if isinstance(curl,dict) else curl
        for j in (1,2,3):
            b='%s_%02d_%s'%(g,j,s); d=unit(sk.T0[b]-sk.P0[b]); R=rot(np.cross(d,n),q[j-1])
            if j==1: R=rot(n,o*(spread*(1.2,.3,-.6,-1.6)[k]+min(1.,(1-fan)/.62)*(FANR[k]-FAN0[k])))@R
            p.add(b,R)
    t=unit(sk.P0['thumb_03_'+s]-sk.P0['thumb_01_'+s]); inward=unit(np.cross(t,unit(n*.8+f*.3-a*.5))); up=unit(np.cross(t,n)); up=up if np.cross(up,t)@n<0 else -up
    p.add('thumb_01_'+s,rot(up,thumb[3] if len(thumb)>3 else 0)@rot(inward,thumb[0])); p.add('thumb_02_'+s,rot(inward,thumb[1])); p.add('thumb_03_'+s,rot(inward,thumb[2]))
def fmix(a,b,t): return {g:tuple(lerp(x,y,t) for x,y in zip(a[g],b[g])) for g in FING}
def tmix(a,b,t): a=tuple(a)+(0,)*(4-len(a)); b=tuple(b)+(0,)*(4-len(b)); return tuple(lerp(x,y,t) for x,y in zip(a,b))
def on(p,b,x): return p.pos(b)+p.D(b)@(np.asarray(x,float)-p.s.P0[b])
def reach(p,s,target,fdir,pn,pole,off=.55,share=.55):
    """palm (point between wrist and knuckles, share off of the way) at target; fdir/pn = finger direction and palm normal in world"""
    sk=p.s; R=hand_R(sk,s,unit(fdir),unit(pn)); c=sk.P0['hand_'+s]+(sk.P0['middle_01_'+s]-sk.P0['hand_'+s])*off; w=np.asarray(target,float)-R@(c-sk.P0['hand_'+s]); ok=p.ik('upperarm_'+s,'lowerarm_'+s,sk.P0['hand_'+s],w,pole); tw=set_hand(p,s,R,share); p.info=getattr(p,'info',{}); p.info[s]=(ok[1],round(tw[0]),round(tw[1])); return ok[1]
# ---------------------------------------------------------------- hands
PAL=dict(index=(6,8,4),middle=(8,10,4),ring=(10,12,6),pinky=(12,12,6)); PALT=(2,2,6,-62); PALF=.60                    # left hand under the palette, thumb up through the hole
PEN=dict(index=(30,52,26),middle=(50,64,34),ring=(62,68,36),pinky=(68,66,36)); PENT=(14,16,26,14); PENF=.12                      # right hand: the brush lies across the palm like a baton, thumb and index finger lead it, the tip points out over the index finger
OPEN=dict(index=(4,10,6),middle=(9,14,8),ring=(13,17,9),pinky=(16,18,10)); OPENT=(-6,4,4,10)
CUP=dict(index=(20,24,14),middle=(24,28,16),ring=(28,30,18),pinky=(30,30,18)); CUPT=(6,10,8,12)
# ---------------------------------------------------------------- one state = flat list of numbers, keys only name what differs from the state before
# pel position (m), hips/chest/head = yaw,pitch,roll (degrees, world), clav = left up, right up, left forward, right forward
# R/L = palm position (m, world), Rf/Lf direction of the fingers, Rn/Ln palm normal, Rp/Lp where the elbow points, open = right hand 0 holds the brush .. 1 open, cup = right hand 1 hollow as for taking something
KEYS=dict(pel=3,hips=3,chest=3,head=3,clav=4,R=3,Rf=3,Rn=3,Rp=3,L=3,Lf=3,Ln=3,Lp=3,open=1,cup=1,heel=1)
FREQ=dict(pel=(1.9,1.),hips=(2.1,1.),chest=(2.6,.92),head=(3.1,.86),clav=(3.0,.9),R=(3.7,.74),Rf=(4.6,.68),Rn=(4.6,.72),Rp=(3.0,.9),L=(3.0,.80),Lf=(3.6,.76),Ln=(3.6,.78),Lp=(3.0,.9),open=(5.,.95),cup=(5.,.95),heel=(3.,1.))      # every group follows its keys like a weight on a spring: hips first, hands last and with a little overshoot
SL={}; _o=0
for _k,_n in KEYS.items(): SL[_k]=slice(_o,_o+_n); _o+=_n
NS=_o
def state(base=None,**kw):
    v=np.zeros(NS) if base is None else base.copy()
    for k,x in kw.items(): v[SL[k]]=x
    return v
_sk=Skel.stored(A+'/wip/rig.npz'); _held=lambda n,first:json.load(open(A+f'/wip/{n}.json')) if os.path.exists(A+f'/wip/{n}.json') else first
_B,_P=_held('brush',dict(d=[0,-1,0])),_held('palette',dict(nn=[-.8,.2,-.5],X=[.2,-.7,-.6]))      # gear.py makes both files with the hands of this script: at the very first build they are missing, then any direction will do
def br(b): return dict(Rb=tuple(b))          # brush direction handle -> tip ; settle() finds the most comfortable turn of the hand for it
def settle(v,b,lam=.55):
    """right hand: the brush points roughly along b; out of all turns of the hand the one with little strain in forearm and wrist and the brush close to b"""
    f0,n0,_=palm(_sk,'r'); d=unit(_B['d']); b=unit(b); q=unit(np.cross(b,[.3,.9,.2])); q2=np.cross(b,q); R0=align(d,f0,b,q); g=lambda k:v[SL[k]]; p0=_sk.pose(); torso(p0,g('pel'),g('hips'),g('chest'),g('head'),g('clav')); best=[1e18]
    def test(t,k,a):
        R=rot(rot(b,k)@q,t)@rot(b,a)@R0; p=p0.copy(); reach(p,'r',g('R'),R@f0,R@n0,g('Rp'),share=.6); _,tw,bd=p.info['r']; e=abs(tw-20); c=.10*e*e+max(0,e-55)**2*2+.45*bd*bd+max(0,bd-42)**2*3+lam*t*t
        if c<best[0]: best[:]=[c,t,k,a,tw,bd,R]
    for a in range(0,360,24):
        test(0,0,a)
        for t in (25,50,75):
            for k in range(0,360,60): test(t,k,a)
    for h in (12,5):
        _,t,k,a=best[:4]
        for da in (-h,0,h):
            for dt in (-h,0,h):
                for dk in (-2*h,0,2*h): test(max(0,t+dt),k+dk,a+da)
    v=v.copy(); v[SL['Rf']]=best[6]@f0; v[SL['Rn']]=best[6]@n0; return v,(best[4],best[5],round(best[1]))
def pl(n,x=(-.45,-.88,0)):
    """left hand from the upper side of the palette and the direction of its long axis (towards the fingers)"""
    f0,n0,_=palm(_sk,'l'); R=align(unit(_P['nn']),unit(_P['X']),unit(n),unit(x)); return dict(Lf=R@f0,Ln=R@n0)
# listening: weight on his right leg, left foot forward, round back, palette on the left forearm, brush hand resting in front of the chest
BASE_=dict(pel=(-.036,.020,-.012),hips=(7,-5,4.6),chest=(-4,17,-5.2),head=(1,2,1.5),clav=(0,-1,9,8),R=(-.150,-.325,1.250),Rp=(-.70,.45,-.75),L=(.205,-.318,1.215),**pl((-.08,-.12,1.),(-.50,-.86,0)),Lp=(.62,.55,-.70)); BRB=(.42,-.52,.74)
FEET=dict(l=((.186,-.214,0),34),r=((-.108,-.058,0),-20))
def torso(p,pel,pr,sp,head,clav=(0,0,0,0),neck=.5):
    p.move('pelvis',pel); p.set('pelvis',ypr(*pr)); bend(p,SPINE,ypr(*sp),(.18,.32,.50)); H=ypr(*head); p.set('neck_01',slerp(p.D('spine_03'),H,neck)); p.set('head',H)
    p.add('clavicle_l',rot(Y,-clav[0])@rot(Z,-clav[2])); p.add('clavicle_r',rot(Y,clav[1])@rot(Z,clav[3]))
def pose(sk,v,br=0.,noise=0.,w=0.):
    """state -> pose; br = breath -1..1, w = phase for tiny restless motion"""
    g=lambda k:v[SL[k]]; p=sk.pose(); n=lambda k,ph:noise*math.sin(2*math.pi*(k*w+ph)); pel=g('pel')+np.array([.002*n(1,.1),.0015*n(2,.4),.0010*br-.0010]); torso(p,pel,g('hips')+[.5*n(1,.3),0,.3*n(1,.6)],g('chest')+[.5*n(1,.8),-1.1*br,.4*n(1,.1)],g('head')+[.8*n(2,.15),.7*n(2,.55)-.4*br,.6*n(1,.35)],g('clav')+np.array([1.1*br,1.1*br,0,0]),neck=.5)
    for s in 'lr': b,y=FEET[s]; leg(p,s,b,y,knee=8 if s=='l' else 14)
    up=np.array([0,0,.0035*br]); o=float(np.clip(g('open')[0],0,1)); cp=float(np.clip(g('cup')[0],0,1)); reach(p,'r',g('R')+up+[.0015*n(2,.2),0,.002*n(2,.7)],g('Rf'),g('Rn'),g('Rp'),share=.6); reach(p,'l',g('L')+up+[0,.001*n(1,.5),.0015*n(2,.1)],g('Lf'),g('Ln'),g('Lp'),share=.6)
    fingers(p,'r',fmix(fmix(PEN,OPEN,o),CUP,cp),2*o,tmix(tmix(PENT,OPENT,o),CUPT,cp),lerp(PENF,.75,max(o,cp))); fingers(p,'l',PAL,0,PALT,PALF); return p
BASE,_i=settle(state(**BASE_),BRB); print('base: forearm turn, wrist bend',_i)
class Clip:
    """keys [(second, dict of changes)] -> smooth motion. loop: last key flows into the first"""
    def __init__(c,T,keys,loop,breaths=2,noise=1.,start=None):
        c.T,c.loop,c.br,c.noise=T,loop,breaths,noise; v=BASE.copy() if start is None else start.copy(); K=[]
        rb=BRB; c.log=[]
        for t,kw in keys:
            kw=dict(kw); b=kw.pop('Rb',None); v=state(v,**kw); rb=b if b is not None else (None if 'Rf' in kw else rb)
            if b is not None or (rb is not None and any(k in kw for k in ('R','Rp'))): v,i_=settle(v,rb); c.log.append((round(t,2),)+i_)
            K.append((t,v))
        c.cv=Curve(K,T if loop else None); H=1/240; n=int(round(T/H)); x=np.array(c.cv(0.),float); dx=np.zeros(NS); om=np.zeros(NS); ze=np.zeros(NS)
        for k,(f,z) in FREQ.items(): om[SL[k]]=2*math.pi*f; ze[SL[k]]=z
        lead=.075; tr=[]                                              # keys are read a little early, the spring brings the delay back
        for rnd in range(3 if loop else 1):
            tr=[]
            for i in range(n+1):
                tr.append(x.copy()); t=(i*H+lead)%T if loop else min(i*H+lead,T); a=om*om*(np.asarray(c.cv(t))-x)-2*ze*om*dx; dx=dx+a*H; x=x+dx*H
            if loop: x=tr[-1].copy()
        X=np.array(tr); u=np.linspace(0,1,n+1)[:,None]
        if loop: X=X+(X[0]-X[-1])*u**3                               # last crumbs of the seam
        else: f=smooth_v((u*T-(T-.34))/.34); X=X*(1-f)+BASE*f        # gestures end exactly where they began
        c.X=X; c.H=H
    def __call__(c,sk,u):
        i=min(int(round(u*c.T/c.H)),len(c.X)-1); return pose(sk,c.X[i],wave(u,c.br,-.25) if c.loop else math.sin(math.pi*2*u-.5*math.pi)*.5-.5+.0*u,c.noise if c.loop else 0.,u)
def smooth_v(t): t=np.clip(t,0,1); return t*t*t*(t*(t*6-15)+10)
CLIPS={}
def clip(name,T,keys,loop=False,**kw): CLIPS[name]=(T,Clip(T,keys,loop,**kw))
exec(open(A+'/src/moves.py').read())
def save(only=None):
    sk=Skel.stored(A+'/wip/rig.npz'); M,C,U=[],[],[]
    for n,(d,fn) in CLIPS.items():
        if only is None or n in only: print('  ',n,'hand turns (second, forearm, wrist, brush off by):',fn.log)
        if only and n not in only: continue
        k=int(round(d*FPS)); P=[fn(sk,f/k) for f in range(k+1)]; m=np.stack([mats(sk,p) for p in P]); M.append(m); C+=[n]*(k+1); U+=[f/k for f in range(k+1)]; seam=np.abs(m[0]-m[-1]).max(); st=np.abs(np.diff(m,axis=0)).max((1,2,3)); print(f'{n:7s} {k+1:4d} pictures, first to last {seam:.4f}, largest step {st.max():.3f} at {int(st.argmax())}, out of reach',[(s,sum(not p.info[s][0] for p in P)) for s in 'lr'],'forearm turn r',min(p.info['r'][1] for p in P),max(p.info['r'][1] for p in P),'l',min(p.info['l'][1] for p in P),max(p.info['l'][1] for p in P),'wrist bend r',max(p.info['r'][2] for p in P),'l',max(p.info['l'][2] for p in P))
    rest=np.repeat(np.eye(4)[None],len(sk.names),0)[None]; np.savez(A+'/wip/clips.npz',M=np.concatenate([rest]+M).astype('f8'),clip=np.array(['rest']+C),u=np.array([0.]+U),names=np.array(sk.names),order=np.array([n for n in CLIPS if not only or n in only]),seconds=np.array([CLIPS[n][0] for n in CLIPS if not only or n in only]))
def study(out):
    """picture of both hands in their grips with palette and brush (rest orientation of the hand)"""
    from kit import nrm,render,sheet,os; import look3; h=dict(np.load(A+'/wip/skin_hi.npz')); sk=Skel.stored(A+'/wip/rig.npz'); ims=[]
    for s,c,t,fn,pr in (('l',PAL,PALT,PALF,'palette'),('r',PEN,PENT,PENF,'brush')):
        p=sk.pose(); fingers(p,s,c,0,t,fn); M=mats(sk,p); tm=np.einsum('ij,jkl->ikl',h['W'],M); V=np.einsum('ikl,il->ik',tm[:,:3,:3],h['V'])+tm[:,:3,3]; N=nrm(np.einsum('ikl,il->ik',tm[:,:3,:3],h['N'])); P=[dict(V=V,T=h['T'],TU=h['TU'],NC=N[h['T']],mat=dict(tex='skin.png',rough=.6))]+([look3.piece('lo_'+pr)] if os.path.exists(A+f'/wip/lo_{pr}.npz') else []); f,n,a=palm(sk,s); c0=sk.P0['middle_01_'+s]
        for d in (n*1.+a*.25+f*.05,a*1.+n*.35,n*.5-f*.25-a*.8,-n*.5+f*.8+a*.4): ims.append(render(P,c0+unit(d)*.95,c0+(.02*n+.01*f),24,size=(420,420),sun=tuple(unit(d*.6+a*.5+n*.4)),shadow=False,warm=False))
    sheet(ims,4,out)
if __name__=='__main__':
    if len(sys.argv)>2 and sys.argv[1]=='hands': study(sys.argv[2])
    else: save(sys.argv[1].split(',') if len(sys.argv)>1 else None)
