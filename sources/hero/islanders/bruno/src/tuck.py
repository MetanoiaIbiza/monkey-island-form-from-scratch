# tuck.py : lays the skin of neck and chest under collar and smock: wherever the finished cloth comes closer than the gap, the skin below it gives way. so there is no ragged line between collar and neck and nothing pokes through
from kit import *
def samples(V,T,step=.005):
    """points spread over triangles, about one every step"""
    a,b,c=V[T[:,0]],V[T[:,1]],V[T[:,2]]; e=np.sqrt(np.maximum(np.maximum(((a-b)**2).sum(1),((b-c)**2).sum(1)),((c-a)**2).sum(1))); n=np.clip(np.ceil(e/step).astype(int),1,14); o=[]
    for k in np.unique(n): m=n==k; i,j=[q.ravel() for q in np.meshgrid(np.arange(k+1),np.arange(k+1))]; q=i+j<=k; u,v=i[q]/k,j[q]/k; o.append((a[m][:,None]*(1-u-v)[None,:,None]+b[m][:,None]*u[None,:,None]+c[m][:,None]*v[None,:,None]).reshape(-1,3))
    return np.concatenate(o)
def tuck(V,T,NC,cV,cT,lo=(-.16,-.20,1.36),hi=(.16,.13,1.64),gap=.0018,deep=.0040,far=.016,rounds=40):
    """V,T,NC = skin with corner normals, cV,cT = finished cloth. returns moved vertices"""
    V=V.copy(); c=cV[cT]; k=((c.max(1)>lo)&(c.min(1)<hi)).all(1); P=samples(cV,cT[k]); P=P[((P>lo)&(P<hi)).all(1)]; s=V[T]; m=np.flatnonzero(((s.max(1)>np.array(lo)-.03)&(s.min(1)<np.array(hi)+.03)).all(1)); t=T[m]; key=np.unique(np.round(V,6),axis=0,return_inverse=True)[1].ravel(); first=np.zeros(key.max()+1,int); first[key[::-1]]=np.arange(len(V))[::-1]; w0=V.copy(); g=np.where(P[:,2]<1.505,deep,gap); n0=nrm(NC[m].mean(1)); worst=0
    for r in range(rounds):
        b=BVH(V,t); L,F,D,B=b.near(P,far+.004); ok=F>=0; fn=b.fn[np.maximum(F,0)]; fn=fn*np.sign((fn*n0[np.maximum(F,0)]).sum(1,keepdims=True)); d=((P-L)*fn).sum(1); a=ok&(d<g)&(d>-far)&(B.min(1)>-1e-6); e=np.where(a,g-d,0)
        inner=(np.abs(d)>.6*D)                                            # nearest point lies below the sample, not on a far border of the skin
        a&=inner; worst=float(e[a].max()) if a.any() else 0
        if r==0: print(f'  tuck: {len(P)} points of cloth, {int(a.sum())} too close, at most {worst*1e3:.1f} mm')
        if worst<2e-4: break
        f=F[a]; wb=B[a]; mv=np.zeros((key.max()+1,3)); mw=np.zeros(key.max()+1); sq=(wb**2).sum(1)
        for i in range(3): k_=key[t[f,i]]; q=wb[:,i]/sq*e[a]; np.add.at(mv,k_,-fn[a]*(q*wb[:,i])[:,None]); np.add.at(mw,k_,wb[:,i])
        V+=(mv/np.maximum(mw,1e-9)[:,None])[key]*1.15
    print(f'  tuck: after {r} rounds at most {worst*1e3:.2f} mm too close, skin moved by up to {np.linalg.norm(V-w0,axis=1).max()*1e3:.1f} mm'); return V
def margin(V,T,drop,chart,which=(1,),far=.030):
    """triangles that hide.py dropped come back when they lie close to the visible ones: nobody looks at a cut edge"""
    from scipy.spatial import cKDTree; c=V[T].mean(1); k=np.isin(chart,which); a=np.flatnonzero(drop&k); b=~drop&np.isin(chart,(0,1,5,6)); d,_=cKDTree(c[b]).query(c[a]); drop=drop.copy(); drop[a[d<far]]=False; print(f'  margin: {int((d<far).sum())} covered triangles of the neck kept'); return drop
def follow(V,W,cV,cT,cW,lo=(-.17,-.20,1.36),hi=(.17,.14,1.66),far=.014):
    """skin that lies under the cloth of neck and shoulders moves like that cloth, so it does not come through when an arm goes up"""
    m=np.flatnonzero(((V>lo)&(V<hi)).all(1)); b=BVH(cV,cT); L,F,D,B=b.near(V[m],far); ok=F>=0; W=W.copy(); d=((V[m]-L)*b.fn[np.maximum(F,0)]).sum(1)
    cN=vnorm(cV,cT); s=np.sign((b.fn[np.maximum(F,0)]*cN[cT[np.maximum(F,0)]].mean(1)).sum(1)); inside=ok&(d*s<0)&(np.abs(d)>.6*D); k=m[inside]; W[k]=(cW[cT[F[inside]]]*B[inside][:,:,None]).sum(1); print(f'  follow: {len(k)} skin vertices take the weights of the cloth over them'); return W
def wrists(V,W,cV,cT,cW,edge=.014,thin=.38):
    """under the cuff (it ends edge before the wrist joint) the forearm gets thinner and moves like the cuff over it: no skin comes through when hand and forearm turn, also with the few triangles of the phone version"""
    r=np.load(A+'/wip/rig.npz'); nm=[str(n) for n in r['names']]; V,W=V.copy(),W.copy()
    for s,sg in (('l',1),('r',-1)):
        E,H=r['head'][nm.index('lowerarm_'+s)],r['head'][nm.index('hand_'+s)]; L=np.linalg.norm(H-E); u=(H-E)/L; q=(V-E)@u; t=L-edge-q; m=np.flatnonzero((V[:,0]*sg>.3)&(t>0)); a=cW[:,[nm.index(x+s) for x in ('lowerarm_','hand_','upperarm_')]].sum(1)>.4; b=BVH(cV,cT[a[cT].all(1)]); _,F,_,B=b.near(V[m]); cw=(cW[b.T[F]]*B[:,:,None]).sum(1); k=sstep(.0005,.007,t[m])[:,None]; W[m]=W[m]*(1-k)+cw*k; ax=E+q[m][:,None]*u; V[m]=ax+(V[m]-ax)*(1-thin*sstep(0,.011,t[m]))[:,None]
        print(f'  wrist {s}: {len(m)} vertices under the cuff')
    return V,W/W.sum(1,keepdims=True)
