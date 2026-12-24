# the grandfather's own handwriting: every letter is a pen movement (own design), one unit = height of the small letters
import numpy as np,math,cv2
A={ # strokes of a letter: points x,y; second value = way to the next letter
'E':([[(1.02,1.62),(1.00,1.90),(.74,2.04),(.42,1.92),(.30,1.60),(.46,1.26),(.80,1.14),(.52,1.10),(.18,.82),(.06,.42),(.26,.06),(.66,-.02),(1.02,.18),(1.26,.50)]],1.30),
'l':([[(-.06,.34),(.20,.80),(.42,1.46),(.46,1.98),(.33,2.12),(.20,1.78),(.13,1.0),(.13,.32),(.26,.0),(.46,.12),(.62,.42)]],.56),
'g':([[(.80,.80),(.60,1.0),(.32,.94),(.12,.64),(.08,.28),(.23,.02),(.46,.10),(.68,.46),(.80,.90)],[(.83,1.0),(.80,.45),(.77,-.25),(.62,-.80),(.34,-.98),(.14,-.78),(.26,-.44),(.62,-.14),(.96,.18),(1.14,.44)]],1.08),
'u':([[(-.04,.40),(.10,.76),(.20,1.0),(.16,.55),(.20,.12),(.38,.0),(.60,.26),(.78,.70),(.83,1.0)],[(.83,1.0),(.79,.45),(.83,.08),(.97,.02),(1.14,.24),(1.24,.46)]],1.14),
'a':([[(.80,.80),(.60,1.0),(.32,.95),(.12,.64),(.08,.28),(.23,.02),(.46,.09),(.68,.44),(.81,.88)],[(.85,1.0),(.80,.50),(.83,.10),(.96,.01),(1.12,.20),(1.24,.46)]],1.14),
'r':([[(-.02,.46),(.10,.84),(.20,1.0),(.19,.60),(.16,.02)],[(.18,.42),(.30,.76),(.48,.98),(.66,.99),(.74,.86)]],.80),
'd':([[(.78,.78),(.58,.99),(.31,.94),(.11,.62),(.08,.27),(.23,.01),(.46,.09),(.67,.44),(.82,1.0)],[(1.02,2.06),(.92,1.56),(.82,.85),(.81,.28),(.92,.02),(1.10,.18),(1.24,.46)]],1.16),
'i':([[(-.04,.40),(.12,.76),(.22,1.0),(.18,.50),(.21,.10),(.34,.0),(.50,.18),(.64,.44)]],.58),
'n':([[(-.03,.52),(.08,.86),(.18,1.0),(.18,.60),(.15,.02)],[(.17,.40),(.34,.80),(.56,1.0),(.73,.88),(.76,.50),(.76,.12),(.90,.0),(1.06,.18),(1.20,.46)]],1.14),
't':([[(-.04,.40),(.16,.90),(.32,1.62),(.25,1.0),(.21,.30),(.32,.0),(.52,.12),(.68,.42)],[(-.08,1.02),(.20,1.06),(.62,1.16)]],.62),
'e':([[(-.02,.40),(.24,.46),(.50,.66),(.54,.90),(.36,1.02),(.15,.80),(.08,.42),(.20,.07),(.44,.01),(.68,.20),(.84,.46)]],.78),
's':([[(-.02,.42),(.20,.72),(.46,1.06),(.42,.84),(.52,.52),(.52,.20),(.34,.0),(.12,.08),(.10,.20)],[(.44,.05),(.62,.18),(.80,.46)]],.74),
'p':([[(-.02,.46),(.12,.86),(.24,1.10),(.20,.50),(.14,-.40),(.08,-1.02)],[(.18,.30),(.34,.74),(.58,1.0),(.82,.86),(.86,.44),(.66,.04),(.38,.03),(.20,.24)],[(.62,.03),(.86,.12),(1.06,.44)]],1.0),
'.':([[(0,0),(.03,-.04),(.05,.0)]],.2)}
def words(layer,P,spline,items,unit,sy,slant=.34,rot=0.,wd=(.078,.245),seed=4,track=.05,SS=2,rng=None):
    """items: (text, place of the base line at the first letter in metres, ink start density). unit = mm in x, sy = stretch in y. Returns the ends"""
    g=np.random.default_rng(seed); ends=[]; ca,sa=math.cos(math.radians(rot)),math.sin(math.radians(rot)); k=16
    def place(q,o): x=(q[:,0]+slant*q[:,1])*unit; y=q[:,1]*unit*sy; return np.stack([o[0]+(x*ca-y*sa)/1000,o[1]+(x*sa+y*ca)/1000],1)
    for txt,at,d0 in items:
        x=0.; dn=d0; late=[]
        for ch in txt:
            if ch==' ': x+=.62; dn=min(1.,dn+.10); continue
            base={'á':'a'}.get(ch,ch); S,adv=A[base]; f=1+g.normal(0,.028); rise=g.normal(0,.022); wob_=g.normal(0,.022,(2,)); a_=g.normal(0,.018)
            for s in S:
                q=np.array(s,float)*[f,f*(1+g.normal(0,.02))]; q+=g.normal(0,.013,q.shape); q=np.stack([q[:,0]*math.cos(a_)-q[:,1]*math.sin(a_),q[:,0]*math.sin(a_)+q[:,1]*math.cos(a_)],1)+[x,rise]; stroke(layer,P,spline,q,place,at,wd,dn,g,SS); dn=max(.80,dn-.012)
            if ch=='i': late.append(([(x+.30,1.46),(x+.36,1.52),(x+.38,1.44)],.30))
            if ch=='á': late.append(([(x+.58,1.34),(x+.74,1.62),(x+.98,1.98)],.0))
            x+=(adv+track)*f*(1+g.normal(0,.02))
        for s,b in late: stroke(layer,P,spline,np.array(s,float),place,at,(wd[0]*(1+b*2.6),wd[1]*(1+b*.4)) if b else (wd[0]*1.5,wd[1]*.95),.97,g,SS,up=.75)
        ends.append(place(np.array([[x,0.]]),at)[0])
    return ends
def stroke(layer,P,spline,q,place,at,wd,dens,g,SS,up=0.):
    c=spline(q,.018); n=len(c); t=np.gradient(c,axis=0); t/=np.maximum(np.hypot(*t.T),1e-9)[:,None]; sl=np.array([.32,.95]); down=np.clip(-(t@sl),0,1); m=np.arange(n)
    h=np.exp(-.5*(np.arange(-9,10)/4.)**2); h/=h.sum(); down=np.convolve(np.pad(down,9,'edge'),h,'valid'); w=wd[0]+(wd[1]-wd[0])*np.maximum(down**1.15,up); w*=.92+.16*np.abs(t[:,0]*.64+t[:,1]*-.77); w*=1+.07*np.interp(np.linspace(0,5,n),np.arange(6),g.standard_normal(6)); u=m*.018; L=u[-1]; w*=np.clip(.55+.45*u/.10,0,1)*np.clip(.35+.65*(L-u)/.16,0,1)
    nn=np.stack([-t[:,1],t[:,0]],1)*(w/2)[:,None]; l,r=P(place(c+nn,at))*SS,P(place(c-nn,at))*SS; k=16; a=np.round(np.stack([l[:-1],l[1:],r[1:],r[:-1]],1)*k).astype(np.int32); D=np.clip(255*dens*(.86+.16*down)*(1+.02*g.standard_normal())*(1+.06*np.interp(np.linspace(0,4,n),np.arange(5),g.standard_normal(5))),90,255)
    lo=np.floor(np.minimum(l,r).min(0)).astype(int)-12; hi=np.ceil(np.maximum(l,r).max(0)).astype(int)+12; buf=np.zeros((hi[1]-lo[1],hi[0]-lo[0]),np.uint8); a-=(lo*k).astype(np.int32)
    for i in range(n-1): cv2.fillConvexPoly(buf,a[i],int(D[i]),shift=4)
    ang=np.linspace(0,2*math.pi,14)[:-1]                                   # round joints, stretched like the letters
    for i in range(0,n,2):
        e=c[i]+np.stack([np.cos(ang),np.sin(ang)],1)*w[i]*.49; cv2.fillConvexPoly(buf,(np.round(P(place(e,at))*SS*k)-lo*k).astype(np.int32),int(D[min(i,n-2)]),shift=4)
    v=layer.a[lo[1]:hi[1],lo[0]:hi[0]]; np.maximum(v,buf,out=v)
