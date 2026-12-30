# paint.py : texel based painting helpers (positions in mm, colours sRGB 0..1). z up, face looks to -y, left side of the person = +x
import numpy as np, cv2, json, sys, time
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from paths import S,A; sys.path.insert(0,A+'/src'); R=2048
def ss(a,b,x):
    t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def rgb(*c): return np.array(c,'f4')/255
_t=np.random.default_rng(99).permutation(4096).astype('i4'); _v=np.random.default_rng(98).uniform(-1,1,4096).astype('f4')
def vnoise(p,f,seed=0):
    q=p*f+seed*17.37+500; i=np.floor(q).astype('i4'); t=(q-i).astype('f4'); t=t*t*(3-2*t); i&=4095
    def h(a,b,c): return _v[_t[(_t[(_t[(i[:,0]+a)&4095]+i[:,1]+b)&4095]+i[:,2]+c)&4095]]
    x,y,z=t[:,0],t[:,1],t[:,2]; l=lambda a,b,w: a+(b-a)*w
    return l(l(l(h(0,0,0),h(1,0,0),x),l(h(0,1,0),h(1,1,0),x),y),l(l(h(0,0,1),h(1,0,1),x),l(h(0,1,1),h(1,1,1),x),y),z)
def fbm(p,f,o=3,seed=0): return sum(vnoise(p,f*2**k,seed+k)*.5**k for k in range(o))/sum(.5**k for k in range(o))
def sdpoly(px,py,poly):
    """signed distance (inside positive) to a closed polygon"""
    poly=np.asarray(poly,'f4'); a=poly; b=np.roll(poly,-1,0); d=np.full(px.shape,1e9,'f4'); ins=np.zeros(px.shape,bool)
    for (x0,y0),(x1,y1) in zip(a,b):
        ex,ey=x1-x0,y1-y0; t=np.clip(((px-x0)*ex+(py-y0)*ey)/max(ex*ex+ey*ey,1e-9),0,1); d=np.minimum(d,(px-x0-t*ex)**2+(py-y0-t*ey)**2); c=((y0>py)!=(y1>py)); 
        with np.errstate(divide='ignore',invalid='ignore'): ins^=c&(px<(x1-x0)*(py-y0)/((y1-y0) if y1!=y0 else 1e-9)+x0)
    d=np.sqrt(d); return np.where(ins,d,-d)
def dcurve(px,py,pts,n=160):
    """distance to a smooth open 2D curve through pts, and the parameter 0..1"""
    pts=np.asarray(pts,float); u=np.r_[0,np.cumsum(np.hypot(*np.diff(pts,axis=0).T))]; u/=u[-1]; from scipy.interpolate import PchipInterpolator as Pi; w=np.linspace(0,1,n); c=np.c_[Pi(u,pts[:,0])(w),Pi(u,pts[:,1])(w)]; d,i=cKDTree(c).query(np.c_[px,py],distance_upper_bound=30,workers=4); return np.minimum(d,30).astype('f4'),w[np.minimum(i,n-1)].astype('f4')
class Canvas:
    """texels of the figure's own picture layout (wip/skin_maps.npz). positions are those of head A (mm, S/hero/heads/A, same mesh topology), so all its region numbers hold; s.q = true position of the texel on this figure (mm)"""
    def __init__(s):
        m=np.load(A+'/wip/skin_maps.npz'); H=np.load(A+'/wip/skin_hi.npz'); s.z=np.load(S+'/hero/heads/A/wip/base.npz'); s.I=np.load(A+'/wip/islands.npz'); from uvmap import body_tris,vnormals; s.T,s.UV,_=body_tris(s.z); s.co=s.z['co']*1000; NA=vnormals(s.co,s.T)
        t=m['tid']; s.valid=t>=0; s.idx=np.flatnonzero(s.valid); t=t.ravel()[s.idx]; b=m['bar'].reshape(-1,3)[s.idx].astype('f4'); src=H['src'][H['T']]; s.tri=src[t]; s.b=b; iv=lambda F:(F[s.tri]*b[:,:,None]).sum(1).astype('f4'); s.iv=iv; s.p=iv(s.co); n=iv(NA); s.n=(n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-6)).astype('f4')
        V=np.zeros((len(s.co),3)); V[H['src']]=H['V']*1000; s.q=iv(V); VN=np.zeros((len(s.co),3)); VN[H['src']]=H['N']; s.ch=H['chart'][t]; s.isl=np.array([1,0,0,3,0,1,1])[s.ch]; s.ISL=np.full((R,R),-1,'i2'); s.ISL.ravel()[s.idx]=s.ch; s.x,s.y,s.z_=s.p.T
        full=lambda v:s.img(v); s.Pm=full(s.p); s.Nm=full(s.n); s.Qm=full(s.q); s.col=np.zeros((len(s.idx),3),'f4'); s.h=np.zeros(len(s.idx),'f4'); g=list(s.z['gnames']); s.grp=lambda k: s.z['gid'][s.z['gptr'][g.index(k)]:s.z['gptr'][g.index(k)+1]]; s.jac(); s.bones=json.loads(str(s.z['bones']))
    def img(s,v,fill=0):
        o=np.full((R*R,)+v.shape[1:],fill,'f4'); o[s.idx]=v; return o.reshape((R,R)+v.shape[1:])
    def flat(s,im): return im.reshape((-1,)+im.shape[2:])[s.idx]
    def jac(s):
        def ax(a,Pm=None):
            Pm=s.Pm if Pm is None else Pm; f=np.diff(Pm,axis=a); I=s.ISL; sl=lambda b: tuple(b if k==a else slice(None) for k in range(2)); ok=(I[sl(slice(1,None))]==I[sl(slice(None,-1))])&(I[sl(slice(None,-1))]>=0)&(np.linalg.norm(f,axis=2)<6); f=f*ok[...,None]; o=np.zeros_like(s.Pm); w=np.zeros((R,R),'f4'); o[sl(slice(1,None))]+=f; w[sl(slice(1,None))]+=ok; o[sl(slice(None,-1))]+=f; w[sl(slice(None,-1))]+=ok; o=cv2.GaussianBlur(o,(0,0),1.6); w=cv2.GaussianBlur(w,(0,0),1.6); return o/np.maximum(w,1e-3)[...,None]
        s.Qu=ax(1,s.Qm); s.Qv=ax(0,s.Qm); del s.Qm; s.Pu=ax(1); s.Pv=ax(0); a=(s.Pu**2).sum(2); b=(s.Pu*s.Pv).sum(2); c=(s.Pv**2).sum(2); det=np.maximum(a*c-b*b,1e-9); s.G=np.stack([(c[...,None]*s.Pu-b[...,None]*s.Pv)/det[...,None],(a[...,None]*s.Pv-b[...,None]*s.Pu)/det[...,None]],2); s.area=np.sqrt(det)*s.valid
    # ---- colour helpers on the flat texel list
    def mix(s,m,c,a=1.): s.col+=(np.asarray(c,'f4')-s.col)*np.clip(m*a,0,1)[:,None]
    def mul(s,m,c): s.col*=1+np.clip(m,0,1.5)[:,None]*(np.asarray(c,'f4')-1)
    def blob(s,c,r,p=1.): d=(((s.p-np.array(c,'f4'))/np.array(r,'f4'))**2).sum(1); return np.exp(-d**p)
    # ---- strokes
    def seeds(s,dens,rng):
        """dens: flat map strokes per mm2 -> start pixels (n,2) float x,y and flat index"""
        w=dens*s.flat(s.area); c=np.cumsum(w,dtype='f8'); n=rng.poisson(c[-1]); k=np.searchsorted(c,rng.uniform(0,c[-1],n)); k=np.minimum(k,len(w)-1); g=s.idx[k]; return np.c_[g%R,g//R]+rng.uniform(-.5,.5,(n,2)),k
    def strokes(s,q,d,L,col,al,rng,K=6,bend=0.,wide=1.,taper=.8,jit=0.,H=None,hh=0.):
        """q start px, d direction (n,3), L length mm, col (n,3), al alpha weight (n,), bend radians over the length (n,) ; composites over s.col"""
        n=len(q); M=2; q=q.astype('f4'); d=np.asarray(d,'f4').copy(); L=np.broadcast_to(np.asarray(L,'f4'),(n,)); al=np.broadcast_to(np.asarray(al,'f4'),(n,)); bend=np.broadcast_to(np.asarray(bend,'f4'),(n,)); W=np.zeros(R*R,'f8'); C=[np.zeros(R*R,'f8') for _ in range(3)]
        def sample(m,c): x=np.clip(np.round(c[:,0]).astype(int),0,R-1); y=np.clip(np.round(c[:,1]).astype(int),0,R-1); return m[y,x]
        def rot(d,nn,a): ca,sa=np.cos(a)[:,None],np.sin(a)[:,None]; return d*ca+np.cross(nn,d)*sa
        nn=sample(s.Nm,q); d-=nn*(d*nn).sum(1,keepdims=True); d/=np.maximum(np.linalg.norm(d,axis=1,keepdims=True),1e-6)
        if jit: d=rot(d,nn,rng.normal(0,jit,n).astype('f4'))
        pts=[q]; live=np.ones(n,bool); is0=sample(s.ISL,q)
        for k in range(K):
            g=sample(s.G,pts[-1]); nn=sample(s.Nm,pts[-1]); d=rot(d,nn,bend/K); d-=nn*(d*nn).sum(1,keepdims=True); d/=np.maximum(np.linalg.norm(d,axis=1,keepdims=True),1e-6); st=np.einsum('nij,nj->ni',g,d)*(L/K)[:,None]; ln=np.linalg.norm(st,axis=1,keepdims=True); st*=np.minimum(1,12/np.maximum(ln,1e-6)); c=pts[-1]+st; live=live&(sample(s.ISL,c)==is0); pts.append(np.where(live[:,None],c,pts[-1]));
        pts=np.stack(pts,1); seg=np.linalg.norm(np.diff(pts,axis=1),axis=2); px=seg.sum(1); order=np.argsort(px)      # seg = 0 after a stroke has left its island, so nothing piles up on the seam
        for ch in np.array_split(order,max(1,n//15000)):
            if not len(ch): continue
            m=int(np.clip(np.ceil(px[ch].max()*1.6),3,120)); t=(np.arange(m)+.5)/m*K; k=np.minimum(t.astype(int),K-1); f=(t-k)[None,:,None].astype('f4'); pp=pts[ch]; xy=pp[:,k]*(1-f)+pp[:,k+1]*f; tt=t/K; prof=(1-tt**2.2)**taper*np.minimum(1,.45+tt*4); w=al[ch][:,None]*seg[ch][:,k]*(K/m)*prof[None]*wide; x=xy[...,0].ravel(); y=xy[...,1].ravel(); w=w.ravel(); ix=np.floor(x).astype('i8'); iy=np.floor(y).astype('i8'); fx=x-ix; fy=y-iy; ok=(ix>=0)&(iy>=0)&(ix<R-1)&(iy<R-1); cc=np.repeat(col[ch],m,0)
            for dx,dy,ww in ((0,0,(1-fx)*(1-fy)),(1,0,fx*(1-fy)),(0,1,(1-fx)*fy),(1,1,fx*fy)):
                j=((iy+dy)*R+ix+dx)[ok]; v=(w*ww)[ok]; W+=np.bincount(j,v,R*R)
                for c_ in range(3): C[c_]+=np.bincount(j,v*cc[ok,c_],R*R)
        W_=W[s.idx]; a=1-np.exp(-W_); c=np.stack([C[k][s.idx] for k in range(3)],1)/np.maximum(W_,1e-9)[:,None]; s.col+=(c-s.col)*a[:,None].astype('f4'); 
        if hh: s.h+=a.astype('f4')*hh
        return a
