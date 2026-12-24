# geometry of the pair without Blender: loads the film meshes, poses them (linear blend skinning in numpy), plays the simulated cloth. used by pair.py and by the scripts in dev/
import numpy as np, os
import pair_act as ACT; from pair_kit import Skel
HERE=os.path.dirname(os.path.abspath(__file__))
NAMES=('skin','hero_beard','hero_boots','hero_brows','hero_eyes','hero_shirt','hero_straps','hero_tee','hero_trousers','dog_coat','dog_collar','dog_ring','dog_eye','dog_nose')
FILM=dict(shirt=('hero_shirt','/data/shirt.npz'),trousers=('hero_trousers','/data/trousers.npz'))       # simulated cloth replaces the game's clothes as soon as the file exists
def blend(bi,bw,M): return np.einsum('nk,nkij->nij',bw,M[bi])
def skin(co,bi,bw,M): T=blend(bi,bw,M); return np.einsum('nij,nj->ni',T[:,:,:3],co)+T[:,:,3],T
def inv34(M): R=np.linalg.inv(M[:,:,:3]); o=np.empty_like(M); o[:,:,:3]=R; o[:,:,3]=-np.einsum('nij,nj->ni',R,M[:,:,3]); return o
def mul34(A,B): o=np.empty_like(B); o[:,:,:3]=np.einsum('nij,njk->nik',A[:,:,:3],B[:,:,:3]); o[:,:,3]=np.einsum('nij,nj->ni',A[:,:,:3],B[:,:,3])+A[:,:,3]; return o
class Cloth:
    """cloth of the loop: mean shape + time weights x shapes, 30 pictures a second, simulated in the still pose M0; the movement of the body is added by skinning"""
    def __init__(s,f): d=np.load(f); s.mean,s.U,s.V,s.quad,s.uv=d['mean'],d['U'],d['V'],d['quad'],d['uv']; s.bi,s.bw=d['bi'].astype('i8'),d['bw']; s.Mi=inv34(d['M0'].astype('f8')).astype('f4'); s.d=d; s.n=len(s.mean)
    def shape(s,t): F=len(s.U); x=((t-12.)%8.)*30.; i=int(np.floor(x+1e-6)); f=max(0.,x-i); f=0. if f<1e-5 else f; u=s.U[i%F]*(1-f)+s.U[(i+1)%F]*f; return s.mean+(u@s.V).reshape(-1,3)
    def at(s,t,Mh): v,T=skin(s.shape(t),s.bi,s.bw,mul34(Mh,s.Mi)); return v,T
def tidy(p):
    """what lies under the film clothes is made a little slimmer, so that it never shows through the moving cloth"""
    if 'hero_tee' in p:
        q=p['hero_tee']; c=q['co']; T=q['vi'].astype('i8')[tris(q)]; n=np.cross(c[T[:,1]]-c[T[:,0]],c[T[:,2]]-c[T[:,0]]); N=np.zeros_like(c); [np.add.at(N,T[:,k],n) for k in range(3)]; key=np.round(c*2e4).astype('i8'); _,iv=np.unique(key,axis=0,return_inverse=True); iv=iv.ravel(); M=np.zeros((iv.max()+1,3)); np.add.at(M,iv,N); N=M[iv]; N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12
        b=np.clip((c[:,1]+.05)/.06,0,1); b=np.maximum(b,np.clip((np.abs(c[:,0])-.12)/.05,0,1)); q['co']=(c-N*(.002+.010*b)[:,None]).astype('f4')
    if 'hero_boots' in p:
        q=p['hero_boots']; c=q['co'].copy(); u=np.clip((c[:,2]-.060)/.030,0,1)
        for sd in (1,-1): m=(c[:,0]*sd>0); a=c[m&(c[:,2]>.12)].mean(0); r=np.hypot(c[m,0]-a[0],c[m,1]-a[1]); w=u[m]*np.clip((.088-r)/.028,0,1); c[m]=c[m]-(c[m]-a)*(w[:,None]*np.array([.26,.24,0],'f4'))
        q['co']=c
class Geo:
    def __init__(s,names=NAMES,cloth=None):
        B=dict(np.load(HERE+'/data/base.npz')); B={k:v for k,v in B.items() if not k.startswith('d')}; B.update(np.load(HERE+'/data/dog.npz')); s.B=B; s.H,s.D=Skel(B,'h.'),Skel(B,'d.'); s.p={}; s.cl={}
        for k,(old,f) in (cloth or {}).items():
            if os.path.exists(HERE+f): s.cl[k]=c=Cloth(HERE+f); names=[n for n in names if n!=old]; s.p[k]=dict(n=k,dog=False,cloth=c,vi=c.quad.ravel(),ls=np.arange(len(c.quad),dtype='i4')*4,uv=c.uv.reshape(-1,2),co=c.mean)
        for n in names: s.p[n]=dict(n=n,dog=n.startswith('dog'),**{k:B[f'{n}.{k}'] for k in ('co','vi','ls','uv','bi','bw')}); s.p[n]['co']=s.p[n]['co'].astype('f4'); s.p[n]['bw']=s.p[n]['bw'].astype('f4')
        if s.cl: tidy(s.p)
    def pose(s,t,gust,only=None):
        Mh,Md,info=ACT.act(s.H,s.D,t,gust); Mh,Md=Mh.astype('f4'),Md.astype('f4')
        for n,p in s.p.items():
            if only is not None and n not in only: continue
            p['v'],p['T']=p['cloth'].at(t,Mh) if 'cloth' in p else skin(p['co'],p['bi'],p['bw'],Md if p['dog'] else Mh)
        return info
def tris(p):
    ls,vi=p['ls'].astype('i8'),p['vi'].astype('i8'); lt=np.diff(np.append(ls,len(vi))); T=[]
    for k in range(1,lt.max()-1): m=lt>k+1; T.append(np.stack([ls[m],ls[m]+k,ls[m]+k+1],1))
    return np.concatenate(T)
# ---------------------------------------------------------------- strands
def roots(d,part):
    """root points and turning matrices of strands from the skinned mesh"""
    V,w=d['V'],d['w'][...,None]; v,T=part['v'],part['T'][:,:,:3]; r=v[V[:,0]]*w[:,0]+v[V[:,1]]*w[:,1]+v[V[:,2]]*w[:,2]; R=T[V[:,0]]*w[:,0,None]+T[V[:,1]]*w[:,1,None]+T[V[:,2]]*w[:,2,None]; return r,R
def hair_pts(d,part,t,gust):
    """hair of the person in the wind: points (n, j, 3) and roots"""
    k=2*np.pi/8*t; wd=np.array([.55,-.83,.12],'f4'); r,R=roots(d,part); P=r[:,None]+np.einsum('nij,nkj->nki',R,d['O']); g=gust(t,r[:,0],r[:,1],.35).astype('f4'); ph=d['cl']*2.399+d['rnd']*.7; s=np.linspace(0,1,P.shape[1],dtype='f4')[None,:,None]**1.8; a=(d['L']*d['flex'])[:,None]
    dv=wd[None]*(.05+.34*g)[:,None]+np.stack([.10*np.sin(k*9+ph),.05*np.sin(k*14+ph*1.7),.11*np.sin(k*12+ph*2.3)],1)*(.35+.8*g)[:,None]; P+=(dv*a)[:,None].astype('f4')*s; return P,r
def fur_pts(d,part,t,gust):
    """fur of the dog: the wind lays the longer hair over, travels over the body with the gusts, small trembling at the tips"""
    r,R=roots(d,part); O=np.einsum('nij,nkj->nki',R,d['O']); P=r[:,None]+O; L=d['L']; g=gust(t,r[:,0],r[:,1],.0).astype('f4'); ph=d['rnd']*6.283; wd=np.array([.55,-.83,.10],'f4'); k=2*np.pi/8*t; amp=(L*d['flex']*(.10+.55*g))[:,None]
    tr=.20*np.sin(k*11+ph+r[:,0]*40+r[:,2]*31)+.12*np.sin(k*17+ph*2.3+r[:,1]*55); s=np.linspace(0,1,O.shape[1],dtype='f4')[None,:,None]**1.6; N=np.einsum('nij,nj->ni',R,d['N']); dv=(wd[None]+N*tr[:,None]*1.0)*amp; dn=(dv*N).sum(1,keepdims=True); dv-=N*np.minimum(dn+amp*.10,0); P+=dv[:,None]*s; return P,r
def fur_col(f):
    """colours of the fur: black gets its own brown sheen (the film look is very dark), white stays white"""
    c=f['C'].copy(); lu=c@np.array([.3,.6,.1],'f4'); bl=np.clip((.20-lu)/.15,0,1)[:,None]; c=c*(1-bl)+(c*1.25+np.array([.066,.050,.042],'f4'))*bl; c*=(1+.28*(f['rnd']-.5))[:,None]; c*=np.exp(np.clip(f['st'][:,None],-2,2)*(.21*bl+.06*(1-bl))) if 'st' in f else 1.; return np.clip(c,0,.95)
