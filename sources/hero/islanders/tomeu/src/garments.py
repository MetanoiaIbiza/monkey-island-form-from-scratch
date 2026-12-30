# garments.py [name ...] : draped fine cloth (simulation pose) -> low game meshes with folded edges, rolled cuffs and weights, brought back to the rest pose -> wip/lo_<name>.npz
# arrays: Vs/Ns simulation pose, V/N rest pose, T, TU pattern metres, TK kind (0 cloth, 1 edge, 2 inner side, 3 cuff/roll), TP piece, W, pieces
from garm import *
B=load(); M=sim_pose(B); body=lbs(B.co,B.W,M); bb=BVH(body,B.tri); bi=B.bi
def bodyw():
    """smoothed body weights, so that every layer of cloth moves with the same soft field"""
    E=np.concatenate([B.tri[:,[0,1]],B.tri[:,[1,2]],B.tri[:,[2,0]]]); E=np.unique(np.sort(E,1),axis=0); n=len(B.co); A_=sparse.csr_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)); d=np.asarray(A_.sum(1)).ravel(); d[d==0]=1; A_=sparse.diags(1/d)@A_; W=B.W.copy()
    for s in 'lr':                                                    # fingers and hand never pull cloth
        k=[i for b,i in bi.items() if b.endswith('_'+s) and b.split('_')[0] in FOREB]; W[:,bi['upperarm_'+s]]+=W[:,k].sum(1); W[:,k]=0
    return smooth_w(W,A_,14,.5)
BW=bodyw()
# body torso and sleeves take their weights from different skins: the torso from the trunk (plus a share of the arm close to the shoulder joint), the sleeves from the arm. The nearest point alone would tie the side of the waistcoat to the hanging arm
AI=[i for b,i in bi.items() if b.split('_')[0] in ARMB]; WA_=BW[:,AI].sum(1); TT=B.tri[(WA_[B.tri]<.5).all(1)]; bt=BVH(body,TT); TW=BW.copy(); TW[:,AI]=0; TW/=np.maximum(TW.sum(1,keepdims=True),1e-9); JO={s:arm_frame(M,B,sd)[0] for s,sd in (('l',1),('r',-1))}
bs={s:BVH(body,B.tri[(BW[:,[i for i in AI if B.bones[i].endswith('_'+s)]].sum(1)[B.tri]>=.30).all(1)]) for s in 'lr'}
def weights(L,it=2,arm=1.,near=(.09,.19),sleeve={}):
    """arm: share of the arm that a layer takes over near the joint; near: distances from the shoulder joint between which the arm lets go; sleeve: {side: piece names}"""
    W,_=bb.attr(BW,L.V); Wt,_=bt.attr(TW,L.V); d=np.minimum(*[np.linalg.norm(L.V-JO[s],axis=1) for s in 'lr']); f=(1-sstep(near[0],near[1],d))[:,None]*arm; W=W*f+Wt*(1-f)
    for s,ns_ in sleeve.items():
        k=np.isin(L.pc,[L.names.index(n) for n in ns_]); v=np.unique(L.Q[k]); o=np.unique(L.Q[~k&(L.kind==0)]); Ws,_=bs[s].attr(BW,L.V[v]); sh=np.isin(v,o)[:,None]; W[v]=np.where(sh,.5*W[v]+.5*Ws,Ws)
    q=L.Q[L.kind==0]; A_=graph(len(L.V),q); on=np.zeros(len(L.V),bool); on[np.unique(q)]=True; W=smooth_w(W,A_,it,.5,fix=~on); h=bi['head']; W[:,bi['neck_01']]+=W[:,h]; W[:,h]=0; return limit4(base_w(L,limit4(W)))
def ringroll(L,ids,inn,uvw,prof,name,t0=0.):
    """rolled cuff round an opening: ids/inn low vertex rows (closed), prof = [(way along the sleeve from the edge row inwards in m, offset outwards in m)], uv: u along the opening, v along the profile"""
    P=L.V[ids]; I=L.V[inn]; N=L.N[ids]; d=nrm(I-P); d=nrm(d-(d*N).sum(1,keepdims=True)*N); k=len(ids); seg=np.linalg.norm(np.roll(P,-1,0)-P,axis=1); u=np.r_[0,np.cumsum(seg)]; pr=np.array(prof); v=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pr,axis=0),axis=1))]; n0=len(L.V); X=np.concatenate([P+d*a+N*b for a,b in prof]); L.V=np.concatenate([L.V,X]); m=len(prof); L.src=np.concatenate([L.src]+[L.src[ids]]*m); id_=n0+np.arange(k*m).reshape(m,k); tg=np.gradient(pr,axis=0); pn=nrm(np.stack([tg[:,1],-tg[:,0]],1)); s_=1 if (pn[len(pn)//2]@np.array([0,1.]))>0 else -1; NN=np.stack([nrm(d*(pn[j,0]*s_)+N*(pn[j,1]*s_)) for j in range(m)]); L.N=np.concatenate([L.N,NN.reshape(-1,3)]); Q,U,QN=[],[],[]
    for j in range(m-1):
        for i in range(k):
            q=(i+1)%k; Q.append([id_[j,i],id_[j,q],id_[j+1,q],id_[j+1,i]]); U.append([(u[i],v[j]),(u[i+1],v[j]),(u[i+1],v[j+1]),(u[i],v[j+1])]); QN.append([NN[j,i],NN[j,q],NN[j+1,q],NN[j+1,i]])
    Q,U,QN=np.array(Q),np.array(U)+uvw,np.array(QN); g=np.cross(L.V[Q[:,1]]-L.V[Q[:,0]],L.V[Q[:,3]]-L.V[Q[:,0]]); 
    if (g*QN.mean(1)).sum()<0: Q,U,QN=Q[:,::-1],U[:,::-1],QN[:,::-1]
    pc=len(L.names); L.names.append(name); L.Q=np.concatenate([L.Q,Q]); L.UV=np.concatenate([L.UV,U]); L.kind=np.concatenate([L.kind,np.full(len(Q),3)]); L.pc=np.concatenate([L.pc,np.full(len(Q),pc)]); L.QN=np.concatenate([L.QN,QN]); L.roll=getattr(L,'roll',[])+[(id_,ids)]
def drop(L,mask): k=~mask; L.Q,L.UV,L.kind,L.pc,L.QN=L.Q[k],L.UV[k],L.kind[k],L.pc[k],L.QN[k]
def finish(name,L,W,z=None):
    for id_,ids in getattr(L,'roll',[]):
        for r_ in id_: W[r_]=W[ids]
    L.final(); u,i=np.unique(L.T,return_inverse=True); V,W,T=L.V[u],limit4(W[u]),i.reshape(L.T.shape); N=nrm(L.TN); R=unlbs(V,W,M); Nr=unlbs_n(N.reshape(-1,3),W[T].reshape(-1,W.shape[1]),M).reshape(N.shape); np.savez_compressed(A+f'/wip/lo_{name}.npz',Vs=V,Ns=N,V=R,N=Nr,T=T,TU=L.TU,TK=L.TK,TP=L.TP,W=W,pieces=np.array(L.names)); print(f'{name}: {len(T)} tris',{str(n):int((L.TP==k).sum()) for k,n in enumerate(L.names)},'rest z',R[:,2].min().round(3),R[:,2].max().round(3))
def start(name,sm=0):
    """fine cloth -> mesh. sm: rounds of smoothing that take the small ripples of the simulation off the creases without shrinking the cloth (open edges stay)"""
    h=load_hi(A+f'/wip/hi_{name}.npz')
    if sm:
        q=h.vid[h.qn]; A_=graph(h.n,q); e=np.sort(np.concatenate([q[:,[0,1]],q[:,[1,2]],q[:,[2,3]],q[:,[3,0]]]),1); u,c=np.unique(e,axis=0,return_counts=True); fx=np.zeros(h.n,bool); fx[u[c==1].ravel()]=True; x=h.x.copy()
        for _ in range(sm):
            for k in (.5,-.52): d=k*((A_@x)-x); d[fx]=0; x=x+d
        print(name,'smoothed by at most mm',(np.linalg.norm(x-h.x,axis=1).max()*1000).round(2)); h.x=x
    r=h.r; h.r=1; L=Low2(h); L.names=[p['name'] for p in h.p]; return h,L,r
def low(L,nodes): return L.id[L.hi.vid[nodes]]
# everything happens on the fine cloth, atlas.py reduces the finished piece to its triangle budget
def lies_under(h,L):
    """1 for the cloth of the trunk and the first centimetres of the sleeves behind their seam, 0 for the rest of the sleeves: they lie outside of the waistcoat even where they touch it"""
    a=np.ones(len(L.V)); tr=np.unique(np.concatenate([low(L,h.I[n+s]).ravel() for n in 'FB' for s in 'lr']))
    for s in 'lr':
        i=h.I['S'+s]; X=L.V[low(L,i)]; dl=np.linalg.norm(np.diff(X,axis=1),axis=2).mean(0); way=np.r_[np.cumsum(dl[::-1])[::-1],0]; a[low(L,i)]=1-sstep(.012,.042,way)[None,:]; print('sleeve rows',i.shape,'length',way[0].round(3))
    a[tr]=1; return a
def under(L,W,over='vest',allow=1.):
    """cloth that lies under another garment takes over its weights (softly from its edge inwards): two layers that move alike cannot come through each other. L.V: simulation pose"""
    p=A+f'/wip/lo_{over}.npz'
    if not os.path.exists(p): print('no',over); return W
    d=np.load(p); T=d['T']; e=np.unique(T[d['TK']==1]); e=e if len(e) else np.arange(1); from scipy.spatial import cKDTree; de=cKDTree(d['Vs'][e]).query(d['Vs'])[0]; to=T[d['TK']==0]; b=BVH(d['Vs'],to); _c,F,D,bc=b.near(L.V); al=np.ones(len(L.V)); al[:len(np.atleast_1d(allow))]=allow; al[len(np.atleast_1d(allow)):]=0 if np.ndim(allow) else 1; Wo=(d['W'][to[F]]*bc[:,:,None]).sum(1); near=(de[to[F]]*bc).sum(1); m=(sstep(.004,.024,near)*(1-sstep(.018,.030,D))*al)[:,None]; print('under the',over,int((m>.99).sum()),'points'); return W*(1-m)+Wo*m
def below(L,over='vest',allow=1.,gap=(.0065,.015),most=.03):
    """presses cloth that lies under another garment to at least `gap` below it (at its edge, further inside), fading out beyond the edge of the garment"""
    p=A+f'/wip/lo_{over}.npz'
    if not os.path.exists(p): print('no',over); return
    d=np.load(p); k=d['TK']==0; T=d['T'][k]; b=BVH(d['Vs'],T); C_,F,D,bc=b.near(L.V); n=nrm((d['Ns'][k][F]*bc[:,:,None]).sum(1)); c0=d['Vs'].mean(0); out=np.sign(((d['Vs'][T].mean(1)-c0*[1,1,0]-d['Vs'][T].mean(1)*[0,0,1])*d['Ns'][k].mean(1)).sum()); n*=out; q=L.V-C_; sd=(q*n).sum(1); td=np.sqrt(np.maximum(D**2-sd**2,0)); from scipy.spatial import cKDTree; e=np.unique(d['T'][d['TK']==1]); de=cKDTree(d['Vs'][e]).query(C_)[0] if len(e) else D*0+1; g_=gap[0]+(gap[1]-gap[0])*sstep(.006,.032,de); mv=np.clip(sd+g_,0,most)*(1-sstep(.004,.020,td))*(1-sstep(.008,.015,sd))*allow; A_=graph(len(L.V),L.Q); m0=mv.copy()
    for _ in range(4): mv=np.maximum(m0,A_@mv*np.minimum(1,allow+.0))*np.where(m0>0,1,.93)
    L.V=L.V-n*mv[:,None]; print('pressed below the',over,'by up to mm',round(mv.max()*1000,1),'points',int((mv>1e-4).sum()),'sign',out)
def shirt():
    h,L,r=start('shirt',2); al=lies_under(h,L); below(L,allow=al); c=lambda n:h.I[n]
    for s in 'lr':
        i=c('S'+s); k=r+1; r1,r2=low(L,i[:-1,k]),low(L,i[:-1,k+3]); drop(L,np.isin(L.Q,low(L,i[:,:k])).any(1))         # sleeve ends higher, a thick rolled cuff closes it
        ringroll(L,r1,r2,0,[(.030,.0005),(.031,.0062),(.022,.0088),(.012,.0080),(-.002,.0076),(-.0085,.0030),(-.004,-.0035),(.010,-.0030)],'cuff'+s)
    n=c('N'); L.fold(n[:,-1],n[:,-3],.0030,.9,.002,.0012); W=under(L,weights(L,16,.80,(.12,.21),{s:['S'+s,'cuff'+s] for s in 'lr'}),allow=al); finish('shirt',L,W)
def vest():
    h,L,r=start('vest',3); c=lambda n:h.I[n]; ns=6*r; k=2; f_=lambda e,i:L.fold(e,i,.0042,.9,.0025,.0012)
    for s in 'lr': f,b=c('F'+s),c('B'+s); f_(np.r_[f[::-1,0],f[0,1:]],np.r_[f[:k-1:-1,k],np.repeat(f[k,k],k),np.repeat(f[k,k],k-1) if k>1 else [],f[k,k:]][:len(f)+f.shape[1]-1]); f_(b[:,0],b[:,k]); f_(b[0,-(3*r+1):],b[k,-(3*r+1):]); f_(f[-1,ns:],f[-1-k,ns:]); f_(b[-1,ns:],b[-1-k,ns:])
    W=weights(L,22,.42,(.10,.20)); finish('vest',L,W)
def trousers():
    h,L,r=start('trousers',5); c=lambda n:h.I[n]
    for s in 'lr':
        for p in ('O','IF','IB'): i=c(p+s); L.fold(i[:,0],i[:,2],.0040,.9,.0025,.0012)
    z=L.V[:,2]; L.V[:,2]=np.where(z<.46,.46+(z-.46)*(.46-.098)/(.46-.055),z)                    # a little shorter: ankles and sandals show
    W=weights(L,14); finish('trousers',L,W)
def cap():
    h,L,r=start('cap',14); i=h.I['C']; e,n=low(L,i[:-1,0]),low(L,i[:-1,2]); ringroll(L,e,n,0,[(.0225,.0004),(.0235,.0046),(.018,.0068),(.010,.0068),(.001,.0060),(-.0050,.0024),(-.003,-.0022),(.008,-.0016)],'rim'); W=np.zeros((len(L.V),len(B.bones))); W[:,bi['head']]=1; finish('cap',L,W)
if __name__=='__main__':
    for n in sys.argv[1:] or ('vest','shirt','trousers','cap'): globals()[n]()
