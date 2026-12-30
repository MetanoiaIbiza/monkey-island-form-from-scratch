# settle.py [lo] : last step for the thinned cloth: nothing may come through its cover, in no moment of the clips. the coarse surfaces are compared at many points in several poses, and points of the inner cloth
# (and of the skin under the blouse) are pressed below the cover until all is clear. works on wip/part_clothes*.npz and wip/part_skin*.npz in place; run after atlas.py and skin_part.py
from tbase import *; import acts
BD=load(); bv_=BVH(BD.co,BD.tri); bn_=vnorm(BD.co,BD.tri)
def outward(V,T,NC):          # the turned-in faces of hems do not count as a cover
    L,F,D,_=bv_.near(V[T].mean(1),.4); b=bn_[BD.tri[np.maximum(F,0)]].mean(1); f=nrm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])); f=f*np.sign((f*NC.mean(1)).sum(1,keepdims=True)); return ((nrm(NC.mean(1))*b).sum(1)>.35)&((f*b).sum(1)>.60)
LO='lo' in sys.argv; sfx='_lo' if LO else ''; sk=acts.Skel.stored(A+'/wip/rig.npz')
M_=[np.tile(np.eye(4),(53,1,1))]+[acts.mats(sk,acts.CLIPS[c][1](sk,t)) for c,ts in (('listen',(0,2.5)),('idle',(1.,4.,6.5)),('talk',(.9,2.4,3.9,5.2)),('greet',(1.0,)),('point',(1.0,)),('shrug',(.9,)),('think',(1.2,)),('laugh',(1.2,)),('offer',(1.0,)),('take',(1.1,)),('no',(.8,))) for t in ts]
def grid(V,T,step=.005,kmax=10):
    """points on every triangle, about step apart -> face, barycentrics"""
    q=V[T]; k=np.clip(np.ceil(np.linalg.norm(q-np.roll(q,1,1),axis=2).max(1)/step).astype(int),2,kmax); F,B=[],[]
    for m in np.unique(k): i,j=np.meshgrid(np.arange(m+1),np.arange(m+1),indexing='ij'); s=(i+j<=m); b=np.stack([i[s],j[s],m-i[s]-j[s]],1)/m; b=b*.98+.02/3; f=np.flatnonzero(k==m); F.append(np.repeat(f,len(b))); B.append(np.tile(b,(len(f),1)))
    return np.concatenate(F),np.concatenate(B)
def vn(V,W,M): t=np.einsum('ij,jkl->ikl',W,M); return np.einsum('ikl,il->ik',t[:,:3,:3],V)+t[:,:3,3],t[:,:3,:3]
def press(name,Vi,Ti,Wi,Vc,Tc,Wc,NCc,margin,H=.007,it=12,free=None,most=.008):
    """presses the inner surface (Vi,Ti,Wi) below the cover; returns the new points"""
    Vi=Vi.copy(); V0=Vi.copy(); u,inv=np.unique(np.round(Vi,6),axis=0,return_inverse=True); inv=inv.ravel(); L_,F_,_,_=bv_.near(Vi,.4); dr=nrm(bn_[BD.tri[np.maximum(F_,0)]].mean(1)); Fc,Bc=grid(Vc,Tc); Fi,Bi=grid(Vi,Ti); log=[]
    for r in range(it):
        best=np.zeros((len(u),3)); bl=np.zeros(len(u)); cnt=0
        def add(tri,bar,dn,n,R):
            """dn: how deep each point has to go along -n"""
            nonlocal cnt
            if not len(tri): return
            cnt+=int((dn>margin).sum()); w=bar/(bar**2).sum(1,keepdims=True); v=Ti[tri]
            for c in range(3): b_=nrm(np.einsum('nij,nj->ni',R[v[:,c]],dr[v[:,c]])); m=np.minimum(dn*w[:,c]/np.maximum((b_*n).sum(1),.5),.006)*.75; d=-dr[v[:,c]]*m[:,None]; k=inv[v[:,c]]; o=np.argsort(m); k,m,d=k[o],m[o],d[o]; up=m>bl[k]; bl[k[up]]=m[up]; best[k[up]]=d[up]
        for M in M_:
            A_,Ra=vn(Vi,Wi,M); C_,Rc=vn(Vc,Wc,M); ba,bc=BVH(A_,Ti),BVH(C_,Tc); nc=np.einsum('nckl,ncl->nck',Rc[Tc],NCc); nf=nrm(np.cross(C_[Tc[:,1]]-C_[Tc[:,0]],C_[Tc[:,2]]-C_[Tc[:,0]])); nf=nf*np.sign((nf*nc.mean(1)).sum(1,keepdims=True)+1e-12)
            p=(C_[Tc[Fc]]*Bc[:,:,None]).sum(1); n=nf[Fc]; h,f=ba.ray(p+n*H,-n,H+margin); k=np.flatnonzero(f>=0)      # from above the cover downwards: does the inner cloth come first?
            if len(k): q=p[k]+n[k]*(H-h[k])[:,None]; _,f2,_,b2=ba.near(q); add(f2,b2,H-h[k]+margin,n[k],Ra)
            q=(A_[Ti[Fi]]*Bi[:,:,None]).sum(1); L,f,D,b=bc.near(q,H); k=np.flatnonzero(f>=0); e=L[k]-q[k]; n=nf[f[k]]; s=(e*n).sum(1); lat=np.linalg.norm(e-s[:,None]*n,axis=1); g=(lat<.0012)&(s<margin)&(s>-H); k=k[g]; add(Fi[k],Bi[k],margin-s[g],n[g],Ra)      # and every point of the inner cloth against the closest place of the cover
        if free is not None: best[np.unique(inv[free])]=0
        Vi+=best[inv]; mv=Vi-V0; l=np.linalg.norm(mv,axis=1,keepdims=True); Vi=V0+mv*np.minimum(1,most/np.maximum(l,1e-9)); log.append(cnt)
    mv=np.linalg.norm(Vi-V0,axis=1); print(f'  {name}: {int((mv>2e-4).sum())} of {len(Vi)} points moved, up to {mv.max()*1000:.1f} mm; points that come through, per round',log); return Vi
if __name__=='__main__':
    f=A+f'/wip/part_clothes{sfx}.npz'; q=dict(np.load(f)); G=np.load(A+f'/wip/at_clothes{sfx}.npz')['G']; nm=[str(n).split('/') for n in np.load(A+'/wip/atlas.npz')['names']]; gar=np.array([nm[g][0] for g in G]); pc=np.array([nm[g][1] for g in G]); V,T,W=q['V'],q['T'],w8(q['W']); NC=q['NC'].astype('f8')
    ow=outward(V,T,NC); V_=np.load(A+f'/wip/at_clothes{sfx}.npz')['V']
    ti=T[(gar=='blouse')&np.isin(pc,('front','back'))]; c=(gar=='blouse')&(pc=='sleeve')&ow; vi,t2=np.unique(ti,return_inverse=True); vc,tc=np.unique(T[c],return_inverse=True); tc=tc.reshape(-1,3); L_,F_,_,_=BVH(V[vc],tc).near(V[vi],.035); n_=vnorm(V[vc],tc)[tc[np.maximum(F_,0)]].mean(1); n_*=np.sign((n_*NC[c].mean(1)[np.maximum(F_,0)]).sum(1,keepdims=True)); e_=L_-V[vi]; h_=(e_*nrm(n_)).sum(1); below=(F_>=0)&(h_>-.0025)&(np.linalg.norm(e_-h_[:,None]*nrm(n_),axis=1)<.002)&(V[vi][:,2]<1.245)
    V[vi]=press('blouse body under sleeve',V[vi],t2.reshape(-1,3),W[vi],V[vc],tc,W[vc],NC[c],.0012,H=.010,it=10,most=.009,free=np.flatnonzero(~below))          # what lies under the sleeve at the armpit must not come out through it when an arm goes up
    if 'only1' in sys.argv: np.savez_compressed(f,**{**q,'V':V}); sys.exit()
    for a,b,ps,mg in (('apron/panel','apron',('band',),.0014),('skirt','apron',None,.0030),('bodice','apron',('bib','band'),.0016),('blouse','bodice',None,.0021)):
        ti=T[(gar==a.split('/')[0])&((pc==a.split('/')[1]) if '/' in a else True)]; c=(gar==b)&(np.isin(pc,ps) if ps else True)&ow; vi,t2=np.unique(ti,return_inverse=True); vc,tc=np.unique(T[c],return_inverse=True); V[vi]=press(a+' under '+b,V[vi],t2.reshape(-1,3),W[vi],V[vc],tc.reshape(-1,3),W[vc],NC[c],mg)
    np.savez_compressed(f,**{**q,'V':V}); s=dict(np.load(A+f'/wip/part_skin{sfx}.npz')); c=(gar=='blouse')&ow&(np.linalg.norm(V-V_,axis=1)[T].max(1)>2e-4); vc,tc=np.unique(T[c],return_inverse=True); hd=(s['V'][:,2]>1.40)|(s['W'][:,[j for j,n in enumerate(BD.bones) if n.split('_')[0] in('hand','index','middle','ring','pinky','thumb','lowerarm')]].sum(1)>.25)          # head, forearms and hands stay as they are: a hand that rests on the blouse is no skin that comes through
    s['V']=press('skin under blouse',s['V'],s['T'],w8(s['W']),V[vc],tc.reshape(-1,3),W[vc],NC[c],.0010,free=np.flatnonzero(hd)); np.savez(A+f'/wip/part_skin{sfx}.npz',**s)
    import prune; prune.run(sfx)
