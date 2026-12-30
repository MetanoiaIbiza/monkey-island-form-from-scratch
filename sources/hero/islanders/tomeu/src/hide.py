# hide.py : which triangles are ever seen? id pictures of the whole figure in some 50 moments of all clips, head also turned by 57 degrees to both sides, from 26 directions -> wip/skin_drop.npy, wip/keep_<name>.npy
from tbase import *; from kit import _rast
t0=time.time() if 'time' in globals() else 0; import time; t0=time.time(); B=load(); hd=B.bi['head']; CL=['shirt','vest','trousers','cap','sash','rope','sandals']; H=np.load(A+'/wip/skin_hi.npz'); P=[('skin',H['V'],H['T'],H['W'].astype('f8'))]
for n in CL: d=np.load(A+f'/wip/lo_{n}.npz'); P.append((n,d['V'],d['T'],d['W'].astype('f8')))
for n in ('eyes','hair'):
    q=load_part(n); t=q['T']; t=t if n=='eyes' else t[(np.load(A+'/wip/part_hair.npz')['kind'][t]==3).all(1)]; P.append((n,q['V'],t,q['W'].astype('f8')))          # loose hair is no cover, only the closed inner volume of the beard
LAY=dict(skin=.013,shirt=.010,trousers=.007,sash=.0045,sandals=.002); z_=np.concatenate([np.full(len(p[1]),LAY.get(p[0],0.)) for p in P]); z_[:len(H['V'])][np.isin(np.arange(len(H['V'])),np.unique(H['T'][H['chart']==3]))]=0           # layers below others are pushed back a little: they count as covered where only the coarse folds cut through
V=np.concatenate([p[1] if p[0] in ('eyes','hair') else squash(p[1]) for p in P]); W=np.concatenate([p[3] for p in P]); o=np.r_[0,np.cumsum([len(p[1]) for p in P])]; T=np.concatenate([p[2]+o[i] for i,p in enumerate(P)]); ot=np.r_[0,np.cumsum([len(p[2]) for p in P])]; seen=np.zeros(len(T),int); C={c:clip_mats(c) for c in ('idle','listen','talk','greet','point','shrug','think','laugh','offer','take','no')}; ax=nrm(B.tail['head']-B.head['head'])
def turn(M,deg):
    if not deg: return M
    M=M.copy(); m=M[hd]; c=(m@np.r_[squash(B.head['head']),1])[:3]; a=m[:3,:3]@ax; r=math.radians(deg); K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]); R=np.eye(3)+math.sin(r)*K+(1-math.cos(r))*K@K; L=np.eye(4); L[:3,:3]=R; L[:3,3]=c-R@c; M[hd]=L@m; return M
def raised():
    """when he lifts the right arm the armhole of the vest gapes: the cloth of the shirt that shows there stays, although the vest covers it on the resting figure"""
    k=np.load(A+'/wip/keep_shirt.npy'); i=CL.index('shirt')+1; a,b=ot[i],ot[i+1]; use=np.zeros(len(T),bool); use[ot[0]:ot[1]]=True; use[a:b]=True; j=CL.index('vest')+1; use[ot[j]:ot[j+1]]=True; ix=np.flatnonzero(use); n=np.zeros(len(T),int); z=z_.copy(); z[o[i]:o[i+1]]=.004; w_=520; al=np.ones((1,1),'f4'); uv=np.zeros((len(ix),3,2),'f4')
    for c,ts in (('greet',(.5,.8,1.1,1.4)),('point',(.6,.9,1.2,1.6)),('think',(.9,1.5)),('talk',(1.,2.5,4.)),('offer',(1.2,)),('take',(1.,)),('no',(.8,))):
        for t in ts:
            M=C[c][min(len(C[c])-1,int(t*30))]; tm=np.einsum('ij,jkl->ikl',W,M); X=np.einsum('ikl,il->ik',tm[:,:3,:3],V)+tm[:,:3,3]; tg=M[B.bi['upperarm_r']]@np.r_[squash(B.head['upperarm_r'])-[0,0,.07],1]; tg=tg[:3]
            for az in (-110,-80,-50,-20,10):
                for el in (-15,10,35):
                    r,q=math.radians(az),math.radians(el); eye=tg+1.2*np.array([math.sin(r)*math.cos(q),-math.cos(r)*math.cos(q),math.sin(q)]); e_,R_=look(eye,tg); Y=(X-e_)@R_.T; f=w_/2/math.tan(math.radians(13)); xy=np.stack([w_/2+Y[:,0]/Y[:,2]*f,w_/2-Y[:,1]/Y[:,2]*f],-1); zb=np.full((w_,w_),1e9); tid=np.full((w_,w_),-1,'i8'); _rast(xy[T[ix]],(Y[:,2]+z)[T[ix]],w_,w_,zb,tid,np.zeros((w_,w_,3)),uv,al,.5,0,False); u,m=np.unique(tid[tid>=0],return_counts=True); n[ix[u[m>=3]]]+=1
    t=P[i][2]; cen=P[i][1][t].mean(1); s=(n[a:b]>=2)&(cen[:,0]<-.09)&(cen[:,2]>1.06); key=np.unique(np.round(P[i][1],5),axis=0,return_inverse=True)[1].ravel()[t]; add=s&~k; print('  shirt: seen with the arm up but dropped',int(add.sum()))
    for _ in range(3): m=np.zeros(key.max()+1,bool); m[key[add].ravel()]=True; add=add|((m[key].sum(1)>=2)&(cen[:,0]<-.09))
    k=k|add
    for _ in range(2): m=np.zeros(key.max()+1,bool); m[key[k].ravel()]=True; k=k|(m[key].all(1)&(cen[:,0]<-.09))
    np.save(A+'/wip/keep_shirt.npy',k); print('  shirt: kept',int(k.sum()))
if __name__=='__main__' and 'raised' in sys.argv: raised()
elif __name__=='__main__':
    N_=dict(idle=9,listen=2,talk=8,greet=4,point=4,shrug=3,think=4,laugh=3,offer=4,take=4,no=2); F=[(c,(k+.5)/n,0) for c,n in N_.items() for k in range(n)]+[(c,u,g) for c,u in (('idle',.0),('talk',.62)) for g in (57,-57)]; W_,H_=560,820; al=np.ones((1,1),'f4'); uv=np.zeros((len(T),3,2),'f4')
    dirs=[(a,e) for e,n in ((4,12),(-14,6),(38,6),(70,2)) for a in np.arange(n)*360/n+e]
    for nf,(c,u,g) in enumerate(F):
        M=C[c]; M=turn(M[int(round(u*(len(M)-1)))],g); tm=np.einsum('ij,jkl->ikl',W,M); X=np.einsum('ikl,il->ik',tm[:,:3,:3],V)+tm[:,:3,3]
        for a,e in dirs:
            a=a+13.*(nf%2); r,q=math.radians(a),math.radians(e); tg=np.array([0,-.03,.86]); eye=tg+4*np.array([math.sin(r)*math.cos(q),-math.cos(r)*math.cos(q),math.sin(q)]); e_,R_=look(eye,tg); Y=(X-e_)@R_.T; f=H_/2/math.tan(math.radians(26)/2); xy=np.stack([W_/2+Y[:,0]/Y[:,2]*f,H_/2-Y[:,1]/Y[:,2]*f],-1); zb=np.full((H_,W_),1e9); tid=np.full((H_,W_),-1,'i8'); _rast(xy[T],(Y[:,2]+z_)[T],W_,H_,zb,tid,np.zeros((H_,W_,3)),uv,al,.5,0,False); k,n=np.unique(tid[tid>=0],return_counts=True); seen[k[n>=2]]+=1
    print('views',len(F)*len(dirs),round(time.time()-t0,1),'s')
    # second test on the resting figure: a layer that lies well inside the next one is dropped even where a gap between folds would show a speck of it
    from scipy.spatial import cKDTree; L={p[0]:p for p in P}; D={n:np.load(A+f'/wip/lo_{n}.npz') for n in CL}
    def covered(n,by,far,margin):
        v,t=L[n][1],L[n][2]; N=vnorm(v,t); cv,ct,o=[],[],0
        for m in by: k=D[m]['TK']!=2; cv.append(L[m][1]); ct.append(L[m][2][k]+o); o+=len(L[m][1])
        b=BVH(np.concatenate(cv),np.concatenate(ct)); hv=b.ray(v-N*.004,N,far)[1]>=0; c=v[t].mean(1); fc=nrm(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])); fc*=np.sign((fc*N[t].mean(1)).sum(1,keepdims=True)); h=hv[t].all(1)&(b.ray(c-fc*.004,fc,far)[1]>=0); mg=np.broadcast_to(margin,h.shape)
        if h.any() and (~h).any(): d,_=cKDTree(c[~h]).query(c[h]); g=np.flatnonzero(h); h[g[d<mg[g]]]=False
        return h
    sk=L['skin']; arm=np.isin(H['chart'],(2,3)); cen=lambda n:L[n][1][L[n][2]].mean(1); J=np.array([.1977,-.012,1.334]); near=lambda n:np.linalg.norm(np.abs(cen(n))*[1,0,0]+cen(n)*[0,1,1]-J,axis=1)<.17
    cov=dict(skin=covered('skin',('shirt','vest','trousers','sash','sandals'),.045,np.where(arm,.045,.014)),shirt=covered('shirt',('vest','sash'),.045,np.where(near('shirt'),.030,.022)),trousers=covered('trousers',('sash','vest'),.04,.018),sash=covered('sash',('vest',),.03,.018))
    for i,p in enumerate(P):
        s=seen[ot[i]:ot[i+1]]>0; t=p[2]; key=np.unique(np.round(p[1],5),axis=0,return_inverse=True)[1].ravel()[t]; ring=3 if p[0] in ('shirt','vest','sash') else 2
        for _ in range(ring): m=np.zeros(key.max()+1,bool); m[key[s].ravel()]=True; s=m[key].any(1) if p[0]=='skin' else (m[key].sum(1)>=2)|s
        k0=int(s.sum())
        if p[0] in cov: s&=~cov[p[0]]
        for _ in range(2): m=np.zeros(key.max()+1,bool); m[key[s].ravel()]=True; s=s|m[key].all(1)          # close half squares: otherwise the border of the cloth looks like a saw
        if p[0]=='skin': np.save(A+'/wip/skin_drop.npy',~s)
        elif p[0] in CL: np.save(A+f'/wip/keep_{p[0]}.npy',s)
        print(f'  {p[0]}: {len(t)} -> seen {k0} -> kept {int(s.sum())}')
    raised()
