# the quiet sounds under the music: sea far below, wind, quill, lantern handle, one far gull, the dog breathing out, cloth in the wind
from band import *
CLICK,GULL,DOG=7.667,4.42,9.60
WIND=np.array([.55,-.83]); _G=[(1,.34,.3),(2,.26,1.9),(3,.20,4.1),(5,.12,.7),(8,.08,2.6)]
def gust(t,x=0.,y=0.,seed=0.):      # same formula as src/shot.py, so shirt and sound react to the same gusts
    s=(x*WIND[0]+y*WIND[1])/4.5; g=.5
    for k,a,p in _G: g=g+a*.5*np.sin(2*math.pi*k*(t-s)/8+p+seed*k*1.7)
    return np.clip(g,0,1)
rng=np.random.default_rng(4)
def rec(name,a,sec): x,_=sf.read(S+f'/smp/amb/{name}.wav',start=int(a*SR),frames=int(sec*SR),dtype='float32'); return x
def ring(name,a,sec=8.,x=1.8):
    """a piece of a recording made endless: its end dissolves into what comes before its start"""
    y=rec(name,a,sec+x); n,k=int(sec*SR),int(x*SR); u=np.arange(k)/k*np.pi/2; o=y[:n].copy(); o[:k]=y[:k]*np.sin(u)[:,None]+y[n:n+k]*np.cos(u)[:,None]; return o
def flat(x,win=1.2,amt=.8):
    """takes the swell out of a recording, so that the swell can be written by hand"""
    e=np.sqrt(uniform_filter1d((x.astype(np.float64)**2).mean(1),int(win*SR),mode='wrap')+1e-9); return (x*((e.mean()/e)**amt)[:,None]).astype(np.float32)
def noise(n): return rng.standard_normal((n,2)).astype(np.float32)
def per(y,f,*a):
    """filter for something periodic: runs it twice, keeps the settled round"""
    return f(np.concatenate([y,y]),*a)[len(y):]
def sea_film(n):
    y=rec('waves',7.02,n/SR+.1)[:n]; y=flt(flt(y,'high',95,2),'low',2600,2); t=np.arange(n)/SR; g=curve([(0,.30),(.9,.58),(2.2,.38),(3.6,.42),(6.,.70),(9.,.62),(16.,.62)],n); return place(y,0,.9)*g[:,None]
def sea_loop():
    y=flat(ring('waves',13.4)); y=per(y,lambda q:flt(flt(q,'high',95,2),'low',2600,2)); t=np.arange(len(y))/SR; g=.62+.20*np.sin(2*np.pi*(t-1.2)/8)+.06*np.sin(4*np.pi*t/8+1); return place(y,0,.9)*g[:,None]
def wind(n,loop):
    y=flat(ring('wind',12.)) if loop else rec('wind',10.4,n/SR+.1)[:n]; f=lambda q:flt(flt(q,'high',160,2),'low',1500,2); y=per(y,f) if loop else f(y); t=np.arange(n)/SR+(12 if loop else 0); return place(y,.1,1.)*(.25+.9*gust(t)**1.4)[:,None]
def cloth(n,loop):
    """shirt in the wind: dull flutter, only when the gust is strong. All tempi are whole numbers per 8 s"""
    t=np.arange(n)/SR+(12 if loop else 0); g=gust(t,-.5,-.3); a=np.zeros(n)
    for k,p,w in ((52,.4,1.),(67,2.1,.8),(83,4.,.5),(38,1.2,.7)): a+=w*np.sin(2*np.pi*k*t/8+p+1.3*np.sin(2*np.pi*3*t/8+p))
    a=np.clip(a/2.2,0,1)**1.6; q=8*SR; z=np.random.default_rng(9).standard_normal((q,2)).astype(np.float32); f=lambda q:flt(flt(q,'high',190,2),'low',1000,2); z=per(z,f); y=np.resize(z,(n,2)) if loop or n<=q else np.tile(z,(n//q+1,1))[:n]
    y=y*(a*np.clip((g-.38)/.45,0,1)**1.3)[:,None]; 
    if not loop: y*=np.clip((t-7.9)/1.2,0,1)[:,None]*(1-.0*t)[:,None]
    return place(y,-.32,.6)
def quill():
    """scratching of the quill in the rhythm of the 6/8 bar. The nib jumps over the fibres: thousands of tiny irregular pushes that ring in the nib (3-5 kHz) and in the sheet (.5-1.3 kHz).
    Long strokes with the grain are dark, short ones against it thin and bright; between them the nib hardly leaves the paper"""
    b=Bus(5.); e=1/3; P=[(2,.95,.75,0),(3,1.45,1.,0),(5,.62,.60,1),(6,1.40,1.,0),(8,.66,.66,1),(9,.92,.95,0),(10,.45,.50,1),(10.5,.42,.46,1),(11,.86,.85,0)]
    def scratch(d,v,up,seed,rate=1500.):
        n=int(d*SR); r=np.random.default_rng(seed); u=np.arange(n)/n; sp=np.sin(np.pi*np.clip(u**.8,0,1))**.6*(1-.2*u); lo=lambda f:np.interp(np.arange(n),np.arange(0,n+int(SR/f)*2,int(SR/f)),r.random(len(np.arange(0,n+int(SR/f)*2,int(SR/f)))))
        fib=(.25+1.5*lo(38)**2)*(.5+lo(130)); push=(r.random(n)<rate/SR*sp*fib*(1.25 if up else 1.))*np.exp(1.5*np.tanh(r.normal(0,.95,n)/1.5))*np.sign(r.standard_normal(n)); x=push+.035*r.standard_normal(n)*sp*fib; x=np.stack([x,x],1).astype(np.float32)
        y=flt(x,'band',(2300,4700) if not up else (2900,5600),1)+.55*flt(x,'band',(480,1350) if not up else (700,1700),1); y=flt(flt(y,'low',5800,3),'high',260,1); return y*(sp**.5*v)[:,None].astype(np.float32)*edge(n,.006,.03)[:,None]
    for i,(s,l,v,up) in enumerate(P): b.add(place(scratch(l*e*.95,v,up,50+i),.08+.02*i,.0),s*e)
    b.add(place(scratch(3.38,.16,0,77,900.),.12,0),.62)      # hardly lifted between the strokes
    k=int(.06*SR); t=np.arange(k)/SR; tap=(np.sin(2*np.pi*610*t)*np.exp(-t/.007)+.45*np.sin(2*np.pi*1480*t)*np.exp(-t/.0035)); b.add(np.stack([tap,tap],1).astype(np.float32)*.9*edge(k,.0006,.02)[:,None],3.985); return b.x*.1      # the last dot
def click():
    """the handle of the lantern falls against its ring: two small brass touches"""
    n=int(.5*SR); t=np.arange(n)/SR; r=np.random.default_rng(2); y=np.zeros(n)
    for dt,g in ((0,1.),(.072,.42),(.118,.18)):
        q=np.maximum(t-dt,0); on=(t>=dt)
        for f,a,d in ((1870,.6,.045),(2960,1.,.060),(4310,.7,.040),(5870,.45,.028),(7650,.25,.018)): y+=on*g*a*np.sin(2*np.pi*f*(1+.004*dt)*q+f)*np.exp(-q/d)
        y+=on*g*.8*r.standard_normal(n)*np.exp(-q/.0016)
    return place(np.stack([y,y],1).astype(np.float32)*.03*edge(n,.0004,.1)[:,None],.36,0)
def gull():
    """three calls, far away: a harsh voice that falls, the high part is lost on the way"""
    b=Bus(3.); r=np.random.default_rng(8)
    for dt,d,f0,v in ((0,.42,1010,.8),(.52,.50,1075,1.),(1.10,.62,985,.62)):
        n=int(d*SR); t=np.arange(n)/SR; u=t/d; f=f0*(.80+.52*np.exp(-((u-.20)/.17)**2)+.20*np.exp(-((u-.5)/.25)**2)-.10*u); f*=1+.012*np.sin(2*np.pi*27*t)+.004*np.cumsum(r.standard_normal(n))/60; p=2*np.pi*np.cumsum(f)/SR; y=sum(a*np.sin(k*p+k) for k,a in ((1,.55),(2,1.),(3,.75),(4,.40),(5,.22),(6,.10))); y*=(1-.35*np.sin(2*np.pi*54*t)**2)*np.sin(np.pi*np.clip(u,0,1))**.7*(1-.35*u); y=np.stack([y,y],1).astype(np.float32); b.add(y*v*.05,dt)
    y=flt(flt(b.x,'high',700,2),'low',2700,2); return place(y,.55,0)
def dogbreath():
    """the dog breathes out through the nose: a short soft puff, then a longer one"""
    b=Bus(1.2); r=np.random.default_rng(12)
    for dt,d,v,a in ((0,.13,.35,.05),(.17,.50,1.,.07)):
        n=int(d*SR); u=np.arange(n)/n; x=r.standard_normal((n,2)).astype(np.float32); y=bell(bell(flt(flt(x,'high',260,2),'low',3000-900*a,2),760,8,1.6),1750,6,2.); y*=(np.minimum(1,u/(a/d))*(1-u)**1.7)[:,None]; b.add(y*v*.03,dt)
    return place(b.x,.06,.5)
LV=dict(sea=-47.5,wind=-51.,cloth=-43.,quill=-31.,click=-29.5,gull=-33.,dog=-28.)      # loudness of each (LUFS while it sounds) with the music at -17. Quill, handle, gull and dog lie 6 to 19 LU under the music, sea and wind far below
def build_sounds():
    """film (16 s), loop (8 s): dictionaries of dry stems and what goes to the room"""
    n=16*SR; sl,wl,cl=sea_loop(),wind(8*SR,True),cloth(8*SR,True); g=lambda x,k: db(LV[k]-lufs(x)); act=lambda x: x[np.abs(x).max(1)>1e-5]
    F={}; L={}; ks=g(np.concatenate([sl,sl]),'sea'); L['sea']=sl*ks; F['sea']=sea_film(n); F['sea']=F['sea']*g(F['sea'][int(4*SR):12*SR],'sea'); kw_=g(np.concatenate([wl,wl]),'wind'); L['wind']=wl*kw_; w=wind(n,False); F['wind']=w*g(w[:12*SR],'wind'); kc=g(np.concatenate([cl,cl]),'cloth'); L['cloth']=cl*kc; F['cloth']=cloth(n,False)*kc
    for k,y,t in (('quill',quill(),0.),('click',click(),CLICK-.001),('gull',gull(),GULL),('dog',dogbreath(),DOG)):
        b=Bus(16.); z=y if k=='quill' else y; b.add(z*g(np.concatenate([z,np.zeros((int(.4*SR),2),np.float32)]),k),t); F[k]=b.x
    return F,L
