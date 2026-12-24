# outline (worn, torn), folds and triangles of the sheet -> pic/sheet.npz. Run: ../fit/venv/bin/python -I parts/chart/mesh.py
import numpy as np,math
from scipy.spatial import Delaunay
from matplotlib.path import Path
HERE='/tmp/vedra/film/parts/chart'; rng=np.random.default_rng(77); HW,HH=.29,.30; FOLDS=dict(x=.121,y=.046)
def loopnoise(n,cell,seed):
    g=np.random.default_rng(seed); m=max(4,int(n/cell)); a=g.standard_normal(m); a=np.r_[a,a[:3]]; q=np.linspace(0,m,n,endpoint=False); i=q.astype(int); f=q-i; f=f*f*(3-2*f); return a[i]*(1-f)+a[i+1]*f
step=.0004; r=.004; pts=[]
def seg(a,b): n=int(np.hypot(b[0]-a[0],b[1]-a[1])/step); u=np.linspace(0,1,n,endpoint=False)[:,None]; pts.append(np.asarray(a)*(1-u)+np.asarray(b)*u)
def arc(c,a0): a=np.linspace(a0,a0+math.pi/2,16,endpoint=False); pts.append(np.asarray(c)+r*np.stack([np.cos(a),np.sin(a)],1))
seg((-HW+r,-HH),(HW-r,-HH)); arc((HW-r,-HH+r),-math.pi/2); seg((HW,-HH+r),(HW,HH-r)); arc((HW-r,HH-r),0); seg((HW-r,HH),(-HW+r,HH)); arc((-HW+r,HH-r),math.pi/2); seg((-HW,HH-r),(-HW,-HH+r)); arc((-HW+r,-HH+r),math.pi)
O=np.vstack(pts); n=len(O); T=np.roll(O,-3,0)-np.roll(O,3,0); T/=np.hypot(*T.T)[:,None]; Nn=np.stack([-T[:,1],T[:,0]],1)      # inwards
ins=.0010+.0009*loopnoise(n,90,1)+.00055*loopnoise(n,22,2)+.00028*np.abs(loopnoise(n,6,3))+.00020*loopnoise(n,2.2,4)
# tears: position on the outline, depth, half width at the mouth, slant
def near(p): return int(np.argmin(np.hypot(*(O-np.asarray(p)).T)))
D_=np.arange(n); tang=np.zeros(n)
for p,dep,wd,sl in(((-.078,HH),.0125,.0016,.35),((.172,HH),.0070,.0022,-.3),((-.205,HH),.0050,.0030,.1),((-HW,.088),.0150,.0018,.3),((-HW,-.045),.0060,.003,0),((HW,-.055),.0120,.0017,-.25),((HW,.150),.0050,.0035,0),((.118,-HH),.0135,.0019,.3),((-.062,-HH),.0065,.0024,-.2),((.046,HH),.0032,.0040,0),((.235,-HH),.0045,.004,.0)):
    i=near(p); d=(D_-i+n//2)%n-n//2; w=np.clip(1-np.abs(d*step)/wd,0,1); ins+=dep*w**1.25*(1+.10*loopnoise(n,3,i%50)*(w<.9)); tang+=sl*dep*w
ins[near((HW,-HH))-12:near((HW,-HH))+12]+=.0
P=O+Nn*ins[:,None]+T*tang[:,None]
# a small piece is missing from the near right corner
c=np.array([HW,-HH]); s=(P-c)@np.array([-.62,.78]); cut=.013+.0012*loopnoise(n,8,60); k=s<cut; P[k]+=((cut-s)[k])[:,None]*np.array([-.62,.78])
keep=[0]                                                                                                     # even spacing
for i in range(1,n):
    if np.hypot(*(P[i]-P[keep[-1]]))>.00028: keep.append(i)
P=P[keep]; path=Path(P)
from scipy.spatial import cKDTree
tr=cKDTree(P)
def grid(a,lo,hi):
    x,y=np.meshgrid(np.arange(-HW,HW,a),np.arange(-HH,HH,a*.866)); x=x+(np.arange(len(x))%2)[:,None]*a/2; q=np.stack([x,y],-1).reshape(-1,2)+rng.uniform(-.12,.12,(x.size,2))*a; d,_=tr.query(q); return q[(d>lo)&(d<=hi)&path.contains_points(q)]
I=np.vstack([grid(.0009,.00035,.0022),grid(.0019,.0022,.007),grid(.0034,.007,9)])
for ax,v in FOLDS.items():                                                                                   # finer rows along the folds
    k=0 if ax=='x' else 1; wv=(lambda s:.0008*np.sin(s*37)) if ax=='x' else (lambda s:.0012*np.sin(s*31)); I=I[np.abs(I[:,k]-v-wv(I[:,1-k]))>.0026]; a=np.arange(-.3,.3,.0016)
    for o in(-.0018,-.0008,0,.0008,.0018): q=np.zeros((len(a),2)); q[:,1-k]=a+(o*900%1)*.0008; q[:,k]=v+o+wv(q[:,1-k]); d,_=tr.query(q); I=np.vstack([I,q[(d>.0005)&path.contains_points(q)]])
A=np.vstack([P,I]); t=Delaunay(A).simplices; m=path.contains_points(A[t].mean(1)); t=t[m]; e1,e2=A[t[:,1]]-A[t[:,0]],A[t[:,2]]-A[t[:,0]]; ar=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0]; t[ar<0]=t[ar<0][:,::-1]; t=t[np.abs(ar)>1e-10]
used=np.unique(t); mp=-np.ones(len(A),int); mp[used]=np.arange(len(used)); nb=len(P); b=mp[np.arange(nb)]; print('points',len(used),'triangles',len(t),'edge',nb,'edge points lost',(b<0).sum())
dist,_=tr.query(A[used]); p=A[used]
def waves(lam,amp,seed,ax=1.,m=46):
    """organic bumps: many flat waves in all directions; ax > 1 makes them longer in x"""
    g=np.random.default_rng(seed); a=g.uniform(0,2*math.pi,m); k=2*math.pi/(lam*g.uniform(.72,1.5,m)); f=g.uniform(0,2*math.pi,m); return amp*np.sin(p[:,0:1]*(k*np.cos(a)/ax)+p[:,1:2]*(k*np.sin(a))+f).sum(1)*math.sqrt(2/m)
x,y=p.T; z0=waves(.170,.00075,1,2.2)+waves(.085,.00036,2,1.6)+waves(.036,.00010,3)+waves(.018,.000032,4)
z0+=.00072*np.exp(-np.abs(y-FOLDS['y']-.0012*np.sin(x*31))/.026)*(1+.3*np.sin(x*23+1))-.00048*np.exp(-np.abs(x-FOLDS['x']-.0008*np.sin(y*37))/.021)*(1+.3*np.sin(y*19+2)); z0-=np.percentile(z0,.5); z0=np.maximum(z0,0)+.0001
for cx,cy,r in((-.20,-.18,.036),(.24,.25,.020)): t_=np.clip((np.hypot(x-cx,y-cy)-r)/(r*1.1+.012),0,1); z0=z0*(.10+.90*t_*t_*(3-2*t_))                    # pressed flat under the compass and under the stone
print('waves mm',np.percentile(z0*1000,[0,5,50,95,100]).round(2)); np.savez_compressed(HERE+'/pic/sheet.npz',p=A[used].astype(np.float32),t=mp[t].astype(np.int32),edge=b[b>=0].astype(np.int32),d=dist.astype(np.float32),fold=np.array([FOLDS['x'],FOLDS['y']]),z0=z0.astype(np.float32))
