# cloth_ao.py : soft shade that clothes, arms, hair and head throw on the clothes, as the mean of several moments of the clips, so that no hard dark patch shows when an arm goes up -> wip/cloth_ao.npy, and tex/cloth.png from the painted wip/cloth_base.npy. "cloth_ao.py shade" only puts the two together
from garm import *
MOMENTS=(('listen',0,2.),('idle',.30,1.),('idle',.72,1.),('talk',.35,1.),('point',.45,1.),('greet',.45,1.),('offer',.5,1.))
def bake(r=512):
    from hide import C; import atlas as at_,time; t0=time.time(); Z=dict(np.load(A+'/wip/atlas.npz')); q=np.load(A+'/wip/skin_hi.npz'); ps=[(q['V'],q['T'][~np.isin(q['chart'],(2,3))],q['W'])]
    v,t,w=ps[0]; k=(Z['GA']==0)&(Z['K']==0); m=v[t].mean(1); nn=nrm(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]])); f=ao(m,nn,BVH(Z['V'].astype('f8'),Z['T'][k]),24,.06,.001,1.)>.35; f&=(np.abs(m[:,0])>.25)|(m[:,2]>1.565); ps[0]=(v,t[f],w); print('  skin under the smock and in the neckline left out:',int((~f).sum()),'of',len(f))   # it is not in the game, and in some poses it would lie above the cloth
    for n in ('hair','face'): d=load_part(n); ps.append((d['V'],d['T'],d['W']))
    pr=[at_.CL.index(g) for g in ('palette','brush')]; keep=~np.isin(Z['GA'],pr); ps.append((Z['V'],Z['T'],Z['W'])); T=Z['T']; res=np.zeros((r,r)); wt=np.zeros((r,r)); px=[]
    for g in range(int(Z['ME'].max())+1):                               # which point of which triangle lies under each texel
        k=np.flatnonzero((Z['ME']==g)&(Z['K']!=2)&keep); im,cv,ti=raster(Z['TU'][k],np.tile(np.eye(3)[None],(len(k),1,1)),r); px.append((cv,k[ti[cv]],im[cv]))
    for i,(c,u,w) in enumerate(MOMENTS):
        M=C[c]; M=M[int(round(u*(len(M)-1)))]; O=[]
        for a,t,W in ps: tm=np.einsum('ij,jkl->ikl',W.astype('f8'),M); O.append((np.einsum('ikl,il->ik',tm[:,:3,:3],a)+tm[:,:3,3],t))
        Np=nrm(np.einsum('nckl,ncl->nck',tm[T][:,:,:3,:3],Z['N'].astype('f8'))); Pp=O[-1][0]; O[-1]=(Pp,T[keep]); o=np.r_[0,np.cumsum([len(a) for a,_ in O])]; b=BVH(np.concatenate([a for a,_ in O]),np.concatenate([t+o[j] for j,(_,t) in enumerate(O)]))
        for cv,ti,bar in px: P=(Pp[T[ti]]*bar[...,None]).sum(1); N=nrm((Np[ti]*bar[...,None]).sum(1)); a=ao(P,N,b,18+i,.16,.004,.9)*.6+ao(P,N,b,12+i,.035,.003,1.)*.4; res[cv]+=a*w; wt[cv]+=w
        print(f'  {c} {u}: {time.time()-t0:.0f} s',flush=True)
    cv=wt>0; a=np.ones((r,r)); a[cv]=res[cv]/wt[cv]; a,_=dilate(a[...,None],cv,10); a=gaussian_filter(a[...,0],1.1); np.save(A+'/wip/cloth_ao.npy',a.astype('f4')); print('  shade: least, mean',a[cv].min().round(2),a[cv].mean().round(2))
def shade(k=.62):
    c=np.load(A+'/wip/cloth_base.npy').astype('f8'); R=len(c); a=np.load(A+'/wip/cloth_ao.npy'); a=np.clip(np.asarray(Image.fromarray(a).resize((R,R),Image.BICUBIC)),0,1); no=np.load(A+'/wip/cloth_props.npy'); a=np.where(no,1,a); c*=(1-(1-a)*k)[...,None]**np.array([1.,1.04,1.07]); Image.fromarray((np.clip(c,0,1)*255+.5).astype('u1')).save(A+'/tex/cloth.png'); print('  tex/cloth.png, darkest shade',(1-(1-a)*k).min().round(2))
if __name__=='__main__':
    if 'shade' not in sys.argv: bake()
    if os.path.exists(A+'/wip/cloth_base.npy'): shade()
