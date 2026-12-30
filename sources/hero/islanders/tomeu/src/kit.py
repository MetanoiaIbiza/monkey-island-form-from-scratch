# kit.py : numpy/numba tools of this figure that run without Blender: BVH (nearest point, rays), ambient occlusion, parts as npz files, skinning, small software renderer for quick looks
import sys, os, json, math
from paths import S,A
sys.path.append(S+'/hero/clothes_island/venv/lib/python3.13/site-packages')      # numba, scipy (read only)
import numpy as np, numba as nb
from PIL import Image
nrm=lambda a:a/(np.linalg.norm(a,axis=-1,keepdims=True)+1e-12)
sstep=lambda a,b,x:(lambda q:q*q*(3-2*q))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
def vnorm(V,T,weld=True):
    """angle weighted vertex normals; weld: vertices at the same place share the normal"""
    V=np.asarray(V,'f8')
    if weld: k=np.unique(np.round(V,6),axis=0,return_inverse=True)[1].ravel()
    else: k=np.arange(len(V))
    a,b,c=V[T[:,0]],V[T[:,1]],V[T[:,2]]; fn=nrm(np.cross(b-a,c-a)); N=np.zeros((k.max()+1,3))
    for i,(p,q,r) in enumerate(((a,b,c),(b,c,a),(c,a,b))): u,v=nrm(q-p),nrm(r-p); np.add.at(N,k[T[:,i]],fn*np.arccos(np.clip((u*v).sum(1),-1,1))[:,None])
    return nrm(N)[k]
# ---------------------------------------------------------------- BVH
@nb.njit(cache=True)
def _build(C,LO,HI,leaf):
    n=len(C); idx=np.arange(n); nl=np.zeros((2*n+2,3)); nh=np.zeros((2*n+2,3)); kid=np.full((2*n+2,2),-1,np.int64); rng=np.zeros((2*n+2,2),np.int64); st=[(0,0,n)]; cnt=1
    while st:
        k,a,b=st.pop(); lo=np.full(3,1e9); hi=np.full(3,-1e9); cl=np.full(3,1e9); ch=np.full(3,-1e9)
        for q in range(a,b):
            i=idx[q]
            for d in range(3): lo[d]=min(lo[d],LO[i,d]); hi[d]=max(hi[d],HI[i,d]); cl[d]=min(cl[d],C[i,d]); ch[d]=max(ch[d],C[i,d])
        nl[k]=lo; nh[k]=hi; rng[k,0]=a; rng[k,1]=b
        if b-a<=leaf: continue
        ax=int(np.argmax(ch-cl)); sub=idx[a:b]; o=np.argsort(C[sub,ax]); idx[a:b]=sub[o]; m=(a+b)//2; kid[k,0]=cnt; kid[k,1]=cnt+1; st.append((cnt,a,m)); st.append((cnt+1,m,b)); cnt+=2
    return idx,nl[:cnt],nh[:cnt],kid[:cnt],rng[:cnt]
@nb.njit(cache=True,fastmath=True)
def _tri_near(p,a,b,c,o):
    ab0,ab1,ab2=b[0]-a[0],b[1]-a[1],b[2]-a[2]; ac0,ac1,ac2=c[0]-a[0],c[1]-a[1],c[2]-a[2]; ap0,ap1,ap2=p[0]-a[0],p[1]-a[1],p[2]-a[2]
    d1=ab0*ap0+ab1*ap1+ab2*ap2; d2=ac0*ap0+ac1*ap1+ac2*ap2
    if d1<=0 and d2<=0: v,w=0.,0.
    else:
        bp0,bp1,bp2=p[0]-b[0],p[1]-b[1],p[2]-b[2]; d3=ab0*bp0+ab1*bp1+ab2*bp2; d4=ac0*bp0+ac1*bp1+ac2*bp2
        cp0,cp1,cp2=p[0]-c[0],p[1]-c[1],p[2]-c[2]; d5=ab0*cp0+ab1*cp1+ab2*cp2; d6=ac0*cp0+ac1*cp1+ac2*cp2
        vc=d1*d4-d3*d2; vb=d5*d2-d1*d6; va=d3*d6-d5*d4
        if d3>=0 and d4<=d3: v,w=1.,0.
        elif vc<=0 and d1>=0 and d3<=0: v,w=d1/(d1-d3+1e-30),0.
        elif d6>=0 and d5<=d6: v,w=0.,1.
        elif vb<=0 and d2>=0 and d6<=0: v,w=0.,d2/(d2-d6+1e-30)
        elif va<=0 and (d4-d3)>=0 and (d5-d6)>=0: w=(d4-d3)/((d4-d3)+(d5-d6)+1e-30); v=1.-w
        else: q=1./(va+vb+vc+1e-30); v,w=vb*q,vc*q
    o[0]=a[0]+ab0*v+ac0*w; o[1]=a[1]+ab1*v+ac1*w; o[2]=a[2]+ab2*v+ac2*w; o[3]=v; o[4]=w
    return (p[0]-o[0])**2+(p[1]-o[1])**2+(p[2]-o[2])**2
@nb.njit(cache=True,fastmath=True)
def _near(P,V,T,idx,nl,nh,kid,rng,far,L,F,D,B):
    st=np.zeros(128,np.int64); o=np.zeros(5)
    for i in range(len(P)):
        p=P[i]; best=far*far; F[i]=-1; sp=0; st[0]=0; sp=1
        while sp:
            sp-=1; k=st[sp]; d=0.
            for a in range(3):
                q=p[a]
                if q<nl[k,a]: d+=(nl[k,a]-q)**2
                elif q>nh[k,a]: d+=(q-nh[k,a])**2
            if d>=best: continue
            if kid[k,0]<0:
                for q in range(rng[k,0],rng[k,1]):
                    t=idx[q]; e=_tri_near(p,V[T[t,0]],V[T[t,1]],V[T[t,2]],o)
                    if e<best: best=e; F[i]=t; L[i,0]=o[0]; L[i,1]=o[1]; L[i,2]=o[2]; B[i,1]=o[3]; B[i,2]=o[4]; B[i,0]=1-o[3]-o[4]
            else:
                c0,c1=kid[k,0],kid[k,1]; e0=0.; e1=0.
                for a in range(3): e0+=(p[a]-.5*(nl[c0,a]+nh[c0,a]))**2; e1+=(p[a]-.5*(nl[c1,a]+nh[c1,a]))**2
                if e0<e1: st[sp]=c1; st[sp+1]=c0
                else: st[sp]=c0; st[sp+1]=c1
                sp+=2
        D[i]=best**.5
@nb.njit(cache=True,fastmath=True)
def _ray1(o,d,V,T,idx,nl,nh,kid,rng,far,st,both):
    best=far; f=-1; st[0]=0; sp=1; iv0=1/(d[0] if abs(d[0])>1e-12 else 1e-12); iv1=1/(d[1] if abs(d[1])>1e-12 else 1e-12); iv2=1/(d[2] if abs(d[2])>1e-12 else 1e-12)
    while sp:
        sp-=1; k=st[sp]; t1=(nl[k,0]-o[0])*iv0; t2=(nh[k,0]-o[0])*iv0; a=min(t1,t2); b=max(t1,t2); t1=(nl[k,1]-o[1])*iv1; t2=(nh[k,1]-o[1])*iv1; a=max(a,min(t1,t2)); b=min(b,max(t1,t2)); t1=(nl[k,2]-o[2])*iv2; t2=(nh[k,2]-o[2])*iv2; a=max(a,min(t1,t2)); b=min(b,max(t1,t2))
        if b<0 or a>b or a>best: continue
        if kid[k,0]<0:
            for q in range(rng[k,0],rng[k,1]):
                t=idx[q]; A,B,C=V[T[t,0]],V[T[t,1]],V[T[t,2]]; e10,e11,e12=B[0]-A[0],B[1]-A[1],B[2]-A[2]; e20,e21,e22=C[0]-A[0],C[1]-A[1],C[2]-A[2]
                p0,p1,p2=d[1]*e22-d[2]*e21,d[2]*e20-d[0]*e22,d[0]*e21-d[1]*e20; det=e10*p0+e11*p1+e12*p2
                if abs(det)<1e-16 or (det<0 and not both): continue
                iq=1/det; s0,s1,s2=o[0]-A[0],o[1]-A[1],o[2]-A[2]; u=(s0*p0+s1*p1+s2*p2)*iq
                if u<-1e-7 or u>1.0000001: continue
                q0,q1,q2=s1*e12-s2*e11,s2*e10-s0*e12,s0*e11-s1*e10; v=(d[0]*q0+d[1]*q1+d[2]*q2)*iq
                if v<-1e-7 or u+v>1.0000001: continue
                h=(e20*q0+e21*q1+e22*q2)*iq
                if h>1e-9 and h<best: best=h; f=t
        else: st[sp]=kid[k,0]; st[sp+1]=kid[k,1]; sp+=2
    return best,f
@nb.njit(cache=True,parallel=False)
def _rays(O,Dr,V,T,idx,nl,nh,kid,rng,far,H,F,both):
    st=np.zeros(128,np.int64)
    for i in range(len(O)): H[i],F[i]=_ray1(O[i],Dr[i],V,T,idx,nl,nh,kid,rng,far,st,both)
@nb.njit(cache=True)
def _ao(P,N,X,Y,Dl,V,T,idx,nl,nh,kid,rng,far,eps,pw,out):
    st=np.zeros(128,np.int64); o=np.zeros(3); d=np.zeros(3); m=len(Dl)
    for i in range(len(P)):
        s=0.
        for a in range(3): o[a]=P[i,a]+N[i,a]*eps
        for k in range(m):
            for a in range(3): d[a]=Dl[k,0]*X[i,a]+Dl[k,1]*Y[i,a]+Dl[k,2]*N[i,a]
            h,f=_ray1(o,d,V,T,idx,nl,nh,kid,rng,far,st,True)
            if f>=0: s+=1-(h/far)**pw
        out[i]=1-s/m
class BVH:
    def __init__(s,V,T,leaf=4): s.V=np.asarray(V,'f8'); s.T=np.asarray(T,'i8'); q=s.V[s.T]; s.b=_build(q.mean(1),q.min(1),q.max(1),leaf); s.fn=nrm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]))
    def near(s,P,far=9.):
        """closest point, face index (-1 none), distance, barycentrics"""
        P=np.asarray(P,'f8').reshape(-1,3); n=len(P); L=np.zeros((n,3)); F=np.full(n,-1,'i8'); D=np.zeros(n); B=np.zeros((n,3)); _near(P,s.V,s.T,*s.b,far,L,F,D,B); return L,F,D,B
    def ray(s,O,D,far=9.,both=True):
        O=np.asarray(O,'f8').reshape(-1,3); D=np.asarray(D,'f8').reshape(-1,3); H=np.zeros(len(O)); F=np.full(len(O),-1,'i8'); _rays(O,D,s.V,s.T,*s.b,far,H,F,both); return H,F
    def signed(s,P,far=9.):
        """signed distance by the normal of the closest triangle"""
        L,F,D,B=s.near(P,far); q=((np.asarray(P)-L)*s.fn[np.maximum(F,0)]).sum(1); return np.where(q<0,-D,D),L,F,B
    def attr(s,W,P): L,F,D,B=s.near(P); return (W[s.T[F]]*B[:,:,None]).sum(1),D
def hemi(n):
    i=np.arange(n)+.5; r=np.sqrt(i/n); a=i*2.399963; return np.stack([r*np.cos(a),r*np.sin(a),np.sqrt(1-r*r)],1)
def ao(P,N,bvh,n=64,far=.12,eps=.0015,pw=1.4):
    N=nrm(np.asarray(N,'f8')); a=np.where(np.abs(N[:,:1])>.8,[[0,1.,0]],[[1.,0,0]]); X=nrm(np.cross(N,a)); Y=np.cross(N,X); out=np.ones(len(P)); _ao(np.asarray(P,'f8'),N,X,Y,hemi(n),bvh.V,bvh.T,*bvh.b,far,eps,pw,out); return out
# ---------------------------------------------------------------- parts : every piece of the figure is one npz in the rest pose
def save_part(name,V,T,TU,NC,W,D=None,DN=None,C=None,kind=None,**mat):
    """V (n,3) rest pose, T (m,3), TU (m,3,2) corner uv (v up), NC (m,3,3) corner normals, W (n,bones), D (14,n,3) movement in the face shapes, DN (14,n,3) change of the normals, C (n,3) linear colour factor, kind (n,) mark for later steps; mat: material name, tex, ntex, rough, alpha ('OPAQUE'|'MASK'|'BLEND'), cut, double, order"""
    W=np.asarray(W); i=np.argsort(-W,1)[:,4:]; W=W.copy(); np.put_along_axis(W,i,0,1); W[W<.004]=0; W=W/np.maximum(W.sum(1,keepdims=True),1e-9); np.savez_compressed(A+f'/wip/part_{name}.npz',V=np.asarray(V,'f8'),T=np.asarray(T,'i4'),TU=np.asarray(TU,'f4'),NC=np.asarray(NC,'f4'),W=W.astype('f4'),mat=json.dumps(mat),**({} if D is None else {'D':np.asarray(D,'f4')}),**({} if DN is None else {'DN':np.asarray(DN,'f4')}),**({} if C is None else {'C':np.asarray(C,'f4')}),**({} if kind is None else {'kind':np.asarray(kind,'i1')})); print(f'  part {name}: {len(T)} tris, {len(V)} verts  -> {mat.get("material",name)}')
SHORT=(.14,.80,.885)                                                  # legs between these heights (m) are shortened by this factor when a piece is loaded; everything above moves down as it is
def squash(V): V=np.array(V,'f8'); z=V[...,2]; a,b,k=SHORT; V[...,2]=np.where(z<a,z,np.where(z<b,a+(z-a)*k,z-(b-a)*(1-k))); return V
def squash_n(N,z): N=np.array(N,'f8'); a,b,k=SHORT; N[...,2]/=np.where((z>a)&(z<b),k,1.); return nrm(N)
def load_part(name,raw=False):
    d=dict(np.load(A+f'/wip/part_{name}.npz'))
    if not raw: d['NC']=squash_n(d['NC'],d['V'][d['T']][...,2]).astype('f4'); d['V']=squash(d['V'])
    d['mat']=json.loads(str(d['mat'])); d['name']=name; return d
def tex_path(p): return p if p.startswith('/') else A+'/tex/'+p
# ---------------------------------------------------------------- software renderer (quick looks only)
@nb.njit(cache=True,fastmath=True)
def _rast(P,Z,W,H,zb,tid,bc,uv,al,cut,off,atest):
    for t in range(len(P)):
        ax,ay,bx,by,cx,cy=P[t,0,0],P[t,0,1],P[t,1,0],P[t,1,1],P[t,2,0],P[t,2,1]
        if Z[t,0]<=.02 or Z[t,1]<=.02 or Z[t,2]<=.02: continue
        ar=(bx-ax)*(cy-ay)-(cx-ax)*(by-ay)
        if abs(ar)<1e-9: continue
        x0=max(0,int(math.floor(min(ax,bx,cx)))); x1=min(W-1,int(math.ceil(max(ax,bx,cx)))); y0=max(0,int(math.floor(min(ay,by,cy)))); y1=min(H-1,int(math.ceil(max(ay,by,cy))))
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                px,py=x+.5,y+.5; w0=((bx-px)*(cy-py)-(cx-px)*(by-py))/ar; w1=((cx-px)*(ay-py)-(ax-px)*(cy-py))/ar; w2=1-w0-w1
                if w0<0 or w1<0 or w2<0: continue
                iz=w0/Z[t,0]+w1/Z[t,1]+w2/Z[t,2]; z=1/iz
                if z>=zb[y,x]: continue
                b0,b1,b2=w0/Z[t,0]*z,w1/Z[t,1]*z,w2/Z[t,2]*z
                if atest:
                    u=b0*uv[t,0,0]+b1*uv[t,1,0]+b2*uv[t,2,0]; v=b0*uv[t,0,1]+b1*uv[t,1,1]+b2*uv[t,2,1]; h_,w_=al.shape; fx=(u%1.)*w_-.5; fy=((1-v)%1.)*h_-.5; i0=int(math.floor(fx)); j0=int(math.floor(fy)); fx-=i0; fy-=j0
                    a=(al[j0%h_,i0%w_]*(1-fx)+al[j0%h_,(i0+1)%w_]*fx)*(1-fy)+(al[(j0+1)%h_,i0%w_]*(1-fx)+al[(j0+1)%h_,(i0+1)%w_]*fx)*fy
                    if a<cut: continue
                zb[y,x]=z; tid[y,x]=t+off; bc[y,x,0]=b0; bc[y,x,1]=b1; bc[y,x,2]=b2
_cache={}
def _img(p,mode):
    k=(p,mode,os.path.getmtime(p))
    if k not in _cache: a=np.asarray(Image.open(p).convert(mode),'f4')/255; _cache[k]=a
    return _cache[k]
def samp(im,uv):
    h,w=im.shape[:2]; x=(uv[:,0]%1)*w-.5; y=((1-uv[:,1])%1)*h-.5; i=np.floor(x).astype(int); j=np.floor(y).astype(int); fx=(x-i)[:,None]; fy=(y-j)[:,None]; g=lambda a,b:im[a%h,b%w]
    return (g(j,i)*(1-fx)+g(j,i+1)*fx)*(1-fy)+(g(j+1,i)*(1-fx)+g(j+1,i+1)*fx)*fy
def look(eye,tgt): f=nrm(np.asarray(tgt,float)-eye); r=nrm(np.cross(f,[0,0,1.])); return np.asarray(eye,float),np.stack([r,np.cross(r,f),f])
def render(parts,eye,tgt,fov=30,size=(700,700),ss=2,sun=(-.45,-.75,.42),flat=False,bg=(.50,.56,.62),shadow=True,warm=True,amb=1.,nmap=True,tex=True):
    """parts: list of dict(V,T,TU,NC,mat) in Blender space (z up, figure looks along -y). returns uint8 image"""
    W,H=size[0]*ss,size[1]*ss; e,R=look(eye,tgt); f=H/2/math.tan(math.radians(fov)/2); zb=np.full((H,W),1e9); tid=np.full((H,W),-1,'i8'); bc=np.zeros((H,W,3)); off=[0]
    def alpha(p): m=p['mat']; return m.get('alpha','OPAQUE')!='OPAQUE' and m.get('tex')
    def go(R_,e_,W_,H_,zb_,tid_,bc_,proj):
        o=0
        for p in parts:
            q=(p['V'][p['T']]-e_)@R_.T; a=alpha(p); al=np.ascontiguousarray(_img(tex_path(p['mat']['tex']),'RGBA')[...,3]).astype('f4') if a else np.ones((1,1),'f4'); cut=float(p['mat'].get('cut',.5)) if p['mat'].get('alpha')!='BLEND' else .35
            xy,z=proj(q); _rast(xy,z,W_,H_,zb_,tid_,bc_,np.ascontiguousarray(p['TU']).astype('f4'),al,cut,o,bool(a)); o+=len(p['T'])
    go(R,e,W,H,zb,tid,bc,lambda q:(np.stack([W/2+q[...,0]/np.maximum(q[...,2],1e-3)*f,H/2-q[...,1]/np.maximum(q[...,2],1e-3)*f],-1),q[...,2]))
    m=tid>=0; t=tid[m]; b=bc[m]; cat=lambda k,s:np.concatenate([np.asarray(p[k],'f8').reshape(-1,3,s) for p in parts]); Pt=np.concatenate([p['V'][p['T']] for p in parts]); Nt=cat('NC',3); Ut=cat('TU',2); pid=np.concatenate([np.full(len(p['T']),i) for i,p in enumerate(parts)])
    pos=(Pt[t]*b[:,:,None]).sum(1); n=nrm((Nt[t]*b[:,:,None]).sum(1)); uv=(Ut[t]*b[:,:,None]).sum(1); vdir=nrm(e-pos); col=np.full((len(t),3),.6); rough=np.full(len(t),.8); pi=pid[t]
    for i,p in enumerate(parts):
        s=pi==i
        if not s.any(): continue
        mt=p['mat']; rough[s]=mt.get('rough',.8); bf=(n[s]*vdir[s]).sum(1)<0
        if mt.get('double',False) or True: ns=n[s]; ns[bf]*=-1; n[s]=ns
        if tex and mt.get('tex'): col[s]=samp(_img(tex_path(mt['tex']),'RGB'),uv[s])**2.2
        elif 'color' in mt: col[s]=np.array(mt['color'])**2.2
        if 'C' in p: j=t[s]-sum(len(x['T']) for x in parts[:i]); col[s]*=(np.asarray(p['C'],'f8')[p['T'][j]]*b[s][:,:,None]).sum(1)
        if nmap and mt.get('ntex'):
            nm=samp(_img(tex_path(mt['ntex']),'RGB'),uv[s])*2-1; tt=t[s]; e1,e2=Pt[tt,1]-Pt[tt,0],Pt[tt,2]-Pt[tt,0]; d1,d2=Ut[tt,1]-Ut[tt,0],Ut[tt,2]-Ut[tt,0]; N=n[s]; q1=np.cross(e2,N); q0=np.cross(N,e1); o=np.sign((np.cross(e1,e2)*N).sum(1,keepdims=True)); Tn=(q1*d1[:,:1]+q0*d2[:,:1])*o; Bn=(q1*d1[:,1:]+q0*d2[:,1:])*o; dt=np.maximum((Tn*Tn).sum(1),(Bn*Bn).sum(1)); k=1/np.sqrt(dt+1e-30); n[s]=nrm(Tn*(k*nm[:,0])[:,None]+Bn*(k*nm[:,1])[:,None]+N*nm[:,2:3])
    L=nrm(np.array(sun,float)); nl=(n*L).sum(1); sh=np.ones(len(t))
    if shadow:
        c=np.asarray(tgt,float); ext=max(.5,min(1.2,np.linalg.norm(e-c)*math.tan(math.radians(fov)/2)*1.6)); SZ=1400; Le,LR=look(c+L*3,c); zb2=np.full((SZ,SZ),1e9); go(LR,Le,SZ,SZ,zb2,np.full((SZ,SZ),-1,'i8'),np.zeros((SZ,SZ,3)),lambda q:(np.stack([SZ/2+q[...,0]/ext*SZ/2,SZ/2-q[...,1]/ext*SZ/2],-1),q[...,2])); q=(pos+n*.003-Le)@LR.T; x=SZ/2+q[:,0]/ext*SZ/2; y=SZ/2-q[:,1]/ext*SZ/2; s=np.zeros(len(t))
        for dx in (-1.5,-.5,.5,1.5):
            for dy in (-1.5,-.5,.5,1.5): i=np.clip((x+dx).astype(int),0,SZ-1); j=np.clip((y+dy).astype(int),0,SZ-1); s+=zb2[j,i]>q[:,2]-.002
        sh=s/16
    key=np.array([1.,.74,.51])*3.4 if warm else np.array([1.,.98,.95])*2.6; sky=np.array([.72,.71,.88]) if warm else np.array([1.,1,1]); gr=np.array([.60,.46,.34]) if warm else np.array([.72,.69,.66]); up=n[:,2:3]*.5+.5; am=(sky*up+gr*(1-up))*.62*amb; h=nrm(L+vdir); nh=np.clip((n*h).sum(1),0,1); sp=np.clip(2/np.maximum(rough,.05)**4-2,1,3000); sc=(.04*(sp+8)/25)*nh**sp*np.clip(nl,0,1)*sh; fl=np.clip((n*nrm(np.array([.55,-.8,.35]))).sum(1),0,1)*.35
    c=col*(key*(np.clip(nl,0,1)*sh)[:,None]/math.pi*1.0+am+fl[:,None]*np.array([1,.85,.72]))+key*sc[:,None]*.6
    if flat: c=col
    img=np.ones((H,W,3))*np.array(bg)**2.2; c=c*1.15; c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14) if not flat else c; img[m]=np.clip(c,0,1); img=img.reshape(size[1],ss,size[0],ss,3).mean((1,3)); return (np.clip(img,0,1)**(1/2.2)*255+.5).astype('u1')
def sheet(imgs,cols,path):
    h,w=imgs[0].shape[:2]; r=(len(imgs)+cols-1)//cols; o=np.zeros((r*h,cols*w,3),'u1')
    for i,a in enumerate(imgs): o[i//cols*h:(i//cols+1)*h,i%cols*w:(i%cols+1)*w]=a
    Image.fromarray(o).save(path,quality=92)
# ---------------------------------------------------------------- mesh reduction (meshoptimizer, node)
def split_corners(V,T,TU,NC,W=None):
    """one vertex per different (position, uv, normal): returns V,U,N,W per vertex and T"""
    k=np.concatenate([V[T.ravel()],TU.reshape(-1,2),np.round(NC.reshape(-1,3),2)],1); u,i,inv=np.unique(np.round(k,6),axis=0,return_index=True,return_inverse=True); f=T.ravel()[i]; return V[f],TU.reshape(-1,2)[i],NC.reshape(-1,3)[i],(None if W is None else W[f]),inv.reshape(-1,3),f
def reduce(V,U,N,T,target,lock=None,wn=.6,wu=.4,err=.05,extra=None,we=(),flags=()):
    """keeps original vertices (positions, uvs and normals stay exact); returns the new triangle list over the same vertices"""
    import subprocess,tempfile; n=len(V); s=1.; At=np.concatenate([N,U]+([] if extra is None else [extra]),1).astype('f4'); w=np.array([wn]*3+[wu]*2+list(we),'f4'); L=np.zeros(n,'u1') if lock is None else np.asarray(lock).astype('u1'); pad=b'\0'*(-n%4); d=tempfile.mkdtemp(dir=A+'/wip'); a,b=d+'/i.bin',d+'/o.bin'
    open(a,'wb').write(np.array([n,At.shape[1],len(T)*3,int(target)*3],'u4').tobytes()+np.array([err],'f4').tobytes()+w.tobytes()+(V*s).astype('f4').tobytes()+At.tobytes()+L.tobytes()+pad+np.asarray(T).astype('u4').tobytes()); r=subprocess.run(['node',A+'/src/simp.mjs',a,b,*flags],capture_output=True,text=True); print(r.stdout.rstrip(),r.stderr[-400:]); o=np.fromfile(b,'u4').reshape(-1,3).astype('i8'); os.remove(a); os.remove(b); os.rmdir(d); return o
def refine(V,U,N,T0,T2,more,gap=.045,near=.30,least=.0006):
    """gives a thinned surface points of the dense one back where its visible outline leaves it most: edges are split, longest departure first.
    T0 dense triangles, T2 the thinned ones (both over the same points V, uv U), more: how many triangles may be added. inner layers (something lies in front within gap) and seams stay as they are"""
    from scipy.spatial import cKDTree
    T=[tuple(int(q) for q in t) for t in T2]; ids=np.unique(T0); kd=cKDTree(U[ids]); bv=BVH(V,np.asarray(T0)); known={}; first=None
    def worth(a,b):
        """(departure, point of the dense surface in the middle of the edge)"""
        k=(min(a,b),max(a,b))
        if k not in known:
            m=(U[a]+U[b])/2; l=np.linalg.norm(U[a]-U[b]); d,i=kd.query(m,3); r=(0.,-1)
            for d_,i_ in zip(d,i):
                c=int(ids[i_])
                if c in (a,b) or d_>near*l: continue
                e=V[b]-V[a]; t=np.clip((V[c]-V[a])@e/max(e@e,1e-12),0,1); q=V[c]-V[a]-t*e; h=float(np.linalg.norm(q))
                if .22<t<.78 and h>least and N[c]@(N[a]+N[b])>.4:
                    n=nrm(N[c]); s,F=bv.ray([V[c]+n*.0015],[n],gap)
                    if F[0]<0: r=(h,c)
                break
            known[k]=r
        return known[k]
    ok={}
    def fits(t,a,b,c):
        """no triangle turns over (in the pattern and in space) and none gets needle thin: else fine light lines show"""
        k=(t,c)
        if k not in ok:
            r=True; n0=np.cross(V[t[1]]-V[t[0]],V[t[2]]-V[t[0]]); w=lambda x,y,z:(U[y][0]-U[x][0])*(U[z][1]-U[x][1])-(U[z][0]-U[x][0])*(U[y][1]-U[x][1]); w0=w(*t)
            for q in (tuple(c if x==a else x for x in t),tuple(c if x==b else x for x in t)):
                n=np.cross(V[q[1]]-V[q[0]],V[q[2]]-V[q[0]]); l=max(np.linalg.norm(V[q[i]]-V[q[i-1]]) for i in range(3)); r=r and n@n0>.6*np.linalg.norm(n)*np.linalg.norm(n0) and w(*q)*w0>.04*w0*w0 and np.linalg.norm(n)>.12*l*l and np.linalg.norm(n0)>1e-12
            ok[k]=r
        return ok[k]
    add=0
    while add+2<=more:
        E={}
        for i,t in enumerate(T):
            for j in range(3): E.setdefault((min(t[j],t[(j+1)%3]),max(t[j],t[(j+1)%3])),[]).append(i)
        best=(0.,None)
        for (a,b),f in E.items():
            if len(f)!=2: continue
            h,c=worth(a,b)
            if h>best[0] and c not in T[f[0]] and c not in T[f[1]] and all(fits(T[i],a,b,c) for i in f): best=(h,(a,b,c,f))
        if best[1] is None: break
        first=first or best[0]; a,b,c,f=best[1]
        for i in f: t=list(T[i]); j=[k for k in range(3) if {t[k],t[(k+1)%3]}=={a,b}][0]; x,y,z=t[j],t[(j+1)%3],t[(j+2)%3]; T[i]=(x,c,z); T.append((c,y,z))
        add+=2
    print(f'  refined: +{add} triangles, departure of the visible outline {1000*(first or 0):.1f} -> {1000*best[0]:.1f} mm'); return np.array(T,np.asarray(T2).dtype)
def compact(T,*arr): u,i=np.unique(T,return_inverse=True); return (i.reshape(T.shape),)+tuple(a[u] for a in arr)
@nb.njit(cache=True)
def _uvrast(X,Y,R,tid,bar):
    for t in range(len(X)):
        ax,bx,cx=X[t]; ay,by,cy=Y[t]; d=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
        if abs(d)<1e-12: continue
        x0=max(int(math.floor(min(ax,bx,cx))),0); x1=min(int(math.ceil(max(ax,bx,cx))),R-1); y0=max(int(math.floor(min(ay,by,cy))),0); y1=min(int(math.ceil(max(ay,by,cy))),R-1)
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                a=((by-cy)*(x-cx)+(cx-bx)*(y-cy))/d; b=((cy-ay)*(x-cx)+(ax-cx)*(y-cy))/d; c=1-a-b; m=min(a,b,c)
                if m>=0 or (m>=-.02 and tid[y,x]<0): tid[y,x]=t; bar[y,x,0]=a; bar[y,x,1]=b; bar[y,x,2]=c
def uvmap(UV,R):
    """texel -> triangle id and barycentrics"""
    tid=np.full((R,R),-1,'i4'); bar=np.zeros((R,R,3),'f4'); _uvrast(UV[...,0].astype('f8')*R-.5,(1-UV[...,1].astype('f8'))*R-.5,R,tid,bar); return tid,bar
