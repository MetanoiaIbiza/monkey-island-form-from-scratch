# acts.py : the eleven clips of Pepa, written as keys for trunk, head and both hands (world-space turns, two-bone arms and legs). she stands behind her counter, talks with hands, shoulders and hips, and never with both arms in mirror
# loops: idle 8 s (stirs in the bowl on the counter, knocks the ladle off, straightens up with a hand on her hip and looks out, stirs again), listen 5 s, talk 6 s; single gestures that begin and end in the first pose of listen
# run without Blender: writes wip/clips.npz (skin matrices of all frames, for hide.py and quick pictures).  assemble.py calls add_clips(rig, fps)
import json,math,os,sys; from paths import S,A
from posekit import *; from kit import squash
FPS=30; FING=('index','middle','ring','pinky'); SPINE=['spine_01','spine_02','spine_03']
# ---- building blocks (as in the clips of the player and of Tomeu)
def palm(sk,s):
    w,m,i,l=(sk.P0[n+'_'+s] for n in ('hand','middle_01','index_01','pinky_01')); f=unit(m-w); a=unit(i-l); n=unit(np.cross(f,a))*(1 if s=='l' else -1); return f,n,a
def foot(p,s,ball,yaw,heel=0.,toe=0.,roll=0.):
    sk=p.s; R=rot(Z,yaw)@rot(Y,roll); b=sk.P0['ball_'+s]; t=np.array([ball[0],ball[1],b[2]+ball[2]]); Rf=R@rot(X,heel); return t+Rf@(sk.P0['foot_'+s]-b),Rf,R@rot(X,-toe)
def leg(p,s,ball,yaw,heel=0.,toe=0.,knee=0.,roll=0.):
    o=1 if s=='l' else -1; a,Rf,Rt=foot(p,s,ball,yaw,heel,toe,roll); ok=p.ik('thigh_'+s,'calf_'+s,p.s.P0['foot_'+s],a,rot(Z,o*knee)@np.array([0,-1,.3])); p.set('foot_'+s,Rf); p.set('ball_'+s,Rt); return ok[1]
def hand_R(sk,s,fingers,palm_n): f,n,_=palm(sk,s); return align(f,n,fingers,palm_n)
def set_hand(p,s,R,share=.6):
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
C4=lambda i,m,r,l:dict(index=i,middle=m,ring=r,pinky=l)
RELAX=C4((12,18,10),(18,24,12),(22,27,14),(25,28,14)); FIST=C4((60,80,46),(64,84,48),(66,86,48),(68,86,46)); POINT=C4((2,5,3),(66,86,50),(70,88,50),(72,88,48)); OPEN=C4((2,8,5),(8,12,7),(13,16,9),(17,18,10)); FLAT=C4((3,6,4),(5,8,5),(8,10,6),(11,12,8)); PURSE=C4((44,34,12),(46,38,14),(48,42,16),(52,44,18)); RIM=C4((6,20,16),(10,24,18),(14,26,18),(18,28,18)); ONHIP=C4((16,20,12),(20,24,14),(24,28,16),(28,30,16)); CHIN=C4((14,12,6),(52,64,36),(60,72,40),(64,74,40)); CUP=C4((10,18,12),(14,22,14),(18,24,14),(22,24,14)); BELLY=C4((10,16,10),(14,20,12),(17,22,12),(20,22,12))
def fmix(a,b,t): return {g:tuple(lerp(x,y,t) for x,y in zip(a[g],b[g])) for g in FING}
def tmix(a,b,t): a=tuple(a)+(0,)*(4-len(a)); b=tuple(b)+(0,)*(4-len(b)); return tuple(lerp(x,y,t) for x,y in zip(a,b))
def on(p,b,x): return p.pos(b)+p.D(b)@(np.asarray(x,float)-p.s.P0[b])
# ---- places of the hands: P = centre of the palm (rest pose, metres, moves with bone fr), f = direction of the fingers, n = where the palm looks, pole = where the elbow goes
def H(P,f,n,pole,fing,th=(4,6,6,0),fr='spine_03',sp=0.,fan=.45,turn=1.,sh=.6,live=1.): return dict(live=live,P=np.array(P,float),f=unit(f),n=unit(n),pole=np.array(pole,float),fing=fing,th=th,fr=fr,sp=sp,fan=fan,turn=turn,sh=sh)
HIPL=H((.199,-.040,.985),(-.12,-.86,-.50),(-1.,.10,-.10),(.95,.55,.10),ONHIP,(-14,8,10,16),fr='pelvis',fan=.3)
BELR=H((-.040,-.212,1.030),(.95,-.16,.20),(.14,1.,-.10),(-.95,.35,-.45),BELLY,(0,6,6,6),fr='spine_01',fan=.35)
OPR=H((-.092,-.322,1.380),(.24,-.78,.46),(.12,.34,1.),(-.72,.45,-1.),OPEN,(-8,4,4,12),sp=2)
OPR2=H((-.108,-.352,1.342),(.06,-.90,.24),(.10,.12,1.),(-.72,.45,-1.),OPEN,(-8,4,4,12),sp=3)
HEART=H((-.012,-.157,1.250),(.80,-.16,.52),(-.05,.93,-.30),(-.95,.10,-.55),FLAT,(2,6,6,4))
OUTR=H((-.168,-.268,1.384),(-.44,-.62,.62),(.05,-.16,1.),(-.75,.45,-1.),OPEN,(-10,2,2,14),sp=4)
OUTL=H((.152,-.290,1.344),(.38,-.80,.42),(-.05,-.02,1.),(.80,.45,-1.),OPEN,(-10,2,2,14),sp=3)
PURR=H((-.082,-.300,1.378),(.12,-.42,.90),(.10,.88,.44),(-.82,.35,-1.),PURSE,(30,16,6,-6),fan=.0)
WAVE=H((-.192,-.216,1.474),(-.08,-.12,1.),(.12,-1.,-.05),(-.72,.25,-1.),OPEN,(-8,2,2,12),sp=5)
FINR=H((-.104,-.300,1.392),(.02,-.20,1.),(.26,-1.,-.10),(-.80,.35,-1.),POINT,(36,34,30,0))
CHINR=H((-.052,-.222,1.330),(.26,.16,.94),(.30,.95,-.12),(-.45,-.25,-1.),CHIN,(8,12,8,6),fr='neck_01')
UNDL=H((-.075,-.238,1.075),(-.92,-.22,.10),(-.10,.55,.80),(.85,.15,-.60),RELAX,(0,6,6,6))
OFFR=H((-.052,-.408,1.330),(.12,-.97,.14),(.02,.14,1.),(-.75,.40,-1.),CUP,(-10,4,4,16),sp=1)
TAKR=H((-.050,-.416,1.318),(.16,-.96,.06),(.04,.06,1.),(-.75,.40,-1.),OPEN,(-10,4,4,16),sp=3)
KEEP=H((-.046,-.226,1.232),(.78,-.42,.34),(.10,.78,.62),(-.95,.30,-.60),C4((40,52,30),(44,56,32),(48,58,32),(50,58,32)),(20,20,16,0))
SHRR=H((-.180,-.264,1.370),(-.50,-.66,.46),(-.05,-.12,1.),(-.72,.50,-1.),OPEN,(-10,2,2,14),sp=5)
SHRL=H((.164,-.274,1.340),(.48,-.72,.34),(.04,-.10,1.),(.78,.50,-1.),OPEN,(-10,2,2,14),sp=4)
ACROSS=H((.062,-.262,1.338),(.84,.42,.33),(-.46,.86,-.10),(-.90,-.05,-.62),POINT,(26,28,26,0),turn=.8)
LAUR=H((-.014,-.160,1.238),(.84,-.20,.42),(-.02,.93,-.32),(-.95,.12,-.55),FLAT,(2,6,6,4))
if os.path.exists(A+'/src/laid.json'):          # places where a hand lies on her clothes, found by lay.py: nothing goes into the cloth, the finger pads just touch it
    for k_,v_ in json.load(open(A+'/src/laid.json')).items(): globals()[k_].update({a:unit(np.array(b,float)) if a in 'fn' else np.array(b,float) if a in('P','pole') else {g:tuple(c) for g,c in b.items()} if a=='fing' else tuple(b) if a=='th' else b for a,b in v_.items()})
FEET=dict(l=((.108,-.150,0),13),r=((-.118,-.172,0),-20))
def place(p,s,k):
    """world position of the palm and turn of the hand for a place"""
    C=slerp(I3,p.D(k['fr']),k['turn']); return on(p,k['fr'],k['P']),C@hand_R(p.s,s,k['f'],k['n'])
def reach(p,s,T,R,pole,off=.55,share=.6):
    sk=p.s; c=sk.P0['hand_'+s]+(sk.P0['middle_01_'+s]-sk.P0['hand_'+s])*off; w=np.asarray(T,float)-R@(c-sk.P0['hand_'+s]); ok=p.ik('upperarm_'+s,'lowerarm_'+s,sk.P0['hand_'+s],w,pole); tw=set_hand(p,s,R,share); p.info=getattr(p,'info',{}); p.info[s]=(ok[1],round(tw[0]),round(tw[1]))
WAY={c:{k:np.array(v,float) for k,v in q.items()} for c,q in json.load(open(A+'/src/way.json')).items()} if os.path.exists(A+'/src/way.json') else {}; NOW=''          # written by way.py: small detours (30 per second) that lead a hand round the body on its way
def way(s,t):
    q=WAY.get(NOW,{}).get(s)
    if q is None: return np.zeros(3)
    x=min(max(t*30.,0.),len(q)-1.); i=min(int(x),len(q)-2); return q[i]*(1-x+i)+q[i+1]*(x-i)
def hand(p,s,tr,t,per=None,lag=.055,off=None,dur=2.5):
    """tr: [(time, place, way)...]: the hand rests on a place at its time and travels to the next one on an arc (way = push at half time, metres); the wrist follows a little later, the fingers last"""
    n=len(tr); way_=way(s,t%per if per else t)
    if per: t=t%per; tr=tr+[(tr[0][0]+per,)+tuple(tr[0][1:])]; t=t if t>=tr[0][0] else t+per
    i=max(0,sum(1 for q in tr if q[0]<=t)-1); i=min(i,len(tr)-2) if len(tr)>1 else 0; a=tr[i]; b=tr[i+1] if len(tr)>1 else a; d=max(b[0]-a[0],1e-6); f=lambda L: smooth((t-a[0]-L)/d); k=f(0); lg=min(lag,d*.25); kr=f(lg)*(1 if t-a[0]<d else 1); kr=min(1.,kr+(smooth((t-a[0])/d)-kr)*smooth((t-a[0])/d)); kf=min(1.,f(lg*1.5)+(k-f(lg*1.5))*k); kf=smooth(((t-a[0])/d-b[3][0])/(b[3][1]-b[3][0])) if len(b)>3 else kf          # b[3]: part of the way in which the fingers change
    Ta,Ra=place(p,s,a[1]); Tb,Rb=place(p,s,b[1]); w=np.asarray(b[2] if len(b)>2 and b[2] is not None else (0,0,0),float); T=Ta*(1-k)+Tb*k+w*math.sin(math.pi*k); R=slerp(Ra,Rb,kr); pole=a[1]['pole']*(1-k)+b[1]['pole']*k
    if off: o=off(t); T=T+p.D('spine_03')@np.asarray(o[0],float); R=R if len(o)<2 or o[1] is None else o[1]@R
    T=T+way_
    reach(p,s,T,R,pole,share=lerp(a[1]['sh'],b[1]['sh'],k)); fg=fmix(a[1]['fing'],b[1]['fing'],kf); lv=lambda j:1.8*(math.sin(2*math.pi*(t/(per or dur)*(1+j%2)+.17*j+(0 if s=='l' else .4)))-math.sin(2*math.pi*(.17*j+(0 if s=='l' else .4)))); fg={g:tuple(x+lv(j)*(1-.4*m)*lerp(a[1]['live'],b[1]['live'],kf) for m,x in enumerate(fg[g])) for j,g in enumerate(FING)}; fingers(p,s,fg,lerp(a[1]['sp'],b[1]['sp'],kf),tmix(a[1]['th'],b[1]['th'],kf),lerp(a[1]['fan'],b[1]['fan'],kf)); return k
# ---- trunk: x = her left, y = back, z = up (m); angles yaw, pitch, roll. order: pelvis shift 3, pelvis turn 3, spine turn 3, head (world) 3, shoulders up l r, forward l r
def body(p,v,br=0.):
    v=np.asarray(v,float); p.move('pelvis',v[:3]+[0,0,-.0065+.0010*br]); p.set('pelvis',ypr(*v[3:6])); bend(p,SPINE,ypr(v[6],v[7]-1.2*br,v[8]),(.22,.33,.45)); H_=ypr(*v[9:12]); p.set('neck_01',slerp(p.D('spine_03'),H_,.5)); p.set('head',H_); u=v[12:16]+np.array([.9*br,.9*br,0,0]); p.add('clavicle_l',rot(Y,-u[0])@rot(Z,-u[2])); p.add('clavicle_r',rot(Y,u[1])@rot(Z,u[3]))
    for s in 'lr': b,y=FEET[s]; leg(p,s,b,y,knee=9 if s=='l' else 16)
L0=np.array([.020,.004,0, -3,-2,-2.6, 2.5,3.5,3.8, .5,1.5,1.8, -1,-1.5,2,4.])
def st(**k):
    """state of the trunk as a change of the listening pose"""
    v=L0.copy(); ix=dict(x=0,y=1,z=2,py=3,pp=4,pr=5,sy=6,sp=7,sr=8,hy=9,hp=10,hr=11,ul=12,ur=13,fl=14,fr=15)
    for a,b in k.items(): v[ix[a]]+=b
    return v
def life(t,T,k=1.):
    """small movements that never stop, whole turns in T seconds"""
    v=np.zeros(16); w=lambda n,ph:math.sin(2*math.pi*(n*t/T+ph))-math.sin(2*math.pi*ph); v[0]=.0020*w(1,.1); v[1]=.0022*w(1,.45); v[6]=.7*w(1,.3); v[8]=.5*w(1,.05); v[9]=1.0*w(1,.62)+.5*w(2,.2); v[10]=.6*w(2,.45); v[11]=.7*w(1,.9); return v*k
def frame(sk,t,ST,RT,LT,per,T,brk,offr=None,offl=None,lf=1.):
    p=sk.pose(); body(p,ST(t)+life(t,per or T,lf),math.sin(2*math.pi*(brk*t/(per or T)-.22))); hand(p,'r',RT,t,per,off=offr,dur=T); hand(p,'l',LT,t,per,off=offl,dur=T); return p
# ---- loops
LIS=Curve([(0,st()),(1.05,st(hp=-.5)),(1.35,st(hp=2.6,y=-.002)),(1.62,st(hp=-.2)),(1.86,st(hp=1.6)),(2.2,st()),(2.9,st(x=-.026,pr=3.2,sr=-4.6,hr=-3.2,sy=1.5,py=1.0)),(3.9,st(x=-.028,pr=3.4,sr=-4.8,hr=-3.6,sy=2,py=1.2)),(4.65,st(x=-.004,pr=.4,sr=-.6,hr=-.4))],5.)
def listen(sk,t): return frame(sk,t,LIS,[(0,BELR)],[(0,HIPL)],5.,5.,2,offr=lambda t:((.004*math.sin(2*math.pi*t/2.5),0,.003*math.sin(2*math.pi*(t/2.5+.2))),None))
TA=Curve([(0,st(sp=2.5,sy=-3,hp=1,ur=2)),(.42,st(sp=4.5,sy=-5,hp=3,ur=1,y=-.006)),(.80,st(sp=2,sy=-3,hp=-1,ur=3,ul=1)),(1.12,st(sp=4.5,sy=-4,hp=3.2,ur=1,y=-.006)),(1.75,st(sp=-1,sy=3,hp=0,hr=4,ur=4,ul=4,x=-.010,pr=1)),(2.35,st(sp=1,sy=4,hp=2.5,hr=4.5,ur=3,ul=2,x=-.018,pr=2,sr=-2)),(3.00,st(sp=-1.5,sy=0,hp=-2,hr=-1,ur=5,ul=6,x=-.026,pr=3,sr=-3.5)),(3.42,st(sp=1.5,sy=-1,hp=1,hr=-3,ur=2,ul=3,x=-.024,pr=3,sr=-3.5)),(4.05,st(sp=4,sy=-5,hp=2,hr=0,ur=3,ul=0,x=-.008,pr=1,sr=-1)),(5.10,st(sp=5,sy=-6,hp=3,hr=1.5,ur=2,x=.002,y=-.006))],6.)
TR=[(0,OPR),(.42,OPR2,(0,0,.010)),(.80,OPR,(0,0,.006)),(1.12,OPR2,(0,0,.008)),(1.30,OPR2),(1.80,HEART,(-.03,-.045,.02)),(2.45,HEART),(3.02,OUTR,(.02,-.07,.02)),(3.42,OUTR),(4.05,PURR,(.02,-.05,-.03)),(5.25,PURR),(5.75,OPR,(-.02,-.02,.01))]
TL=[(0,HIPL),(2.52,HIPL),(3.16,OUTL,(.05,-.05,.02)),(3.62,OUTL),(4.35,HIPL,(.06,-.04,.02))]
def talk(sk,t):
    def offr(t): k=ease((t-4.0)/.15)*(1-ease((t-5.2)/.2)); w=math.sin(2*math.pi*(t-4.05)/.40); h=ease((t-1.8)/.2)*(1-ease((t-2.4)/.12))*max(0.,math.sin(2*math.pi*(t-1.85)/.30)); return (.002*w*k,-.010*w*k-.006*h,.020*w*k),rot(X,9*k*math.sin(2*math.pi*((t-4.05)/.40-.18)))
    return frame(sk,t%6.,TA,TR,TL,6.,6.,3,offr=offr,lf=.7)
BC=np.array([-.020,-.590,.8925]); LD=None
LADG=dict(c1=(52.3,-6.0),c2=(91.4,-1.9),c3=(80.0,7.6),sp=-3.0,fan=0.24,th=(7.0,33.1,72.2,50.0),out=0.0069,fwd=-0.0043,tilt=0.037,lean=0.118)          # found by grip2.py: fingers and palm close round the handle, the thumb goes across it and lies on the fingers (wear.py puts the ladle there)
def ladle_hand(p,sk,tip,top,nrm_):
    """right hand that holds the ladle: head of the ladle at tip, the handle runs through top"""
    global LD
    if LD is None: LD=dict(np.load(A+'/wip/ladle.npz'))
    d=unit(np.asarray(tip,float)-top); R=align(LD['d'],LD['n'],d,nrm_); w=np.asarray(tip,float)-R@(LD['tip']-sk.P0['hand_r']); ok=p.ik('upperarm_r','lowerarm_r',sk.P0['hand_r'],w,np.array((-.95,.45,-.55))); tw=set_hand(p,'r',R,.6); p.info=getattr(p,'info',{}); p.info['r']=(ok[1],round(tw[0]),round(tw[1])); fingers(p,'r',{g:tuple(LADG[c][0]+j*LADG[c][1] for c in ('c1','c2','c3')) for j,g in enumerate(FING)},LADG['sp'],LADG['th'],LADG['fan'])
RIMG=dict(at=-10.6,r=0.1525,z=0.9545,down=12.7,roll=26.0,c1=(31.9,1.3),c2=(4.0,-2.3),c3=(2.0,-1.2),sp=-2.4,th=(9.0,13.6,-2.1,21.2),fan=0.41)          # found by grip.py: palm and fingers outside on the wall of the bowl, thumb on the rim
def rim_place(g):
    a,d,k=(math.radians(g[q]) for q in ('at','down','roll')); f=(math.sin(a)*math.cos(d),-math.cos(a)*math.cos(d),-math.sin(d)); n=(-math.cos(a)*math.cos(k),-math.sin(a)*math.cos(k),math.sin(k)); return H((BC[0]+g['r']*math.cos(a),BC[1]+g['r']*math.sin(a),g['z']),f,n,(.90,.50,-.35),{q:(g['c1'][0]+j*g['c1'][1],g['c2'][0]+j*g['c2'][1],g['c3'][0]+j*g['c3'][1]) for j,q in enumerate(FING)},g['th'],fr='Root',turn=0.,fan=g['fan'],sp=g['sp'],live=.12)
RIML=rim_place(RIMG)
IDW=[.16,.040,.004,.134,.055,.032,.0]          # way of the left hand off the bowl and back: time, out, up; time, out, up, back
def idle(sk,t):
    T=8.; t=t%T; I0=dict(y=-.052,sp=11,pp=5,hp=14,ur=1,fr=5,fl=5)
    ID=Curve([(0,st(**I0)),(3.9,st(**{**I0,'hp':13})),(4.35,st(**{**I0,'sp':10,'hp':10,'ur':4})),(4.75,st(**{**I0,'sp':8,'hp':9,'ur':3})),(5.45,st(x=-.006,y=-.030,sp=-1.5,pp=1,hp=-2,hy=-9,sy=-2,sr=-1,ul=2,ur=1)),(6.35,st(x=-.022,y=-.028,sp=-2.5,pp=1,hp=-1,hy=-12,hr=-2,sy=-3,pr=3,sr=-4,ul=3,ur=2)),(6.95,st(x=-.012,y=-.034,sp=0,pp=2,hp=1,hy=4,hr=1,sy=1,pr=1.5,sr=-2,ul=1)),(7.6,st(**{**I0,'sp':9,'hp':11}))],T)
    turns=4; ph=-2*math.pi*(turns*ease_io(t/4.15)) if t<4.15 else 0.; k=smooth((t-7.35)/.55); a=ph if t<4.15 else 0.; q=smooth((t-4.10)/.42)*(1-k); lf=life(t,T,.7); s=math.sin; stir=1-smooth((t-3.7)/.5)+smooth((t-7.4)/.55); lf[6]+=stir*2.2*s(a+.6); lf[8]+=stir*1.3*s(a+1.9); lf[0]+=stir*.0045*s(a+1.5); lf[1]+=stir*.0040*s(a); lf[13]+=stir*2.0*s(a+1.0); lf[10]+=stir*.8*s(a+.4)
    p=sk.pose(); body(p,ID(t)+lf,math.sin(2*math.pi*(3*t/T-.1)))
    r=.052; tip1=BC+[r*math.cos(a),r*.9*math.sin(a),.056]; top1=BC+[-.030+.55*r*math.cos(a+.25),.075+.55*r*.9*math.sin(a+.25),.262]           # stirring
    tap=smooth((t-4.10)/.40)*(1-smooth((t-4.95)/.35)); kn=max(0.,s(2*math.pi*(t-4.47)/.24))*(1 if 4.47<t<4.95 else 0)*.020; tip2=BC+[-.112,.018,.150+kn]; top2=BC+[-.120,.140,.330+kn*.5]           # knocked off on the edge
    tip3=BC+[-.030,-.045,.062]; top3=BC+[-.098,.126,.215]                # leaning in the bowl while she looks up
    g=smooth((t-4.10)/.40); h=smooth((t-4.95)/.42); b=smooth((t-7.35)/.55); mix=lambda A_,B_,C_:((np.asarray(A_)*(1-g)+np.asarray(B_)*g)*(1-h)+np.asarray(C_)*h)*(1-b)+np.asarray(A_)*b
    tip=mix(tip1,tip2,tip3)+np.array([0,0,.085])*math.sin(math.pi*h)*(1 if t<6 else 0)*.6+np.array([0,0,.02])*math.sin(math.pi*b); top=mix(top1,top2,top3)+np.array([0,.01,.07])*math.sin(math.pi*h)*(1 if t<6 else 0)*.6; n_=mix((.80,.42,.12),(.86,.30,.10),(.86,.35,.10)); ladle_hand(p,sk,tip,top,n_)
    w1=ease((t-4.60)/IDW[0])*(1-ease((t-4.60-IDW[0])/.34)); w2=ease((t-7.45+IDW[3]+.22)/.22)*(1-ease((t-7.45+IDW[3])/IDW[3]))          # off the bowl and back to it from outside, so that no finger goes through the rim
    hand(p,'l',[(0,RIML),(4.60,RIML),(5.35,HIPL,(.09,.02,.05),(0,.30)),(6.75,HIPL),(7.45,RIML,(.08,.0,.06),(.62,1.)),(8.,RIML)],t,None,off=lambda t:((IDW[1]*w1+IDW[4]*w2,IDW[6]*w2,IDW[2]*w1+IDW[5]*w2),None),dur=8.); return p
def ease_io(x): x=min(1.,max(0.,x)); return x+.0*x if False else (x-math.sin(2*math.pi*x)/(2*math.pi)*.55)
# ---- single gestures
def gest(T,ST,RT,LT,offr=None,offl=None,brk=1): 
    S_=Curve([(0,st())]+ST+[(T,st())]); return lambda sk,t: frame(sk,min(max(t,0.),T),S_,[(0,BELR)]+RT+[(T,BELR,(-.02,-.03,.01))],[(0,HIPL)]+LT,None,T,brk,offr=offr,offl=offl,lf=0.)
def wv(t): k=ease((t-.50)/.16)*(1-ease((t-1.62)/.22)); w=math.sin(2*math.pi*(t-.52)/.42); return (-.022*w*k,0,.004*abs(w)*k),rot(Y,-17*k*math.sin(2*math.pi*((t-.52)/.42-.10)))
greet=gest(2.3,[(.22,st(sp=4,hp=3,ur=-2)),(.62,st(sp=-2,hp=-3,hr=5,sr=2,ur=9,ul=1,sy=3,y=-.004)),(1.20,st(sp=0,hp=0,hr=6,sr=2,ur=8,ul=2,sy=2,y=-.008)),(1.62,st(sp=2,hp=2.5,hr=3,ur=6,sy=1,y=-.006))],[(.60,WAVE,(-.03,-.07,.0)),(1.66,WAVE)],[(2.3,HIPL)],offr=wv)
def pu(t): k=ease((t-.58)/.12)*(1-ease((t-1.42)/.15)); w=math.sin(2*math.pi*(t-.60)/.42); d=unit([.80,.46,.36]); return tuple(d*.020*w*k),None
point=gest(2.2,[(.20,st(sy=-3,hp=2,ur=-1)),(.60,st(sy=9,py=3,sp=0,hy=10,hp=-1,hr=-3,ur=6,fr=6,x=-.012,pr=1.5)),(1.10,st(sy=11,py=3,sp=2,hy=5,hp=2,hr=-2,ur=6,fr=6,x=-.016,pr=2)),(1.55,st(sy=7,py=2,sp=1,hy=0,hp=2.5,ur=4,fr=3,x=-.010,pr=1))],[(.62,ACROSS,(-.05,-.07,-.01)),(1.50,ACROSS)],[(2.2,HIPL)],offr=pu)
shrug=gest(1.9,[(.16,st(sp=2,hp=2,ul=-2,ur=-2)),(.50,st(sp=-3,hp=-1,hr=-6,ul=13,ur=11,sr=-1.5,y=.006)),(.98,st(sp=-2,hp=1,hr=-7,ul=12,ur=12,sr=-2,y=.006)),(1.36,st(sp=3,hp=3,hr=-2,ul=-3,ur=-2,y=-.004))],[(.48,SHRR,(.0,-.05,.02)),(1.02,SHRR)],[(.10,HIPL),(.58,SHRL,(.04,-.05,.02)),(1.06,SHRL),(1.9,HIPL,(.05,-.03,.02))],offr=lambda t:((0,0,.010*math.sin(math.pi*min(1.,max(0.,(t-.48)/.5)))),None))
think=gest(2.5,[(.25,st(sp=3,hp=2)),(.70,st(sp=1,sy=4,hy=8,hp=-3,hr=5,ur=3,x=-.014,pr=1.5,sr=-1)),(1.30,st(sp=0,sy=5,hy=11,hp=-4,hr=6,ur=3,x=-.020,pr=2.5,sr=-2)),(1.85,st(sp=2,sy=3,hy=4,hp=2,hr=3,ur=2,x=-.012,pr=1))],[(.68,CHINR,(-.02,-.07,0)),(1.85,CHINR)],[(.12,HIPL),(.74,UNDL,(.05,-.08,.0)),(1.84,UNDL),(2.5,HIPL,(.06,-.07,.0))],offr=lambda t:((0,-.004*max(0,math.sin(2*math.pi*(t-.8)/.55)),.003*math.sin(2*math.pi*(t-.8)/.55)*ease((t-.7)/.2)*(1-ease((t-1.7)/.2))),None))
def lau(t):
    k=ease((t-.30)/.25)*(1-ease((t-1.35)/.75)); return k*math.sin(2*math.pi*(t-.30)*4.3)
_la=Curve([(0,st()),(.18,st(sp=3,hp=3,ul=-1,ur=-1)),(.54,st(sp=-9,hp=-14,hr=4,ul=6,ur=7,y=.014,pp=-1.5)),(1.00,st(sp=-6,hp=-10,hr=7,ul=6,ur=6,y=.010,sr=2.5)),(1.58,st(sp=7,hp=6,hr=4,ul=3,ur=4,y=-.008)),(2.0,st(sp=3,hp=2.5,hr=1,ul=1,ur=1)),(2.5,st())])
def laugh(sk,t):
    b=lau(t); p=sk.pose(); v=_la(t).copy(); v[7]+=2.8*b; v[10]+=1.7*lau(t-.03); v[12]+=4.4*b; v[13]+=4.8*lau(t+.02); v[2]+=.0030*b; body(p,v,math.sin(2*math.pi*(t/2.5-.22))); hand(p,'r',[(0,BELR),(.50,LAUR,(-.02,-.05,.01)),(1.85,LAUR),(2.5,BELR,(-.01,-.02,0))],t); hand(p,'l',[(0,HIPL)],t); return p
offer=gest(2.1,[(.22,st(sp=-2,hp=1,ur=2)),(.68,st(sp=7,sy=7,hp=2,hr=3,ur=2,fr=8,y=-.018,pp=1.5)),(1.35,st(sp=8,sy=7,hp=3.5,hr=5,ur=3,fr=9,y=-.020,pp=1.5)),(1.72,st(sp=3,sy=2,hp=1,hr=2,fr=3,y=-.006))],[(.24,KEEP,(-.01,-.02,.01)),(.72,OFFR,(-.03,-.02,.045)),(1.42,OFFR)],[(2.1,HIPL)],offr=lambda t:((0,-.008*math.sin(math.pi*min(1.,max(0.,(t-.95)/.42))),.014*math.sin(math.pi*min(1.,max(0.,(t-.95)/.42)))),None))
take=gest(2.2,[(.20,st(sp=2,hp=2)),(.62,st(sp=7,sy=7,hp=4,hr=2,fr=8,ur=2,y=-.018,pp=1.5)),(1.02,st(sp=6,sy=6,hp=5,hr=2,fr=7,ur=2,y=-.016,pp=1.5)),(1.45,st(sp=0,sy=-2,hp=6,hr=-2,ur=2,y=0)),(1.72,st(sp=1,sy=-2,hp=-1,hr=-3,ur=1))],[(.64,TAKR,(-.02,-.04,.03)),(.86,TAKR),(1.42,KEEP,(-.01,-.01,.05)),(1.70,KEEP)],[(2.2,HIPL)])
def wg(t): k=ease((t-.42)/.12)*(1-ease((t-1.28)/.16)); return (-.018*k*math.sin(2*math.pi*(t-.45)/.36),0,0),rot(Y,-24*k*math.sin(2*math.pi*((t-.45)/.36-.12)))
no=gest(1.9,[(.18,st(sp=3,hp=2)),(.46,st(sp=1,hy=-4,hp=3,hr=2,ur=4)),(.64,st(sp=2,hy=5,hp=3.5,hr=2,ur=4)),(.82,st(sp=2,hy=-5,hp=3.5,hr=2,ur=4)),(1.00,st(sp=2,hy=4,hp=3.5,hr=2,ur=4)),(1.22,st(sp=2,hy=-2,hp=3,hr=1,ur=3))],[(.46,FINR,(-.01,-.07,0)),(1.34,FINR)],[(1.9,HIPL)],offr=wg)
CLIPS=dict(idle=(8.,idle),listen=(5.,listen),talk=(6.,talk),greet=(2.3,greet),point=(2.2,point),shrug=(1.9,shrug),think=(2.5,think),laugh=(2.5,laugh),offer=(2.1,offer),take=(2.2,take),no=(1.9,no));
def named(n,fn):
    def g(sk,t): global NOW; NOW=n; return fn(sk,t)
    return g
CLIPS={n:(d,named(n,fn)) for n,(d,fn) in CLIPS.items()}; LOOPS=('idle','listen','talk')
def add_clips(rig,fps=FPS):
    sk=Skel(rig)
    for n,(d,fn) in CLIPS.items(): k=int(round(d*fps)); write(sk,n,[fn(sk,f/fps) for f in range(k+1)],fps)
if __name__=='__main__':
    sk=Skel.stored(A+'/wip/rig.npz'); M,C,U=[],[],[]; first=None
    for n,(d,fn) in CLIPS.items():
        k=int(round(d*FPS)); P=[fn(sk,f/FPS) for f in range(k+1)]; m=np.stack([mats(sk,p) for p in P]); M.append(m); C+=[n]*(k+1); U+=[f/k for f in range(k+1)]
        if n=='listen': first=m[0]
        tip=np.stack([p.pos('hand_r') for p in P]+[p.pos('hand_l') for p in P]).reshape(2,k+1,3); v=np.linalg.norm(np.diff(tip,axis=1),axis=2).max(1)*FPS; seam=np.abs(m[0]-m[-1]).max() if n in LOOPS else max(np.abs(m[0]-first).max(),np.abs(m[-1]-first).max()); st_=np.abs(np.diff(m,axis=0)).max((1,2,3)); ft=max(np.linalg.norm(p.pos('foot_'+s)-P[0].pos('foot_'+s)) for p in P for s in 'lr')
        print(f'{n:7s} {k+1:3d} frames  seam {seam:.4f}  largest step {st_.max():.3f} at {st_.argmax()/FPS:.2f}s  hand speed r {v[0]:.2f} l {v[1]:.2f} m/s  feet move {ft*1000:.1f} mm  out of reach {[sum(not p.info[s][0] for p in P) for s in "rl"]}  forearm turn r {min(p.info["r"][1] for p in P)}..{max(p.info["r"][1] for p in P)} l {min(p.info["l"][1] for p in P)}..{max(p.info["l"][1] for p in P)}  wrist r {max(p.info["r"][2] for p in P)} l {max(p.info["l"][2] for p in P)}')
    rest=np.repeat(np.eye(4)[None],len(sk.names),0)[None]; np.savez(A+'/wip/clips.npz',M=np.concatenate([rest]+M),clip=np.array(['rest']+C),u=np.array([0.]+U),names=np.array(sk.names))
