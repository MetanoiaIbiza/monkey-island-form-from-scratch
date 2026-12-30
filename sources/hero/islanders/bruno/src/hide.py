# hide.py : which triangles are ever seen? id pictures of the whole figure in moments of all clips, head also turned by 50 degrees to both sides, from 40 directions -> wip/skin_drop.npy, wip/keep_<name>.npy
from tbase import *; from kit import _rast
import time; t0=time.time(); B=load(); hd=B.bi['head']; CL=['smock','sash','kerchief','legs','shoes','beret']; H=np.load(A+'/wip/skin_hi.npz'); P=[('skin',H['V'],H['T'],H['W'].astype('f8'))]
for n in CL: d=np.load(A+f'/wip/lo_{n}.npz'); P.append((n,d['V'],d['T'],d['W'].astype('f8')))
q=load_part('eyes'); P.append(('eyes',q['V'],q['T'],q['W'].astype('f8')))
LAY=dict(skin=.013,smock=.006,legs=.007,sash=.0,shoes=.002); z_=np.concatenate([np.full(len(p[1]),LAY.get(p[0],0.)) for p in P]); z_[:len(H['V'])][np.isin(np.arange(len(H['V'])),np.unique(H['T'][H['chart']==3]))]=0           # layers below others are pushed back a little: they count as covered where only the coarse folds cut through
V=np.concatenate([p[1] for p in P]); W=np.concatenate([p[3] for p in P]); o=np.r_[0,np.cumsum([len(p[1]) for p in P])]; T=np.concatenate([p[2]+o[i] for i,p in enumerate(P)]); ot=np.r_[0,np.cumsum([len(p[2]) for p in P])]; seen=np.zeros(len(T),int)
_z=np.load(A+'/wip/clips.npz'); C={str(c):_z['M'][_z['clip']==c] for c in _z['order']}; ax=nrm(B.tail['head']-B.head['head'])
def turn(M,deg):
    """the game turns the head: M with the head bone turned by deg about its long axis"""
    if not deg: return M
    M=M.copy(); m=M[hd]; c=(m@np.r_[B.head['head'],1])[:3]; a=m[:3,:3]@ax; r=math.radians(deg); K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]); R=np.eye(3)+math.sin(r)*K+(1-math.cos(r))*K@K; L=np.eye(4); L[:3,:3]=R; L[:3,3]=c-R@c; M[hd]=L@m; return M
if __name__=='__main__':
    F=[('idle',u,0) for u in (0,.15,.28,.42,.50,.62,.70,.79,.88)]+[('listen',0,0)]+[('talk',u,0) for u in (.12,.26,.5,.77)]+[(c,u,0) for c,u in (('greet',.3),('greet',.58),('point',.45),('shrug',.45),('think',.5),('laugh',.5),('offer',.5),('take',.42),('take',.7),('no',.4))]+[(c,u,g) for c,u in (('listen',.0),('idle',.28),('talk',.5)) for g in (50,-50)]; W_,H_=520,780; al=np.ones((1,1),'f4'); uv=np.zeros((len(T),3,2),'f4')
    dirs=[(a,e) for e,n in ((3,14),(-10,6),(35,8),(68,3)) for a in np.arange(n)*360/n+e]
    for c,u,g in F:
        M=C[c]; M=turn(M[int(round(u*(len(M)-1)))],g); tm=np.einsum('ij,jkl->ikl',W,M); X=np.einsum('ikl,il->ik',tm[:,:3,:3],V)+tm[:,:3,3]
        for a,e in dirs:
            r,q=math.radians(a),math.radians(e); tg=np.array([0,-.03,.93]); eye=tg+4*np.array([math.sin(r)*math.cos(q),-math.cos(r)*math.cos(q),math.sin(q)]); e_,R_=look(eye,tg); Y=(X-e_)@R_.T; f=H_/2/math.tan(math.radians(28)/2); xy=np.stack([W_/2+Y[:,0]/Y[:,2]*f,H_/2-Y[:,1]/Y[:,2]*f],-1); zb=np.full((H_,W_),1e9); tid=np.full((H_,W_),-1,'i8'); _rast(xy[T],(Y[:,2]+z_)[T],W_,H_,zb,tid,np.zeros((H_,W_,3)),uv,al,.5,0,False); k,n=np.unique(tid[tid>=0],return_counts=True); seen[k[n>=2]]+=1
    print('views',len(F)*len(dirs),round(time.time()-t0,1),'s')
    # second test on the resting figure: a layer that lies well inside the next one is dropped even where a gap between folds would show a speck of it
    from scipy.spatial import cKDTree; L={p[0]:p for p in P}; D={n:np.load(A+f'/wip/lo_{n}.npz') for n in CL}
    def covered(n,by,far,margin):
        v,t=L[n][1],L[n][2]; N=vnorm(v,t); cv,ct,o=[],[],0
        for m in by: k=(D[m]['TK']!=2)&(D[m]['TK']!=3); cv.append(L[m][1]); ct.append(L[m][2][k]+o); o+=len(L[m][1])
        b=BVH(np.concatenate(cv),np.concatenate(ct)); hv=b.ray(v-N*.004,N,far)[1]>=0; c=v[t].mean(1); fc=nrm(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])); fc*=np.sign((fc*N[t].mean(1)).sum(1,keepdims=True)); h=hv[t].all(1)&(b.ray(c-fc*.004,fc,far)[1]>=0); mg=np.broadcast_to(margin,h.shape)
        if h.any() and (~h).any(): d,_=cKDTree(c[~h]).query(c[h]); g=np.flatnonzero(h); h[g[d<mg[g]]]=False
        return h
    arm=np.isin(H['chart'],(2,3)); cov=dict(skin=covered('skin',('smock','kerchief'),.05,np.where(arm,.028,.012)),smock=covered('smock',('sash',),.030,.010),legs=covered('legs',('smock',),.16,.045))
    for i,p in enumerate(P):
        s=seen[ot[i]:ot[i+1]]>0; t=p[2]; key=np.unique(np.round(p[1],5),axis=0,return_inverse=True)[1].ravel()[t]
        for _ in range(2): m=np.zeros(key.max()+1,bool); m[key[s].ravel()]=True; s=m[key].any(1) if p[0]=='skin' else (m[key].sum(1)>=2)|s
        k0=int(s.sum())
        if p[0] in cov: s&=~cov[p[0]]
        if p[0]=='skin': s|=np.isin(H['chart'],(0,3,7)); np.save(A+'/wip/skin_drop.npy',~s)
        if p[0]=='smock': s|=D['smock']['TK']==3                    # the strip behind the buttons is needed as a whole
        if p[0] in CL: np.save(A+f'/wip/keep_{p[0]}.npy',s)
        print(f'  {p[0]}: {len(t)} -> seen {k0} -> kept {int(s.sum())}')
