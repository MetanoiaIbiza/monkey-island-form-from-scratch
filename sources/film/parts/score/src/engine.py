# small sampler and mixer for the film music: exact tuning per sample, blended dynamic layers, one common room, loudness and true peak
import numpy as np,soundfile as sf,json,os,math
import numba as nb
from scipy.signal import butter,sosfilt,oaconvolve,resample_poly,lfilter
SR=48000; S='/tmp/vedra/film/parts/score'; R=S+'/smp/'
DB={d['p']:d for d in json.load(open(S+'/samples.json'))}
if os.path.exists(S+'/trim.json'):      # fine tuning measured on the finished notes (trim.py)
    for _p,_c in json.load(open(S+'/trim.json')).items(): DB[_p]['f0']*=2**(_c/1200)
hz=lambda m:440*2**((np.asarray(m,float)-69)/12)
NN={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
def M(s): return NN[s[0]]+s.count('#')-(s[1:].count('b'))+12*(int(s[-1])+1)
db=lambda x:10**(x/20)
_c={}
def wav(p):
    if p not in _c:
        x,sr=sf.read(R+p,dtype='float32',always_2d=True); _c[p]=x if x.shape[1]==2 else np.repeat(x,2,1)
    return _c[p]
# ---- reading a sample at any speed: windowed sinc, 24 zero crossings, no aliasing when read faster
_H,_OS=24,512; _u=np.arange(_H*_OS+2)/_OS; _FC=.955; _tab=(_FC*np.sinc(_u*_FC)*np.i0(9.2*np.sqrt(np.maximum(0,1-(_u/_H)**2)))/np.i0(9.2)).astype(np.float64)
@nb.njit(fastmath=True,cache=True)
def _read(x,pos,step,tab,H,OS):
    n=x.shape[0]; out=np.zeros((len(pos),2),np.float32)
    for i in range(len(pos)):
        p=pos[i]
        if p<0 or p>=n-1: continue
        c=1. if step[i]<=1. else 1./step[i]; w=H/c; k0=max(0,int(math.ceil(p-w))); k1=min(n-1,int(math.floor(p+w))); a=0.; b=0.
        for k in range(k0,k1+1):
            u=abs(k-p)*c*OS; j=int(u)
            if j>=H*OS: continue
            f=u-j; h=tab[j]*(1-f)+tab[j+1]*f; a+=x[k,0]*h; b+=x[k,1]*h
        out[i,0]=a*c; out[i,1]=b*c
    return out
def read(p,midi=None,dur=2.,start=0.,cents=None,rate=1.):
    """sample p at the pitch midi (float) for dur seconds from start (s, inside the sample). cents: None, number or curve(len n)"""
    d=DB[p]; n=int(dur*SR); r=(hz(midi)/d['f0'] if midi is not None else rate)*d['sr']/SR; st=np.full(n,r) if cents is None else r*2**(np.broadcast_to(np.asarray(cents,float),(n,))/1200); pos=start*d['sr']+np.concatenate([[0],np.cumsum(st)[:-1]]); return _read(wav(p),pos,st,_tab,_H,_OS)
# ---- curves and filters
def curve(pts,n,smooth=True):
    """points (seconds, value) to a curve of n samples, eased"""
    t=np.arange(n)/SR; P=np.array(pts,float); 
    if len(P)==1: return np.full(n,P[0,1])
    i=np.clip(np.searchsorted(P[:,0],t,side='right')-1,0,len(P)-2); u=np.clip((t-P[i,0])/np.maximum(P[i+1,0]-P[i,0],1e-9),0,1); u=u*u*(3-2*u) if smooth else u; return P[i,1]*(1-u)+P[i+1,1]*u
def flt(x,kind,f,order=2):
    f=np.asarray(f,float); return sosfilt(butter(order,np.minimum(f,SR*.47),kind,fs=SR,output='sos'),x,axis=0).astype(np.float32)
def shelf(x,f,g,high=True,q=.707):
    A=10**(g/40); w=2*math.pi*f/SR; c,s=math.cos(w),math.sin(w); al=s/(2*q); k=2*math.sqrt(A)*al; e=1 if high else -1
    b=[A*((A+1)+e*(A-1)*c+k),-2*e*A*((A-1)+e*(A+1)*c),A*((A+1)+e*(A-1)*c-k)]; a=[(A+1)-e*(A-1)*c+k,2*e*((A-1)-e*(A+1)*c),(A+1)-e*(A-1)*c-k]; return lfilter(np.array(b)/a[0],np.array(a)/a[0],x,axis=0).astype(np.float32)
def bell(x,f,g,q=1.):
    A=10**(g/40); w=2*math.pi*f/SR; al=math.sin(w)/(2*q); c=math.cos(w); b=np.array([1+al*A,-2*c,1-al*A]); a=np.array([1+al/A,-2*c,1-al/A]); return lfilter(b/a[0],a/a[0],x,axis=0).astype(np.float32)
def edge(n,a,r):
    """soft start and end (seconds)"""
    e=np.ones(n,np.float32); na,nr=min(n,int(a*SR)),min(n,int(r*SR))
    if na>0: e[:na]*=.5-.5*np.cos(np.pi*np.arange(na)/na)
    if nr>0: e[-nr:]*=.5+.5*np.cos(np.pi*np.arange(1,nr+1)/nr)
    return e
def place(x,pan=0.,width=1.):
    """pan -1..1 with equal power, width of the stereo picture 0..1"""
    m=(x[:,0]+x[:,1])*.5; s=(x[:,0]-x[:,1])*.5*width; a=(pan+1)*math.pi/4; return np.stack([(m+s)*math.cos(a)*1.4142,(m-s)*math.sin(a)*1.4142],1).astype(np.float32)
class Bus:
    def __init__(s,sec): s.x=np.zeros((int(sec*SR),2),np.float32)
    def add(s,y,t,g=1.):
        i=int(round(t*SR)); a=max(0,-i); b=min(len(y),len(s.x)-i)
        if b>a: s.x[i+a:i+b]+=y[a:b]*g
# ---- the room: one scoring stage for everybody. Early echoes by place of the player, late sound common
def room(rt=(2.9,2.6,2.3,1.9,1.35,.8),length=3.6,seed=5,pre=.022):
    n=int(length*SR); rng=np.random.default_rng(seed); fc=[0,180,400,1000,2500,6000,SR/2*.98]; out=np.zeros((n,2)); t=np.arange(n)/SR; co=[.95,.55,.2,.05,0,0]
    for k in range(6):
        a=rng.standard_normal((n,3)); 
        if k==0: h=butter(4,fc[1],'low',fs=SR,output='sos')
        elif k==5: h=butter(4,fc[5],'high',fs=SR,output='sos')
        else: h=butter(3,(fc[k],fc[k+1]),'band',fs=SR,output='sos')
        a=sosfilt(h,a,axis=0); L=a[:,0]*math.sqrt(1-co[k])+a[:,2]*math.sqrt(co[k]); Q=a[:,1]*math.sqrt(1-co[k])+a[:,2]*math.sqrt(co[k]); e=10**(-3*t/rt[k]); out[:,0]+=L*e; out[:,1]+=Q*e
    b=np.clip((t-pre)/.055,0,1); out*=(b*b*(3-2*b))[:,None]; out*=edge(n,0,.4)[:,None]; return (out/np.sqrt((out**2).sum()/2)).astype(np.float32)
def echoes(px,py,seed=1,dim=(26.,19.,11.),mic=(0.,5.5,3.2),amt=1.):
    """first reflections of a shoebox stage for a player at px (left/right), py (depth), for two microphones 1.6 m apart"""
    n=int(.12*SR); h=np.zeros((n,2)); rng=np.random.default_rng(seed); W,D,Hh=dim; src=np.array([px,py,1.2])
    for c,mx in enumerate((-.8,.8)):
        m=np.array([mic[0]+mx,-mic[1],mic[2]]); d0=np.linalg.norm(src-m)
        for ix in (-1,0,1):
            for iy in (-1,0,1):
                for iz in (-1,0,1):
                    o=abs(ix)+abs(iy)+abs(iz)
                    if o==0 or o>2: continue
                    p=np.array([ix*W+(-1)**ix*src[0],iy*D+(-1)**iy*src[1],(iz*Hh+(-1)**iz*(src[2]-Hh/2))+Hh/2]); d=np.linalg.norm(p-m); k=(d-d0)/343*SR+rng.uniform(-6,6); g=d0/d*(.62**o)*(1 if rng.random()<.5 else -1); i=int(k); f=k-i
                    if 0<=i<n-1: h[i,c]+=g*(1-f); h[i+1,c]+=g*f
    return flt(h.astype(np.float32),'low',5200,1)*amt
def conv(x,h): return np.stack([oaconvolve(x[:,c],h[:,c])[:len(x)] for c in (0,1)],1).astype(np.float32)
# ---- measuring
def kw(x): 
    x=lfilter([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,.73248077421585],x,axis=0); return lfilter([1,-2,1],[1,-1.99004745483398,.99007225036621],x,axis=0)
def lufs(x,gate=True):
    y=kw(np.asarray(x,np.float64)); b,h=int(.4*SR),int(.1*SR); c=np.concatenate([np.zeros((1,y.shape[1])),np.cumsum(y**2,0)]); i=np.arange(0,max(1,len(y)-b+1),h); z=((c[np.minimum(i+b,len(y))]-c[i])/b).sum(1); l=-.691+10*np.log10(z+1e-12)
    if not gate: return l
    k=l>-70
    if not k.any(): return -99.
    r=-.691+10*np.log10(z[k].mean())-10; k&=l>r; return float(-.691+10*np.log10(z[k].mean()))
def tpeak(x): return float(np.abs(resample_poly(x,4,1,axis=0)).max())
def limiter(x,ceil=.78,look=.004,rel=.12):
    """looks ahead, works only where it is needed"""
    u=np.abs(resample_poly(x,4,1,axis=0)).max(1); n=len(x); u=u[:n*4].reshape(n,4).max(1); g=np.minimum(1,ceil/np.maximum(u,1e-9)); 
    if g.min()>=1: return x,0.
    from scipy.ndimage import minimum_filter1d,uniform_filter1d
    k=int(look*SR); g=minimum_filter1d(g,2*k+1); a=math.exp(-1/(rel*SR)); y=np.empty(n); s=1.
    for i in range(n): s=g[i] if g[i]<s else 1-(1-s)*a if 1-(1-s)*a<g[i] else g[i]; y[i]=s
    y=uniform_filter1d(y,k); return (x*y[:,None]).astype(np.float32),float(20*np.log10(y.min()))
