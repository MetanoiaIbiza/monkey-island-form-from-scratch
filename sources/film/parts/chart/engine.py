# helpers of the drawing (own work, all strokes computed), first part of bake.py
import sys,os; HERE='/tmp/vedra/film/parts/chart'; sys.path.insert(0,HERE)
import numpy as np,cv2,time,math
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage as ni
import contourpy
from coast import to_sheet,START,END,SC,ri,up
R=float(sys.argv[1]) if len(sys.argv)>1 else 10.; SS=2; W,H=int(round(580*R)),int(round(600*R)); OUT=os.environ.get('OUT',HERE+'/pic'); os.makedirs(OUT,exist_ok=True); T0=time.time(); rng=np.random.default_rng(1712)
def log(*a): print(f'{time.time()-T0:6.1f}s',*a,flush=True)
# ---------- helpers. sheet coordinates: metres, x right, y away from the viewer, middle = 0,0. row 0 of every picture = far edge
def P(q): q=np.asarray(q,float); return np.stack([(q[...,0]+.29)*1000*R,(.30-q[...,1])*1000*R],-1)
def noise(cell,seed,w=W,h=H,r=R):
    """smooth noise, about -1..1, cell = size of one bump in mm"""
    g=np.random.default_rng(seed); s=cell*r; a=g.standard_normal((int(h/s)+4,int(w/s)+4)).astype(np.float32); b=cv2.resize(a,(int(a.shape[1]*s),int(a.shape[0]*s)),interpolation=cv2.INTER_CUBIC); return b[:h,:w]
def fract(cell,seed,n=4,p=.5,**k): return sum(noise(max(cell/2**i,1.01/R),seed+i,**k)*p**i for i in range(n))/sum(p**(2*i) for i in range(n))**.5
def sm(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def blur(a,mm): return cv2.GaussianBlur(a,(0,0),max(mm*R,.3))
def spline(K,step=.0004):
    """smooth curve through points (Catmull-Rom, centripetal)"""
    K=np.asarray(K,float); K=np.vstack([2*K[0]-K[1],K,2*K[-1]-K[-2]]); out=[]
    for i in range(1,len(K)-2):
        p0,p1,p2,p3=K[i-1:i+3]; t0=0; t1=t0+max(np.linalg.norm(p1-p0),1e-9)**.5; t2=t1+max(np.linalg.norm(p2-p1),1e-9)**.5; t3=t2+max(np.linalg.norm(p3-p2),1e-9)**.5; n=max(2,int(np.linalg.norm(p2-p1)/step)); t=np.linspace(t1,t2,n,endpoint=False)[:,None]
        a1=(t1-t)/(t1-t0)*p0+(t-t0)/(t1-t0)*p1; a2=(t2-t)/(t2-t1)*p1+(t-t1)/(t2-t1)*p2; a3=(t3-t)/(t3-t2)*p2+(t-t2)/(t3-t2)*p3; b1=(t2-t)/(t2-t0)*a1+(t-t0)/(t2-t0)*a2; b2=(t3-t)/(t3-t1)*a2+(t-t1)/(t3-t1)*a3; out.append((t2-t)/(t2-t1)*b1+(t-t1)/(t2-t1)*b2)
    return np.vstack(out+[K[-2:-1]])
def resample(p,step):
    p=np.asarray(p,float); s=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]; n=max(2,int(s[-1]/step)+1); q=np.linspace(0,s[-1],n); return np.stack([np.interp(q,s,p[:,0]),np.interp(q,s,p[:,1])],1)
def wob(n,k,seed=None):
    """smooth random curve with n values, k = correlation length in samples"""
    g=rng if seed is None else np.random.default_rng(seed); m=max(4,int(n/max(k,1))+4); a=g.standard_normal(m); return np.interp(np.linspace(1,m-2.001,n),np.arange(m),a)
class Layer:
    """picture of ink density, drawn at double size without smoothing, soft edges come from shrinking and from the bleeding"""
    def __init__(s): s.a=np.zeros((H*SS,W*SS),np.uint8)
    def quads(s,p,w,d=255):
        """p: points in metres, w: widths in mm (one per point), d: density 0..255"""
        q=P(p)*SS; t=np.gradient(q,axis=0); t/=np.maximum(np.hypot(t[:,0],t[:,1]),1e-9)[:,None]; n=np.stack([-t[:,1],t[:,0]],1)*(np.asarray(w)*R*SS/2)[:,None]; l,r=(q+n),(q-n); k=16; a=np.round(np.stack([l[:-1],l[1:],r[1:],r[:-1]],1)*k).astype(np.int32); D=np.broadcast_to(d,len(q))
        for i in range(len(a)): cv2.fillConvexPoly(s.a,a[i],int(D[i]),shift=4)
        if np.max(w)*R*SS>5:
            for i in range(0,len(q)): cv2.circle(s.a,tuple(int(v) for v in np.round(q[i]*k)),int(max(w[i]*R*SS/2-.5,0)*k),int(D[min(i,len(D)-1)]),-1,shift=4)
    def pen(s,p,w=.4,nib=.45,ang=40,press=.18,taper=(.6,1.2),d=235,step=.35,shake=.05,dry=0.):
        """goose quill: width depends on direction (nib), pressure wanders, ends taper (mm), hand shakes (mm)"""
        p=resample(p,step/1000); n=len(p); t=np.gradient(p,axis=0); th=np.arctan2(t[:,1],t[:,0]); f=(1-nib)+nib*np.abs(np.sin(th-math.radians(ang)))*1.35; w=w*f*(1+press*wob(n,3/step)); u=np.arange(n)*step; L=u[-1]+1e-6
        if taper[0]: w*=np.clip(.25+.75*u/taper[0],0,1)
        if taper[1]: w*=np.clip(.12+.88*(L-u)/taper[1],0,1)
        if shake: p=p+np.stack([wob(n,2.2/step),wob(n,2.2/step)],1)*shake/1000
        D=np.clip(d*(1+.10*wob(n,5/step)),40,255)
        if dry: D=np.where(wob(n,1.2/step)>dry,D,0)
        s.quads(p,np.maximum(w,.04),D)
    def get(s): return cv2.resize(s.a,(W,H),interpolation=cv2.INTER_AREA).astype(np.float32)/255
def glyph_mask(txt,font,size_mm,r):
    """text set letter by letter with small irregularities, returns picture (float 0..1) and offset; size_mm = font size in mm"""
    k=4; f=ImageFont.truetype(f'{HERE}/fonts/{font}',int(size_mm*r*k/2)); return f
def write(layer,txt,at,size,font='FellEnglishIt.ttf',sx=1.,sy=1.,rot=0.,jit=1.,d=235,anchor='m',space=0.,slant=0.,curve=0.,grow=0.):
    """writes text with its base line at `at` (metres); size = font size in mm; letters are placed one by one with a shaky hand"""
    r=R*SS; k=1; f=ImageFont.truetype(f'{HERE}/fonts/{font}',max(8,int(size*r*k))); adv=[f.getlength(txt[:i+1])-f.getlength(txt[:i]) for i in range(len(txt))]; L=sum(adv)+space*r*len(txt); x=-L*{'l':0,'m':.5,'r':1}[anchor]; c0=P(at)*SS; ca,sa=math.cos(math.radians(rot)),math.sin(math.radians(rot)); pad=int(size*r*.9)
    for ch,a in zip(txt,adv):
        if ch!=' ':
            g=Image.new('L',(int(a)+2*pad,int(size*r*1.0)+2*pad),0); ImageDraw.Draw(g).text((pad,pad+int(size*r*.75)),ch,font=f,fill=255,anchor='ls'); m=np.asarray(g)
            if grow: m=cv2.GaussianBlur(m,(0,0),grow*r); m=np.where(m>92,255,0).astype(np.uint8)
            al=math.radians(rng.normal(0,1.6*jit)); ss=1+rng.normal(0,.025*jit); dy=rng.normal(0,.018*jit)*size*r; cx=x+a/2; oy=curve*((cx/(L/2+1e-6))**2)*r
            A=np.array([[math.cos(al)*ss*sx,math.sin(al)*ss*sy+slant],[-math.sin(al)*ss*sx,math.cos(al)*ss*sy]]); B=np.array([[ca,sa],[-sa,ca]])@A; o=np.array([pad+a/2,pad+int(size*r*.75)]); tt=c0+np.array([[ca,sa],[-sa,ca]])@np.array([cx*sx,(dy+oy)*sy]); M=np.c_[B,tt-B@o]
            cr=np.array([[0,0],[m.shape[1],0],[0,m.shape[0]],[m.shape[1],m.shape[0]]])@B.T+M[:,2]; x0,y0=np.floor(cr.min(0)).astype(int); x1,y1=np.ceil(cr.max(0)).astype(int); x0c,y0c,x1c,y1c=max(x0,0),max(y0,0),min(x1,W*SS),min(y1,H*SS)
            if x1c>x0c and y1c>y0c:
                M2=M.copy(); M2[:,2]-=[x0c,y0c]; g2=cv2.warpAffine(m,M2,(x1c-x0c,y1c-y0c),flags=cv2.INTER_LINEAR); v=np.clip(d*rng.normal(1,.06),60,255)/255; s=layer.a[y0c:y1c,x0c:x1c]; np.maximum(s,(g2*v).astype(np.uint8),out=s)
        x+=a+space*r
    return L*sx/r
