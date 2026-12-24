# helpers around sculpt.c (numpy only): calls, camera of the film, quick looks without Blender
import ctypes as C,numpy as np,math,json,re,os,time
S='/tmp/vedra'; F=S+'/film'; ME=F+'/parts/rock/'; os.makedirs(ME+'work',exist_ok=True); L=C.CDLL(ME+'libsculpt.so'); fp=C.POINTER(C.c_float); ip=C.POINTER(C.c_int)
f32=lambda a:np.ascontiguousarray(a,np.float32); f=lambda a:a.ctypes.data_as(fp); i=lambda a:a.ctypes.data_as(ip); cf=C.c_float
class Par(C.Structure): _fields_=[('a',cf),('b',cf),('thick',cf),('fault',cf),('k',cf),('s',C.c_int),('amp',cf),('cave',cf*6),('notch',cf)]
def noise(x,y,z,o=4,s=1,ridge=False):
    x,y,z=np.broadcast_arrays(x,y,z); sh=x.shape; x,y,z=f32(x.ravel()),f32(y.ravel()),f32(z.ravel()); r=np.empty(x.size,np.float32); L.nz(f(x),f(y),f(z),x.size,o,s,int(ridge),f(r)); return r.reshape(sh)
def beds(x,y,z,P): x,y,z=np.broadcast_arrays(x,y,z); sh=x.shape; x,y,z=f32(x.ravel()),f32(y.ravel()),f32(z.ravel()); r=np.empty(x.size,np.float32); L.bedfield(f(x),f(y),f(z),x.size,C.byref(P),f(r)); return r.reshape(sh)
def bednum(d,thick,s): a=f32(d.ravel()); u,v=np.empty_like(a),np.empty_like(a); L.bednum(f(a),a.size,cf(thick),s,f(u),f(v)); return u.reshape(d.shape),v.reshape(d.shape)
def rain(H,K,c,n,life=60,inertia=.08,cap=4.,er=.3,dep=.3,evap=.015,rad=2,seed=1): H=f32(H).copy(); K=f32(K); s=np.zeros_like(H); L.rain(f(H),f(K),H.shape[1],H.shape[0],cf(c),n,life,cf(inertia),cf(cap),cf(er),cf(dep),cf(evap),rad,seed,f(s)); return H,s
def slide(H,tn,c,it,rate=1.): H=f32(H).copy(); s=np.zeros_like(H); t=f32(np.broadcast_to(tn,H.shape)); L.slide(f(H),f(t),H.shape[1],H.shape[0],cf(c),it,cf(rate),f(s)); return H,s
def flow(H): H=f32(H); A=np.empty_like(H); L.flow(f(H),H.shape[1],H.shape[0],f(A)); return A
def ridges(H,R,XW,YW):
    st=np.cumsum([0]+[len(r) for r in R]).astype(np.int32); a=f32(np.concatenate(R)); H=f32(H).copy(); w=np.full(H.shape,-1,np.int32); L.ridges(f(a),i(st),len(R),f(H),H.shape[1],H.shape[0],f(f32(XW)),f(f32(YW)),i(w)); return H,w
def nets(H,N,St,M,x0,y0,c,box,h,P,maxv=9000000):
    b0,b1=np.array(box[0],float),np.array(box[1],float); n=np.ceil((b1-b0)/h).astype(int)+1; V=np.empty((maxv,4),np.float32); Q=np.empty((maxv,4),np.int32); nq=C.c_int(); H,N,St,M=f32(H),f32(N),f32(St),f32(M)
    nv=L.nets(f(H),f(N),f(St),f(M),H.shape[1],H.shape[0],cf(x0),cf(y0),cf(c),cf(b0[0]),cf(b0[1]),cf(b0[2]),int(n[0]),int(n[1]),int(n[2]),cf(h),C.byref(P),f(V),maxv,i(Q),maxv,C.byref(nq)); return V[:nv].copy(),Q[:nq.value].copy()
def clean(V,Q,least=400):      # throws loose crumbs away
    Q=np.ascontiguousarray(Q,np.int32); lab=np.empty(len(V),np.int32); size=np.empty(len(V),np.int32); L.parts(i(Q),len(Q),len(V),i(lab),i(size)); keep=size[lab]>=least; m=np.cumsum(keep)-1; return V[keep],m[Q[keep[Q[:,0]]]].astype(np.int32)
def tri(Q): return np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]]]).astype(np.int32)
def raster(P,T,W,H,ids=False): P=f32(P); T=np.ascontiguousarray(T,np.int32); Z=np.empty((H,W),np.float32); I=np.empty((H,W),np.int32) if ids else None; L.raster(f(P),i(T),len(T),W,H,f(Z),i(I) if ids else None); return (Z,I) if ids else Z
def normals(V,T): V=f32(V); T=np.ascontiguousarray(T,np.int32); N=np.empty((len(V),3),np.float32); L.normals(f(V),V.shape[1],len(V),i(T),len(T),f(N)); return N
# ---- the game's outline with its teeth (same random numbers as ridge() in land.js)
def game():
    src=open(S+'/game/gfx/land.js').read(); out=[]
    for m in re.finditer(r"\{ at: \[(-?\d+), (-?\d+)\], turn: ([-.\d]+), deep: ([\d.]+), seed: (\d+), teeth: ([\d.]+).*?arms: (\[\[.*?\]\]), line: (\[\[.*?\]\]) \}",src): out.append(dict(deep=float(m[4]),seed=int(m[5]),teeth=float(m[6]),arms=json.loads(re.sub(r'(?<![\d])\.',r'0.',m[7])),line=np.array(json.loads(re.sub(r'(?<![\d])\.',r'0.',m[8])),float)))
    return out
def mulberry(s):
    s&=0xffffffff
    def r():
        nonlocal s; s=(s+0x6D2B79F5)&0xffffffff; t=((s^(s>>15))*(1|s))&0xffffffff; t=((t+(((t^(t>>7))*(61|t))&0xffffffff))&0xffffffff)^t; return ((t^(t>>14))&0xffffffff)/4294967296
    return r
def ridge(I,n=512):
    T=I['line']; x0,x1=T[0,0],T[-1,0]; top=T[:,1].max(); r=mulberry(I['seed']*77); rows=[]
    for l,a in ((17,1),(8,.55),(3.7,.28)): m=math.ceil((x1-x0)/(l*I['teeth']/7+1))+3; rows.append(((x1-x0)/(m-3),a,[(r(),r()) for _ in range(m)]))
    X=np.linspace(x0,x1,n); out=np.zeros(n); ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(min(max((x-a)/(b-a),0),1))
    for k,x in enumerate(X):
        h=float(np.interp(x,T[:,0],T[:,1])); rough=ss(.04,.4,h/top); j=0
        for l,a,p in rows: t=(x-x0)/l; q=int(math.floor(t)); u=t-q; A,B=p[q],p[q+1]; g=u*.35 if u<A[1]*.6+.2 else 1-(1-u)*.35; j+=a*(A[0]+(B[0]-A[0])*g-.5)
        out[k]=max(0,h+j*I['teeth']*1.5*rough*ss(0,4,h))
    return X,out
# ---- camera of the film: local rock metres -> direction. The camera stands at (.3,-1,6.8), the rock 1350 m away at azimuth 2.5
D,AZ=1350.,math.radians(2.5); CAM=np.array([.3,-1.,6.8])
def world(V,az=AZ,d=D): x,y=V[:,0],V[:,1]+d; return np.stack([x*math.cos(az)+y*math.sin(az),-x*math.sin(az)+y*math.cos(az),V[:,2]],1)
def azel(W): p=W-CAM; return np.degrees(np.arctan2(p[:,0],p[:,1])),np.degrees(np.arctan2(p[:,2],np.hypot(p[:,0],p[:,1])))
def project(W,px=1336.,view=(-13.,17.5,-1.,17.)):      # upright film camera looking at azimuth 2.5, level: x right, y down
    p=W-CAM; a=math.radians(2.5); x=p[:,0]*math.cos(a)-p[:,1]*math.sin(a); y=p[:,0]*math.sin(a)+p[:,1]*math.cos(a); X=x/y*px; Y=-p[:,2]/y*px; return X,Y,y
def dirv(az,el): a,e=math.radians(az),math.radians(el); return np.array([math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e)])
_sky={}
def sky(d):      # light of the sky picture from a direction (strength .42 like the film)
    if not _sky: a=np.load(F+'/hdri/fire_2k_c.npy'); h,w,_=a.shape; a=a.copy(); a[h//2:]=a[h//2-6:h//2-2].mean(0)[None]*.35; _sky['a']=a[:h//32*32,:w//32*32].reshape(h//32,32,w//32,32,3).mean((1,3))*.42
    a=_sky['a']; h,w,_=a.shape; th=math.atan2(d[1],d[0])-math.radians(90-11.4); u=(.5-th/2/math.pi)%1; v=math.acos(max(-1,min(1,d[2])))/math.pi; return a[min(h-1,int(v*h)),min(w-1,int(u*w))]
def shadow(W,N,T,d,res=1.5,bias=2.2,scale=1.):      # 1 where light from direction d arrives
    d=np.asarray(d,float); a=np.cross(d,[0,0,1]); a/=np.linalg.norm(a); b=np.cross(a,d); x,y,z=(W@a)/res,-(W@b)/res,-(W@d); x0,y0=x.min()-2,y.min()-2; w,h=int(x.max()-x0)+3,int(y.max()-y0)+3; Z=raster(np.stack([x-x0,y-y0,z],1),T,w,h); q=W+N*bias; X=np.clip((q@a)/res-x0,0,w-1).astype(int); Y=np.clip(-(q@b)/res-y0,0,h-1).astype(int); zz=-(q@d); return (zz<Z[Y,X]+.6*res).astype(np.float32)
def fib(n): k=np.arange(n)+.5; z=1-k/n; p=math.pi*(1+5**.5)*k; r=np.sqrt(1-z*z); return np.stack([r*np.cos(p),r*np.sin(p),z],1)      # half sphere
def light(W,N,T,lamps,n=40):      # sky and lamps arriving at every point
    E=np.zeros((len(W),3),np.float32); ao=np.zeros(len(W),np.float32); wsum=0
    for d in fib(n):
        if d[2]<.03: continue
        s=shadow(W,N,T,d,3.,3.2)*np.maximum(N@f32(d),0); E+=s[:,None]*f32(sky(d))*(2*math.pi/n)/math.pi; ao+=s; 
    ao*=2/n; g=np.maximum(-N[:,2],0)*.5+.5*(1-np.abs(N[:,2])); E+=(g*.10)[:,None]*f32([.55,.30,.32])
    for d,col in lamps: E+=(shadow(W,N,T,d)*np.maximum(N@f32(d),0))[:,None]*f32(col)/math.pi
    return E,ao
def tone(c,ex=1.):      # AgX, approximation from https://iolite-engine.com/blog_posts/minimal_agx_implementation, with a little more contrast
    c=np.maximum(np.asarray(c,float)*ex,1e-9); M=np.array([[.842479062253094,.0784335999999992,.0792237451477643],[.0423282422610123,.878468636469772,.0791661274605434],[.0423756549057051,.0784336,.879142973793104]]); v=np.clip((np.log2(np.maximum(c@M.T,1e-10))+12.47393)/16.5,0,1); v2=v*v; v4=v2*v2
    s=15.5*v4*v2-40.14*v4*v+31.96*v4-6.868*v2*v+.4298*v2+.1191*v-.00232; I=np.array([[1.19687900512017,-.0980208811401368,-.0990297440797205],[-.0528968517574562,1.15190312990417,-.0989611768448433],[-.0529716355144438,-.0980434501171241,1.15107367264116]]); s=np.clip(s,0,1); s=np.clip(s+.55*(s-.42)*s*(1-s)*1.2,0,1); return np.clip(s@I.T,0,1)
def skyimg(win,px,ss=1):
    a=np.load(F+'/hdri/fire_2k_c.npy'); h,w,_=a.shape; a[h//2:]=a[h//2-6:h//2-2].mean(0)[None]*.35; x0,x1,y0,y1=win; X,Y=np.meshgrid(np.arange(x0+.5,x1),np.arange(y0+.5,y1)); X=X/px; Y=-Y/px; az=np.arctan(X)+math.radians(2.5); el=np.arctan2(Y,np.sqrt(1+X*X)); th=math.pi/2-az-math.radians(90-11.4); u=((.5-th/2/math.pi)%1)*w; v=(math.pi/2-el)/math.pi*h; return tone(a[np.clip(v,0,h-1).astype(int),np.clip(u,0,w-1).astype(int)]*.42)
def picture(W,T,col,px=1336.,win=(-380,380,-420,20),ss=2,bg=None,quads=None):
    X,Y,z=project(W,px*ss); x0,x1,y0,y1=[v*ss for v in win]; w,h=int(x1-x0),int(y1-y0); Z,I=raster(np.stack([X-x0,Y-y0,z],1),T,w,h,True); im=np.zeros((h,w,3),np.float32); m=I>=0; im[m]=(col[T[I[m]]].mean(1))
    a=m.reshape(h//ss,ss,w//ss,ss).mean((1,3))[...,None]
    im=im[:h//ss*ss,:w//ss*ss].reshape(h//ss,ss,w//ss,ss,3).mean((1,3)); im=im+(1-a)*skyimg(win,px); return im,Z,I
def save(im,path,scale=1):
    from PIL import Image
    a=Image.fromarray((np.clip(im,0,1)*255).astype(np.uint8)); a=a if scale==1 else a.resize((int(a.width*scale),int(a.height*scale)),Image.LANCZOS); a.save(path,quality=92)
def sstep(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
