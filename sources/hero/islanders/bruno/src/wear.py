# wear.py [name ...] : draped smock and trouser legs (simulation pose) -> game cloth with folded edges and weights in the rest pose -> wip/lo_smock.npz, wip/lo_legs.npz
from garments import *
from scipy.ndimage import gaussian_filter
def skirt(L,W):
    """below the waist the smock hangs from the hips and is moved softly by both thighs, never torn between them"""
    V=L.V; z=V[:,2]; arm=sum(W[:,bi[b+x]] for b in ('upperarm_','lowerarm_') for x in 'lr'); k=(1-sstep(.93,1.09,z))*(1-sstep(.15,.5,arm)); s=k*np.interp(z,[.45,.60,.80,.95,1.05],[.80,.76,.60,.27,0.]); l=sstep(-.13,.13,V[:,0]); out=W*(1-k)[:,None]; out[:,bi['pelvis']]+=k-s; out[:,bi['thigh_l']]+=s*l; out[:,bi['thigh_r']]+=s*(1-l); return out/out.sum(1,keepdims=True)
def cuffs(L,h,s,K=24,band=4):
    """the wide sleeve is gathered into a narrow cuff round the wrist: the last K rows are drawn onto a ring round the forearm"""
    from posekit import Skel; r=np.load(A+'/wip/rig.npz'); nm=[str(n) for n in r['names']]; J=lambda b:lbs(r['head'][nm.index(b)][None],np.eye(len(nm))[nm.index(b)][None],M)[0]; E,H=J('lowerarm_'+s),J('hand_'+s); u=nrm(H-E); LN=np.linalg.norm(H-E); e1=nrm(np.cross(u,[0,0,1.])); e2=np.cross(u,e1); aw=wsum(B,('lowerarm_'+s,'hand_'+s,'upperarm_'+s)); ab=BVH(body,B.tri[(aw[B.tri]>.5).all(1)]); I=low(L,h.I['S'+s][:-1]); n,m=I.shape
    X=L.V[I]; q=X-E; sa=q@u; th=np.arctan2(q@e2,q@e1); send=LN-.014; sK=sa[:,K].mean(); dr=np.sign(np.sin(np.roll(th[:,K],-1)-th[:,K]).sum()); col=np.arange(n)*2*np.pi/n*dr; t0=np.angle(np.exp(1j*(th[:,K]-col)).mean()); new=X.copy(); rng=np.random.default_rng(5+(s=='r')); ph=rng.uniform(0,6,3)
    for k in range(K):
        t=k/K; st=send+(sK-send)*t; an=t0+col+.10*np.sin(3*col+ph[0])*(1-t); D=np.cos(an)[:,None]*e1+np.sin(an)[:,None]*e2; O=E+u*st; hh,F_=ab.ray(O+D*.12,-D,.12); rs=np.where(F_>=0,.12-hh,.03); rs=np.clip(rs,.022,np.interp(k,[0,6,17],[.0335,.036,.052])); rs=gaussian_filter(rs,1.2,mode='wrap'); g=sstep(band-.5,band+3.5,k); bag=.020*sstep(band,band+6,k)*(1+.55*np.sin(an-1.2)); gath=.0030*np.cos(11*an+ph[1]+.8*np.sin(2*an))+.0018*np.cos(17*an+ph[2]); rt=rs+.0046+.0010*np.cos(5*an)+bag+g*gath*(1-.5*t); P=O+D*rt[:,None]+u*(.006*np.cos(6*an+ph[2])*g*(1-t))[:,None]; b=1-sstep(.34,1.,t); xo=X[:,k]; so=(xo-E)@u; qo=xo-E-so[:,None]*u; ro=np.linalg.norm(qo,axis=1); lim=.050+.020*t; ro2=np.where(ro>lim,lim+(ro-lim)*.25,ro); xo=E+u*np.minimum(so,st+.012)[:,None]+qo*(ro2/ro)[:,None]; new[:,k]=xo*(1-b)+P*b
    L.V[I]=new; print('cuff',s,'row spacing at the wrist',np.linalg.norm(new[:,1]-new[:,0],axis=1).mean().round(4))
def folds(L,h):
    """more life in the hanging skirt: gathers under the belt, a few wide waves towards the hem; the hem ends just under the knee"""
    I=np.concatenate([h.I[p].ravel() for p in ('Fl','Fr','Bl','Br')]); I=np.unique(low(L,I)); V=L.V[I]; c=np.array([0,-.02]); an=np.arctan2(V[:,0],-(V[:,1]-c[1])); z=V[:,2]; z0=z.min(); t=np.clip((1.06-z)/(1.06-z0),0,1); w=.0100*np.cos(7*an+.9*np.sin(2*an+.4)+.5)+.0065*np.cos(11*an+1.9+1.2*np.sin(an))+.0035*np.cos(17*an+.3); g=.0032*np.cos(26*an+1.5*np.sin(3*an))+.0025*np.cos(37*an+2.); d=w*t**.9*sstep(.0,.35,t)+g*np.exp(-((z-1.02)/.045)**2)+.8*g*np.exp(-((z-1.165)/.035)**2); R=nrm(np.c_[V[:,:2]-c,0*z]); V=V+R*(np.maximum(d,-.35*np.abs(d))+.005*t)[:,None]; V[:,2]=np.where(z<.95,.502+(z-z0)*(.95-.502)/(.95-z0),z)+.006*np.cos(3*an+1)*t**2; L.V[I]=V
def seam(L,ps='Sl Sr'.split()):
    """armhole: which vertices belong to sleeve and body, which lie on the seam, and the way along the cloth to the seam"""
    from scipy.sparse.csgraph import dijkstra
    nm=np.array(L.names)[L.pc]; k0=L.kind==0; S_=np.zeros(len(L.V),bool); S_[L.Q[np.isin(nm,ps)&k0]]=True; F_=np.zeros(len(L.V),bool); F_[L.Q[np.isin(nm,('Fl','Fr','Bl','Br'))&k0]]=True; q=L.Q[k0]; E=np.concatenate([q[:,[0,1]],q[:,[1,2]],q[:,[2,3]],q[:,[3,0]]]); E=np.unique(np.sort(E,1),axis=0); d=np.linalg.norm(L.V[E[:,0]]-L.V[E[:,1]],axis=1); n=len(L.V); G=sparse.csr_matrix((d,(E[:,0],E[:,1])),shape=(n,n)); on=np.flatnonzero(S_&F_); D,_,src=dijkstra(G,directed=False,indices=on,min_only=True,return_predecessors=True); return S_,F_,on,D,src,graph(n,q)
def armhole(L,rounds=260):
    """under the arm and at the back of the armhole the draped cloth is crumpled between arm and chest: it is drawn smooth there, like a set-in sleeve that has been pulled straight"""
    S_,F_,on,D,src,A_=seam(L); z=L.V[:,2]; zs=np.where(src>=0,z[np.maximum(src,0)],9.); low_=1-sstep(1.425,1.462,zs); way=np.where(S_&~F_,1-sstep(.075,.135,D),1-sstep(.030,.085,D)); m=(low_*way)[:,None]; m[~np.isfinite(m)]=0; X=L.V.copy()
    for k in range(rounds): X=X+m*.5*(A_@X-X)
    e=np.where(S_&~F_,1-sstep(.012,.050,D),1-sstep(.010,.040,D)); e[~np.isfinite(e)]=0                                            # the seam itself: no ragged line, also over the shoulder
    for k in range(36): X=X+e[:,None]*.5*(A_@X-X)
    print('armhole: seam vertices',len(on),'height',z[on].min().round(3),z[on].max().round(3),'moved mm',(np.linalg.norm(X-L.V,axis=1).max()*1e3).round(1)); L.V=X; L.soft=(m[:,0]>.05)
def setin(L,it=36):
    """weights of a set-in sleeve: the body of the smock follows the trunk only, the sleeve the arm only, both flow into each other round the armhole"""
    arm=sum(BW[:,bi[b+x]] for b in ('upperarm_','lowerarm_') for x in 'lr'); Wt,_=BVH(body,B.tri[(arm[B.tri]<.42).all(1)]).attr(BW,L.V); S_,F_,on,D,src,A_=seam(L); Wa=Wt.copy(); x=L.V[:,0]
    for s,sg in (('l',1),('r',-1)):
        a=BW[:,bi['upperarm_'+s]]+BW[:,bi['lowerarm_'+s]]; q,_=BVH(body,B.tri[(a[B.tri]>.30).all(1)]).attr(BW,L.V); k=S_&(x*sg>0); Wa[k]=q[k]
    W=np.where((S_&~F_)[:,None],Wa,np.where((S_&F_)[:,None],(Wa+Wt)/2,Wt)); W=smooth_w(W,A_,it,.5); m=(1-sstep(.05,.13,D))[:,None]; m[~np.isfinite(m)]=0
    for _ in range(60): W=W+m*.5*(A_@W-W)
    h=bi['head']; W[:,bi['neck_01']]+=W[:,h]; W[:,h]=0; e=W.sum(1)<1e-6; W[e]=Wt[e]; return limit4(base_w(L,limit4(W)))
def smock():
    h,L,r=start('smock'); c=lambda n:h.I[n]; folds(L,h)
    for s in 'lr': cuffs(L,h,s)
    armhole(L)
    L.N=vnorm_q(L)
    for p in ('Fl','Fr','Bl','Br'): i=c(p); L.fold(i[:,0],i[:,2],.0042,.9,.0025,.0012)
    for s in 'lr': i=c('S'+s); L.fold(i[:,0],i[:,2],.0036,.9,.0025,.0012)
    n=c('N'); L.fold(n[:,-1],n[:,-3],.0034,.9,.0022,.0012); L.fold(n[0,:],n[2,:],.0034,.9,.0022,.0012); L.fold(n[-1,:],n[-3,:],.0034,.9,.0022,.0012); W=setin(L); W=limit4(skirt(L,W)); finish('smock',L,W)
def vnorm_q(L):
    """normals of the moved cloth"""
    Q=L.Q; N=np.zeros_like(L.V); f=np.cross(L.V[Q[:,2]]-L.V[Q[:,0]],L.V[Q[:,3]]-L.V[Q[:,1]])
    for k in range(4): np.add.at(N,Q[:,k],f)
    N=nrm(N); return N*np.sign((N*L.N).sum())
def hem(L):
    """the last hand of cloth above the shoe: the draped hem stands out in front in a sharp corner, here it falls close round the ankle"""
    from posekit import Skel; V=L.V; r=np.load(A+'/wip/rig.npz'); nm=[str(n) for n in r['names']]; J=lambda b:lbs(r['head'][nm.index(b)][None],np.eye(len(nm))[nm.index(b)][None],M)[0]
    for s,sg in (('l',1),('r',-1)):
        k=(V[:,0]*sg>0)&(V[:,2]<.20); K,F=J('calf_'+s),J('foot_'+s); v=V[k]; t=((v[:,2]-F[2])/(K[2]-F[2]))[:,None]; c=F[:2]*(1-t)+K[:2]*t+[0,-.004]; q=v[:,:2]-c; rr=np.linalg.norm(q,axis=1); si=q[:,1]/np.maximum(rr,1e-6); g=1-sstep(.10,.185,v[:,2]); lim=.0555+g*np.where(si<0,.0140,.0085)*np.abs(si)**1.5; new=np.where(rr>lim,lim+.28*(rr-lim),rr); new=rr+(new-rr)*(1-sstep(.165,.20,v[:,2])); V[k,:2]=c+q*(new/np.maximum(rr,1e-6))[:,None]
        print('hem',s,'pulled in, mm',((rr-new).max()*1e3).round(1),'front',(v[:,1].min()*1e3).round(),'->',(V[k][:,1].min()*1e3).round(),'back',(v[:,1].max()*1e3).round(),'->',(V[k][:,1].max()*1e3).round())
    L.N=vnorm_q(L)
def legs():
    """narrow trousers: the draped legs are pulled in towards the skin (folds stay, smaller), they end above the shoes"""
    h,L,r=start('legs'); c=lambda n:h.I[n]
    for s in 'lr': i=c('L'+s); L.fold(i[:,0],i[:,2],.0040,.9,.0025,.0012)
    sd,near,F_,_=bb.signed(L.V,.3); z=L.V[:,2]; k=np.interp(z,[.05,.20,.45,.75],[.50,.46,.50,.60]); new=np.where(sd>.004,.004+(sd-.004)*k,sd); L.V=L.V-nrm(L.V-near)*(np.abs(sd)-new)[:,None]*(sd>.004)[:,None]; z=L.V[:,2]; z0=z.min(); L.V[:,2]=np.where(z<.36,.092+(z-z0)*(.36-.092)/(.36-z0),z)
    hem(L)
    W=weights(L,14); rg=np.load(A+'/wip/rig.npz'); nm=[str(n) for n in rg['names']]; z=L.V[:,2]; sd_=np.where(L.V[:,0]>0,1,-1); T_,C_=rg['head'][nm.index('thigh_l')],rg['head'][nm.index('calf_l')]; ax=np.stack([np.interp(z,[C_[2]-.1,C_[2],T_[2]],[C_[i],C_[i],T_[i]]) for i in (0,1)],1); ax[:,0]*=sd_; k=1-.40*sstep(.505,.60,z); L.V[:,:2]=ax+(L.V[:,:2]-ax)*k[:,None]                  # under the skirt the legs get thinner, so a bent knee does not come through
    drop(L,(L.V[L.Q][:,:,2]>.600).all(1)); finish('legs',L,W)
def info():
    h,L,r=start('smock'); print('r',r,{n:h.I[n].shape for n in ('Fl','Bl','Sl','Sr','N')}); i=h.I['Sl']
    a=low(L,i); print('same column',(a[0]==a[-1]).mean(),(a[0]==a[-2]).mean(),a[0,:4],a[-1,:4],a[1,:4]); X=L.V[a[:,0]]; print('ring steps mm',(np.linalg.norm(np.diff(X,axis=0),axis=1)*1000).round(1))
    for k in (): P=L.V[i[k]] if i.max()<len(L.V) else None; print(k,P.mean(0).round(3),'girth',np.linalg.norm(np.diff(P,axis=0),axis=1).sum().round(3),'from skin',bb.signed(P,.2)[0].min().round(4),bb.signed(P,.2)[0].max().round(4))
if __name__=='__main__':
    for n in sys.argv[1:] or ('smock','legs'): globals()[n]()
