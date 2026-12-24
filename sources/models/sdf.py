"""Small sculpting kit: distance fields on a grid -> marching cubes -> skinned glTF."""
import numpy as np, json, base64
from skimage.measure import marching_cubes
from scipy.ndimage import map_coordinates
F=np.float32
def V(*a): return np.array(a,F)
def lin(h): c=np.array([int(h[i:i+2],16)/255 for i in (1,3,5)]); return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def sstep(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def smin(a,b,k):
    h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
def frame(o,f,up=(0,1,0)):
    f=np.array(f,float); f/=np.linalg.norm(f); x=np.cross(up,f); x/=np.linalg.norm(x); y=np.cross(f,x); return np.array(o,F),np.stack([x,y,f],1).astype(F)   # columns x,y,z
def rcone(a,b,r1,r2,s=(1,1,1)):
    s=np.array(s,F); m=float(s.min()); a=np.array(a,F)/s; b=np.array(b,F)/s; R1=r1; R2=r2
    ba=b-a; l2=float(ba@ba); rr=R1-R2; a2=max(l2-rr*rr,1e-9); il2=1/l2
    def f(x,y,z):
        px,py,pz=x/s[0]-a[0],y/s[1]-a[1],z/s[2]-a[2]; t=px*ba[0]+py*ba[1]+pz*ba[2]; w=t-l2
        qx,qy,qz=px*l2-ba[0]*t,py*l2-ba[1]*t,pz*l2-ba[2]*t; x2=qx*qx+qy*qy+qz*qz; y2=t*t*l2; z2=w*w*l2; k=np.sign(rr)*rr*rr*x2
        d=(np.sqrt(np.maximum(x2*a2*il2,0))+t*rr)*il2-R1; d=np.where(np.sign(t)*a2*y2<k,np.sqrt(x2+y2)*il2-R1,d); d=np.where(np.sign(w)*a2*z2>k,np.sqrt(x2+z2)*il2-R2,d); return d*m
    lo=np.minimum(a-R1,b-R2)*s; hi=np.maximum(a+R1,b+R2)*s; return f,lo,hi
def ell(c,r):
    c=np.array(c,F); r=np.array(r,F)
    def f(x,y,z):
        px,py,pz=(x-c[0]),(y-c[1]),(z-c[2]); k0=np.sqrt((px/r[0])**2+(py/r[1])**2+(pz/r[2])**2); k1=np.sqrt((px/r[0]**2)**2+(py/r[1]**2)**2+(pz/r[2]**2)**2)+1e-6; return k0*(k0-1)/k1
    return f,c-r,c+r
def inframe(prim,fr):
    f,lo,hi=prim; o,M=fr; cs=np.array([[x,y,z] for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])])@M.T+o
    def g(x,y,z):
        a,b,c=x-o[0],y-o[1],z-o[2]; return f(*[M[0,i]*a+M[1,i]*b+M[2,i]*c for i in range(3)])
    return g,cs.min(0),cs.max(0)
class Field:
    def __init__(s,lo,hi,h):
        s.lo=np.array(lo,F); s.h=h; n=(np.ceil((np.array(hi)-lo)/h)+1).astype(int); s.f=np.full(n,.5,F); s.ax=[(lo[i]+h*np.arange(n[i])).astype(F) for i in range(3)]
    def cut(s,lo,hi,pad): return tuple(slice(max(0,int((lo[i]-pad-s.lo[i])/s.h)),min(s.f.shape[i],int((hi[i]+pad-s.lo[i])/s.h)+2)) for i in range(3))
    def grid(s,c): return s.ax[0][c[0]][:,None,None],s.ax[1][c[1]][None,:,None],s.ax[2][c[2]][None,None,:]
    def add(s,prim,k=.05,op='u'):
        f,lo,hi=prim; c=s.cut(lo,hi,k+.05); d=f(*s.grid(c)).astype(F); a=s.f[c]; s.f[c]=smin(a,d,k) if op=='u' else -smin(-a,d,k)
    def warp(s,fn,lo,hi): c=s.cut(lo,hi,0); s.f[c]=fn(s.f[c],*s.grid(c)).astype(F)
    def mesh(s):
        v,t,_,_=marching_cubes(s.f,0,allow_degenerate=False); g=np.gradient(s.f,s.h); n=np.stack([map_coordinates(gi,v.T,order=1) for gi in g],1); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9; return (v*s.h+s.lo).astype(F),n.astype(F),t[:,::-1].astype(np.uint32)
# value noise, tile-free
_R=np.random.RandomState(7).rand(64,64,64).astype(F)
def noise(x,y,z,s=1.):
    x,y,z=np.broadcast_arrays(np.asarray(x)*s+31.7,np.asarray(y)*s+17.3,np.asarray(z)*s+5.1); i=[np.floor(q).astype(int) for q in (x,y,z)]; f=[q-j for q,j in zip((x,y,z),i)]; f=[q*q*(3-2*q) for q in f]; r=0
    for a in (0,1):
        for b in (0,1):
            for c in (0,1): r=r+_R[(i[0]+a)&63,(i[1]+b)&63,(i[2]+c)&63]*(f[0] if a else 1-f[0])*(f[1] if b else 1-f[1])*(f[2] if c else 1-f[2])
    return r*2-1
def fbm(x,y,z,s=1.,o=3): return sum(noise(x,y,z,s*2**i)*.5**i for i in range(o))/sum(.5**i for i in range(o))
def cells(x,y,z,s):   # distance to nearest / second nearest random point
    P=np.stack([x,y,z],1)*s+40; i=np.floor(P).astype(int); best=np.full((2,len(P)),9.)
    for a in (-1,0,1):
        for b in (-1,0,1):
            for c in (-1,0,1):
                j=i+[a,b,c]; q=j+np.stack([_R[j[:,0]&63,j[:,1]&63,j[:,2]&63],_R[(j[:,0]+11)&63,(j[:,1]+5)&63,j[:,2]&63],_R[j[:,0]&63,(j[:,1]+23)&63,(j[:,2]+9)&63]],1)*.9; d=np.linalg.norm(P-q,axis=1); far=np.maximum(best[0],np.minimum(best[1],d)); best[1]=np.where(d<best[0],best[0],np.minimum(best[1],d)); best[0]=np.minimum(best[0],d)
    return best
def seg(P,a,b): a=np.array(a,float); b=np.array(b,float); ab=b-a; t=np.clip(((P-a)@ab)/max(ab@ab,1e-9),0,1); return np.linalg.norm(P-a-t[:,None]*ab,axis=1),t
def skin(P,bones,only=None,p=6,smooth=2):   # bones: (name,parent,head,tail,radius)
    D=np.stack([seg(P,b[2],b[3])[0]/b[4] for b in bones],1)
    if only is not None: D=D+only(P,[b[0] for b in bones])
    W=1/(D+.12)**p; return W
def top4(W): ix=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,ix,1); w=np.where(w<w[:,:1]*.02,0,w); w/=w.sum(1,keepdims=True); return ix.astype(np.uint8),w.astype(F)
def relax(W,T,n,it):   # soften weights along the surface
    import scipy.sparse as sp
    e=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]); e=np.concatenate([e,e[:,::-1]]); A=sp.csr_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(n,n)); A=sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
    for _ in range(it): W=.5*W+.5*(A@W)
    return W
def export(path,parts,bones):   # parts: list of dict(name,P,N,C,T,J,W); bones have no rest rotation
    buf=b''; views=[]; acc=[]
    def put(a,ct,ty,target=None,mm=False):
        nonlocal buf; buf+=b'\0'*(-len(buf)%4); v={'buffer':0,'byteOffset':len(buf),'byteLength':a.nbytes}
        if target: v['target']=target
        buf+=a.tobytes(); views.append(v); d={'bufferView':len(views)-1,'componentType':ct,'count':len(a),'type':ty}
        if mm: d['min']=a.min(0).tolist(); d['max']=a.max(0).tolist()
        acc.append(d); return len(acc)-1
    names=[b[0] for b in bones]; nodes=[]; kids={n:[] for n in names}
    for b in bones:
        if b[1]: kids[b[1]].append(names.index(b[0]))
    for b in bones:
        h=np.array(b[2],float); ph=np.array(bones[names.index(b[1])][2],float) if b[1] else np.zeros(3); d={'name':b[0],'translation':(h-ph).tolist()}
        if kids[b[0]]: d['children']=kids[b[0]]
        nodes.append(d)
    ib=np.stack([np.concatenate([np.eye(3,4,dtype=F).T.reshape(-1)[:0],np.array([1,0,0,0,0,1,0,0,0,0,1,0,-b[2][0],-b[2][1],-b[2][2],1],F)]) for b in bones]).astype(F); ibm=put(ib,5126,'MAT4'); meshes=[]; mats=[]; roots=[names.index(b[0]) for b in bones if not b[1]]
    for q in parts:
        at={'POSITION':put(q['P'].astype(F),5126,'VEC3',34962,True),'NORMAL':put(q['N'].astype(F),5126,'VEC3',34962),'COLOR_0':put(np.clip(q['C'],0,1).astype(F),5126,'VEC3',34962),'JOINTS_0':put(np.ascontiguousarray(q['J'].astype(np.uint8)),5121,'VEC4',34962),'WEIGHTS_0':put(np.ascontiguousarray(q['W'].astype(F)),5126,'VEC4',34962)}
        mats.append({'name':q['name'],'pbrMetallicRoughness':{'metallicFactor':0,'roughnessFactor':q.get('rough',.6)}}); meshes.append({'name':q['name'],'primitives':[{'attributes':at,'indices':put(q['T'].reshape(-1).astype(np.uint32),5125,'SCALAR',34963),'material':len(mats)-1}]}); nodes.append({'name':q['name']+'_mesh','mesh':len(meshes)-1,'skin':0})
    g={'asset':{'version':'2.0'},'scene':0,'scenes':[{'nodes':roots+[i for i,n in enumerate(nodes) if 'mesh' in n]}],'nodes':nodes,'meshes':meshes,'materials':mats,'skins':[{'joints':list(range(len(bones))),'inverseBindMatrices':ibm,'skeleton':roots[0]}],'accessors':acc,'bufferViews':views,'buffers':[{'byteLength':len(buf),'uri':'data:application/octet-stream;base64,'+base64.b64encode(buf).decode()}]}
    json.dump(g,open(path,'w')); print(path.split('/')[-1],sum(len(q['T']) for q in parts),'triangles',sum(len(q['P']) for q in parts),'vertices')
