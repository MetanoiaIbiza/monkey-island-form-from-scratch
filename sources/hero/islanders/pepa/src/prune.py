# prune.py [lo] [dry]: takes away triangles of the clothes that only do harm. 1. turned-in sides of hems that lie outside of the cloth they belong to (small dark spots, for example at the neckline).
# 2. triangles of the blouse body that nobody ever needs: in every pose each of their points is either covered from outside by another piece, or the sleeve lies directly under it (then the triangle only sticks
# out through the sleeve, for example as a dark flap at the armpit when the arm goes up). works on wip/part_clothes*.npz and the list of pieces in wip/at_clothes*.npz; settle.py runs it as its last step
from tbase import *; import acts
def poses(sk,clips=None,step=.25): return [acts.mats(sk,acts.CLIPS[c][1](sk,float(t))) for c in (clips or acts.CLIPS) for t in np.arange(0,acts.CLIPS[c][0],step)]
def vn(V,W,M): t=np.einsum('ij,jkl->ikl',W,M); return np.einsum('ikl,il->ik',t[:,:3,:3],V)+t[:,:3,3],t[:,:3,:3]
def needless(q,gar,pc,PS,over=.045,under=.016,face=.2):
    """triangles of blouse front and back that can go. returns a mask over all triangles and the share of poses in which each stuck out"""
    V,T,W,NC=q['V'],q['T'],w8(q['W']),q['NC'].astype('f8'); body=(gar=='blouse')&np.isin(pc,('front','back')); slv=(gar=='blouse')&np.char.startswith(pc.astype(str),'sleeve'); k=np.flatnonzero(body); B_=np.array([(.7,.15,.15),(.15,.7,.15),(.15,.15,.7),(1/3,1/3,1/3),(.96,.02,.02),(.02,.96,.02),(.02,.02,.96)]); need=np.zeros(len(k)); out=np.zeros(len(k)); oth=np.flatnonzero(~body)
    for M in PS:
        P,R=vn(V,W,M); fn=nrm(np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]])); nc=nrm(np.einsum('nckl,ncl->nck',R[T],NC).mean(1)); fn=fn*np.sign((fn*nc).sum(1,keepdims=True)+1e-12); bo,bs=BVH(P,T[oth]),BVH(P,T[slv]); fo,fs=fn[oth],fn[slv]
        p=np.einsum('nij,bi->nbj',P[T[k]],B_).reshape(-1,3); n=np.repeat(fn[k],len(B_),0); h,f=bo.ray(p+n*2e-4,n,over); cov=(f>=0)&((fo[np.maximum(f,0)]*n).sum(1)>face); h,f=bs.ray(p-n*2e-4,-n,under); slv_=(f>=0)&((fs[np.maximum(f,0)]*n).sum(1)>face); need+=(~cov&~slv_).reshape(len(k),-1).any(1); out+=(~cov&slv_).reshape(len(k),-1).any(1)
    g=np.zeros(len(T),bool); g[k[need==0]]=True; o=np.zeros(len(T)); o[k]=out/len(PS); w=np.zeros(len(T)); w[k]=need/len(PS); return g,o,w
def hems(q,K,gar,deep=.014,over=.03):
    """turned-in sides (K 2) of which a part lies in front of the outer side of the same garment and no part is needed openly. returns a mask over all triangles"""
    V,T=q['V'],q['T']; BD=load(); bv=BVH(BD.co,BD.tri); bn=vnorm(BD.co,BD.tri); n_=6; B_=np.array([(i,j,n_-i-j) for i in range(n_+1) for j in range(n_+1-i)])/n_*.94+.02; out=np.zeros(len(T),bool); fn=nrm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])); fn=fn*np.sign((fn*q['NC'].astype('f8').mean(1)).sum(1,keepdims=True)+1e-12)
    for g in sorted(set(gar)):
        k=np.flatnonzero((gar==g)&(K==2)); o=np.flatnonzero((gar==g)&(K!=2))
        if not len(k) or not len(o): continue
        p=np.einsum('nij,bi->nbj',V[T[k]],B_).reshape(-1,3); _,F,_,_=bv.near(p,.4); n=nrm(bn[BD.tri[np.maximum(F,0)]].mean(1)); b=BVH(V,T[o]); h,f=b.ray(p-n*1e-6,-n,deep); front=(f>=0)&((fn[o][np.maximum(f,0)]*n).sum(1)>.15); h,f=b.ray(p+n*1e-6,n,over); hid=(f>=0); out[k[front.reshape(len(k),-1).any(1)&~(~hid&~front).reshape(len(k),-1).any(1)]]=True
    return out
def run(sfx,dry=False):
    sk=acts.Skel.stored(A+'/wip/rig.npz'); f=A+f'/wip/part_clothes{sfx}.npz'; q=dict(np.load(f)); a=dict(np.load(A+f'/wip/at_clothes{sfx}.npz')); nm=[str(n).split('/') for n in np.load(A+'/wip/atlas.npz')['names']]; gar=np.array([nm[g][0] for g in a['G']]); pc=np.array([nm[g][1] for g in a['G']]); PS=poses(sk); g,o,w=needless(q,gar,pc,PS); hm=hems(q,a['K'],gar); n=len(q['T'])
    print(f"  taken away of {n} triangles: inner sides of hems {({x:int((hm&(gar==x)).sum()) for x in sorted(set(gar.tolist()))})}, blouse body {int(g.sum())} (looked at in {len(PS)} poses)"); g|=hm
    if not dry: cut=lambda d:{k:(v[~g] if getattr(v,'shape',(0,))[:1]==(n,) else v) for k,v in d.items()}; np.savez_compressed(f,**cut(q)); np.savez_compressed(A+f'/wip/at_clothes{sfx}.npz',**cut(a))
if __name__=='__main__': run('_lo' if 'lo' in sys.argv else '','dry' in sys.argv)
