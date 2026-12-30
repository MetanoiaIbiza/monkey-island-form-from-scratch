# check_wrists.py [m] : a check, makes nothing: how much skin of the wrist comes through the cuff, in every clip. samples of the covered skin look outwards: no cloth above them = they show
from tuck import *
SUF='_m' if 'm' in sys.argv[1:] else ''
def dens(V,T,W,step=.0035):
    """samples with weights"""
    a=[]; e=np.linalg.norm(V[T]-V[T[:,[1,2,0]]],axis=2).max(1); n=np.clip(np.ceil(e/step).astype(int),1,10)
    for k in np.unique(n): m=n==k; i,j=[q.ravel() for q in np.meshgrid(np.arange(k+1),np.arange(k+1))]; q=i+j<=k; u,v=i[q]/k,j[q]/k; b=np.stack([1-u-v,u,v],1); a.append((np.einsum('sk,tkd->tsd',b,V[T[m]]).reshape(-1,3),np.einsum('sk,tkd->tsd',b,W[T[m]]).reshape(-1,W.shape[1])))
    return np.concatenate([x[0] for x in a]),np.concatenate([x[1] for x in a])
r=np.load(A+'/wip/rig.npz'); nm=[str(n) for n in r['names']]; b=load_part('body'+SUF); c=load_part('clothes'+SUF); zc=np.load(A+'/wip/clips.npz'); bV,bT,bW=b['V'].astype(float),b['T'],b['W'].astype(float); cV,cT,cW=c['V'].astype(float),c['T'],c['W'].astype(float)
def pose(V,W,M): tm=np.einsum('ij,jkl->ikl',W,M); return np.einsum('ikl,il->ik',tm[:,:3,:3],V)+tm[:,:3,3]
def run(bV,bW,say=True):
    tot={}
    for s in 'lr':
        E,H=r['head'][nm.index('lowerarm_'+s)],r['head'][nm.index('hand_'+s)]; u=nrm(H-E); L=np.linalg.norm(H-E); sg=1 if s=='l' else -1; side=(bV[bT].mean(1)[:,0]*sg>0); P,PW=dens(bV,bT[side],bW); st=(P-E)@u; cov=st<L-.014-.004; P,PW=P[cov],PW[cov]; k=(cW[:,[nm.index(x+s) for x in ('lowerarm_','hand_','upperarm_')]].sum(1)>.4)[cT].all(1); ct=cT[k]
        if say and s=='l': print('covered samples',len(P),'skin reaches',round(float((L-.014-((bV[bT[side]].reshape(-1,3)-E)@u).min())*1e3),1),'mm under the cuff, cloth',k.sum())
        for cl in dict.fromkeys(zc['clip'].tolist()):
            ks=np.flatnonzero(zc['clip']==cl); w=(0,0)
            for q in ks[::5]:
                M=zc['M'][q].astype(float); p=pose(P,PW,M); cv=pose(cV,cW,M); e,h=[(M[nm.index(x+s)]@np.r_[r['head'][nm.index(x+s)],1])[:3] for x in ('lowerarm_','hand_')]; ax=nrm(h-e); d=p-e-((p-e)@ax)[:,None]*ax; d=nrm(d); hit,F=BVH(cv,ct).ray(p-d*.0004,d,.08); n=int((F<0).sum())
                if n>w[0]: w=(n,(q-ks[0])/(len(ks)-1))
            tot[cl+' '+s]=(w[0],round(float(w[1]),2))
    return tot
if __name__=='__main__': t=run(bV,bW); print(SUF or 'computer','samples that show (worst picture of the clip):',{k:v for k,v in t.items() if v[0]})
