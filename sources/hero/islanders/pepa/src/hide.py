# hide.py : which triangles are ever seen? id pictures of the whole figure in some 30 moments of all clips, head also turned by 57 degrees to both sides, from 24 directions -> wip/skin_drop.npy, wip/keep_<name>.npy
from tbase import *; from kit import _rast; import time
t0=time.time(); B=load(); hd=B.bi['head']; CL=['blouse','bodice','skirt','apron','extras']; H=np.load(A+'/wip/skin_hi.npz'); P=[('skin',H['V'],H['T'],H['W'].astype('f8'))]
for n in CL: d=np.load(A+f'/wip/lo_{n}.npz'); P.append((n,d['V'],d['T'],d['W'].astype('f8')))
q=load_part('eyes'); P.append(('eyes',q['V'],q['T'],q['W'].astype('f8')))
q=load_part('hair'); NT,NA=10,72; t=q['T']; k=(t<NT*NA).all(1)&((t%NT)>=2).all(1); P.append(('hair',q['V'],t[k],q['W'].astype('f8')))          # only the closed cap is a cover, without its front where the skin shows between the single roots
LAY=dict(skin=.010,blouse=.0065,bodice=.0045,skirt=.0030); z_=np.concatenate([np.full(len(p[1]),LAY.get(p[0],0.)) for p in P]); z_[:len(H['V'])][np.isin(np.arange(len(H['V'])),np.unique(H['T'][H['chart']<2]))]=.015; z_[:len(H['V'])][np.isin(np.arange(len(H['V'])),np.unique(H['T'][H['chart']==3]))]=0           # layers below others are pushed back a little: they count as covered where only the coarse folds cut through
V=np.concatenate([p[1] for p in P]); W=np.concatenate([p[3] for p in P]); o=np.r_[0,np.cumsum([len(p[1]) for p in P])]; T=np.concatenate([p[2]+o[i] for i,p in enumerate(P)]); ot=np.r_[0,np.cumsum([len(p[2]) for p in P])]; seen=np.zeros(len(T),int); ax=nrm(B.tail['head']-B.head['head'])
N_=dict(idle=5,listen=2,talk=5,greet=2,point=2,shrug=2,think=2,laugh=2,offer=2,take=2,no=1); C={c:clip_mats(c) for c in N_}
def turn(M,deg):
    if not deg: return M
    M=M.copy(); m=M[hd]; c=(m@np.r_[B.head['head'],1])[:3]; a=m[:3,:3]@ax; r=math.radians(deg); K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]); R=np.eye(3)+math.sin(r)*K+(1-math.cos(r))*K@K; L=np.eye(4); L[:3,:3]=R; L[:3,3]=c-R@c; M[hd]=L@m; return M
if __name__=='__main__':
    F=[(c,(k+.5)/n,0) for c,n in N_.items() for k in range(n)]+[(c,u,g) for c,u in (('listen',.0),('talk',.62)) for g in (57,-57)]; W_,H_=520,780; al=np.ones((1,1),'f4'); uv=np.zeros((len(T),3,2),'f4')
    dirs=[(a,e,.86,4.) for e,n in ((4,8),(-14,1),(38,4),(70,1)) for a in np.arange(n)*360/n+e]+[(a,e,1.20,2.1) for e,n in ((6,7),(34,3)) for a in np.arange(n)*360/n+e*2]         # the whole figure and, closer, its upper half: the cloth there has very small triangles
    for nf,(c,u,g) in enumerate(F):
        M=C[c]; M=turn(M[int(round(u*(len(M)-1)))],g); tm=np.einsum('ij,jkl->ikl',W,M); X=np.einsum('ikl,il->ik',tm[:,:3,:3],V)+tm[:,:3,3]
        for a,e,hz,far_ in dirs:
            a=a+13.*(nf%2); r,q=math.radians(a),math.radians(e); tg=np.array([0,-.03,hz]); eye=tg+far_*np.array([math.sin(r)*math.cos(q),-math.cos(r)*math.cos(q),math.sin(q)]); e_,R_=look(eye,tg); Y=(X-e_)@R_.T; f=H_/2/math.tan(math.radians(26)/2); xy=np.stack([W_/2+Y[:,0]/Y[:,2]*f,H_/2-Y[:,1]/Y[:,2]*f],-1); zb=np.full((H_,W_),1e9); tid=np.full((H_,W_),-1,'i8'); _rast(xy[T],(Y[:,2]+z_)[T],W_,H_,zb,tid,np.zeros((H_,W_,3)),uv,al,.5,0,False); k,n=np.unique(tid[tid>=0],return_counts=True); seen[k[n>=1]]+=1
    np.save(A+'/wip/seen.npy',seen); print('views',len(F)*len(dirs),round(time.time()-t0,1),'s',flush=True)
    # second test on the resting figure: a layer that lies well inside the next one is dropped even where a gap between folds would show a speck of it
    from scipy.spatial import cKDTree; L={p[0]:p for p in P}; D={n:np.load(A+f'/wip/lo_{n}.npz') for n in CL}
    def covered(n,by,far,margin,poke=True):
        v,t=L[n][1],L[n][2]; N=vnorm(v,t); cv,ct,o=[],[],0
        for m in by: k=D[m]['TK']!=2; cv.append(L[m][1]); ct.append(L[m][2][k]+o); o+=len(L[m][1])
        b=BVH(np.concatenate(cv),np.concatenate(ct)); hv=b.ray(v-N*.004,N,far)[1]>=0; c=v[t].mean(1); fc=nrm(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])); fc*=np.sign((fc*N[t].mean(1)).sum(1,keepdims=True)); h=hv[t].all(1)&(b.ray(c-fc*.004,fc,far)[1]>=0); h|=poke*(b.ray(c+fc*.0005,-fc,.011)[1]>=0)&(np.abs((fc*N[t].mean(1)).sum(1))>.2);         # also what pokes through the next layer by less than a centimetre
        mg=np.broadcast_to(margin,h.shape)
        if h.any() and (~h).any(): d,_=cKDTree(c[~h]).query(c[h]); g=np.flatnonzero(h); h[g[d<mg[g]]]=False
        return h
    arm=np.isin(H['chart'],(2,3)); cen=lambda n:L[n][1][L[n][2]].mean(1); J=np.array([.1620,-.037,1.270]); near=lambda n:np.linalg.norm(np.abs(cen(n))*[1,0,0]+cen(n)*[0,1,1]-J,axis=1)<.15
    cov=dict(skin=covered('skin',('blouse','bodice','skirt','apron'),.045,np.where(arm,.040,.014),False),blouse=covered('blouse',('bodice',),.04,.018)&~near('blouse'),bodice=covered('bodice',('apron',),.03,.014),skirt=covered('skirt',('apron',),.04,.014))
    for i,p in enumerate(P):
        s=seen[ot[i]:ot[i+1]]>0; t=p[2]; key=np.unique(np.round(p[1],5),axis=0,return_inverse=True)[1].ravel()[t]; ring=3 if p[0] in ('blouse','bodice') else 2
        for _ in range(ring): m=np.zeros(key.max()+1,bool); m[key[s].ravel()]=True; s=m[key].any(1) if p[0]=='skin' else (m[key].sum(1)>=2)|s
        k0=int(s.sum())
        if p[0] in cov: s&=~cov[p[0]]
        if p[0]=='skin': np.save(A+'/wip/skin_drop.npy',~s)
        elif p[0] in CL: np.save(A+f'/wip/keep_{p[0]}.npy',s)
        print(f'  {p[0]}: {len(t)} -> seen {k0} -> kept {int(s.sum())}')
