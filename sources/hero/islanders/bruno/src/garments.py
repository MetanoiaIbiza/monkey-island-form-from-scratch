# garments.py [name ...] : draped fine cloth (simulation pose) -> low game meshes with folded edges, rolled cuffs and weights, brought back to the rest pose -> wip/lo_<name>.npz
# arrays: Vs/Ns simulation pose, V/N rest pose, T, TU pattern metres, TK kind (0 cloth, 1 edge, 2 inner side, 3 cuff/roll), TP piece, W, pieces
from garm import *
B=load(); M=sim_pose(B); body=lbs(B.co,B.W,M); bb=BVH(body,B.tri); bi=B.bi
def bodyw():
    """smoothed body weights, so that every layer of cloth moves with the same soft field"""
    E=np.concatenate([B.tri[:,[0,1]],B.tri[:,[1,2]],B.tri[:,[2,0]]]); E=np.unique(np.sort(E,1),axis=0); n=len(B.co); A_=sparse.csr_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)); d=np.asarray(A_.sum(1)).ravel(); d[d==0]=1; A_=sparse.diags(1/d)@A_; W=B.W.copy()
    for s in 'lr':                                                    # fingers and hand never pull cloth
        k=[i for b,i in bi.items() if b.endswith('_'+s) and b.split('_')[0] in FOREB[1:]]; W[:,bi['lowerarm_'+s]]+=W[:,k].sum(1); W[:,k]=0
    return smooth_w(W,A_,14,.5)
BW=bodyw()
def weights(L,it=2,arm=1.,to_head=True):
    W,_=bb.attr(BW,L.V); q=L.Q[L.kind==0]; A_=graph(len(L.V),q); W=smooth_w(W,A_,it,.5)
    if arm<1:
        for s in 'lr': a,c=bi['upperarm_'+s],bi['clavicle_'+s]; W[:,c]+=W[:,a]*(1-arm); W[:,a]*=arm
    h=bi['head']; W[:,bi['neck_01']]+=W[:,h]; W[:,h]=0; W=limit4(W); return limit4(base_w(L,W[:len(L.src)] if False else W))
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
def start(name): h=load_hi(A+f'/wip/hi_{name}.npz'); r=h.r; h.r=1; L=Low2(h); L.names=[p['name'] for p in h.p]; return h,L,r
def low(L,nodes): return L.id[L.hi.vid[nodes]]
# everything happens on the fine cloth, atlas.py reduces the finished piece to its triangle budget
def shirt():
    h,L,r=start('shirt'); c=lambda n:h.I[n]
    for s in 'lr':
        i=c('S'+s); k=r+1; r1,r2=low(L,i[:-1,k]),low(L,i[:-1,k+3]); drop(L,np.isin(L.Q,low(L,i[:,:k])).any(1))         # sleeve ends higher, a thick rolled cuff closes it
        ringroll(L,r1,r2,0,[(.030,.0005),(.031,.0062),(.022,.0088),(.012,.0080),(-.002,.0076),(-.0085,.0030),(-.004,-.0035),(.010,-.0030)],'cuff'+s)
    n=c('N'); L.fold(n[:,-1],n[:,-3],.0030,.9,.002,.0012); W=weights(L,8); finish('shirt',L,W)
def vest():
    h,L,r=start('vest'); c=lambda n:h.I[n]; ns=6*r; k=2; f_=lambda e,i:L.fold(e,i,.0042,.9,.0025,.0012)
    for s in 'lr': f,b=c('F'+s),c('B'+s); f_(np.r_[f[::-1,0],f[0,1:]],np.r_[f[:k-1:-1,k],np.repeat(f[k,k],k),np.repeat(f[k,k],k-1) if k>1 else [],f[k,k:]][:len(f)+f.shape[1]-1]); f_(b[:,0],b[:,k]); f_(b[0,-(3*r+1):],b[k,-(3*r+1):]); f_(f[-1,ns:],f[-1-k,ns:]); f_(b[-1,ns:],b[-1-k,ns:])
    W=weights(L,12,.55); finish('vest',L,W)
def trousers():
    h,L,r=start('trousers'); c=lambda n:h.I[n]
    for s in 'lr':
        for p in ('O','IF','IB'): i=c(p+s); L.fold(i[:,0],i[:,2],.0040,.9,.0025,.0012)
    z=L.V[:,2]; L.V[:,2]=np.where(z<.46,.46+(z-.46)*(.46-.098)/(.46-.055),z)                    # a little shorter: ankles and sandals show
    W=weights(L,14); finish('trousers',L,W)
def cap():
    h,L,r=start('cap'); i=h.I['C']; e,n=low(L,i[:-1,0]),low(L,i[:-1,2]); ringroll(L,e,n,0,[(.0225,.0004),(.0235,.0046),(.018,.0068),(.010,.0068),(.001,.0060),(-.0050,.0024),(-.003,-.0022),(.008,-.0016)],'rim'); W=np.zeros((len(L.V),len(B.bones))); W[:,bi['head']]=1; finish('cap',L,W)
if __name__=='__main__':
    for n in sys.argv[1:] or ('shirt','vest','trousers','cap'): globals()[n]()
