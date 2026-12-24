# the players. Every function returns a stereo note and the time (s) by which its ear-onset comes after its first sample
from engine import *
import hashlib,functools,inspect
from scipy.ndimage import uniform_filter1d
_CD=S+'/tmp/cache'; os.makedirs(_CD,exist_ok=True)
_BASE=hashlib.md5(b''.join(open(S+f,'rb').read() for f in ('/src/engine.py','/trim.json'))).hexdigest()
def keep(f):
    """remembers rendered notes on disk; the key holds the source of the player, all values, the sampler and the last cents, so a change of any of them makes the notes again"""
    src=inspect.getsource(f)
    @functools.wraps(f)
    def w(*a,**k):
        h=hashlib.md5((_BASE+src+repr(a)+repr(sorted(k.items()))).encode()).hexdigest(); q=f'{_CD}/{h}.npz'
        if os.path.exists(q):
            try: z=np.load(q); return z['y'],float(z['o'])
            except Exception: pass
        y,o=f(*a,**k); y=y.astype(np.float32); np.savez(q[:-4]+f'.{os.getpid()}.npz',y=y,o=o); os.replace(q[:-4]+f'.{os.getpid()}.npz',q); return y,o
    return w
def _pick(prefix,midi,want=None,not_=()):
    c=[d for p,d in DB.items() if p.startswith(prefix) and d['midi'] and (want is None or want in p) and p not in not_]; c.sort(key=lambda d:(abs(round(d['midi'])-midi),d['p'])); return c
_lv={}
def level(p,a=.0,b=.3,hp=140.):
    """loudness of a stretch of a sample after its onset, used to make all samples of an instrument equally strong"""
    k=(p,a,b)
    if k not in _lv: d=DB[p]; x=wav(p); i=int((d['on']+a)*d['sr']); y=x[i:i+int((b-a)*d['sr'])]; y=sosfilt(butter(1,hp,'high',fs=d['sr'],output='sos'),y,axis=0); _lv[k]=float(np.sqrt((y**2).mean())+1e-9)
    return _lv[k]
class Rng:
    def __init__(s,seed): s.r=np.random.default_rng(seed)
    def u(s,a,b): return float(s.r.uniform(a,b))
_st={}
def stroke(p):
    """seconds from the noted onset of a sample to the moment the ear takes as the stroke (finger contact before the pluck does not count)"""
    if p not in _st:
        d=DB[p]; x=wav(p); sr=d['sr']; i=max(0,int((d['on']-.003)*sr)); y=x[i:i+int(.16*sr)].mean(1); w=max(1,int(.004*sr)); e=np.sqrt(np.convolve(y.astype(np.float64)**2,np.ones(w)/w,'same')); _st[p]=float(np.argmax(e>e.max()*.42)/sr)
    return _st[p]
# ---------------- guitar: one real Spanish guitar; softer strokes are darker, neighbours of a note serve as second and third stroke
@keep
def guitar(midi,v,dur=2.4,rel=.14,alt=0,cents=0.,start_soft=0.):
    c=_pick('guitar/samples/',midi); c=[d for d in c if abs(round(d['midi'])-midi)<=1][:3]; d=c[alt%len(c)]; p=d['p']; on=max(0,d['on']-.003); L=(d['dur']-on)*d['f0']/hz(midi); n_dur=min(dur+rel,L-.01)
    y=read(p,midi,n_dur,start=on,cents=cents); y=y/(level(p)**.45*level(p,.07,.55)**.55)*.092      # equal in the stroke and in the singing part
    # a better instrument: high notes of this recording die too fast. An exponential gain only makes the decay longer, the timbre stays
    q=lambda t:10*np.log10((flt(y[int(t*SR):int((t+.12)*SR)],'high',120,1)**2).mean()+1e-10)
    if len(y)>.9*SR: slope=(q(.72)-q(.10))/.62; want=-(7+.22*(midi-40)); up=float(np.clip(want-slope,0,15)); tt=np.arange(len(y))/SR; y=y*db(up*np.minimum(tt,1.0+.12*np.tanh((tt-1.)/.12)*(tt>1)))[:,None].astype(np.float32)
    fc=900+8200*v**1.35; y=flt(y,'low',fc,1); y=flt(y,'low',min(16000,fc*2.6),1)
    if midi<48: y=shelf(y,130,-2.5,False)      # the low strings of the recording boom a little
    if midi>57: y=flt(y,'high',.36*float(hz(midi)),2)      # the knock of the hand on the body stays, the rumble under it goes
    y*=edge(len(y),.0008+start_soft,min(rel,n_dur*.5))[:,None]; return y*(v**1.35),max(.002,stroke(p)-.005)
@keep
def harmonic(string_midi,v,dur=4.,node=2):
    """flageolet: the finger touches the string at 1/node, only every node-th partial is left"""
    p=_pick('guitar/samples/',string_midi)[0]['p']; d=DB[p]; on=max(0,d['on']-.003); y=read(p,string_midi,min(dur,d['dur']-on-.02),start=on); T=SR/hz(string_midi)/node; s=y.copy(); n=len(y); t=np.arange(n)
    for k in range(1,node): q=t-k*T; i=np.floor(q).astype(int); f=(q-i)[:,None]; ok=(i>=1)&(i<n-2); z=np.zeros_like(y); a,b,c0,d0=y[i[ok]-1],y[i[ok]],y[i[ok]+1],y[i[ok]+2]; g=f[ok]; z[ok]=b+.5*g*(c0-a+g*(2*a-5*b+4*c0-d0+g*(3*(b-c0)+d0-a))); s+=z
    s=flt(s/node,'low',3600,1); s*=edge(n,.002,.5)[:,None]; return s/level(p)*.1*v,.006
# ---------------- strings: two recorded strengths of each section, blended by the bow curve dyn (0..1)
SEC=dict(v1=('vsco/Strings/Violin Section/susVib/','_v1','_v2'),va=('vsco/Strings/Viola Section/susvib/','_v1','_v2'),vc=('vsco/Strings/Cello Section/susvib/','_v1_1','_v3'),cb=('vsco/Strings/Solo Contrabass/SusVib/','_v1','_v3'),
    v1t=('vsco/Strings/Violin Section/Trem/','_v1','_v2'),vat=('vsco/Strings/Viola Section/trem/','_v1','_v2'),vct=('vsco/Strings/Cello Section/trem/','_v1','_v2'))
@keep
def bow(sec,midi,dur,dyn,att=.14,rel=.32,off=.22,alt=0,cents=0.):
    """sustained note; dyn: number or points (s, 0..1)"""
    a,lo,hi=SEC[sec]; n=int((dur+rel)*SR); D=np.clip(curve(dyn,n) if isinstance(dyn,(list,tuple)) else np.full(n,float(dyn)),0,1.1); q=np.clip((D-.12)/.62,0,1); q=q*q*(3-2*q); out=np.zeros((n,2),np.float32); o=off
    for w,k in ((np.cos(q*np.pi/2),lo),(np.sin(q*np.pi/2),hi)):
        if w.max()<.02: continue
        d=_pick(a,midi,k)[alt]; p=d['p']; oo=min(o,max(0,d['dur']-(dur+rel)*hz(midi)/d['f0']-d['on']-.05)); y=read(p,midi,dur+rel,start=d['on']+oo,cents=cents); y=y/level(p,.6,3.,60.)*.1; out+=y*w[:,None]
    # few players hold a note: they beat against each other. Take a good half of the slow wobble out, as a hand on the fader would
    if n>.45*SR: e=np.sqrt(np.maximum(uniform_filter1d((out.astype(np.float64)**2).mean(1),int(.10*SR)),1e-10)); m=np.exp(uniform_filter1d(np.log(e),int(1.1*SR))); out=out*uniform_filter1d(np.clip((m/e)**.65,.45,2.4),int(.03*SR))[:,None].astype(np.float32)
    g=db((D-1)*25); fc=3200+13000*D**1.1; out=flt(out,'low',float(np.clip(fc.max(),3000,17000)),1); out*=(g*edge(n,att,rel))[:,None]; return out,att*.42
PZ=dict(vc='vsco/Strings/Cello Section/pizzT/',cb='vsco/Strings/Solo Contrabass/Pizz/')
@keep
def pizz(sec,midi,v,alt=0):
    c=[d for d in _pick(PZ[sec],midi) if d['conf']>.8 and d['nom'] and abs(d['midi']-d['nom']-12)<1.5]; d=c[alt]; p=d['p']; y=read(p,midi,min(1.6,d['dur']-d['on']-.03),start=max(0,d['on']-.004)); y=y/level(p,0,.3,60)*.1; y=flt(y,'low',900+5000*v,1); y*=edge(len(y),.002,.25)[:,None]; return y*v**1.3,.012
# ---------------- winds
@keep
def flute(midi,dur,dyn,kind='susvib',rel=.13,att=.02,cents=0.,alt=0,off=0.):
    n=int((dur+rel)*SR); d=_pick(f'vsco/Woodwinds/Flute/{kind}/',midi,'_v1' if kind!='susNV' else None)[alt]; p=d['p']; D=np.clip(curve(dyn,n) if isinstance(dyn,(list,tuple)) else np.full(n,float(dyn)),0,1); y=read(p,midi,dur+rel,start=max(0,d['on']-.01)+off,cents=cents); y=y/level(p,.4,2.,300)*.1; y=flt(y,'low',2200+7000*float(D.max()),1); y*=(db((D-1)*20)*edge(n,att,rel))[:,None]; return y,.045
@keep
def recorder(midi,dur,dyn,rel=.10,att=.012,cents=0.,who='Baroque Alto Recorder/SusVib',alt=0):
    n=int((dur+rel)*SR); d=_pick(f'vcsl/Aerophones/Edge-blown Aerophones/{who}/',midi)[alt]; p=d['p']; D=np.clip(curve(dyn,n) if isinstance(dyn,(list,tuple)) else np.full(n,float(dyn)),0,1); y=read(p,midi,dur+rel,start=max(0,d['on']-.008),cents=cents); y=y/level(p,.4,2.,300)*.1
    # the recorded tremble of the breath is very deep: take about half of it out
    e=np.sqrt(np.maximum(uniform_filter1d((y.astype(np.float64)**2).mean(1),1200),1e-9)); m=np.exp(uniform_filter1d(np.log(e),14400)); g=np.clip((m/e)**.6,.4,2.5); g[:int(.05*SR)]=g[int(.05*SR)]; y*=g[:,None]; y=flt(y,'low',6500,1); y*=(db((D-1)*18)*edge(n,att,rel))[:,None]; return y,.03
@keep
def horn(midi,dur,dyn,att=.05,rel=.3,off=0.,cents=0.):
    n=int((dur+rel)*SR); D=np.clip(curve(dyn,n) if isinstance(dyn,(list,tuple)) else np.full(n,float(dyn)),0,1); d=[x for x in _pick('vsco/Brass/F Horn/sus/',midi) if x['midi']<73 and '_v1' in x['p'] or '_v2' in x['p']]; q=np.clip((D-.25)/.6,0,1); out=np.zeros((n,2),np.float32)
    for w,k in ((np.cos(q*np.pi/2),'_v1'),(np.sin(q*np.pi/2),'_v2')):
        if w.max()<.02: continue
        e=[x for x in d if k in x['p']][0]; y=read(e['p'],midi,dur+rel,start=max(0,e['on']-.01)+off,cents=cents); out+=y/level(e['p'],.4,2.,100)*.1*w[:,None]
    out=flt(out,'low',1100+3200*float(D.max()),1); out*=(db((D-1)*22)*edge(n,att,rel))[:,None]; return out,.05
# ---------------- harp, bells, drums
@keep
def harp(midi,v,dur=4.,rel=.3):
    c=_pick('vcsl/Chordophones/Composite Chordophones/Concert Harp/',midi,'_f' if v>.55 else '_m') or _pick('vcsl/Chordophones/Composite Chordophones/Concert Harp/',midi); d=c[0]; p=d['p']; y=read(p,midi,min(dur,(d['dur']-d['on'])*d['f0']/hz(midi)-.03),start=max(0,d['on']-.003)); y=y/level(p,0,.25)*.1; y=flt(y,'low',1800+9000*v,1); y*=edge(len(y),.0015,rel)[:,None]; return y*v**1.3,.006
@keep
def glock(midi,v,dur=3.2):
    k='soft' if v<.45 else 'medium'; d=_pick('vcsl/Idiophones/Struck Idiophones/Glockenspiel/',midi,k)[0]; p=d['p']; y=read(p,midi,min(dur,(d['dur']-d['on'])*d['f0']/hz(midi)-.03),start=max(0,d['on']-.002)); y=y/level(p,0,.25,600)*.1; y=shelf(flt(y,'low',9500,1),3800,-5.); y*=edge(len(y),.001,.8)[:,None]; return y*v**1.3,.004
@keep
def chime(midi,v,dur=4.):
    d=_pick('vcsl/Idiophones/Struck Idiophones/Hand Chimes/',midi)[0]; p=d['p']; y=read(p,midi,min(dur,(d['dur']-d['on'])*d['f0']/hz(midi)-.03),start=max(0,d['on']-.002)); y=y/level(p,0,.4,300)*.1; y*=edge(len(y),.004,1.)[:,None]; return y*v**1.3,.01
@keep
def shot(p,rate=1.,dur=2.,v=1.,lp=None,hp=None,rel=.2,lv=(0,.15)):
    """drum or noise sample, rate = speed"""
    d=DB[p]; y=read(p,None,min(dur,(d['dur']-d['on'])/rate-.02),start=max(0,d['on']-.002),rate=rate); y=y/level(p,*lv,hp=30.)*.1
    if lp: y=flt(y,'low',lp,2)
    if hp: y=flt(y,'high',hp,2)
    return y*edge(len(y),.0005,rel)[:,None]*v,.003
