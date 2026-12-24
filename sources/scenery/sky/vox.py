# Voxel clouds: soft balls in a box, lit from the left, the right and above, looked at from the side (or slightly from below).
import numpy as np
X,Y=2048,128
def smooth(a,b,x): k=np.clip((x-a)/(b-a),0,1); return k*k*(3-2*k)
def cells(S,n,seed):
    r=np.random.default_rng(seed); p=r.uniform(size=(n,n,n,3)); c=S/n; g=(np.arange(S)+.5)/c; i=np.floor(g).astype(int); m=np.full((S,S,S),9.,np.float32)
    for a in (-1,0,1):
        for b in (-1,0,1):
            for e in (-1,0,1):
                q=p[np.ix_((i+a)%n,(i+b)%n,(i+e)%n)]; dx=(i+a)[:,None,None]+q[...,0]-g[:,None,None]; dy=(i+b)[None,:,None]+q[...,1]-g[None,:,None]; dz=(i+e)[None,None,:]+q[...,2]-g[None,None,:]
                np.minimum(m,(dx*dx+dy*dy+dz*dz).astype(np.float32),out=m)
    return 1-np.minimum(1,np.sqrt(m))
def values(S,n,seed):   # smooth noise with n waves per side
    r=np.random.default_rng(seed); p=r.uniform(size=(n,n,n)).astype(np.float32); g=np.arange(S)/S*n; i=np.floor(g).astype(int); f=g-i; f=(f*f*(3-2*f)).astype(np.float32); out=0
    for a in (0,1):
        for b in (0,1):
            for e in (0,1):
                wa=f if a else 1-f; wb=f if b else 1-f; we=f if e else 1-f; out=out+p[np.ix_((i+a)%n,(i+b)%n,(i+e)%n)]*wa[:,None,None]*wb[None,:,None]*we[None,None,:]
    return out
_W=None
def noise():
    global _W
    if _W is None:
        try: _W=np.load('noise3.npz'); _W=(_W['b'],_W['s'])
        except Exception:
            b=cells(128,12,5)*.55+cells(128,26,6)*.45; s=values(128,5,7)*.5+values(128,11,8)*.3+values(128,24,9)*.2
            _W=((b-b.mean())/b.std(),(s-s.mean())/s.std()); np.savez('noise3.npz',b=_W[0].astype(np.float32),s=_W[1].astype(np.float32))
    return _W
ms=lambda t: .60*np.exp(-t)+.27*np.exp(-t*.34)+.13*np.exp(-t*.09)      # light that is scattered several times reaches deeper
class Layer:
    def __init__(s,seed,Z=88,base=8.): s.r=np.random.default_rng(seed); s.b=[]; s.Z=Z; s.base=base
    def ball(s,x,y,z,r): s.b.append((x,y,z,r))
    def kids(s,x,y,z,r,n,lo,hi,level,small=1.5):
        R=s.r
        for _ in range(n):
            v=R.normal(size=3); v/=np.linalg.norm(v)
            if v[1]<-.3: v[1]*=-1
            q=r*R.uniform(lo,hi)
            if q<small: continue
            a,b,c=x+v[0]*r*.84,y+v[1]*r*.84,z+v[2]*r*.84; s.ball(a,b,c,q)
            if level: s.kids(a,b,c,q,6,.36,.58,level-1,small)
    # one heap cloud: footprint w wide, up to h high, flat below
    def heap(s,x,w,h,z=None,puff=1.,lean=0.,peak=0.,rmax=15.,dens=1.):
        R=s.r; Z=s.Z; z=Z/2+R.normal()*Z*.08 if z is None else z; dep=min(w*.32,Z*.36); n=max(4,int(w/6.5*dens)); 
        for i in range(n):
            u=R.uniform(-1,1); vz=R.uniform(-1,1); prof=(max(0,1-abs(u-peak)**2.2/(1+abs(peak)))**.7)*(1-.35*vz*vz); H=max(3.5,h*prof*R.uniform(.45,1.08)); cx=x+u*w*.5; cz=np.clip(z+vz*dep,7,Z-7)
            r0=min(rmax,np.clip(H*.42,2.6,h*.34+3)*R.uniform(.8,1.2)*puff); k=max(1,int(np.ceil(H/(r0*.8))))
            for j in range(k):
                f=j/max(1,k-1); r=r0*(1-.38*f)*R.uniform(.82,1.15); s_=(cx+lean*f*H+R.uniform(-.4,.4)*r0, s.base+r0*.2+f*max(0,H-r0*.2-r), np.clip(cz+R.uniform(-.4,.4)*r0,5,Z-5)); s.ball(*s_,r); s.kids(*s_,r,12,.30,.58,1)
    def scraps(s,x,w,y,h,n,rmin=1.6,rmax=4.):   # torn bits without a base
        R=s.r
        for _ in range(n): r=R.uniform(rmin,rmax); s.ball(x+R.normal()*w*.4,y+R.normal()*h*.4,s.Z/2+R.normal()*s.Z*.12,r)
    def bake(s,sig=.17,rough=.12,soft=.30,wisp=.10,tilt=0.,slope=.22,flat=True,drag=0.):
        Z=s.Z; F=np.full((X,Y,Z),-1.,np.float32); G=np.zeros((X,Y,Z),np.float32)
        for (x,y,z,r) in s.b:
            i0,i1=int(np.floor(x-r)),int(np.ceil(x+r))+1; j0,j1=max(0,int(y-r)),min(Y,int(y+r)+2); k0,k1=max(0,int(z-r)),min(Z,int(z+r)+2)
            if j1<=j0 or k1<=k0: continue
            xs=np.arange(i0,i1); d=(1-(((xs-x)**2)[:,None,None]+((np.arange(j0,j1)-y)**2)[None,:,None]+((np.arange(k0,k1)-z)**2)[None,None,:])/(r*r)).astype(np.float32); ix=xs%X; e=np.maximum(d,0)**2
            if ix[0]<=ix[-1]: a=slice(ix[0],ix[-1]+1); np.maximum(F[a,j0:j1,k0:k1],d,out=F[a,j0:j1,k0:k1]); G[a,j0:j1,k0:k1]+=e
            else: q=np.ix_(ix,np.arange(j0,j1),np.arange(k0,k1)); F[q]=np.maximum(F[q],d); G[q]+=e
        F=.55*F+.45*(np.tanh(G*1.1)*1.35-.35*(G<=0)); del G
        b,w=noise(); yy=np.arange(Y,dtype=np.float32)[:,None]; out=np.zeros((4,X,Y),np.float32); zz=np.arange(Z)
        if tilt: J=np.clip(np.arange(Y)[:,None]-(zz-Z*.35)[None,:]*tilt,0,Y-1); J0=np.floor(J).astype(int); Jf=(J-J0).astype(np.float32); J1=np.minimum(J0+1,Y-1)
        def rho(i):
            n1=b[i%128][:, :Z]; n2=w[(i*2)%128][:, :Z]; n1=n1+drag*w[(i//3)%128][:, :Z]; f=F[i]+np.clip(n1,-3,2.2)*rough+np.clip(n2,-3,2.)*wisp; d=smooth(.02,soft,f)
            if flat: d=d*smooth(s.base-2.5,s.base+3.5,yy+n1*1.1+n2*1.2)
            return d
        def see(a):  # look a little from below: far parts of the box sink
            return a[J0,zz[None,:]]*(1-Jf)+a[J1,zz[None,:]]*Jf if tilt else a
        def shift(A,sl): k=int(np.floor(sl)); f=sl-k; B=np.zeros_like(A); B[:Y-k]=A[k:]*(1-f); B[:Y-k-1]+=A[k+1:]*f; return B
        def side(order,ch):
            A=np.zeros((Y,Z),np.float32)
            for pas in (0,1):
                for i in order if pas else order[-260:]:
                    d=rho(i)*sig
                    if pas: l=see(ms(A+d*.5)); q=see(d); T=np.exp(-(np.cumsum(q,1)-q*.5)); out[ch,i]+=(T*(1-np.exp(-q))*l).sum(1)
                    A=shift(A+d,slope)*.9992
        side(list(range(X)),0); side(list(range(X-1,-1,-1)),1)
        for i in range(X):
            d=rho(i)*sig; top=np.cumsum(d[::-1],0)[::-1]-d*.5; l=see(ms(top*.7)); q=see(d); T=np.exp(-(np.cumsum(q,1)-q*.5)); out[2,i]=(T*(1-np.exp(-q))*l).sum(1); out[3,i]=q.sum(1)
        return out          # light from left, right, above (all already weighted with what can be seen), optical thickness
def over(front,back):
    t=np.exp(-front[3]); o=back.copy(); o[:3]=front[:3]+back[:3]*t; o[3]=front[3]+back[3]; return o
