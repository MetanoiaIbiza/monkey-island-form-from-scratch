# packed.py : reads a packed model of the game (after unpack.mjs) and gives its pieces in a pose, in the axes of the build (z up, looks along -y), for gamerender.py
import subprocess
from kit import *
def qm(q): x,y,z,w=np.moveaxis(np.asarray(q,float),-1,0); return np.stack([np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],-1),np.stack([2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],-1),np.stack([2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1)],-2)
class Packed:
    def __init__(s,path):
        s.dir=os.path.dirname(os.path.abspath(path)); n=os.path.basename(path).split('.')[0]; os.makedirs(A+'/wip/unp',exist_ok=True); o=A+f'/wip/unp/{n}.json'
        if not os.path.exists(o) or os.path.getmtime(o)<os.path.getmtime(path): print(subprocess.run(['node',A+'/src/unpack.mjs',path,o],capture_output=True,text=True).stdout.strip())
        s.j=json.load(open(o)); s.b=open(o[:-5]+'.bin','rb').read(); s.clips={c['name']:c for c in s.j['clips']}
    def a(s,e):
        if e is None: return None
        q=np.frombuffer(s.b,'u4' if e['i'] else 'f4',e['n'],e['o']); return q.reshape(-1,e['s']).astype('f8') if 's' in e and e['s']>1 else q
    def pose(s,clip=None,t=0.,gaze=None):
        """matrices of all nodes. gaze: (to his left, down, tilt) in degrees, spread over chest, neck and head as the game does it on top of a clip (gfx/acting.js)"""
        N=s.j['nodes']; T=[np.array(n['t'],float) for n in N]; R=[np.array(n['r'],float) for n in N]; S_=[np.array(n['s'],float) for n in N]
        if clip:
            for c in s.clips[clip]['tr']:
                k=s.a(c['t']).ravel(); v=s.a(c['v']); v=v.reshape(len(k),-1); i=int(np.clip(np.searchsorted(k,t,'right')-1,0,len(k)-1)); j=min(i+1,len(k)-1); f=0 if j==i or c['mode']=='STEP' else float(np.clip((t-k[i])/(k[j]-k[i]),0,1)); a_,b_=v[i],v[j]
                if c['path']=='rotation': b_=-b_ if a_@b_<0 else b_; q=a_*(1-f)+b_*f; R[c['node']]=q/np.linalg.norm(q)
                elif c['path']=='translation': T[c['node']]=a_*(1-f)+b_*f
                elif c['path']=='scale': S_[c['node']]=a_*(1-f)+b_*f
        W=[None]*len(N); par=[-1]*len(N)
        for i,n in enumerate(N):
            for k in n['kids']: par[k]=i
        def w(i):
            if W[i] is None: m=np.eye(4); m[:3,:3]=qm(R[i])*S_[i]; m[:3,3]=T[i]; W[i]=m if par[i]<0 else w(par[i])@m
            return W[i]
        L=[w(i) for i in range(len(N))]
        if gaze:
            nm={n['name']:i for i,n in enumerate(N)}; yaw,down,lean=[math.radians(g) for g in (tuple(gaze)+(0,0))[:3]]
            def turn(b,ax,an):
                c,q=math.cos(an),math.sin(an); X=np.eye(4); u,v=[(1,2),(2,0),(0,1)][ax]; X[u,u]=X[v,v]=c; X[u,v]=-q; X[v,u]=q; p=L[nm[b]][:3,3].copy(); X[:3,3]=p-X[:3,:3]@p; todo=[nm[b]]
                while todo: k=todo.pop(); L[k]=X@L[k]; todo+=N[k]['kids']
            turn('spine_03',1,yaw*.14)
            for b,k in (('neck_01',.4),('head',.46)): turn(b,1,yaw*k); turn(b,0,down*(k+.07)); turn(b,2,lean*(k+.07))
        return L
    def parts(s,clip=None,t=0.,shapes={},gaze=None):
        W=s.pose(clip,t,gaze); out=[]; Z=np.array([[1.,0,0],[0,0,-1.],[0,1.,0]])
        for p in s.j['prims']:
            P,N,U=s.a(p['P']).copy(),s.a(p['N']).copy(),s.a(p['U'])
            for i,k in enumerate(p['names'] or []):
                if shapes.get(k) and i<len(p['D']): P+=s.a(p['D'][i])*shapes[k]; N+=0 if p['DN'][i] is None else s.a(p['DN'][i])*shapes[k]
            M=np.stack([W[j] for j in p['joints']])@np.swapaxes(s.a(p['ibm']).reshape(-1,4,4),1,2); J=s.a(p['J']).astype(int); w=s.a(p['W']); tm=(M[J]*w[...,None,None]).sum(1); V=np.einsum('ikl,il->ik',tm[:,:3,:3],P)+tm[:,:3,3]; n=np.einsum('ikl,il->ik',tm[:,:3,:3],N); T=s.a(p['idx']).reshape(-1,3).astype('i8'); o,k=np.array(p['uvt'][0]),np.array(p['uvt'][1]); uv=U*k+o; uv=np.stack([uv[:,0],1-uv[:,1]],1); im=lambda i:None if i is None else s.dir+'/'+s.j['images'][i]
            d=dict(V=V@Z.T,T=T,TU=uv[T],NC=nrm(n@Z.T)[T],mat=dict(material=p['mat'],tex=im(p['tex']),ntex=im(p['ntex']),nscale=p['nscale'],rough=p['rough'],alpha=p['alpha'],cut=p['cut'],double=p['double'])); d.update({'C':s.a(p['C'])[:,:3]} if p['C'] else {}); out.append(d)
        return out
