# acting of the pair: act(t) -> bone matrices (world, rest -> posed) of person and dog and a few values for cloth and fur. Everything in the loop runs with k/8 Hz
from pair_kit import *
LED=6.0; HX,HY,HYAW=-.430,-.285,-4.0; DX,DY,DYAW,DS=-.016,-.130,20.0,1.085            # places, turn (degrees, + = to the left seen from behind), size of the dog
Wh=np.zeros((3,4)); Wh[:,:3]=rot(Z,180+HYAW); Wh[:,3]=(HX,HY,LED); Wd=np.zeros((3,4)); Wd[:,:3]=rot(Z,180+DYAW)*DS; Wd[:,3]=(DX,DY,LED)
def mul(A,B): o=np.empty(B.shape); o[...,:3]=A[:,:3]@B[...,:3]; o[...,3]=B[...,3]@A[:,:3].T+A[:,3]; return o
def inv_pt(A,p): return np.linalg.solve(A[:,:3],np.asarray(p,float)-A[:,3])
K=lambda *k:Curve(k)
AMP=[1.]                                                          # 0 = the still middle pose, the clothes were simulated in it
from pair_kit import wave as _w
def wave(u,k=1,ph=0.): return AMP[0]*_w(u,k,ph)
# the short moment between the two (seconds): dog looks up first, the person answers, the person looks away last. every joint with its own delay
UPh=K((9.34,0),(9.52,.10),(9.98,1.03),(10.22,1.0),(10.70,.97),(11.05,.42),(11.38,.0)); UPn=K((9.28,0),(9.48,.14),(9.92,.98),(10.2,1.0),(10.74,.98),(11.12,.40),(11.46,.0)); UPc=K((9.40,0),(10.05,1.),(10.80,.95),(11.52,0))
DNh=K((9.62,0),(9.82,.12),(10.30,1.02),(10.52,1.0),(10.86,.96),(11.18,.40),(11.46,.0)); DNn=K((9.58,0),(9.80,.16),(10.24,.98),(10.5,1.0),(10.90,.97),(11.22,.40),(11.52,.0)); DNb=K((9.60,0),(10.36,1.),(10.95,.95),(11.72,0))
SCR=K((9.9,0),(10.25,1.),(10.75,1.),(11.3,0))                    # the hand scratches a little stronger while they look at each other
EARU=K((9.22,0),(9.42,1.),(9.75,.35),(10.6,.25),(11.2,0))        # ears go up before the head moves
WAG=K((9.7,0),(10.1,1.),(10.9,.9),(11.7,0))
def dog_pose(sk,t,gust):
    u=((t-12.)/8.)%1.; p=sk.pose(); br=wave(u,4,.02); br2=wave(u,4,.14); sw=wave(u,1,.1); h,n,c=UPh(t),UPn(t),UPc(t); w=WAG(t); sniff=pulse(u,.62,.03)*wave(u,16)
    look=wave(u,1,.55)*2.6+wave(u,2,.1)*1.2; nod=1.3*wave(u,1,.27)+.7*wave(u,2,.6)+.8*sniff; Y0=-DYAW-1.5
    fl=AMP[0]*(pulse(u,.385,.012)*1.-.55*pulse(u,.405,.012)+.25*pulse(u,.425,.014))                                  # one flick of the right ear at 15.1 s
    sit(p,(.002*sw+.006*c,0,.0015*br),(2,0,.4*sw),(1+2*c,.5*br,.3*sw+1.5*c),(-1+6*c,1.1*br+1.5*c,2.*c),
        (Y0*.42+look*.5+22*n,.9*br2-6+nod*.4-16*n,-2+6*n),(Y0+look+56*h,1.+nod-44*h,1.+.8*wave(u,1,.8)+16*h),None,scap=(17,17),hyaw=(32,36))
    e=EARU(t)
    for s,o,ph,f in (('L',1,.0,0.),('R',-1,.11,fl)):
        g=float(gust(t-ph,DX+.1*o,DY,.7*(o<0))); q=[(g*g*15+3.5*g*wave(u,13,ph*3-.13*j)+2.2*g*wave(u,21,ph*5-.17*j))*(0,.12,.35,.8,1.,1.1)[j] for j in range(6)]
        ear_chain(p,s,back=9*(g-.35)-10*e+30*f-6*h,out=5*(g-.4)-6*e+26*f+(5*h if o>0 else 0),fold=-22*e-10*f,tw=14*f+5*(g-.4),w=q)
    f=(9.7<t<11.8)*w; q=2*math.pi*(t-9.7)*2.2; tail_chain(p,lambda s:-14-62*s**1.25+(7*wave(u,2,-.16*s)+3*wave(u,1,.3-.1*s))*(.35+.9*s)+f*(9+24*s)*math.sin(q-2.4*s),-30)
    return p,dict(br=br,flick=fl)
NAPE=np.array([.046,-.285,.676]); NAPE_N=unit([.56,.44,.70])     # place of the palm on the neck of the dog (rest pose, his left side is +x) and direction out of the neck there
def hero_pose(sk,t,gust,dg,dsk):
    u=((t-12.)/8.)%1.; p=sk.pose(); br=wave(u,2,.04); br2=wave(u,2,.12); sw=wave(u,1,.3); sw2=wave(u,1,.05); h,n,b=DNh(t),DNn(t),DNb(t)
    # weight on the left leg, the pelvis sinks to the right, the spine leans over to the dog, the head comes back upright
    pel=(.034+.004*sw,.006+.003*sw2,-.031-.004*b); pr=(-3+.4*sw,-1.0,-4.5+.25*sw-.6*b); sp=(-3-5*b+.4*sw2,2.5+.5*br+4*b,-12.2-2.4*b+.3*sw)
    look=1.6*wave(u,1,.62)+.8*wave(u,2,.3); hd=(-9+look-33*h,2+.7*wave(u,1,.1)-.3*br2+27*h,-1.5+.5*sw2-6.*h)
    p.move('pelvis',pel); p.set('pelvis',ypr(*pr)); bend(p,SPINE,ypr(*sp),(.36,.36,.28)); H=ypr(*hd); N=ypr(-5+look*.5-15*n,1+16*n,-1-6*n); p.set('neck_01',slerp(p.D('spine_03'),N,.72)); p.set('head',H)
    p.add('clavicle_l',rot(Y,4.5-.8*br)@rot(Z,3)); p.add('clavicle_r',rot(Y,-(8.8-.6*br))@rot(Z,2))
    leg(p,'l',(.115,-.205,0),9,0,0,8); leg(p,'r',(-.150,-.262,0),-20,3,2,12)
    f,_=arm_down(p,'l',14.5+.3*br,-6+.6*sw,15+.8*sw2,30); set_hand(p,'l',hand_R(sk,'l',unit(f*.62+np.array([-.02,-.06,-.40])),unit([-.86,.42,-.05]))); fingers(p,'l',{k:tuple(x*(1.15+.05*sw) for x in v) for k,v in RELAX.items()},0,(6,10,8,-6),fan=.42)
    # right hand on the neck: place and turn come from the dog, the arm follows by inverse kinematics
    st=wave(u,2,.0); st2=wave(u,2,.12); s=SCR(t); sc=s*math.sin(2*math.pi*3.1*(t-9.9))
    q=NAPE+np.array([.004*st2,.013*st+.006*sc,-.006*st]); Pn,Dn=dg.at('neck',q),dg.D('neck'); Pc,Dc=dg.at('chest',q),dg.D('chest'); k=.62; Pw=Wd[:,:3]@(Pn*k+Pc*(1-k))+Wd[:,3]; Nw=Wd[:,:3]@(slerp(Dc,Dn,k)@NAPE_N)/DS; Pf=inv_pt(Wh,Pw); Nf=unit(Wh[:,:3].T@Nw)
    fd=np.array([-.52,-.10,-.84]); R=hand_R(sk,'r',unit(fd),-Nf); w0=sk.P0['hand_r']; palm0=sk.P0['middle_01_r']*.62+w0*.38; fn,pn,_=palm(sk,'r'); tgt=Pf+Nf*.030-R@(palm0-w0)
    sh=p.pos('upperarm_r'); ok=p.ik('upperarm_r','lowerarm_r',sk.P0['hand_r'],tgt,unit([-.55,.80,.0])); set_hand(p,'r',R,.5)
    c=1+.10*st+.16*sc; fingers(p,'r',dict(index=(12*c,20*c,12),middle=(16*c,24*c,14),ring=(20*c,25*c,14),pinky=(22*c,24*c,14)),3+1.5*st,(-6+7*st2+9*sc,8+6*st2,10,-4),fan=.62)
    return p,dict(br=br,b=b,ok=ok[1],reach=float(np.linalg.norm(tgt-sh)))
def still(H,D):
    """middle pose of the loop without any movement: bone matrices in the figure space of the person"""
    AMP[0]=0.; d,_=dog_pose(D,12.,lambda *a:.45); h,j=hero_pose(H,12.,None,d,D); AMP[0]=1.; return h.mats(),d.mats(),j
def act(H,D,t,gust):
    d,i=dog_pose(D,t,gust); h,j=hero_pose(H,t,gust,d,D); return mul(Wh,h.mats()),mul(Wd,d.mats()),dict(dog=i,hero=j,h=h,d=d)
