# lips.py : lips that touch at rest. looks through the mouth from the front, measures the gap between the lips over the width and closes it
from kit import *; from units import unit; from uvmap import body_tris
def gap(co,T,xs,z0=None,h=.006,m=161):
    """for every x: upper and lower edge of the open slit seen from the front (nan = closed)"""
    b=BVH(co,T); xs=np.asarray(xs); y0=co[T].reshape(-1,3)[:,1].min()-.05; zz=np.linspace(-h,h,m); O=np.stack([np.repeat(xs,m),np.full(len(xs)*m,y0),(np.asarray(z0)[:,None]+zz).reshape(-1)],1); H,F=b.ray(O,np.tile([0,1.,0],(len(O),1)),.5); D=np.where(F<0,1.,H).reshape(len(xs),m); k0=6; pad=np.pad(D,((0,0),(k0*2,k0*2)),'edge'); mn=np.min(np.stack([pad[:,i:i+m] for i in range(4*k0+1)]),0); op=D>mn+.007; o=np.full((len(xs),2),np.nan)
    for i in range(len(xs)):
        k=np.flatnonzero(op[i]); 
        if len(k): o[i]=(z0[i]+zz[k.max()]+h/m,z0[i]+zz[k.min()]-h/m)
    return o
def close(z,rounds=10,keep=.0005,log=False):
    co=z['co'].copy(); isl=np.load(A+'/wip/islands.npz')['isl']; T=body_tris(z)[0]; Th=T[isl==1]; n=len(co); mo=np.linalg.norm(unit('mouth-open',n=n),axis=1); lp=np.unique(T[(isl==1)|(isl==6)]); cA=np.load(S+'/hero/heads/A/wip/base.npz')['co'][:n]*1000 if n<=19158 else None
    near=lp[(np.abs(cA[lp,0])<36)&(np.abs(cA[lp,2]-1634)<17)&(cA[lp,1]<-128)]; low=mo[near]>.0155; xs=np.linspace(-.026,.026,27)
    for r in range(rounds):
        # height of the mouth line : between the lowest upper and the highest lower lip points
        P=co[near]; zl=np.array([np.sort(P[low&(np.abs(P[:,0]-x)<.004)&(np.abs(cA[near,2]-1634)<9)][:,2])[-4:].mean() for x in xs]); g=gap(co,Th,xs,zl); ok=np.isfinite(g[:,0]); w=np.where(ok,g[:,0]-g[:,1],0.); 
        if log: print('round',r,'gap mm',(w*1000).round(2))
        if w.max()<1e-4: break
        w=np.where(ok,w+keep,0); w=np.convolve(np.pad(w,1,'edge'),[.25,.5,.25],'valid'); mid=np.where(ok,(g[:,0]+g[:,1])/2,zl); x=P[:,0]; gw=np.interp(x,xs,w,left=0,right=0)*np.interp(np.abs(x),[0,.024,.030],[1,1,0]); d=P[:,2]-np.interp(x,xs,mid); f=np.exp(-(np.abs(d)/.0060)**2.2); co[near,2]+=np.where(low,.62*gw*f,-.38*gw*f)
    z['co']=co; return z
_L={}
def lipset(z,n):
    """which points belong to the upper and to the lower lip, and the mouth line seen from above (the same points for every face shape)"""
    if _L: return _L
    isl=np.load(A+'/wip/islands.npz')['isl']; T=body_tris(z)[0]; cA=np.load(S+'/hero/heads/A/wip/base.npz')['co'][:n]*1000; loop=np.intersect1d(np.unique(T[isl==6]),np.unique(T[isl==1])); mo=np.linalg.norm(unit('mouth-open',n=n),axis=1)
    T=T[(isl==1)|(isl==6)]; lp=np.unique(T); near=np.zeros(n,bool); near[lp]=(np.abs(cA[lp,0])<36)&(np.abs(cA[lp,2]-1634)<17)&(cA[lp,1]<-122); low=near&(mo>.0155); up=near&(mo<.0105); E=np.unique(np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1),axis=0)
    _L.update(near=near,low=low,up=up,El=E[low[E].all(1)],Eu=E[up[E].all(1)],loop=loop,t=np.linspace(0,1,7)[None,:,None]); return _L
def seal(co,z,over=.0010,rounds=9,log=False):
    """lips touch from every side: measured across the mouth line (which runs backwards at the corners) the highest line of the lower lip stands at least `over` above the lowest line of the upper lip. returns the moved points"""
    co=co.copy(); n=len(co); L=lipset(z,n); near,low,up,El,Eu,t=(L[k] for k in ('near','low','up','El','Eu','t')); q=co[L['loop']]; xc=np.abs(q[:,0]).max(); gx=np.linspace(-xc,xc,81); k_=np.stack([np.exp(-((q[:,0]-g)/.0022)**2) for g in gx]); gy=(k_*q[:,1]).sum(1)/k_.sum(1); C=np.c_[gx,gy]; C=np.r_[[C[0]+(C[0]-C[3])/np.linalg.norm(C[0]-C[3])*.006],C,[C[-1]+(C[-1]-C[-4])/np.linalg.norm(C[-1]-C[-4])*.006]]; sl=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; sl-=sl[-1]/2; ends=sl[-2]-.0006
    f_=np.linspace(0,1,9)[:,None]; D_=np.concatenate([C[i]+(C[i+1]-C[i])*f_ for i in range(len(C)-1)]); sD=np.concatenate([sl[i]+(sl[i+1]-sl[i])*f_[:,0] for i in range(len(C)-1)]); from scipy.spatial import cKDTree; tr=cKDTree(D_); S_=lambda p:sD[tr.query(p[:,:2])[1]]; xs=np.arange(sl[0],sl[-1]+.0009,.001)
    def line(E,f):
        P=(co[E[:,0]][:,None]*(1-t)+co[E[:,1]][:,None]*t).reshape(-1,3); k=np.round((S_(P)-xs[0])/.001).astype(int); o=np.full(len(xs),np.nan)
        for i in range(len(xs)): q=P[k==i]; o[i]=np.nan if not len(q) else (q[:,2].max() if f>0 else q[:,2].min())
        k=np.isfinite(o); return np.interp(xs,xs[k],o[k])
    for r in range(rounds):
        a,b=line(El,1),line(Eu,-1); d=np.maximum(0,over-(a-b))*(np.abs(xs)<ends)
        if log: print('round',r,'missing overlap mm',(d*1000).round(1).max(),(d*1000).round(1)[::3])
        if d.max()<5e-5: break
        d=np.maximum(d,np.convolve(np.pad(d,2,'edge'),[.1,.2,.4,.2,.1],'valid')); mid=(a+b)/2; i=np.flatnonzero(near); x=S_(co[i]); q=co[i,2]-np.interp(x,xs,mid); f=np.exp(-(np.abs(q)/.0065)**2.2)*np.interp(x,xs,d,left=0,right=0); co[i,2]+=np.where(low[i],.62*f,np.where(up[i],-.45*f,.08*f))
    return co
if __name__=='__main__': z=dict(np.load(A+'/wip/base.npz')); close(z,log=True)
