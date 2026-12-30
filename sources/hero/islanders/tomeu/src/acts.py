# acts.py : all clips of Tomeu, written pose by pose (world-space turns, two-bone arms and legs). the left hand always holds the coil of rope on his shoulder, everything else is done with the right hand, small and dry.
# loops: idle 8 s (weight on the left leg, strokes the beard, looks aside), listen 5.6 s, talk 6 s.  single gestures, begin and end in the first pose of listen: greet, point, shrug, think, laugh, offer, take, no.
# runs without Blender: writes wip/clips.npz (skin matrices of all frames, 30 a second; used for the export, for hidden triangles and for quick pictures).  acts.py [name ...] prints only
import json, math, sys; from paths import S,A
from posekit import *; from kit import squash
FPS=30
FING=('index','middle','ring','pinky'); SPINE=['spine_01','spine_02','spine_03']
# ---- building blocks, copied from hero/poses/poses.py
def palm(sk,s):
    w,m,i,l=(sk.P0[n+'_'+s] for n in ('hand','middle_01','index_01','pinky_01')); f=unit(m-w); a=unit(i-l); n=unit(np.cross(f,a))*(1 if s=='l' else -1); return f,n,a
def foot(p,s,ball,yaw,heel=0.,toe=0.,roll=0.):
    sk=p.s; R=rot(Z,yaw)@rot(Y,roll); b=sk.P0['ball_'+s]; t=np.array([ball[0],ball[1],b[2]+ball[2]]); Rf=R@rot(X,heel); return t+Rf@(sk.P0['foot_'+s]-b),Rf,R@rot(X,-toe)
def leg(p,s,ball,yaw,heel=0.,toe=0.,knee=0.,roll=0.):
    o=1 if s=='l' else -1; a,Rf,Rt=foot(p,s,ball,yaw,heel,toe,roll); ok=p.ik('thigh_'+s,'calf_'+s,p.s.P0['foot_'+s],a,rot(Z,o*knee)@np.array([0,-1,.3])); p.set('foot_'+s,Rf); p.set('ball_'+s,Rt); return ok[1]
def hand_R(sk,s,fingers,palm_n): f,n,_=palm(sk,s); return align(f,n,fingers,palm_n)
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
def torso(p,pel,pr,sp,head,clav=(0,0,0,0),neck=.5):
    p.move('pelvis',pel); p.set('pelvis',ypr(*pr)); bend(p,SPINE,ypr(*sp),(.22,.33,.45)); H=ypr(*head); p.set('neck_01',slerp(p.D('spine_03'),H,neck)); p.set('head',H)
    p.add('clavicle_l',rot(Y,-clav[0])@rot(Z,-clav[2])); p.add('clavicle_r',rot(Y,clav[1])@rot(Z,clav[3]))
RELAX=dict(index=(12,18,10),middle=(18,24,12),ring=(22,27,14),pinky=(25,28,14)); FIST=dict(index=(58,78,45),middle=(62,82,48),ring=(64,84,48),pinky=(66,84,46)); SASH=dict(index=(34,30,16),middle=(38,34,18),ring=(42,36,18),pinky=(46,38,18)); POINT=dict(index=(2,5,3),middle=(66,86,50),ring=(70,88,50),pinky=(72,88,48)); OPEN=dict(index=(4,10,6),middle=(9,14,8),ring=(13,17,9),pinky=(16,18,10)); STROKE=dict(index=(8,14,9),middle=(9,15,9),ring=(11,16,10),pinky=(13,17,10)); GRIP=dict(index=(30,42,24),middle=(34,46,26),ring=(38,48,28),pinky=(42,48,28))
def fmix(a,b,t): return {g:tuple(lerp(x,y,t) for x,y in zip(a[g],b[g])) for g in FING}
def tmix(a,b,t): a=tuple(a)+(0,)*(4-len(a)); b=tuple(b)+(0,)*(4-len(b)); return tuple(lerp(x,y,t) for x,y in zip(a,b))
# ---- places on the figure (rest pose with short legs, metres; x = his left, -y = forward, z = up)
FEET=dict(l=((.112,-.112,0),14),r=((-.150,-.176,0),-26))
ROPE=dict(P=squash((.142,-.205,1.128)),f=(-.55,.02,.42),n=(.10,.92,.10))         # left fist on the front strand of the coil: point of the palm centre, direction of the fingers' knuckle line, palm normal
HIP=dict(P=squash((-.168,-.176,.992)),f=(.70,-.34,-.62),n=(.46,.88,.06))         # right hand: thumb in the sash
def on(p,b,x): return p.pos(b)+p.D(b)@(np.asarray(x,float)-p.s.P0[b])
def reach(p,s,target,fdir,pn,pole,off=.55,share=.55):
    """palm (point between wrist and knuckles, share off of the way) at target; fdir/pn = finger direction and palm normal in world"""
    sk=p.s; R=hand_R(sk,s,unit(fdir),unit(pn)); c=sk.P0['hand_'+s]+(sk.P0['middle_01_'+s]-sk.P0['hand_'+s])*off; w=np.asarray(target,float)-R@(c-sk.P0['hand_'+s]); ok=p.ik('upperarm_'+s,'lowerarm_'+s,sk.P0['hand_'+s],w,pole); tw=set_hand(p,s,R,share); p.info=getattr(p,'info',{}); p.info[s]=(ok[1],round(tw[0]),round(tw[1])); return ok[1]
# ---- the body: one pose from a few channels. every channel is an addition to his resting stance
CH=dict(w=1.,px=0.,py=0.,pz=0.,pyaw=0.,ppit=0.,yaw=0.,lean=0.,roll=0.,hyaw=0.,hpit=0.,hroll=0.,up=0.,upl=0.,fwd=0.,br=0.,belly=0.)
def stand(sk,**c):
    """w weight (1 left leg, -1 right leg), px py pz shift of the pelvis, pyaw ppit its turn, yaw lean roll of the trunk, hyaw hpit hroll of the head, up / upl right and left shoulder, fwd right shoulder forward, br breath -1..1, belly forward shift of the belly (m)"""
    q=dict(CH); q.update(c); C=type('C',(),q); p=sk.pose(); w=C.w
    torso(p,(.004+.017*w+C.px,-.004+C.py,-.0040-.0025*(1-w*w)+.0012*C.br+C.pz),(-3+C.pyaw,-3.0+C.ppit,-2.4*w),(3.0+C.yaw,15.0-1.5*C.br+C.lean,1.0+2.6*w+C.roll),(C.hyaw,3.0+C.hpit,1.5+C.hroll),(-1.5+1.0*C.br+C.upl,-2.5+1.0*C.br+C.up,7,8+C.fwd),neck=.55)
    if C.belly: p.move('spine_01',(0,-C.belly,.35*C.belly)); p.move('spine_03',(0,C.belly,-.35*C.belly))
    for s in 'lr': b,y=FEET[s]; leg(p,s,b,y,knee=10 if s=='l' else 22)
    D=p.D('spine_03'); reach(p,'l',on(p,'spine_03',ROPE['P']),D@np.array(ROPE['f']),D@np.array(ROPE['n']),(.75,.45,-.75)); fingers(p,'l',FIST,0,(30,28,30),.2); return p
def hip(p):
    D=slerp(p.D('pelvis'),p.D('spine_01'),.6); return on(p,'spine_01',HIP['P']),D@np.array(HIP['f']),D@np.array(HIP['n'])
HOME=dict(home=1,pole=(-.95,.55,-.25),fg=SASH,th=(6,6,10,14),sp=0.)
def K(T,f,n,pole=(-.75,.45,-.85),fg=OPEN,th=(-4,4,6,8),sp=0.,b='spine_03',fan=.6): return dict(T=T,f=f,n=n,pole=pole,fg=fg,th=th,sp=sp,b=b,fan=fan)
def righthand(p,keys,t,lagr=.05,lagf=.09,add=(0,0,0)):
    """right arm along keys [(time, key), ...]: the palm glides on a curve through the places, the turn of the hand follows a moment later, the fingers last"""
    sk=p.s; ts=[k[0] for k in keys]; Tw,Rw,Pw=[],[],[]
    for _,k in keys:
        if 'home' in k: T,f,n=hip(p); pl=np.array(k['pole'])
        else: D=slerp(I3,p.D(k['b']),.75 if k['b']=='spine_03' else 1.); T=on(p,k['b'],k['T']); f,n=D@unit(k['f']),D@unit(k['n']); pl=np.array(k['pole'],float)
        Tw.append(T); Rw.append(hand_R(sk,'r',f,unit(n))); Pw.append(pl)
    def seg(t): i=min(len(ts)-2,max(0,int(np.searchsorted(ts,t,side='right'))-1)); return i,min(1.,max(0.,(t-ts[i])/(ts[i+1]-ts[i])))
    T=np.array(Curve(list(zip(ts,Tw)))(t))+np.asarray(add,float); i,a=seg(t); pl=Pw[i]*(1-ease(a))+Pw[i+1]*ease(a); i,a=seg(t-lagr); R=slerp(Rw[i],Rw[i+1],ease(a)); f0,n0,_=palm(sk,'r'); i,a=seg(t-lagf); A_,B_=keys[i][1],keys[i+1][1]; e=ease(a); reach(p,'r',T,R@f0,R@n0,pl,share=.58); fingers(p,'r',fmix(A_['fg'],B_['fg'],e),lerp(A_['sp'],B_['sp'],e),tmix(A_['th'],B_['th'],e),lerp(A_.get('fan',.5),B_.get('fan',.5),e)); return p
def track(t,**c): return {k:Curve(v)(t) if isinstance(v,list) else v for k,v in c.items()}
# ---- listen: weight goes slowly to the right leg and back, breathes twice, a small nod
LISTEN=5.6
def listen_ch(u): w=Curve([(0,1),(.10,1),(.42,-.75),(.60,-.80),(.92,.98)],1.)(u); return dict(w=w,br=wave(u,2,-.25),yaw=1.5+1.6*wave(u,1,.62),lean=1.2+.5*wave(u,1,.1),hyaw=0.+1.4*wave(u,1,.80),hpit=-.6+Curve([(0,0),(.50,0),(.545,3.2),(.585,.6),(.62,1.8),(.67,0)],1.)(u)+.4*wave(u,2,-.10),hroll=2.6+1.8*wave(u,1,.55),upl=Curve([(0,0),(.80,0),(.845,3.0),(.90,0)],1.)(u))
def listen_pose(sk,t): u=t/LISTEN; p=stand(sk,**listen_ch(u)); return righthand(p,[(0,HOME),(1,HOME)],0)
REST=lambda: listen_ch(0.)
def mixch(t,**c):
    """resting channels of listen plus additions along keys"""
    q=REST(); a=track(t,**c)
    for k,v in a.items(): q[k]=q.get(k,CH[k])+v
    return q
# ---- idle: strokes his beard twice, looks aside, puts the rope right on his shoulder
IDLE=8.
BEARD=[(-.016,-.222,1.392),(-.014,-.236,1.330),(-.010,-.240,1.262),(-.006,-.236,1.205)]        # front of the beard from the chin down (rest pose); replaced by beardline.json, which hairs.py writes
try: BEARD=json.load(open(A+'/src/beardline.json'))
except OSError: pass
BEARDZ=[b[2] for b in BEARD]; BEARD=squash(BEARD)      # heights before the legs were shortened: they say how much the beard follows the head there
KB=Curve([(0,0),(.200,0),(.338,1),(.598,1),(.742,0)],1.)          # 0 = hand in the sash, 1 = hand at the beard
QB=Curve([(.30,.20),(.345,.17),(.440,.94),(.468,.98),(.505,.27),(.525,.22),(.620,1.0),(.70,1.)])            # way down the beard, two strokes
LB=Curve([(.30,0),(.44,0),(.468,.035),(.500,.040),(.525,0),(.605,0),(.64,.03),(.70,.05)])                  # hand lifted off the beard on the way back up
LOOK=Curve([(0,0),(.05,0),(.30,-3),(.45,-5),(.62,-2),(.735,3),(.800,21),(.900,23),(.965,3)],1.)            # own left
def beardhand(p,k,q,lift):
    """right hand: k 0 = in the sash, 1 = on the front of the beard; q = way down the beard 0..1"""
    sk=p.s; T,f,n=hip(p); pole=np.array((-.95,.55,-.25))
    if k>0:
        b=np.array(BEARD); L=np.linspace(0,1,len(b)); x=np.array([np.interp(q,L,b[:,i]) for i in range(3)]); h=np.interp(np.interp(q,L,BEARDZ),[1.17,1.24,1.33,1.43],[.26,.38,.70,1.]); sh=(('head',h),('neck_01',(1-h)*.45),('spine_03',(1-h)*.55)); H=slerp(p.D('head'),p.D('spine_03'),1-h); kk=smooth(k)
        t2=sum(w*on(p,b_,x) for b_,w in sh)+H@np.array([-.012,-(max(0.,lift)+.032),0]); f2=H@unit([.86,-.15,.40-.34*q]); n2=H@unit([.02,1.,.10]); arc=math.sin(math.pi*kk)
        T=T*(1-kk)+t2*kk+np.array([-.050,-.120,-.02])*arc; R=slerp(hand_R(sk,'r',f,unit(n)),hand_R(sk,'r',f2,n2),kk); f0,n0,_=palm(sk,'r'); f,n=R@f0,R@n0; pole=pole*(1-kk)+np.array((-.80,.25,-.85))*kk
    reach(p,'r',T,f,n,pole); fingers(p,'r',fmix(SASH,STROKE,smooth(k)),0,tmix((6,6,10,14),(-4,4,8,6),smooth(k)),.5); return p
def idle_pose(sk,t):
    u=t/IDLE; k=min(1.,max(0.,KB(u))); q=min(1.,max(0.,QB(u))); lo=LOOK(u); far=max(0.,(lo-3)/20); s1,s2=wave(u,1,.10),wave(u,1,.37); hitch=Curve([(0,0),(.05,0),(.10,1),(.15,.9),(.20,0)],1.)(u)
    p=stand(sk,w=.94+.06*s1-.18*far,br=wave(u,3,-.25),pyaw=.8*s2+far*2,yaw=lo*.42-1.0*s2,lean=-2.*far+1.0*k+.8*hitch,roll=-1.0*s1-1.2*hitch,hyaw=lo+1.0*wave(u,2,.1),hpit=.8*wave(u,2,.6)+3.0*k*q-2.5*far+1.5*k,hroll=-2.0*k+1.5*far+.6*wave(u,1,.2),upl=5.5*hitch); return beardhand(p,k,q,LB(u))
# ---- talk: an open hand with two beats, the raised finger, then he throws the whole thing away
TALK=6.
A1=K((-.268,-.330,1.098),(-.30,-.90,.18),(.42,-.12,.90),fg=OPEN,th=(-6,4,4,12)); A2=K((-.292,-.362,1.052),(-.38,-.90,-.02),(.36,-.10,.93),fg=OPEN,th=(-8,2,4,14),sp=3)
B1=K((-.262,-.338,1.205),(.08,-.34,1.),(.62,.78,.14),pole=(-.62,.50,-1.),fg=POINT,th=(34,30,30,0)); B2=K((-.292,-.352,1.190),(-.20,-.36,1.),(.58,.80,.10),pole=(-.66,.50,-1.),fg=POINT,th=(34,30,30,0))
C1=K((-.305,-.335,1.170),(-.12,-.72,.60),(.72,.60,-.30),pole=(-.80,.40,-.80),fg=RELAX,th=(4,8,8,4)); C2=K((-.418,-.250,1.035),(-.62,-.62,-.42),(.30,-.62,.72),pole=(-.70,.60,-.80),fg=OPEN,th=(-6,2,4,14),sp=4)
TALKHAND=[(-.55,A1),(0,A1),(.42,A1),(.72,A2),(1.02,A1),(1.32,A2),(1.62,A1),(2.12,B1),(2.42,B1),(2.68,B2),(2.92,B1),(3.18,B2),(3.44,B1),(3.86,C1),(4.22,C2),(4.72,C2),(5.45,A1),(6.0,A1),(6.42,A1)]
TB=dict(lean=[(0,0),(.40,.0),(.72,2.0),(1.02,1.0),(1.32,2.6),(1.75,.6),(2.3,3.2),(3.4,3.6),(4.0,-1.5),(4.4,-3.2),(4.9,-2.6),(5.6,0),(6.,0)],yaw=[(0,-2),(.7,-3.2),(1.6,-2.4),(2.4,3.0),(3.4,2.6),(4.2,-4.5),(4.8,-4.0),(5.6,-2),(6.,-2)],hpit=[(0,0),(.45,-.8),(.74,2.8),(1.02,.4),(1.34,3.2),(1.7,.4),(2.45,1.0),(2.74,3.4),(2.98,1.0),(3.24,3.6),(3.5,1.4),(4.25,-2.6),(4.8,-1.8),(5.5,0),(6.,0)],hroll=[(0,0),(1.0,.6),(2.4,-2.2),(3.4,-1.6),(4.25,3.8),(4.8,3.2),(5.6,0),(6.,0)],hyaw=[(0,0),(1.6,-1.),(2.6,2.0),(3.5,1.),(4.3,-3.5),(4.9,-2.5),(5.7,0),(6.,0)],up=[(0,1),(2.2,3.5),(3.4,3.),(4.05,3.),(4.28,7.5),(4.7,6.),(5.5,1),(6.,1)],upl=[(0,0),(3.95,0),(4.28,5.),(4.7,3.6),(5.4,0),(6.,0)],w=[(0,.0),(1.4,-.1),(2.5,-.55),(3.5,-.5),(4.5,.0),(6.,.0)],roll=[(0,0),(2.4,.8),(4.3,-2.2),(4.8,-1.8),(5.7,0),(6.,0)])
def talk_pose(sk,t): q=mixch(t,**TB); q['br']=wave(t/TALK,2,-.25); q['w']=min(1.,q['w']); p=stand(sk,**q); return righthand(p,TALKHAND,t)
# ---- greet: two fingers to the edge of the cap, a nod
GREET=2.1; SALUTE=dict(index=(4,8,5),middle=(6,11,6),ring=(48,62,34),pinky=(54,66,36))
G0=K((-.330,-.300,1.120),(.10,-.88,.40),(.88,.22,.36),pole=(-.95,.40,-.55),fg=RELAX,th=(8,10,10,0)); G1=K((-.172,-.176,1.424),(.42,-.02,.86),(.55,.80,.04),pole=(-.95,.05,-.55),fg=SALUTE,th=(26,26,24,0),b='head'); G2=K((-.262,-.266,1.408),(.14,-.48,.87),(.62,.72,.28),pole=(-.95,.10,-.55),fg=SALUTE,th=(26,26,24,0),b='head')
def greet_pose(sk,t): p=stand(sk,**mixch(t,hpit=[(0,0),(.45,-1.6),(.80,0),(1.02,6.5),(1.30,1.5),(1.7,0),(2.1,0)],hroll=[(0,0),(.7,-2.2),(1.2,-1.5),(1.8,0),(2.1,0)],lean=[(0,0),(.4,-1.2),(1.02,2.8),(1.5,.6),(2.1,0)],up=[(0,0),(.55,6.5),(1.05,5.),(1.6,1.),(2.1,0)],yaw=[(0,0),(.55,3.2),(1.1,1.2),(2.1,0)],roll=[(0,0),(.6,1.6),(1.6,0),(2.1,0)],br=[(0,0),(.5,.7),(1.3,-.3),(2.1,0)])); return righthand(p,[(0,HOME),(.05,HOME),(.34,G0),(.68,G1),(.88,G1),(1.08,G2),(1.26,G2),(1.62,G0),(2.02,HOME),(2.1,HOME)],t)
# ---- point: turns his chest to his left and points across, far out behind his left shoulder; looks along the arm and comes back with the eyes first
POINTS=2.5
P0_=K((-.245,-.385,1.045),(.30,-.90,.20),(.45,.45,-.70),pole=(-.80,.10,-1.),fg=RELAX,th=(8,10,10,0)); P1=K((.045,-.458,1.178),(.86,-.46,.26),(-.16,.42,-.90),pole=(-.70,-.05,-1.),fg=POINT,th=(30,26,26,0)); P2=K((.062,-.455,1.196),(.88,-.42,.29),(-.16,.42,-.90),pole=(-.70,-.05,-1.),fg=POINT,th=(30,26,26,0))
def point_pose(sk,t): p=stand(sk,**mixch(t,yaw=[(0,0),(.20,-3.),(.78,31.),(1.05,34.),(1.55,33.),(2.1,3.),(2.5,0)],pyaw=[(0,0),(.7,12.),(1.5,12.),(2.2,1.),(2.5,0)],hyaw=[(0,0),(.16,1.),(.55,30.),(.95,38.),(1.28,36.),(1.58,9.),(2.1,0),(2.5,0)],hpit=[(0,0),(.6,-2.5),(1.3,-2.),(1.62,2.5),(2.1,0),(2.5,0)],lean=[(0,0),(.8,1.5),(1.5,1.),(2.2,0),(2.5,0)],fwd=[(0,0),(.7,16.),(1.5,16.),(2.1,2.),(2.5,0)],up=[(0,0),(.7,4.),(1.5,3.5),(2.2,0),(2.5,0)],w=[(0,0),(.8,-.25),(1.6,-.2),(2.5,0)])); return righthand(p,[(0,HOME),(.06,HOME),(.40,P0_),(.84,P1),(1.02,P2),(1.24,P1),(1.44,P2),(1.98,P0_),(2.42,HOME),(2.5,HOME)],t)
# ---- shrug: both shoulders, the open right hand, head to the side
SHRUG=1.9
S1=K((-.390,-.290,1.095),(-.62,-.70,.22),(.20,-.18,.98),pole=(-.70,.70,-.75),fg=OPEN,th=(-10,0,2,16),sp=5)
def shrug_pose(sk,t): p=stand(sk,**mixch(t,up=[(0,0),(.12,-1.5),(.50,15.),(.98,13.5),(1.42,-1.),(1.9,0)],upl=[(0,0),(.12,-1.),(.54,11.),(.98,10.),(1.45,-.8),(1.9,0)],hroll=[(0,0),(.52,5.5),(1.0,5.),(1.6,0),(1.9,0)],hpit=[(0,0),(.12,1.),(.52,-3.),(1.0,-2.),(1.42,1.6),(1.9,0)],lean=[(0,0),(.12,1.2),(.52,-3.2),(1.0,-2.6),(1.5,.8),(1.9,0)],yaw=[(0,0),(.52,-4.),(1.0,-3.4),(1.6,0),(1.9,0)],br=[(0,0),(.5,1.2),(1.0,.9),(1.45,-.9),(1.9,0)],pz=[(0,0),(.12,-.003),(.5,.002),(1.45,-.003),(1.9,0)])); return righthand(p,[(0,HOME),(.05,HOME),(.50,S1),(.72,S1),(.98,S1),(1.50,K((-.300,-.250,.985),(-.10,-.80,-.40),(.80,.50,-.10),fg=RELAX,th=(4,8,8,6))),(1.84,HOME),(1.9,HOME)],t)
# ---- think: takes hold of the beard, looks up, one slow stroke, nods
THINK=2.6
def think_pose(sk,t):
    k=Curve([(0,0),(.02,0),(.76,1),(1.76,1),(2.56,0),(2.6,0)])(t); q=Curve([(0,.24),(.62,.24),(1.02,.27),(1.80,.92),(2.1,1.),(2.6,1.)])(t); lift=Curve([(0,0),(1.72,0),(1.95,.022),(2.6,.05)])(t)
    p=stand(sk,**mixch(t,hroll=[(0,0),(.62,-4.2),(1.5,-4.8),(2.1,-1.),(2.6,0)],hpit=[(0,0),(.55,1.0),(.95,-4.),(1.45,-3.6),(1.95,4.6),(2.3,1.),(2.6,0)],hyaw=[(0,0),(.9,-7.),(1.5,-7.5),(2.0,-1.),(2.6,0)],lean=[(0,0),(.6,1.6),(1.2,-.8),(1.9,1.5),(2.6,0)],yaw=[(0,0),(.7,4.),(1.8,3.5),(2.6,0)],up=[(0,0),(.6,4.),(1.8,3.),(2.6,0)],br=[(0,0),(.9,1.),(1.9,-.8),(2.6,0)],w=[(0,0),(.9,-.3),(1.8,-.3),(2.6,0)])); return beardhand(p,k,q,lift)
# ---- laugh: head back, belly and beard shake, slaps his belly
LAUGH=2.6
L1=K((-.150,-.268,.945),(.86,-.30,-.10),(.18,.96,.05),pole=(-.90,.35,-.50),fg=OPEN,th=(-2,6,6,10),sp=3); L2=K((-.175,-.335,.990),(.80,-.42,.10),(.22,.94,.0),pole=(-.90,.35,-.50),fg=OPEN,th=(-4,4,6,12),sp=4)
def laugh_pose(sk,t):
    e=Curve([(0,0),(.18,0),(.42,1),(1.50,.85),(2.15,.12),(2.5,0),(2.6,0)])(t); ha=math.sin(2*math.pi*(4.6*t-.35*max(0,t-1.2)*t)); h2=math.sin(2*math.pi*(4.6*(t-.05)-.35*max(0,t-1.25)*(t-.05))); q=mixch(t,hpit=[(0,0),(.16,2.),(.50,-14.),(1.05,-10.),(1.55,4.),(2.1,2.),(2.6,0)],lean=[(0,0),(.16,2.5),(.52,-7.5),(1.0,-4.5),(1.55,6.),(2.1,2.),(2.6,0)],up=[(0,0),(.45,5.),(1.6,3.),(2.6,0)],upl=[(0,0),(.45,4.),(1.6,2.5),(2.6,0)],hroll=[(0,0),(.6,3.),(1.6,-1.5),(2.6,0)],yaw=[(0,0),(.7,3.),(1.6,-2.),(2.6,0)],pz=[(0,0),(1.5,-.004),(2.6,0)])
    q['belly']=.0105*e*ha; q['up']+=3.6*e*h2; q['upl']+=3.0*e*h2; q['hpit']+=2.6*e*h2; q['lean']+=1.5*e*ha; q['pz']=q.get('pz',0)+.0032*e*ha; p=stand(sk,**q); return righthand(p,[(0,HOME),(.10,HOME),(.42,L2),(.60,L1),(.86,L2),(1.04,L1),(1.30,L2),(1.48,L1),(1.95,L1),(2.45,HOME),(2.6,HOME)],t,add=np.array([0,-1.,0])*q['belly']*1.2)
# ---- offer: the open hand comes forward, waits, a small nudge ("take it")
OFFER=2.5
O0=K((-.262,-.285,.990),(-.10,-.86,.10),(.55,-.05,.82),fg=GRIP,th=(10,14,14,6)); O1=K((-.172,-.462,1.110),(.06,-.96,.16),(.12,.06,1.),pole=(-.70,.45,-1.),fg=dict(index=(12,16,9),middle=(14,18,10),ring=(17,20,11),pinky=(20,22,12)),th=(-2,4,6,12),sp=2); O2=K((-.166,-.484,1.104),(.06,-.97,.10),(.12,.02,1.),pole=(-.70,.45,-1.),fg=dict(index=(8,12,7),middle=(10,14,8),ring=(13,17,9),pinky=(16,19,10)),th=(-6,2,4,14),sp=3)
def offer_pose(sk,t): p=stand(sk,**mixch(t,lean=[(0,0),(.70,5.),(1.15,4.6),(1.32,6.2),(1.7,4.4),(2.2,0),(2.5,0)],yaw=[(0,0),(.16,-2.),(.70,8.),(1.7,7.5),(2.25,0),(2.5,0)],fwd=[(0,0),(.7,8.),(1.7,8.),(2.2,0),(2.5,0)],hpit=[(0,0),(.45,3.5),(.80,.5),(1.18,-1.),(1.34,3.2),(1.6,0),(2.5,0)],hroll=[(0,0),(.8,-2.4),(1.7,-2.),(2.3,0),(2.5,0)],w=[(0,0),(.8,-.45),(1.7,-.4),(2.5,0)],py=[(0,0),(.8,-.012),(1.7,-.012),(2.4,0),(2.5,0)])); return righthand(p,[(0,HOME),(.05,HOME),(.36,O0),(.76,O1),(1.14,O1),(1.32,O2),(1.50,O1),(1.74,O1),(2.10,O0),(2.44,HOME),(2.5,HOME)],t)
# ---- take: reaches out, closes the hand, draws it in, looks at it, puts it to his belt
TAKE=2.4
T1=K((-.185,-.456,1.100),(.02,-.97,.12),(.42,-.02,.90),pole=(-.72,.45,-1.),fg=OPEN,th=(-10,0,2,16),sp=4); T2=K((-.185,-.464,1.096),(.02,-.97,.12),(.46,-.02,.88),pole=(-.72,.45,-1.),fg=GRIP,th=(14,16,16,8)); T3=K((-.205,-.330,1.070),(.20,-.86,.42),(.52,.22,.82),pole=(-.80,.45,-.90),fg=GRIP,th=(14,16,16,8))
def take_pose(sk,t): p=stand(sk,**mixch(t,lean=[(0,0),(.55,4.6),(.95,5.),(1.35,1.2),(1.8,1.6),(2.4,0)],yaw=[(0,0),(.60,7.5),(.95,7.),(1.5,2.),(2.4,0)],fwd=[(0,0),(.6,8.),(1.,7.),(1.5,0),(2.4,0)],hpit=[(0,0),(.5,2.),(.98,3.),(1.22,7.5),(1.62,7.),(1.95,.5),(2.4,0)],hyaw=[(0,0),(1.2,-4.),(1.6,-4.),(2.0,0),(2.4,0)],hroll=[(0,0),(1.3,-2.),(1.7,-1.5),(2.4,0)],w=[(0,0),(.6,-.4),(1.4,-.1),(2.4,0)],py=[(0,0),(.6,-.012),(1.3,-.002),(2.4,0)])); return righthand(p,[(0,HOME),(.05,HOME),(.30,O0),(.66,T1),(.86,T1),(1.00,T2),(1.12,T2),(1.40,T3),(1.72,T3),(2.32,HOME),(2.4,HOME)],t)
# ---- no: shakes his head, the flat hand cuts it off
NO=1.8
N0_=K((-.215,-.350,1.105),(.30,-.88,.20),(.10,.25,-1.),pole=(-.90,.35,-.50),fg=dict(index=(6,8,5),middle=(8,10,6),ring=(11,13,7),pinky=(14,15,8)),th=(4,8,8,0)); N1_=K((-.410,-.330,1.080),(-.42,-.86,.05),(.05,.10,-1.),pole=(-.95,.40,-.45),fg=dict(index=(2,5,3),middle=(3,6,4),ring=(5,8,5),pinky=(7,10,6)),th=(-4,4,6,8),sp=3)
def no_pose(sk,t): p=stand(sk,**mixch(t,hyaw=[(0,0),(.22,7.5),(.50,-8.5),(.78,7.),(1.04,-4.5),(1.3,1.),(1.8,0)],hpit=[(0,0),(.3,2.),(1.0,2.4),(1.8,0)],lean=[(0,0),(.35,1.6),(.70,-2.),(1.1,-1.4),(1.8,0)],yaw=[(0,0),(.34,4.),(.70,-4.5),(1.1,-3.5),(1.8,0)],up=[(0,0),(.35,3.),(.7,2.),(1.8,0)],hroll=[(0,0),(.6,-1.5),(1.8,0)])); return righthand(p,[(0,HOME),(.04,HOME),(.36,N0_),(.44,N0_),(.70,N1_),(1.04,N1_),(1.40,K((-.325,-.255,.985),(-.10,-.82,-.40),(.70,.55,-.30),fg=RELAX,th=(4,8,8,6))),(1.74,HOME),(1.8,HOME)],t)
CLIPS=dict(idle=(IDLE,idle_pose),listen=(LISTEN,listen_pose),talk=(TALK,talk_pose),greet=(GREET,greet_pose),point=(POINTS,point_pose),shrug=(SHRUG,shrug_pose),think=(THINK,think_pose),laugh=(LAUGH,laugh_pose),offer=(OFFER,offer_pose),take=(TAKE,take_pose),no=(NO,no_pose)); LOOPS=('idle','listen','talk')
if __name__=='__main__':
    sk=Skel.stored(A+'/wip/rig.npz'); M,C,U=[],[],[]; L0=mats(sk,listen_pose(sk,0.)); only=sys.argv[1:]
    for n,(d,fn) in CLIPS.items():
        if only and n not in only: continue
        k=int(round(d*FPS)); k+=k%2; P=[fn(sk,f/k*d) for f in range(k+1)]; m=np.stack([mats(sk,p) for p in P]); M.append(m); C+=[n]*(k+1); U+=[f/k for f in range(k+1)]; W=np.stack([[p.pos(b) for b in sk.names] for p in P]); v=np.linalg.norm(np.diff(W,axis=0),axis=2)*FPS; ac=np.linalg.norm(np.diff(W,2,axis=0),axis=2)*FPS*FPS; g=lambda a,b:np.abs(a-b).max().round(4)
        print(f'{n:7s} {k/FPS:.2f} s; seam {g(m[0],m[-1])} to listen {g(m[0],L0)} {g(m[-1],L0)}; fastest {v.max():.2f} m/s {sk.names[v.max(0).argmax()]}; sharpest {ac.max():.0f} m/s2 at {ac.max(1).argmax()/FPS:.2f} s {sk.names[ac.max(0).argmax()]}; reach fails',[(s,sum(not p.info[s][0] for p in P)) for s in 'lr'],'twist r',min(p.info['r'][1] for p in P),max(p.info['r'][1] for p in P),'wrist',max(p.info['r'][2] for p in P))
    if not only: rest=np.repeat(np.eye(4)[None],len(sk.names),0)[None]; np.savez(A+'/wip/clips.npz',M=np.concatenate([rest]+M),clip=np.array(['rest']+C),u=np.array([0.]+U),names=np.array(sk.names))
